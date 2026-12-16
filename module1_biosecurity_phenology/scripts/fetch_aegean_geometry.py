#!/usr/bin/env python3
"""
Download Natural Earth 1:10m public-domain land & country boundary GeoJSON,
clip strictly to the Aegean / Western Anatolia cartographic bounding box
(lon 24.4..30.1 E, lat 36.3..40.5 N), and cache a lightweight JSON polygon file
for crisp, geographically authentic vector cartography (Figure 0 / Map).

Upstream license: Natural Earth — Public Domain (https://www.naturalearthdata.com/)
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)
OUT_PATH = RAW_DIR / "aegean_coastline_ne10m.json"

LON_MIN, LON_MAX = 24.2, 30.2
LAT_MIN, LAT_MAX = 36.2, 40.6

URL_COUNTRIES = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_0_countries.geojson"


def ring_intersects_bbox(ring: list[list[float]]) -> bool:
    for lon, lat in ring:
        if LON_MIN <= lon <= LON_MAX and LAT_MIN <= lat <= LAT_MAX:
            return True
    return False


def clip_polygon_rings(coords, iso_code: str) -> list[dict]:
    out = []
    # Polygon: list of rings; exterior ring is coords[0]
    if not coords:
        return out
    ext = coords[0]
    if ring_intersects_bbox(ext):
        # Round to 4 decimals (~11m precision) and keep rings cleanly
        simplified = [[round(p[0], 4), round(p[1], 4)] for p in ext]
        holes = [
            [[round(p[0], 4), round(p[1], 4)] for p in h]
            for h in coords[1:]
            if ring_intersects_bbox(h)
        ]
        out.append({"iso": iso_code, "exterior": simplified, "holes": holes})
    return out


def main() -> int:
    if OUT_PATH.exists():
        print(f"[CACHE] {OUT_PATH.name} ({OUT_PATH.stat().st_size / 1024:.1f} KB)")
        return 0

    print("[FETCH] Natural Earth 10m admin_0 countries GeoJSON ...")
    req = urllib.request.Request(
        URL_COUNTRIES,
        headers={"User-Agent": "AegeanOliveOpenScience/1.0"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    kept = []
    for feat in data.get("features", []):
        props = feat.get("properties") or {}
        iso = props.get("ISO_A3") or props.get("ADM0_A3") or "UNK"
        if iso not in ("TUR", "GRC", "BGR"):
            continue
        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        if gtype == "Polygon":
            kept.extend(clip_polygon_rings(geom["coordinates"], iso))
        elif gtype == "MultiPolygon":
            for poly in geom["coordinates"]:
                kept.extend(clip_polygon_rings(poly, iso))

    payload = {
        "source": "Natural Earth 1:10m Admin 0 Countries (Public Domain)",
        "bbox": [LON_MIN, LAT_MIN, LON_MAX, LAT_MAX],
        "polygons": kept,
    }
    OUT_PATH.write_text(json.dumps(payload), encoding="utf-8")
    print(f"[OK] Saved {len(kept)} Aegean land polygons to {OUT_PATH.name} ({OUT_PATH.stat().st_size / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
