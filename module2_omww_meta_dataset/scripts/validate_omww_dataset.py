#!/usr/bin/env python3
"""
Validate the Module II OMWW meta-dataset CSV against structural rules,
DOI regex integrity, duplicate DOI checks, and anti-hallucination guardrails.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
CSV_PATH = BASE_DIR / "data" / "omww_meta_seed_verified.csv"
SCHEMA_PATH = BASE_DIR / "schema" / "omww_study_schema.json"

DOI_RE = re.compile(r"^10\.\d{4,9}/[-._;()/:A-Za-z0-9]+$")
REC_RE = re.compile(r"^OMWW-\d{4}$")
OA_ID_RE = re.compile(r"^https://openalex\.org/W\d+$")


def main() -> int:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    required = schema["required"]
    valid_tracks = set(schema["properties"]["search_track"]["enum"])
    valid_screening = set(schema["properties"]["screening_status"]["enum"])
    valid_extraction = set(schema["properties"]["extraction_status"]["enum"])

    errors: list[str] = []
    seen_dois: set[str] = set()
    seen_ids: set[str] = set()

    with CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            print("[FAIL] Empty CSV")
            return 1
        missing_cols = [c for c in required if c not in reader.fieldnames]
        if missing_cols:
            print(f"[FAIL] Missing required columns: {missing_cols}")
            return 1

        rows = list(reader)

    if len(rows) < 10:
        errors.append(f"Expected >= 10 seed records, found {len(rows)}")

    for i, r in enumerate(rows, start=2):
        rid = r["record_id"]
        doi = r["doi"]
        if not REC_RE.match(rid):
            errors.append(f"Line {i}: invalid record_id '{rid}'")
        if rid in seen_ids:
            errors.append(f"Line {i}: duplicate record_id '{rid}'")
        seen_ids.add(rid)

        if not DOI_RE.match(doi):
            errors.append(f"Line {i}: invalid DOI '{doi}'")
        if doi.lower() in seen_dois:
            errors.append(f"Line {i}: duplicate DOI '{doi}'")
        seen_dois.add(doi.lower())

        if not OA_ID_RE.match(r["openalex_id"]):
            errors.append(f"Line {i}: invalid openalex_id '{r['openalex_id']}'")

        yr = int(r["publication_year"])
        if not (2010 <= yr <= 2026):
            errors.append(f"Line {i}: publication_year out of range ({yr})")

        if r["search_track"] not in valid_tracks:
            errors.append(f"Line {i}: invalid search_track '{r['search_track']}'")
        if r["screening_status"] not in valid_screening:
            errors.append(f"Line {i}: invalid screening_status '{r['screening_status']}'")
        if r["extraction_status"] not in valid_extraction:
            errors.append(f"Line {i}: invalid extraction_status '{r['extraction_status']}'")

        # Guardrail: if extraction_status == PENDING_FULLTEXT_EXTRACTION, numeric lab fields MUST NOT hold guessed numbers
        if r["extraction_status"] == "PENDING_FULLTEXT_EXTRACTION":
            for col in ("raw_cod_mg_l", "raw_total_phenols_mg_l", "cod_removal_pct", "phenol_recovery_or_removal_pct"):
                if r[col] != "PENDING_FULLTEXT_EXTRACTION":
                    errors.append(f"Line {i}: unverified value in '{col}' while extraction_status is PENDING")

    if errors:
        print(f"[FAIL] {len(errors)} validation errors:")
        for e in errors[:20]:
            print("  -", e)
        return 1

    by_track: dict[str, int] = {}
    oa_count = 0
    for r in rows:
        by_track[r["search_track"]] = by_track.get(r["search_track"], 0) + 1
        if r["is_open_access"] == "true":
            oa_count += 1

    print(f"[PASS] Validated {len(rows)} DOI-verified OMWW & bioprotection records (0 errors, 0 duplicate DOIs).")
    print(f"       Tracks: {by_track}")
    print(f"       Open-access articles ready for immediate full-text extraction: {oa_count}/{len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
