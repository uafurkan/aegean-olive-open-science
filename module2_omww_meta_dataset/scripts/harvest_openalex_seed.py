#!/usr/bin/env python3
"""
Harvest a 100% DOI-verified bibliographic seed dataset of peer-reviewed articles
from the OpenAlex open scientific catalog (CC0) across three PRISMA tracks:
  1. OMWW phenolic recovery & valorization (membrane, adsorption, Fenton, enzymatic)
  2. OMWW / olive polyphenols vs. Xylella fastidiosa
  3. OMWW / olive by-products vs. Bactrocera oleae

Strict Anti-Hallucination Rule:
  Only verified bibliographic metadata returned by OpenAlex is populated.
  All experimental/wet-lab columns are initialized to 'PENDING_FULLTEXT_EXTRACTION'.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

OPENALEX_URL = "https://api.openalex.org/works"
DOI_RE = re.compile(r"^10\.\d{4,9}/[-._;()/:A-Za-z0-9]+$")

TRACK_QUERIES = [
    {
        "track": "omww_phenolic_recovery",
        "search": "olive mill wastewater phenolic recovery hydroxytyrosol",
        "per_page": 25,
    },
    {
        "track": "omww_phenolic_recovery",
        "search": "olive mill wastewater Fenton laccase membrane phenolic",
        "per_page": 20,
    },
    {
        "track": "omww_xylella_biocontrol",
        "search": "Xylella fastidiosa olive polyphenols antimicrobial",
        "per_page": 20,
    },
    {
        "track": "omww_xylella_biocontrol",
        "search": "Xylella fastidiosa olive mill wastewater phenolic",
        "per_page": 15,
    },
    {
        "track": "omww_xylella_biocontrol",
        "search": "Xylella fastidiosa olive extract antimicrobial",
        "per_page": 15,
    },
    {
        "track": "omww_bactrocera_biocontrol",
        "search": "Bactrocera oleae olive phenolic biopesticide",
        "per_page": 20,
    },
    {
        "track": "omww_bactrocera_biocontrol",
        "search": "Bactrocera oleae oviposition deterrent olive",
        "per_page": 20,
    },
    {
        "track": "omww_bactrocera_biocontrol",
        "search": "Bactrocera oleae olive fruit fly temperature climate model",
        "per_page": 20,
    },
]


def clean_doi(raw_doi: str | None) -> str | None:
    if not raw_doi:
        return None
    d = raw_doi.strip()
    for prefix in ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "doi:"):
        if d.lower().startswith(prefix):
            d = d[len(prefix):]
    d = d.strip()
    if DOI_RE.match(d):
        return d
    return None


def query_openalex(search_str: str, per_page: int) -> list[dict]:
    params = {
        "search": search_str,
        "filter": "type:article,has_doi:true,publication_year:2014-2026",
        "sort": "cited_by_count:desc",
        "per-page": str(per_page),
        "select": "id,doi,title,publication_year,cited_by_count,open_access,authorships,primary_location",
    }
    url = f"{OPENALEX_URL}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "AegeanOliveOpenScience/0.1 (mailto:open-science@example.org)"
        },
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("results", [])


def title_matches_track(title: str, track: str) -> bool:
    tl = title.lower()
    if track == "omww_phenolic_recovery":
        has_waste_stream = any(k in tl for k in ("wastewater", "omww", "mill waste", "pomace", "processing waste"))
        has_chem = any(k in tl for k in ("phenolic", "polyphenol", "hydroxytyrosol", "fenton", "laccase", "membrane", "adsorption", "valoris", "valoriz"))
        return ("olive" in tl) and has_waste_stream and has_chem
    if track == "omww_xylella_biocontrol":
        return ("xylella" in tl) and any(k in tl for k in ("olive", "polyphenol", "phenolic", "wastewater", "extract", "antimicrobial", "by-product", "pomace", "mill"))
    if track == "omww_bactrocera_biocontrol":
        return ("bactrocera oleae" in tl or "olive fruit fly" in tl)
    return True


def main() -> int:
    seen_dois: set[str] = set()
    rows: list[dict] = []
    rec_num = 1

    for q in TRACK_QUERIES:
        print(f"[OPENALEX] Querying track={q['track']} ...")
        results = query_openalex(q["search"], q["per_page"])
        kept = 0
        for item in results:
            doi = clean_doi(item.get("doi"))
            title = (item.get("title") or "").strip().replace("\n", " ")
            if not doi or not title:
                continue
            if doi.lower() in seen_dois:
                continue
            if not title_matches_track(title, q["track"]):
                continue

            seen_dois.add(doi.lower())
            authorships = item.get("authorships") or []
            first_author = "Unknown"
            country_code = ""
            if authorships:
                first_author = (authorships[0].get("author") or {}).get("display_name") or "Unknown"
                countries = authorships[0].get("countries") or []
                if countries:
                    country_code = str(countries[0])

            primary_loc = item.get("primary_location") or {}
            source = primary_loc.get("source") or {}
            journal = source.get("display_name") or "Unknown"
            is_oa = bool((item.get("open_access") or {}).get("is_oa", False))

            rows.append(
                {
                    "record_id": f"OMWW-{rec_num:04d}",
                    "doi": doi,
                    "openalex_id": item.get("id", ""),
                    "publication_year": int(item.get("publication_year") or 0),
                    "first_author": first_author,
                    "country_code": country_code,
                    "title": title,
                    "journal": journal,
                    "is_open_access": str(is_oa).lower(),
                    "cited_by_count": int(item.get("cited_by_count") or 0),
                    "search_track": q["track"],
                    "screening_status": "seed_title_abstract_screen",
                    "extraction_status": "PENDING_FULLTEXT_EXTRACTION",
                    "mill_type": "PENDING_FULLTEXT_EXTRACTION",
                    "process_family": "PENDING_FULLTEXT_EXTRACTION",
                    "scale": "PENDING_FULLTEXT_EXTRACTION",
                    "raw_cod_mg_l": "PENDING_FULLTEXT_EXTRACTION",
                    "raw_total_phenols_mg_l": "PENDING_FULLTEXT_EXTRACTION",
                    "cod_removal_pct": "PENDING_FULLTEXT_EXTRACTION",
                    "phenol_recovery_or_removal_pct": "PENDING_FULLTEXT_EXTRACTION",
                    "target_compound": "PENDING_FULLTEXT_EXTRACTION",
                    "biocontrol_target": (
                        "Xylella_fastidiosa"
                        if q["track"] == "omww_xylella_biocontrol"
                        else "Bactrocera_oleae"
                        if q["track"] == "omww_bactrocera_biocontrol"
                        else "PENDING_FULLTEXT_EXTRACTION"
                    ),
                    "notes": "Harvested from OpenAlex API; awaiting double-blind full-text extraction.",
                }
            )
            rec_num += 1
            kept += 1
        print(f"  -> Kept {kept} DOI-verified papers for {q['track']}")
        time.sleep(0.5)

    out_csv = DATA_DIR / "omww_meta_seed_verified.csv"
    fieldnames = list(rows[0].keys()) if rows else []
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    sha = hashlib.sha256(out_csv.read_bytes()).hexdigest()
    meta = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "source": "OpenAlex REST API (CC0)",
        "total_verified_records": len(rows),
        "tracks": {
            t["track"]: sum(1 for r in rows if r["search_track"] == t["track"])
            for t in TRACK_QUERIES
        },
        "open_access_count": sum(1 for r in rows if r["is_open_access"] == "true"),
        "csv_file": out_csv.name,
        "csv_sha256": sha,
    }
    (DATA_DIR / "omww_seed_provenance.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[OK] Wrote {len(rows)} DOI-verified seed records to {out_csv} (sha256={sha[:12]}...)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
