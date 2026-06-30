"""
Batch runner — processes thousands of candidates without loading all
results into memory at once and without running them serially.

Design:
  - ProcessPoolExecutor (not threads): extraction work is CPU/IO-bound
    (file parsing, network calls for GitHub), and processes sidestep the
    GIL, unlike threads, for the CPU-bound parsing portion.
  - Streaming write to .jsonl: each candidate's result is written to disk
    immediately and discarded from memory. Memory usage is O(1) per
    candidate, not O(N) for the whole batch.
  - Per-candidate failure isolation: one bad source or malformed file
    never aborts the batch; it's logged to a separate errors file.
"""

from __future__ import annotations

import json
import os
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from transformer.pipeline import run_pipeline


def _worker(candidate_id: str, source_refs: list[str], config: dict[str, Any]) -> dict[str, Any]:
    """Module-level function — required so ProcessPoolExecutor can pickle it for worker processes."""
    return run_pipeline(candidate_id=candidate_id, source_refs=source_refs, config=config)


def run_batch(
    candidates: list[dict[str, Any]],
    config: dict[str, Any],
    output_path: str = "output/batch_output.jsonl",
    error_path: str = "output/batch_errors.jsonl",
    max_workers: int = min(8, os.cpu_count() or 1),
    chunk_size: int = 200,
) -> None:
    """
    candidates: list of {"candidate_id": str, "sources": list[str]}
    config: the runtime projection config dict (already loaded from JSON)

    Results stream to output_path as newline-delimited JSON, one line per
    candidate, written as soon as each candidate finishes — not buffered
    until the whole batch completes.
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    total = len(candidates)
    success, failed = 0, 0

    with (
        open(output_path, "w", encoding="utf-8") as out_f,
        open(error_path, "w", encoding="utf-8") as err_f,
        ProcessPoolExecutor(max_workers=max_workers) as pool,
    ):
        for chunk_start in range(0, total, chunk_size):
            chunk = candidates[chunk_start: chunk_start + chunk_size]
            futures = {
                pool.submit(_worker, c["candidate_id"], c["sources"], config): c["candidate_id"]
                for c in chunk
            }
            for future in as_completed(futures):
                cid = futures[future]
                try:
                    result = future.result()
                    out_f.write(json.dumps(result, default=str) + "\n")
                    out_f.flush()
                    success += 1
                except Exception:
                    err_f.write(json.dumps({"candidate_id": cid, "error": traceback.format_exc()}) + "\n")
                    err_f.flush()
                    failed += 1

            print(f"[BATCH] {chunk_start + len(chunk)}/{total} processed ({success} ok, {failed} failed)")

    print(f"\n[BATCH COMPLETE] {success} succeeded, {failed} failed.")
    print(f"  Output -> {output_path}")
    print(f"  Errors -> {error_path}")
