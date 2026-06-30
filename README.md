# Multi-Source Candidate Data Transformer

A pipeline that ingests messy, conflicting candidate data from multiple
sources (structured + unstructured) and produces one canonical, confidence-
scored, provenance-tracked "Golden Profile" per candidate, projectable into
any shape via a runtime JSON config.

## Quick start

No dependencies beyond the Python standard library.

```bash
cd candidate-transformer
python cli.py
```

This runs the bundled sample inputs through both `configs/default_config.json`
and `configs/minimal_config.json`, prints the result, and writes it to
`output/demo_default.json` and `output/demo_minimal.json`.

## Running against your own inputs

```bash
python cli.py \
  --candidate-id C001 \
  --sources sample_inputs/ats_blob.json sample_inputs/recruiter_notes.txt \
  --config configs/default_config.json \
  --out output/c001.json
```

`--sources` accepts any mix of:
- `.json` → ATS JSON blob (structured)
- `.csv` → recruiter export (structured)
- `.txt` → recruiter notes or resume prose (unstructured)
- `.pdf` / `.docx` → resume (unstructured) — see "Known limitations" below
- A GitHub profile URL (`https://github.com/<username>`) — real API call, no auth needed
- A LinkedIn profile URL — **stub only**, see below

At least one structured and one unstructured source should be provided
(the spec requirement); the pipeline will warn but not crash if you don't.

## Running the tests

```bash
python tests/test_normalizers.py
python tests/test_merge.py
python tests/test_project.py
```

Each file is self-contained (no pytest dependency) and prints PASS/FAIL
per test. 18 tests total, covering the edge cases called out in the
design doc: ambiguous phone country codes, cyclic skill aliases,
overlapping employment date ranges, and all three missing-value policies.

## Folder structure

```
candidate-transformer/
├── cli.py                          # entry point
├── configs/
│   ├── default_config.json         # full schema, matches spec's default output table
│   └── minimal_config.json         # subset + remap example, matches spec's example config
├── sample_inputs/
│   ├── ats_blob.json                # structured — ATS JSON with deliberately mismatched field names
│   ├── recruiter_export.csv         # structured — recruiter CSV
│   ├── recruiter_notes.txt          # unstructured — free text, deliberately conflicts with ATS data
│   └── resume.txt                   # unstructured — resume prose (stands in for PDF/DOCX, see limitations)
├── src/transformer/
│   ├── schema.py                    # CanonicalProfile, FieldValue dataclasses
│   ├── detect.py                    # phase 1: source type detection
│   ├── extractors/
│   │   ├── structured.py            # CSV + ATS JSON, including the ATS field-name remap table
│   │   └── unstructured.py          # resume/notes regex extraction, real GitHub API call, LinkedIn stub
│   ├── normalizers/
│   │   ├── dates.py                 # -> strict YYYY-MM
│   │   ├── phones.py                # -> E.164-ish
│   │   ├── countries.py             # -> ISO-3166 alpha-2
│   │   └── skills.py                # -> canonical lowercase + alias collapsing
│   ├── merge.py                     # phase 4: conflict resolution (the core logic)
│   ├── confidence.py                # phase 5
│   ├── project.py                   # phase 6: runtime config engine
│   ├── validate.py                  # phase 7
│   └── pipeline.py                  # wires all phases together
├── tests/
└── output/                          # generated JSON lands here
```

## Where to change things

**To change what fields appear in output / rename them / set a missing-value
policy**: edit or create a config JSON in `configs/`. No code changes needed.
Config shape:

```json
{
  "fields": [
    { "path": "full_name", "type": "string", "required": true },
    { "path": "primary_email", "from": "emails[0]", "type": "string", "required": true },
    { "path": "phone", "from": "phones[0]", "type": "string", "normalize": "E164" },
    { "path": "skills", "from": "skills[].name", "type": "string[]", "normalize": "canonical" }
  ],
  "include_confidence": true,
  "on_missing": "null"
}
```

`path` is the OUTPUT key; `from` is the path into the canonical profile
(defaults to `path` if omitted). `skills[].name` is the one piece of path
syntax beyond plain dot/bracket access — `[]` maps the rest of the path
over every item in a list.

**To change source trust weights**: `schema.py`, `SOURCE_TRUST` dict.

**To change skill aliases**: `normalizers/skills.py`, `_ALIASES` dict.

**To fix ATS field-name mismatches** (if your real ATS uses different
keys than the sample): `extractors/structured.py`, `_ATS_FIELD_MAP` dict.

## Merge / conflict-resolution policy

1. **Recency gate**: if two sources disagree on a scalar field and their
   extraction timestamps differ by more than 30 days, the newer source
   wins outright, regardless of trust.
2. **Source-trust tiebreak**: within the 30-day window, higher
   `SOURCE_TRUST` wins (recruiter notes > ATS JSON > recruiter CSV >
   LinkedIn > GitHub > resume).
3. **List fields** (emails, phones, skills) are unioned and deduplicated,
   never overwritten.
4. **Overlapping employment date ranges** at the same company are kept as
   separate entries flagged `overlap_flag: true`, never silently merged
   or dropped — a human should resolve genuine ambiguity.

Every scalar assignment carries a `FieldValue` with `source`, `method`,
`confidence`, and `extracted_at`, so any value in the final profile is
traceable back to where it came from.

## Known limitations / deliberately descoped

- **PDF/DOCX extraction**: the unstructured extractor currently reads
  `.pdf`/`.docx` paths as plain text for demo purposes. Production would
  swap in `pdfplumber` (PDF) and `python-docx` (DOCX) at the single point
  marked `_extract_binary_prose_stub()` in `extractors/unstructured.py` —
  no other code changes needed, since the function returns the same
  `dict` shape regardless of how the text was obtained.
- **Entity extraction from free text** uses regex + a fixed keyword list,
  not real NER. A production version would swap this for spaCy phrase
  matching. This is a known source of false negatives (skills not in the
  hardcoded list won't be found) — documented, not hidden.
- **LinkedIn extraction is a stub.** LinkedIn has no public unauthenticated
  profile API; a real integration requires their partner API + OAuth,
  which is out of scope for this assignment. The stub raises a clear,
  caught exception so the pipeline degrades gracefully rather than crash.
- **Country/phone normalization** uses small hardcoded lookup tables for
  the demo. Production would use `pycountry` and `phonenumbers` libraries
  for full coverage.
- **No full JSON-schema validation** — `validate.py` checks required-field
  presence and a basic type tag, not a complete schema validator. Kept
  intentionally lightweight per the assignment's lower-priority note on
  output surface polish.

## Demo video notes

A design decision worth highlighting: phone numbers with no explicit
country code and no inferable hint are tagged `UNRESOLVED:<digits>`
rather than guessed — this directly implements the spec's "wrong-but-
confident is worse than honestly-empty" principle.

An edge case worth showing on camera: running the pipeline with a GitHub
URL pointed at a real profile, and again with a bad/unreachable URL,
demonstrating the source is skipped with a warning rather than crashing
the whole run.
