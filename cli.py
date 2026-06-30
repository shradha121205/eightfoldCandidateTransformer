#!/usr/bin/env python3
"""
CLI for the Multi-Source Candidate Data Transformer.

Usage:
    python cli.py --candidate-id C001 \\
        --sources sample_inputs/ats_blob.json sample_inputs/recruiter_notes.txt \\
        --config configs/default_config.json \\
        --out output/c001_default.json

Run with no args to execute against the bundled sample inputs with both
the default and minimal configs (useful for a quick demo / sanity check).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from transformer.pipeline import run_pipeline
from transformer.batch import run_batch


def _demo_run() -> None:
    """No-args convenience path: runs the bundled samples through both configs."""
    base = Path(__file__).parent
    sources = [
        str(base / "sample_inputs" / "ats_blob.json"),
        str(base / "sample_inputs" / "recruiter_notes.txt"),
    ]

    for config_name in ["default_config.json", "minimal_config.json"]:
        config_path = base / "configs" / config_name
        with open(config_path) as f:
            config = json.load(f)

        print(f"\n{'=' * 60}\nRunning with {config_name}\n{'=' * 60}")
        result = run_pipeline(candidate_id="DEMO-001", source_refs=sources, config=config)

        out_dir = base / "output"
        out_dir.mkdir(exist_ok=True)
        out_path = out_dir / f"demo_{config_name.replace('_config.json', '')}.json"
        with open(out_path, "w") as f:
            json.dump(result, f, indent=2)

        print(json.dumps(result, indent=2))
        print(f"\nWritten to {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-Source Candidate Data Transformer")
    parser.add_argument("--candidate-id", type=str, help="Candidate identifier")
    parser.add_argument("--sources", nargs="+", help="Paths to each source")
    parser.add_argument("--config", type=str, help="Path to runtime projection config JSON")
    parser.add_argument("--out", type=str, help="Path to write the output JSON (default: stdout only)")
    parser.add_argument(
        "--batch", type=str,
        help=(
            "Path to a JSON manifest for batch mode: a list of "
            '{"candidate_id": str, "sources": [str, ...]} objects. '
            "Processes in parallel and streams results to --batch-output."
        ),
    )
    parser.add_argument("--batch-output", type=str, default="output/batch_output.jsonl")
    parser.add_argument("--batch-errors", type=str, default="output/batch_errors.jsonl")
    parser.add_argument("--max-workers", type=int, default=None)
    args = parser.parse_args()

    if args.batch:
        if not args.config:
            parser.error("--config is required with --batch")
        with open(args.config) as f:
            config = json.load(f)
        with open(args.batch) as f:
            candidates = json.load(f)
        kwargs = {}
        if args.max_workers:
            kwargs["max_workers"] = args.max_workers
        run_batch(
            candidates, config,
            output_path=args.batch_output,
            error_path=args.batch_errors,
            **kwargs,
        )
        return

    if not args.candidate_id and not args.sources and not args.config:
        _demo_run()
        return

    if not (args.candidate_id and args.sources and args.config):
        parser.error("--candidate-id, --sources, and --config are all required together.")

    with open(args.config) as f:
        config = json.load(f)

    result = run_pipeline(candidate_id=args.candidate_id, source_refs=args.sources, config=config)
    print(json.dumps(result, indent=2))

    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(result, f, indent=2)
        print(f"\nWritten to {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
