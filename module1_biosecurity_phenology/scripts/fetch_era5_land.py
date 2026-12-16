#!/usr/bin/env python3
"""
Fetch and cache 20 years (2006-2025) of hourly ECMWF Copernicus ERA5-Land
reanalysis data (~9 km / 0.1 deg) via the Open-Meteo Historical Archive API
for five representative Aegean olive-growing corridors in Western Türkiye.

License: MIT (Code) | Upstream Data: Copernicus ERA5-Land via Open-Meteo (CC-BY 4.0)
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

START_DATE = "2006-01-01"
END_DATE = "2025-12-31"
API_URL = "https://archive-api.open-meteo.com/v1/archive"

# Five canonical Aegean olive corridors spanning north-to-south latitudinal gradient
CORRIDORS = [
    {
        "id": "edremit",
        "name": "Edremit (Balıkesir)",
        "province": "Balıkesir",
        "region_note": "Northern Aegean Gulf corridor (Ayvalık cultivar zone)",
        "latitude": 39.5961,
        "longitude": 27.0244,
    },
    {
        "id": "ayvalik",
        "name": "Ayvalık (Balıkesir)",
        "province": "Balıkesir",
        "region_note": "Coastal Northern Aegean olive plain",
        "latitude": 39.3193,
        "longitude": 26.6934,
    },
    {
        "id": "kemalpasa",
        "name": "Kemalpaşa–Bornova (İzmir)",
        "province": "İzmir",
        "region_note": "Central Aegean / İzmir research & Memecik-Domat belt",
        "latitude": 38.4262,
        "longitude": 27.4167,
    },
    {
        "id": "aydin",
        "name": "Aydın (Büyük Menderes)",
        "province": "Aydın",
        "region_note": "Inland Southern-Central Aegean valley (Memecik belt)",
        "latitude": 37.8444,
        "longitude": 27.8458,
    },
    {
        "id": "milas",
        "name": "Milas (Muğla)",
        "province": "Muğla",
        "region_note": "Southern Aegean Memecik corridor",
        "latitude": 37.3167,
        "longitude": 27.7833,
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_corridor(corridor: dict, force: bool = False) -> Path:
    out_path = RAW_DIR / f"era5_land_{corridor['id']}_{START_DATE}_{END_DATE}.json"
    if out_path.exists() and not force:
        print(f"[CACHE] {corridor['id']}: {out_path.name} ({out_path.stat().st_size / 1e6:.2f} MB)")
        return out_path

    params = {
        "latitude": corridor["latitude"],
        "longitude": corridor["longitude"],
        "start_date": START_DATE,
        "end_date": END_DATE,
        "hourly": "temperature_2m,relative_humidity_2m,precipitation",
        "models": "era5_land",
        "timezone": "UTC",
    }
    url = f"{API_URL}?{urllib.parse.urlencode(params)}"
    print(f"[FETCH] {corridor['name']} ({corridor['latitude']}, {corridor['longitude']}) ...")

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "AegeanOliveOpenScience/0.1 (Non-Commercial Academic Open Science)"
        },
    )
    raw_bytes = None
    for attempt in range(1, 5):
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                raw_bytes = resp.read()
            break
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < 4:
                wait_s = 20 * attempt
                print(f"  [RATE LIMIT 429] Waiting {wait_s}s before retry {attempt + 1}/4 ...")
                time.sleep(wait_s)
            else:
                raise
    assert raw_bytes is not None

    payload = json.loads(raw_bytes.decode("utf-8"))
    if "hourly" not in payload or "temperature_2m" not in payload["hourly"]:
        raise RuntimeError(f"Unexpected payload structure for {corridor['id']}: keys={list(payload.keys())}")

    # Attach non-destructive provenance wrapper metadata
    payload["_provenance"] = {
        "corridor_id": corridor["id"],
        "corridor_name": corridor["name"],
        "requested_latitude": corridor["latitude"],
        "requested_longitude": corridor["longitude"],
        "grid_latitude": payload.get("latitude"),
        "grid_longitude": payload.get("longitude"),
        "grid_elevation_m": payload.get("elevation"),
        "start_date": START_DATE,
        "end_date": END_DATE,
        "model": "era5_land",
        "timezone": "UTC",
        "fetched_utc": datetime.now(timezone.utc).isoformat(),
        "source_api": API_URL,
        "n_hours": len(payload["hourly"]["time"]),
    }

    tmp_path = out_path.with_suffix(".tmp.json")
    tmp_path.write_text(json.dumps(payload), encoding="utf-8")
    tmp_path.replace(out_path)
    print(
        f"  -> Saved {out_path.name}: {payload['_provenance']['n_hours']:,} hourly obs, "
        f"grid=({payload.get('latitude')}, {payload.get('longitude')}), elev={payload.get('elevation')}m"
    )
    return out_path


def main() -> int:
    force = "--force" in sys.argv
    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "start_date": START_DATE,
        "end_date": END_DATE,
        "model": "era5_land",
        "corridors": [],
    }
    for idx, corridor in enumerate(CORRIDORS):
        path = fetch_corridor(corridor, force=force)
        data = json.loads(path.read_text(encoding="utf-8"))
        prov = data["_provenance"]
        manifest["corridors"].append(
            {
                **corridor,
                "file": path.name,
                "sha256": sha256_file(path),
                "grid_latitude": prov["grid_latitude"],
                "grid_longitude": prov["grid_longitude"],
                "grid_elevation_m": prov["grid_elevation_m"],
                "n_hours": prov["n_hours"],
            }
        )
        if idx < len(CORRIDORS) - 1:
            time.sleep(1.5)

    manifest_path = RAW_DIR / "provenance_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[OK] Provenance manifest written to {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
