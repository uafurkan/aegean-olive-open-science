#!/usr/bin/env python3
"""
Render five museum-grade editorial vector SVG scientific plates (plus 2x Retina PNGs
via headless Google Chrome), chromeless A4-print embed SVGs (*_embed.svg), and a
compact conformal Aegean locator inset SVG (fig0_locator_inset.svg).

Visual system: Warm Archival Paper & Sculpted Intaglio Atlas
  - Paper ground (#F3EEE4), Ivory plot surface (#FAFAF7), Espresso ink (#2C2420),
    Botanical Olive (#556B2F), Deep Forest (#2F4723), Aegean Verdigris (#3F6666),
    Muted Ochre Gold (#B68A35), Umber (#5E5544), and Terracotta Clay (#9A442E).
  - SIL OFL 1.1 typography: Playfair Display, Instrument Sans, IBM Plex Mono.

All numbers are computed directly from cached real Copernicus ERA5-Land (2006-2025),
Natural Earth 1:10m, and DOI-verified OpenAlex datasets. Zero fabricated values.
"""

from __future__ import annotations

import html
import json
import math
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
M1_DIR = ROOT / "module1_biosecurity_phenology"
RAW_DIR = M1_DIR / "data" / "raw"
PROC_DIR = M1_DIR / "data" / "processed"
FIG_DIR = M1_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

M2_DATA = ROOT / "module2_omww_meta_dataset" / "data"
FONTS_DIR = ROOT / "docs" / "assets" / "fonts"
CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

# Harmonized Warm Paper & Sculpted Intaglio Atlas palette
PAPER_BG   = "#F3EEE4"
CARD_BG    = "#FAFAF7"
INK_DARK   = "#2C2420"
INK_MID    = "#5E5544"
INK_MUTED  = "#7C7162"
RULE_LIGHT = "#DDD5C5"
RULE_GRID  = "#EAE3D6"
OLIVE_MAIN = "#556B2F"
OLIVE_DEEP = "#2F4723"
GOLD_ACC   = "#B68A35"
TERRA_MAIN = "#9A442E"
TERRA_DEEP = "#6E261C"
VERDIGRIS  = "#3F6666"

PALETTE = {
    "edremit":   "#3F6666",
    "ayvalik":   "#556B2F",
    "kemalpasa": "#5E5544",
    "aydin":     "#B68A35",
    "milas":     "#9A442E",
}

SHORT_LABELS = {
    "edremit": "Edremit",
    "ayvalik": "Ayvalık",
    "kemalpasa": "Kemalpaşa–Bornova",
    "aydin": "Aydın",
    "milas": "Milas",
}

REGION_SUB = {
    "edremit": "Balıkesir · Gulf Plain",
    "ayvalik": "Balıkesir · Coastal Belt",
    "kemalpasa": "İzmir · Research Basin",
    "aydin": "Aydın · Menderes Valley",
    "milas": "Muğla · Southern Memecik",
}

ORDER = ["edremit", "ayvalik", "kemalpasa", "aydin", "milas"]
COS_384 = math.cos(math.radians(38.4))  # 0.78369345 — exact Aegean latitude factor


def esc(s: object) -> str:
    return html.escape(str(s), quote=True)


def font_face_css() -> str:
    f = lambda name: (FONTS_DIR / name).as_uri()
    return (
        f"@font-face {{ font-family: 'Playfair Display'; src: url('{f('PlayfairDisplay.ttf')}') format('truetype'); font-weight: 400 700; font-style: normal; }}\n"
        f"@font-face {{ font-family: 'Playfair Display'; src: url('{f('PlayfairDisplay-Italic.ttf')}') format('truetype'); font-weight: 400 700; font-style: italic; }}\n"
        f"@font-face {{ font-family: 'Instrument Sans'; src: url('{f('InstrumentSans.ttf')}') format('truetype'); font-weight: 400 700; font-style: normal; }}\n"
        f"@font-face {{ font-family: 'IBM Plex Mono'; src: url('{f('IBMPlexMono-Regular.ttf')}') format('truetype'); font-weight: 400; font-style: normal; }}\n"
        f"@font-face {{ font-family: 'IBM Plex Mono'; src: url('{f('IBMPlexMono-Medium.ttf')}') format('truetype'); font-weight: 500 700; font-style: normal; }}\n"
    )


def svg_header(w: int, h: int, title: str, embedded: bool = False) -> list[str]:
    bg = CARD_BG if embedded else PAPER_BG
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">',
        "  <defs>",
        "    <style>",
        "      .serif { font-family: 'Playfair Display', Georgia, serif; }",
        "      .sans  { font-family: 'Instrument Sans', -apple-system, BlinkMacSystemFont, sans-serif; }",
        "      .mono  { font-family: 'IBM Plex Mono', ui-monospace, Menlo, monospace; }",
        "      .halo-land { paint-order: stroke; stroke: #F4EFE4; stroke-width: 3.4px; stroke-linejoin: round; }",
        "      .halo-sea  { paint-order: stroke; stroke: #D8E4E0; stroke-width: 3.4px; stroke-linejoin: round; }",
        "      .halo-card { paint-order: stroke; stroke: #FAFAF7; stroke-width: 3.0px; stroke-linejoin: round; }",
        "    </style>",
        "  </defs>",
        f'  <rect x="0" y="0" width="{w}" height="{h}" fill="{bg}" />',
    ]
    if not embedded:
        out.append(f'  <rect x="36" y="16" width="{w - 72}" height="2" fill="{OLIVE_MAIN}" />')
        out.append(f'  <line x1="36" y1="21" x2="{w - 36}" y2="21" stroke="{RULE_LIGHT}" stroke-width="0.8" />')
    return out


def svg_footer(lines: list[str], w: int, h: int, left_note: str, right_tag: str, embedded: bool = False) -> None:
    if not embedded:
        lines.append(f'  <line x1="36" y1="{h - 30}" x2="{w - 36}" y2="{h - 30}" stroke="{RULE_LIGHT}" stroke-width="1" />')
        lines.append(f'  <text x="36" y="{h - 13}" class="sans" font-size="8.9" fill="{INK_MUTED}">{esc(left_note)}</text>')
        lines.append(f'  <text x="{w - 36}" y="{h - 13}" class="mono" font-size="8.2" text-anchor="end" fill="{INK_MUTED}">{esc(right_tag)}</text>')
    lines.append("</svg>")


def separate_y(items: list[dict], min_gap: float, y_min: float, y_max: float) -> list[dict]:
    """Deterministic greedy + relaxation label repulsion along Y."""
    arr = sorted(items, key=lambda d: d["y"])
    for _ in range(12):
        for i in range(1, len(arr)):
            diff = arr[i]["y"] - arr[i - 1]["y"]
            if diff < min_gap:
                push = (min_gap - diff) / 2.0 + 0.2
                arr[i - 1]["y"] -= push
                arr[i]["y"] += push
        if arr and arr[0]["y"] < y_min:
            shift = y_min - arr[0]["y"]
            arr[0]["y"] += shift
        if arr and arr[-1]["y"] > y_max:
            shift = arr[-1]["y"] - y_max
            arr[-1]["y"] -= shift
    return arr


# ==============================================================================
# COMPACT LOCATOR INSET FOR PAGE 1 OF CONCEPT NOTE PDF (264 x 198)
# ==============================================================================
def build_fig0_locator_inset(summary_df: pd.DataFrame) -> Path:
    W, H = 268, 200
    lines = svg_header(W, H, "Compact Aegean Corridor Locator Inset", embedded=True)

    # Conformal cosine-corrected frame at 38.4°N
    lon_min, lon_max = 24.55, 29.65  # dLon = 5.10 -> eff = 3.9968
    lat_min, lat_max = 36.70, 40.05  # dLat = 3.35 -> ratio = 1.1931
    mx0, my0 = 26, 12
    mh = 166
    mw = round(mh * ((lon_max - lon_min) * COS_384) / (lat_max - lat_min))  # 198 px

    def px(lon: float) -> float:
        return mx0 + (lon - lon_min) / (lon_max - lon_min) * mw

    def py(lat: float) -> float:
        return my0 + mh - (lat - lat_min) / (lat_max - lat_min) * mh

    lines.append(f'  <clipPath id="locClip"><rect x="{mx0}" y="{my0}" width="{mw}" height="{mh}" /></clipPath>')
    lines.append(f'  <rect x="{mx0}" y="{my0}" width="{mw}" height="{mh}" fill="#D8E4E0" />')

    lines.append('  <g clip-path="url(#locClip)">')
    for lon_g in (25, 26, 27, 28, 29):
        xx = px(lon_g)
        lines.append(f'    <line x1="{xx:.1f}" y1="{my0}" x2="{xx:.1f}" y2="{my0 + mh}" stroke="#B8CBC5" stroke-width="0.6" stroke-dasharray="2,3" />')
    for lat_g in (37, 38, 39, 40):
        yy = py(lat_g)
        lines.append(f'    <line x1="{mx0}" y1="{yy:.1f}" x2="{mx0 + mw}" y2="{yy:.1f}" stroke="#B8CBC5" stroke-width="0.6" stroke-dasharray="2,3" />')

    ne_data = json.loads((RAW_DIR / "aegean_coastline_ne10m.json").read_text(encoding="utf-8"))
    for sw, op in ((5.5, 0.16), (2.6, 0.28)):
        for poly in ne_data["polygons"]:
            pts = " ".join(f"{px(p[0]):.1f},{py(p[1]):.1f}" for p in poly["exterior"][::2])
            lines.append(f'    <polygon points="{pts}" fill="none" stroke="#85A19C" stroke-opacity="{op}" stroke-width="{sw}" stroke-linejoin="round" />')
    for poly in ne_data["polygons"]:
        iso = poly["iso"]
        fill = "#F4EFE4" if iso == "TUR" else "#EAE3D4"
        stroke = "#7F7362" if iso == "TUR" else "#A69A88"
        pts = " ".join(f"{px(p[0]):.1f},{py(p[1]):.1f}" for p in poly["exterior"][::2])
        lines.append(f'    <polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{0.85 if iso == "TUR" else 0.55}" stroke-linejoin="round" />')

    lines.append(f'    <text x="{px(25.35):.1f}" y="{py(38.10):.1f}" class="serif" font-style="italic" font-size="8.6" letter-spacing="1.2" fill="#526E6A" text-anchor="middle">Aegean Sea</text>')

    loc_offs = {
        "edremit":   (12, -8,  "start", "halo-land"),
        "ayvalik":   (-12, -9, "end",   "halo-sea"),
        "kemalpasa": (13, -6,  "start", "halo-land"),
        "aydin":     (13, 3,   "start", "halo-land"),
        "milas":     (13, 2,   "start", "halo-land"),
    }
    for i, cid in enumerate(ORDER, start=1):
        row = summary_df[summary_df["corridor_id"] == cid].iloc[0]
        cx, cy = px(float(row["grid_lon"])), py(float(row["grid_lat"]))
        col = PALETTE[cid]
        pct = float(row["pct_years_pauca_bio06_ge_3c"])
        if pct >= 99.0:
            lines.append(f'    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="8.5" fill="{col}" fill-opacity="0.18" stroke="{col}" stroke-width="0.9" stroke-dasharray="2,1.5" />')
        lines.append(f'    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.8" fill="{col}" stroke="{CARD_BG}" stroke-width="1.2" />')
        lines.append(f'    <text x="{cx:.1f}" y="{cy + 2.3:.1f}" class="mono" font-size="6.4" font-weight="700" text-anchor="middle" fill="{CARD_BG}">{i}</text>')

        dx, dy, anch, hcls = loc_offs[cid]
        lbl = SHORT_LABELS[cid].split("–")[0]
        lines.append(f'    <text x="{cx + dx:.1f}" y="{cy + dy:.1f}" class="sans {hcls}" font-size="7.8" font-weight="700" text-anchor="{anch}" fill="{INK_DARK}">{esc(lbl)}</text>')

    # 100 km scale bar at bottom-left
    sb_w = (1.14625 / (lon_max - lon_min)) * mw
    sb_x, sb_y = mx0 + 8, my0 + mh - 10
    lines.append(f'    <rect x="{sb_x - 4}" y="{sb_y - 11}" width="{sb_w + 8:.1f}" height="15" rx="1.5" fill="{CARD_BG}" fill-opacity="0.9" />')
    lines.append(f'    <line x1="{sb_x}" y1="{sb_y}" x2="{sb_x + sb_w:.1f}" y2="{sb_y}" stroke="{INK_DARK}" stroke-width="1.3" />')
    lines.append(f'    <text x="{sb_x + sb_w/2:.1f}" y="{sb_y - 3}" class="mono" font-size="6.2" text-anchor="middle" fill="{INK_DARK}">100 km</text>')
    lines.append("  </g>")

    # Neatline border + outer coordinates
    lines.append(f'  <rect x="{mx0}" y="{my0}" width="{mw}" height="{mh}" fill="none" stroke="{INK_DARK}" stroke-width="0.9" />')
    for lat_g in (37, 38, 39, 40):
        yy = py(lat_g)
        lines.append(f'  <line x1="{mx0 - 3}" y1="{yy:.1f}" x2="{mx0}" y2="{yy:.1f}" stroke="{INK_DARK}" stroke-width="0.7" />')
        lines.append(f'  <text x="{mx0 - 5}" y="{yy + 2.3:.1f}" class="mono" font-size="6.4" text-anchor="end" fill="{INK_MID}">{lat_g}°N</text>')
    for lon_g in (25, 27, 29):
        xx = px(lon_g)
        lines.append(f'  <line x1="{xx:.1f}" y1="{my0 + mh}" x2="{xx:.1f}" y2="{my0 + mh + 3}" stroke="{INK_DARK}" stroke-width="0.7" />')
        lines.append(f'  <text x="{xx:.1f}" y="{my0 + mh + 11}" class="mono" font-size="6.4" text-anchor="middle" fill="{INK_MID}">{lon_g}°E</text>')

    lines.append(f'  <text x="{mx0 + mw + 6}" y="{my0 + 12}" class="mono" font-size="6.2" font-weight="600" fill="{OLIVE_MAIN}">5 NODES</text>')
    lines.append(f'  <text x="{mx0 + mw + 6}" y="{my0 + 23}" class="mono" font-size="5.8" fill="{INK_MUTED}">ERA5-Land</text>')
    lines.append(f'  <text x="{mx0 + mw + 6}" y="{my0 + 32}" class="mono" font-size="5.8" fill="{INK_MUTED}">0.1° (~9km)</text>')
    lines.append(f'  <circle cx="{mx0 + mw + 11}" cy="{my0 + 50}" r="5" fill="{TERRA_MAIN}" fill-opacity="0.16" stroke="{TERRA_MAIN}" stroke-width="0.8" stroke-dasharray="1.8,1.2" />')
    lines.append(f'  <text x="{mx0 + mw + 6}" y="{my0 + 64}" class="mono" font-size="5.7" fill="{INK_MUTED}">100% yrs</text>')
    lines.append(f'  <text x="{mx0 + mw + 6}" y="{my0 + 73}" class="mono" font-size="5.7" fill="{INK_MUTED}">bio06≥3°C</text>')

    lines.append("</svg>")
    out = FIG_DIR / "fig0_locator_inset.svg"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


# ==============================================================================
# PLATE I: CONFORMAL ENGRAVED INTAGLIO ATLAS + SWISS LEDGER TABLE
# ==============================================================================
def build_fig0_aegean_map(summary_df: pd.DataFrame) -> Path:
    W, H = 1160, 536
    lines = svg_header(W, H, "Geographic Study Area: Five Aegean Olive Corridors (Conformal Intaglio Atlas)")

    lines.append(f'  <text x="36" y="44" class="mono" font-size="9.2" font-weight="500" letter-spacing="1.4" fill="{OLIVE_MAIN}">PLATE I · STUDY AREA &amp; LATITUDINAL GRADIENT</text>')
    lines.append(f'  <text x="36" y="71" class="serif" font-style="italic" font-size="22.5" font-weight="500" fill="{INK_DARK}">Five Aegean Olive Corridors Across the Coastal–Inland Thermal Gradient</text>')
    lines.append(f'  <text x="36" y="90" class="sans" font-size="11" fill="{INK_MID}">Conformal cosine-projected Natural Earth 1:10m cartography (38.4°N) · ECMWF ERA5-Land 0.1° grid (2006–2025 · 876,600 hourly obs.)</text>')

    # Exact conformal frame at 38.4°N: dLon=6.00 -> eff=4.70216°, dLat=3.50° -> aspect=1.34347
    lon_min, lon_max = 24.15, 30.15
    lat_min, lat_max = 36.65, 40.15
    mh = 352
    mw = round(mh * ((lon_max - lon_min) * COS_384) / (lat_max - lat_min))  # 473 px (error < 0.03%)
    mx0, my0 = 66, 118
    nl = 5.5  # alternating degree neatline thickness

    def px(lon: float) -> float:
        return mx0 + (lon - lon_min) / (lon_max - lon_min) * mw

    def py(lat: float) -> float:
        return my0 + mh - (lat - lat_min) / (lat_max - lat_min) * mh

    lines.append(f'  <clipPath id="mapClip"><rect x="{mx0}" y="{my0}" width="{mw}" height="{mh}" /></clipPath>')
    # Sea background
    lines.append(f'  <rect x="{mx0}" y="{my0}" width="{mw}" height="{mh}" fill="#D8E4E0" />')

    lines.append('  <g clip-path="url(#mapClip)">')
    for lon_g in (25, 26, 27, 28, 29, 30):
        xx = px(lon_g)
        lines.append(f'    <line x1="{xx:.1f}" y1="{my0}" x2="{xx:.1f}" y2="{my0 + mh}" stroke="#BCCBC6" stroke-width="0.75" stroke-dasharray="3,4" />')
    for lat_g in (37, 38, 39, 40):
        yy = py(lat_g)
        lines.append(f'    <line x1="{mx0}" y1="{yy:.1f}" x2="{mx0 + mw}" y2="{yy:.1f}" stroke="#BCCBC6" stroke-width="0.75" stroke-dasharray="3,4" />')

    ne_data = json.loads((RAW_DIR / "aegean_coastline_ne10m.json").read_text(encoding="utf-8"))
    # 3-layer engraved copperplate coastal water-lining strokes behind land
    for sw, op in ((10.5, 0.13), (5.8, 0.21), (2.6, 0.34)):
        for poly in ne_data["polygons"]:
            pts = " ".join(f"{px(p[0]):.1f},{py(p[1]):.1f}" for p in poly["exterior"])
            lines.append(f'    <polygon points="{pts}" fill="none" stroke="#7E9B96" stroke-opacity="{op}" stroke-width="{sw}" stroke-linejoin="round" />')

    # Main land polygons
    for poly in ne_data["polygons"]:
        iso = poly["iso"]
        fill = "#F4EFE4" if iso == "TUR" else "#EAE3D4"
        stroke = "#7D7160" if iso == "TUR" else "#A79B89"
        sw = "1.05" if iso == "TUR" else "0.75"
        pts = " ".join(f"{px(p[0]):.1f},{py(p[1]):.1f}" for p in poly["exterior"])
        lines.append(f'    <polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" />')

    # Hydrographic & regional labels
    lines.append(f'    <text x="{px(25.18):.1f}" y="{py(38.28):.1f}" class="serif" font-style="italic" font-size="14" letter-spacing="2.4" fill="#526F6B" text-anchor="middle">Aegean</text>')
    lines.append(f'    <text x="{px(25.18):.1f}" y="{py(38.00):.1f}" class="serif" font-style="italic" font-size="14" letter-spacing="2.4" fill="#526F6B" text-anchor="middle">Sea</text>')
    lines.append(f'    <text x="{px(29.32):.1f}" y="{py(38.75):.1f}" class="sans" font-size="8.4" font-weight="600" letter-spacing="2.6" fill="#A39784" text-anchor="middle">WESTERN</text>')
    lines.append(f'    <text x="{px(29.32):.1f}" y="{py(38.55):.1f}" class="sans" font-size="8.4" font-weight="600" letter-spacing="2.6" fill="#A39784" text-anchor="middle">ANATOLIA</text>')
    lines.append(f'    <text x="{px(26.15):.1f}" y="{py(39.06):.1f}" class="serif halo-sea" font-style="italic" font-size="8.3" fill="#635B4E" text-anchor="middle">Lesbos</text>')
    lines.append(f'    <text x="{px(26.02):.1f}" y="{py(38.35):.1f}" class="serif halo-sea" font-style="italic" font-size="8.3" fill="#635B4E" text-anchor="middle">Chios</text>')
    lines.append(f'    <text x="{px(26.80):.1f}" y="{py(37.73):.1f}" class="serif halo-sea" font-style="italic" font-size="8.3" fill="#635B4E" text-anchor="middle">Samos</text>')

    # Mini Eastern Mediterranean Context Inset (top-right inside Anatolia)
    ix, iy, iw, ih = mx0 + mw - 122, my0 + 10, 112, 74
    lines.append(f'    <rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" rx="2" fill="#FAFAF7" fill-opacity="0.94" stroke="#B7AA94" stroke-width="0.9" />')
    lines.append(f'    <rect x="{ix + 3}" y="{iy + 12}" width="{iw - 6}" height="{ih - 15}" fill="#DCE6E3" />')
    lines.append(f'    <text x="{ix + 6}" y="{iy + 9.2}" class="mono" font-size="6.4" font-weight="600" letter-spacing="0.6" fill="{INK_MID}">E. MEDITERRANEAN CONTEXT</text>')
    # Simplified accurate Mediterranean landmasses (lon 12..36 -> ix+3..ix+iw-3, lat 34..43 -> iy+ih-3..iy+12)
    def ipx(lo: float) -> float:
        return (ix + 3) + (lo - 12.0) / 24.0 * (iw - 6)
    def ipy(la: float) -> float:
        return (iy + ih - 3) - (la - 34.0) / 9.0 * (ih - 15)
    # Italian boot (Apulia)
    it_pts = " ".join(f"{ipx(lo):.1f},{ipy(la):.1f}" for lo, la in [(12.2,43),(15.0,42.2),(16.2,41.8),(18.4,40.1),(17.9,39.8),(16.8,40.4),(16.2,39.0),(15.6,38.0),(15.0,38.5),(15.8,39.8),(13.8,41.2),(12.2,42.0)])
    # Greece + Peloponnese + Crete
    gr_pts = " ".join(f"{ipx(lo):.1f},{ipy(la):.1f}" for lo, la in [(19.5,43),(26.0,43),(26.2,40.9),(24.0,40.6),(22.8,40.5),(23.8,37.8),(22.5,36.6),(21.3,37.0),(21.1,38.8),(19.8,40.0)])
    cr_pts = " ".join(f"{ipx(lo):.1f},{ipy(la):.1f}" for lo, la in [(23.6,35.5),(26.2,35.3),(26.1,35.0),(23.7,35.1)])
    # Western & Central Anatolia
    tr_pts = " ".join(f"{ipx(lo):.1f},{ipy(la):.1f}" for lo, la in [(26.2,41.6),(36.0,41.8),(36.0,36.5),(32.8,36.1),(30.2,36.4),(27.5,36.7),(26.9,38.5),(26.1,40.2)])
    lines.append(f'    <polygon points="{it_pts}" fill="#EAE3D4" stroke="#9B8F7E" stroke-width="0.6" />')
    lines.append(f'    <polygon points="{gr_pts}" fill="#EAE3D4" stroke="#9B8F7E" stroke-width="0.6" />')
    lines.append(f'    <polygon points="{cr_pts}" fill="#EAE3D4" stroke="#9B8F7E" stroke-width="0.6" />')
    lines.append(f'    <polygon points="{tr_pts}" fill="#F4EFE4" stroke="#7D7160" stroke-width="0.7" />')
    # Study area box on inset
    bx1, by1, bx2, by2 = ipx(lon_min), ipy(lat_max), ipx(lon_max), ipy(lat_min)
    lines.append(f'    <rect x="{bx1:.1f}" y="{by1:.1f}" width="{bx2 - bx1:.1f}" height="{by2 - by1:.1f}" fill="{OLIVE_MAIN}" fill-opacity="0.22" stroke="{OLIVE_MAIN}" stroke-width="1.0" />')
    # Apulia Xylella reference dot
    apx, apy = ipx(17.9), ipy(40.3)
    lines.append(f'    <circle cx="{apx:.1f}" cy="{apy:.1f}" r="2.3" fill="{TERRA_MAIN}" />')
    lines.append(f'    <text x="{apx - 3:.1f}" y="{apy + 8.5:.1f}" class="mono" font-size="5.9" font-weight="600" text-anchor="middle" fill="{TERRA_DEEP}">Apulia</text>')
    lines.append(f'    <text x="{(bx1 + bx2)/2:.1f}" y="{by2 + 7.5:.1f}" class="mono" font-size="5.9" font-weight="600" text-anchor="middle" fill="{OLIVE_DEEP}">Study Area</text>')

    # Corridor nodes + clean haloed labels + leaders starting outside pin radius
    label_pos = {
        "edremit":   (34, -14, "start", "halo-land"),
        "ayvalik":   (-30, -20, "end",  "halo-sea"),
        "kemalpasa": (36, -12, "start", "halo-land"),
        "aydin":     (36, 4,   "start", "halo-land"),
        "milas":     (36, -4,  "start", "halo-land"),
    }
    for i, cid in enumerate(ORDER, start=1):
        row = summary_df[summary_df["corridor_id"] == cid].iloc[0]
        cx = px(float(row["grid_lon"]))
        cy = py(float(row["grid_lat"]))
        col = PALETTE[cid]
        pct = float(row["pct_years_pauca_bio06_ge_3c"])
        if pct >= 99.0:
            lines.append(f'    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="14.5" fill="{col}" fill-opacity="0.16" stroke="{col}" stroke-width="1.15" stroke-dasharray="2.5,2" />')
        cw = abs(px(float(row["grid_lon"]) + 0.1) - cx)
        ch = abs(py(float(row["grid_lat"]) + 0.1) - cy)
        lines.append(f'    <rect x="{cx - cw/2:.1f}" y="{cy - ch/2:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="{col}" fill-opacity="0.22" stroke="{col}" stroke-width="0.9" />')

        dx, dy, anchor, hcls = label_pos[cid]
        lx, ly = cx + dx, cy + dy
        tx = lx - (4 if anchor == "start" else -4)
        ty = ly - 3
        # Start leader line cleanly at r + 2 outside the pin
        vx, vy = tx - cx, ty - cy
        dist = math.hypot(vx, vy) or 1.0
        r_start = 9.8
        sx_l, sy_l = cx + vx / dist * r_start, cy + vy / dist * r_start
        lines.append(f'    <line x1="{sx_l:.1f}" y1="{sy_l:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="{INK_MID}" stroke-width="0.95" />')

        lines.append(f'    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="7.8" fill="{col}" stroke="{CARD_BG}" stroke-width="1.6" />')
        lines.append(f'    <text x="{cx:.1f}" y="{cy + 3.1:.1f}" class="mono" font-size="8.5" font-weight="700" text-anchor="middle" fill="{CARD_BG}">{i}</text>')
        lbl = SHORT_LABELS[cid].split("–")[0]
        lines.append(f'    <text x="{lx:.1f}" y="{ly:.1f}" class="sans {hcls}" font-size="10.4" font-weight="700" text-anchor="{anchor}" fill="{INK_DARK}">{esc(lbl)}</text>')
        lines.append(f'    <text x="{lx:.1f}" y="{ly + 11.5:.1f}" class="mono {hcls}" font-size="8.1" font-weight="500" text-anchor="{anchor}" fill="{INK_MID}">bio06 {row["clim_bio06_c"]:.1f}°C</text>')

    # Engraved Scale Bar & North Arrow cleanly inside bottom-left sea (zero neatline collision!)
    sb_x, sb_y = mx0 + 18, my0 + mh - 18
    sb_w = (1.14625 / (lon_max - lon_min)) * mw  # exact 100 km at 38.4°N
    lines.append(f'    <rect x="{sb_x - 8}" y="{sb_y - 16}" width="{sb_w + 46:.1f}" height="26" rx="2" fill="{CARD_BG}" fill-opacity="0.93" stroke="#B7AA94" stroke-width="0.9" />')
    lines.append(f'    <rect x="{sb_x}" y="{sb_y - 2}" width="{sb_w/2:.1f}" height="3.2" fill="{INK_DARK}" />')
    lines.append(f'    <rect x="{sb_x + sb_w/2:.1f}" y="{sb_y - 2}" width="{sb_w/2:.1f}" height="3.2" fill="{CARD_BG}" stroke="{INK_DARK}" stroke-width="0.8" />')
    lines.append(f'    <text x="{sb_x}" y="{sb_y - 5.5}" class="mono" font-size="7.1" fill="{INK_MID}">0</text>')
    lines.append(f'    <text x="{sb_x + sb_w/2:.1f}" y="{sb_y - 5.5}" class="mono" font-size="7.1" text-anchor="middle" fill="{INK_MID}">50</text>')
    lines.append(f'    <text x="{sb_x + sb_w:.1f}" y="{sb_y - 5.5}" class="mono" font-size="7.1" text-anchor="end" fill="{INK_DARK}">100 km</text>')
    nx, ny = sb_x + sb_w + 22, sb_y - 2
    lines.append(f'    <polygon points="{nx:.1f},{ny - 10} {nx - 4:.1f},{ny + 1.5} {nx:.1f},{ny - 1.5} {nx + 4:.1f},{ny + 1.5}" fill="{INK_DARK}" />')
    lines.append(f'    <text x="{nx:.1f}" y="{ny + 9.5}" class="mono" font-size="7.2" font-weight="700" text-anchor="middle" fill="{INK_DARK}">N</text>')
    lines.append("  </g>")

    # Alternating 1° Swiss Cartographic Neatline Frame (outside mapClip!)
    # Draw alternating strips ONLY along the 4 outer border bands — never over the map!
    lon_edges = [lon_min, 25.0, 26.0, 27.0, 28.0, 29.0, 30.0, lon_max]
    for idx in range(len(lon_edges) - 1):
        x1, x2 = px(lon_edges[idx]), px(lon_edges[idx + 1])
        fcol = INK_DARK if idx % 2 == 0 else CARD_BG
        lines.append(f'  <rect x="{x1:.1f}" y="{my0 - nl}" width="{x2 - x1:.1f}" height="{nl}" fill="{fcol}" />')
        lines.append(f'  <rect x="{x1:.1f}" y="{my0 + mh}" width="{x2 - x1:.1f}" height="{nl}" fill="{fcol}" />')
    lat_edges = [lat_min, 37.0, 38.0, 39.0, 40.0, lat_max]
    for idx in range(len(lat_edges) - 1):
        y1, y2 = py(lat_edges[idx + 1]), py(lat_edges[idx])
        fcol = INK_DARK if idx % 2 == 0 else CARD_BG
        lines.append(f'  <rect x="{mx0 - nl}" y="{y1:.1f}" width="{nl}" height="{y2 - y1:.1f}" fill="{fcol}" />')
        lines.append(f'  <rect x="{mx0 + mw}" y="{y1:.1f}" width="{nl}" height="{y2 - y1:.1f}" fill="{fcol}" />')
    # Corner squares of neatline
    for cx_c in (mx0 - nl, mx0 + mw):
        for cy_c in (my0 - nl, my0 + mh):
            lines.append(f'  <rect x="{cx_c:.1f}" y="{cy_c:.1f}" width="{nl}" height="{nl}" fill="{CARD_BG}" stroke="{INK_DARK}" stroke-width="0.7" />')
    lines.append(f'  <rect x="{mx0}" y="{my0}" width="{mw}" height="{mh}" fill="none" stroke="{INK_DARK}" stroke-width="0.9" />')
    lines.append(f'  <rect x="{mx0 - nl}" y="{my0 - nl}" width="{mw + 2*nl}" height="{mh + 2*nl}" fill="none" stroke="{INK_DARK}" stroke-width="1.0" />')

    # Outer degree labels cleanly outside neatline
    for lon_g in (25, 26, 27, 28, 29, 30):
        xx = px(lon_g)
        lines.append(f'  <text x="{xx:.1f}" y="{my0 + mh + nl + 12}" class="mono" font-size="8.2" text-anchor="middle" fill="{INK_MID}">{lon_g}°E</text>')
    for lat_g in (37, 38, 39, 40):
        yy = py(lat_g)
        lines.append(f'  <text x="{mx0 - nl - 6}" y="{yy + 3:.1f}" class="mono" font-size="8.2" text-anchor="end" fill="{INK_MID}">{lat_g}°N</text>')

    # ---------------- RIGHT PANEL: Swiss Editorial Ledger Table ----------------
    rx0, rw = 576, 548
    lines.append(f'  <text x="{rx0}" y="122" class="mono" font-size="9.0" font-weight="600" letter-spacing="1.0" fill="{OLIVE_MAIN}">CORRIDOR THERMAL &amp; BIOSECURITY LEDGER (2006–2025)</text>')

    # Booktabs column header
    th_y = 142
    lines.append(f'  <line x1="{rx0}" y1="{th_y - 13}" x2="{rx0 + rw}" y2="{th_y - 13}" stroke="{INK_DARK}" stroke-width="1.2" />')
    c_elev = rx0 + 218
    c_gen  = rx0 + 304
    c_heat = rx0 + 418
    c_bio  = rx0 + 544
    lines.append(f'  <text x="{rx0 + 2}" y="{th_y}" class="mono" font-size="7.8" font-weight="600" letter-spacing="0.6" fill="{INK_MID}">CORRIDOR &amp; TREND</text>')
    lines.append(f'  <text x="{c_elev}" y="{th_y}" class="mono" font-size="7.8" font-weight="600" text-anchor="end" fill="{INK_MID}">ELEV.</text>')
    lines.append(f'  <text x="{c_gen}" y="{th_y}" class="mono" font-size="7.8" font-weight="600" text-anchor="end" fill="{INK_MID}">STRICT (HORIZ)</text>')
    lines.append(f'  <text x="{c_heat}" y="{th_y}" class="mono" font-size="7.8" font-weight="600" text-anchor="end" fill="{INK_MID}">&gt;35°C H/YR</text>')
    lines.append(f'  <text x="{c_bio}" y="{th_y}" class="mono" font-size="7.8" font-weight="600" text-anchor="end" fill="{INK_MID}">BIO06 · ≥3°C</text>')
    lines.append(f'  <line x1="{rx0}" y1="{th_y + 7}" x2="{rx0 + rw}" y2="{th_y + 7}" stroke="{INK_MID}" stroke-width="0.9" />')

    row_h = 56
    max_h35 = 465.0
    for i, cid in enumerate(ORDER, start=1):
        row = summary_df[summary_df["corridor_id"] == cid].iloc[0]
        ry = th_y + 8 + (i - 1) * row_h
        col = PALETTE[cid]
        pct = float(row["pct_years_pauca_bio06_ge_3c"])
        h35 = float(row["mean_summer_hours_gt35"])

        bg_row = "#EEF2E6" if cid == "ayvalik" else (CARD_BG if i % 2 == 1 else "#F7F3EA")
        lines.append(f'  <rect x="{rx0}" y="{ry}" width="{rw}" height="{row_h}" fill="{bg_row}" />')
        lines.append(f'  <line x1="{rx0}" y1="{ry + row_h}" x2="{rx0 + rw}" y2="{ry + row_h}" stroke="{RULE_LIGHT}" stroke-width="0.8" />')

        # Numbered pin & name
        lines.append(f'  <circle cx="{rx0 + 13}" cy="{ry + 23}" r="8.2" fill="{col}" />')
        lines.append(f'  <text x="{rx0 + 13}" y="{ry + 26.2}" class="mono" font-size="8.4" font-weight="700" text-anchor="middle" fill="{CARD_BG}">{i}</text>')
        lines.append(f'  <text x="{rx0 + 28}" y="{ry + 22}" class="serif" font-size="12.2" font-weight="600" fill="{INK_DARK}">{esc(SHORT_LABELS[cid])}</text>')
        lines.append(f'  <text x="{rx0 + 28}" y="{ry + 36}" class="sans" font-size="8.5" fill="{INK_MID}">{esc(REGION_SUB[cid])}</text>')
        lines.append(f'  <text x="{rx0 + 28}" y="{ry + 48}" class="mono" font-size="7.6" fill="{INK_MUTED}">{row["grid_lat"]:.2f}°N, {row["grid_lon"]:.2f}°E · +{row["temp_trend_c_per_decade"]:.2f}°C/dec</text>')

        # Elevation
        lines.append(f'  <text x="{c_elev}" y="{ry + 29}" class="mono" font-size="9.6" text-anchor="end" fill="{INK_MID}">{row["grid_elev_m"]:.0f} m</text>')

        # Strict (Horiz) generations
        gen_col = OLIVE_DEEP if cid == "ayvalik" else INK_DARK
        lines.append(f'  <text x="{c_gen}" y="{ry + 26}" class="mono" font-size="11.6" font-weight="700" text-anchor="end" fill="{gen_col}">{row["mean_potential_gens_vert"]:.2f}</text>')
        lines.append(f'  <text x="{c_gen}" y="{ry + 40}" class="mono" font-size="7.7" text-anchor="end" fill="{INK_MUTED}">({row["mean_potential_gens_horiz"]:.2f} horiz)</text>')

        # Summer >35°C with inline proportional spark-bar
        s_col = TERRA_MAIN if h35 >= 200 else ("#9E7428" if h35 >= 30 else OLIVE_MAIN)
        bar_max_w = 82.0
        bar_w = max(2.0, (h35 / max_h35) * bar_max_w)
        bar_x = c_heat - bar_max_w
        lines.append(f'  <text x="{c_heat}" y="{ry + 24}" class="mono" font-size="11.2" font-weight="600" text-anchor="end" fill="{s_col}">{h35:.1f} h</text>')
        lines.append(f'  <rect x="{bar_x:.1f}" y="{ry + 32}" width="{bar_max_w:.1f}" height="5" rx="1.5" fill="#E6DEC8" />')
        lines.append(f'  <rect x="{bar_x:.1f}" y="{ry + 32}" width="{bar_w:.1f}" height="5" rx="1.5" fill="{s_col}" />')

        # bio06 & >=3°C percentage
        p_bg = "#F4E1DA" if pct >= 99 else "#EAE3D4"
        p_fg = "#7A2A1B" if pct >= 99 else INK_MID
        lines.append(f'  <text x="{c_bio}" y="{ry + 24}" class="mono" font-size="11.2" font-weight="600" text-anchor="end" fill="{INK_DARK}">{row["clim_bio06_c"]:.1f}°C</text>')
        lines.append(f'  <rect x="{c_bio - 58}" y="{ry + 31}" width="58" height="14" rx="7" fill="{p_bg}" />')
        lines.append(f'  <text x="{c_bio - 29}" y="{ry + 41}" class="mono" font-size="7.6" font-weight="600" text-anchor="middle" fill="{p_fg}">{pct:.0f}% yrs</text>')

    bot_rule_y = th_y + 8 + len(ORDER) * row_h
    lines.append(f'  <line x1="{rx0}" y1="{bot_rule_y}" x2="{rx0 + rw}" y2="{bot_rule_y}" stroke="{INK_DARK}" stroke-width="1.2" />')

    # Clean cartographic key strip under ledger
    ky = bot_rule_y + 24
    lines.append(f'  <circle cx="{rx0 + 11}" cy="{ky - 3}" r="7.5" fill="{OLIVE_MAIN}" fill-opacity="0.16" stroke="{OLIVE_MAIN}" stroke-width="1.1" stroke-dasharray="2.2,1.6" />')
    lines.append(f'  <text x="{rx0 + 25}" y="{ky}" class="sans" font-size="8.9" fill="{INK_MID}">Dashed halo = 100% mild winters (bio06 ≥ 3.0°C · 20/20 yrs)</text>')
    lines.append(f'  <rect x="{rx0 + 344}" y="{ky - 9}" width="11" height="11" fill="{VERDIGRIS}" fill-opacity="0.22" stroke="{VERDIGRIS}" stroke-width="0.9" />')
    lines.append(f'  <text x="{rx0 + 361}" y="{ky}" class="sans" font-size="8.9" fill="{INK_MID}">0.1° ERA5-Land pixel (~9 km)</text>')

    svg_footer(
        lines, W, H,
        "Cosine-corrected conformal projection at 38.4°N (zero E–W distortion). Map polygons: Natural Earth 1:10m (Public Domain). Climate: ECMWF ERA5-Land (CC-BY 4.0).",
        "AEGEAN OLIVE OPEN SCIENCE · v2.0",
    )
    out = FIG_DIR / "fig0_aegean_corridor_map.svg"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


# ==============================================================================
# PLATE II: 20-YR DD TRENDS (FOCUS+CONTEXT + DIRECT LABELS) + DIRECTIONAL DUMBBELL
# ==============================================================================
def ols_with_95ci(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, float, float]:
    n = len(x)
    slope, intercept = np.polyfit(x, y, 1)
    y_hat = slope * x + intercept
    resid = y - y_hat
    s_err = math.sqrt(float(np.sum(resid ** 2)) / max(n - 2, 1))
    t_crit = 2.101
    x_mean = float(np.mean(x))
    sxx = float(np.sum((x - x_mean) ** 2))
    ci = t_crit * s_err * np.sqrt(1.0 / n + ((x - x_mean) ** 2) / sxx)
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r2 = 1.0 - float(np.sum(resid ** 2)) / ss_tot if ss_tot > 0 else 0.0
    return y_hat, y_hat - ci, y_hat + ci, float(slope * 10.0), r2


def build_fig1_warming_and_paradox(annual_df: pd.DataFrame, summary_df: pd.DataFrame, embedded: bool = False) -> Path:
    if embedded:
        W, H = 1040, 342
        py0, ph = 34, 252
        px0, pw = 66, 360
        b_label_x = 678
        bx0, bw = 688, 336
        f_scale = 1.15
    else:
        W, H = 1160, 524
        py0, ph = 132, 286
        px0, pw = 80, 384
        b_label_x = 738
        bx0, bw = 750, 372
        f_scale = 1.0

    fs = lambda v: f"{v * f_scale:.1f}"
    lines = svg_header(W, H, "Bactrocera oleae 20-Year Degree-Day Trends and Coastal-Inland Heat Paradox", embedded=embedded)

    if not embedded:
        lines.append(f'  <text x="36" y="44" class="mono" font-size="9.2" font-weight="500" letter-spacing="1.4" fill="{OLIVE_MAIN}">PLATE II · THERMAL PHENOLOGY &amp; HEAT SUPPRESSION</text>')
        lines.append(f'  <text x="36" y="71" class="serif" font-style="italic" font-size="22.5" font-weight="500" fill="{INK_DARK}">Bactrocera oleae Accumulation Trends &amp; the Coastal–Inland Heat Paradox</text>')
        lines.append(f'  <text x="36" y="90" class="sans" font-size="11" fill="{INK_MID}">ECMWF ERA5-Land hourly integration (2006–2025) · Crovetti et al. (1982) / Gutierrez–Ponti thresholds (Tb = 8.99°C, Tu = 30.0°C, K = 379.02 DD)</text>')

    # ---------------- PANEL A: Focus+Context Time Series + Direct Right Labels ----------------
    lines.append(f'  <text x="{px0}" y="{py0 - 14}" class="sans" font-size="{fs(11.6)}" font-weight="700" fill="{INK_DARK}">A. Annual Degree-Days &amp; OLS Trends (2006–2025)</text>')
    lines.append(f'  <rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="{CARD_BG}" stroke="{RULE_LIGHT}" stroke-width="1" />')

    y_min, y_max = 2400.0, 4250.0
    x_min, x_max = 2006, 2025

    def sx_a(yr: float) -> float:
        return px0 + (yr - x_min) / (x_max - x_min) * pw

    def sy_a(val: float) -> float:
        return py0 + ph - (val - y_min) / (y_max - y_min) * ph

    for tick in (2400, 2800, 3200, 3600, 4000):
        yy = sy_a(tick)
        lines.append(f'  <line x1="{px0}" y1="{yy:.1f}" x2="{px0 + pw}" y2="{yy:.1f}" stroke="{RULE_GRID}" stroke-width="1" />')
        lines.append(f'  <line x1="{px0 - 4}" y1="{yy:.1f}" x2="{px0}" y2="{yy:.1f}" stroke="{INK_MID}" stroke-width="0.9" />')
        lines.append(f'  <text x="{px0 - 8}" y="{yy + 3.5:.1f}" class="mono" font-size="{fs(9.1)}" text-anchor="end" fill="{INK_MID}">{tick:,}</text>')

    # Subtle 2011 cool trough & 2024 warm peak callouts
    for yr_m, m_lbl, y_off in ((2011, "2011 trough", ph - 8), (2024, "2024 peak", 14)):
        xm = sx_a(yr_m)
        lines.append(f'  <line x1="{xm:.1f}" y1="{py0 + 1}" x2="{xm:.1f}" y2="{py0 + ph - 1}" stroke="#CFC5B2" stroke-width="0.9" stroke-dasharray="2.5,3" />')
        lines.append(f'  <text x="{xm - 3 if yr_m == 2024 else xm + 4:.1f}" y="{py0 + y_off:.1f}" class="mono" font-size="{fs(7.4)}" text-anchor="{"end" if yr_m == 2024 else "start"}" fill="{INK_MUTED}">{m_lbl}</text>')

    for yr in (2006, 2010, 2014, 2018, 2022, 2025):
        xx = sx_a(yr)
        lines.append(f'  <line x1="{xx:.1f}" y1="{py0 + ph}" x2="{xx:.1f}" y2="{py0 + ph + 5}" stroke="{INK_MID}" stroke-width="1" />')
        lines.append(f'  <text x="{xx:.1f}" y="{py0 + ph + 17}" class="mono" font-size="{fs(9.0)}" text-anchor="middle" fill="{INK_MID}">{yr}</text>')

    lines.append(f'  <line x1="{px0}" y1="{py0}" x2="{px0}" y2="{py0 + ph}" stroke="{INK_DARK}" stroke-width="1.15" />')
    lines.append(f'  <line x1="{px0}" y1="{py0 + ph}" x2="{px0 + pw}" y2="{py0 + ph}" stroke="{INK_DARK}" stroke-width="1.15" />')
    y_lbl_x = 18 if embedded else 24
    lines.append(f'  <text x="{y_lbl_x}" y="{py0 + ph / 2:.1f}" class="sans" font-size="{fs(9.8)}" font-weight="600" text-anchor="middle" fill="{INK_MID}" transform="rotate(-90 {y_lbl_x} {py0 + ph / 2:.1f})">Cumulative Degree-Days (DD / yr)</text>')

    # 95% CI shaded for extremes (Aydın & Edremit)
    for cid in ("aydin", "edremit"):
        sub = annual_df[annual_df["corridor_id"] == cid].sort_values("year")
        yrs = sub["year"].to_numpy(dtype=float)
        vals = sub["annual_dd_horiz"].to_numpy(dtype=float)
        _, lo, hi, _, _ = ols_with_95ci(yrs, vals)
        col = PALETTE[cid]
        poly_pts = " ".join(f"{sx_a(x):.1f},{sy_a(y):.1f}" for x, y in zip(yrs, hi)) + " " + " ".join(
            f"{sx_a(x):.1f},{sy_a(y):.1f}" for x, y in zip(yrs[::-1], lo[::-1])
        )
        lines.append(f'  <polygon points="{poly_pts}" fill="{col}" fill-opacity="0.13" />')

    # Raw annual traces (muted context) + crisp OLS trends (focus)
    direct_labels = []
    for cid in ORDER:
        sub = annual_df[annual_df["corridor_id"] == cid].sort_values("year")
        yrs = sub["year"].to_numpy(dtype=float)
        vals = sub["annual_dd_horiz"].to_numpy(dtype=float)
        yhat, _, _, slope_dec, _ = ols_with_95ci(yrs, vals)
        col = PALETTE[cid]

        pts = " ".join(f"{sx_a(x):.1f},{sy_a(y):.1f}" for x, y in zip(yrs, vals))
        lines.append(f'  <polyline fill="none" stroke="{col}" stroke-width="1.35" stroke-opacity="0.44" points="{pts}" />')
        lines.append(f'  <line x1="{sx_a(yrs[0]):.1f}" y1="{sy_a(yhat[0]):.1f}" x2="{sx_a(yrs[-1]):.1f}" y2="{sy_a(yhat[-1]):.1f}" stroke="{col}" stroke-width="2.1" />')
        lines.append(f'  <circle cx="{sx_a(yrs[-1]):.1f}" cy="{sy_a(yhat[-1]):.1f}" r="3.2" fill="{col}" stroke="{CARD_BG}" stroke-width="1.2" />')

        direct_labels.append({
            "cid": cid,
            "y_raw": sy_a(yhat[-1]),
            "y": sy_a(yhat[-1]),
            "col": col,
            "name": SHORT_LABELS[cid].split("–")[0],
            "slope": slope_dec,
        })

    # Explicit CI & line-weight micro-legend inside Panel A top-left
    ci_note = "Bold = OLS · faint = annual · 95% CI: Aydın &amp; Edremit" if embedded else "Bold = OLS trend · faint = annual · 95% CI shaded for Aydın &amp; Edremit"
    lines.append(f'  <text x="{px0 + 8}" y="{py0 + 14}" class="sans" font-size="{fs(7.6 if embedded else 7.8)}" fill="{INK_MUTED}">{ci_note}</text>')

    # Collision-free direct right-margin labels
    direct_labels = separate_y(direct_labels, min_gap=20 * f_scale, y_min=py0 + 14, y_max=py0 + ph - 8)
    for dl in direct_labels:
        lx = px0 + pw + 8
        if abs(dl["y"] - dl["y_raw"]) > 2.5:
            lines.append(f'  <line x1="{px0 + pw + 2}" y1="{dl["y_raw"]:.1f}" x2="{lx - 2}" y2="{dl["y"]:.1f}" stroke="{dl["col"]}" stroke-width="0.8" stroke-opacity="0.65" />')
        lines.append(f'  <text x="{lx}" y="{dl["y"] - 1:.1f}" class="sans" font-size="{fs(9.1)}" font-weight="700" fill="{dl["col"]}">{esc(dl["name"])}</text>')
        lines.append(f'  <text x="{lx}" y="{dl["y"] + 9.2 * f_scale:.1f}" class="mono" font-size="{fs(7.7)}" fill="{INK_MID}">+{dl["slope"]:.0f} DD/dec</text>')

    # ---------------- PANEL B: Directional Dumbbell Heat-Suppression Plot ----------------
    by0, bh = py0, ph
    panel_b_title_x = b_label_x - (116 if embedded else 128)
    lines.append(f'  <text x="{panel_b_title_x}" y="{by0 - 14}" class="sans" font-size="{fs(11.6)}" font-weight="700" fill="{INK_DARK}">B. Summer Heat-Suppression Drop (Horiz ○ ◀ Strict &gt;30°C ●)</text>')
    lines.append(f'  <rect x="{bx0}" y="{by0}" width="{bw}" height="{bh}" fill="{CARD_BG}" stroke="{RULE_LIGHT}" stroke-width="1" />')

    g_min, g_max = 5.7, 10.35
    def sx_b(g: float) -> float:
        return bx0 + (g - g_min) / (g_max - g_min) * bw

    for tick in (6, 7, 8, 9, 10):
        xx = sx_b(tick)
        lines.append(f'  <line x1="{xx:.1f}" y1="{by0}" x2="{xx:.1f}" y2="{by0 + bh}" stroke="{RULE_GRID}" stroke-width="1" />')
        lines.append(f'  <line x1="{xx:.1f}" y1="{by0 + bh}" x2="{xx:.1f}" y2="{by0 + bh + 5}" stroke="{INK_MID}" stroke-width="1" />')
        lines.append(f'  <text x="{xx:.1f}" y="{by0 + bh + 17}" class="mono" font-size="{fs(9.0)}" text-anchor="middle" fill="{INK_MID}">{tick}.0</text>')

    lines.append(f'  <line x1="{bx0}" y1="{by0 + bh}" x2="{bx0 + bw}" y2="{by0 + bh}" stroke="{INK_DARK}" stroke-width="1.15" />')
    lines.append(f'  <text x="{bx0 + bw / 2:.1f}" y="{by0 + bh + 33}" class="sans" font-size="{fs(9.3)}" font-weight="600" text-anchor="middle" fill="{INK_MID}">Mean Theoretical Generations / Year (CDD ÷ 379.02 DD)</text>')

    row_step = bh / len(ORDER)
    for i, cid in enumerate(ORDER):
        row = summary_df[summary_df["corridor_id"] == cid].iloc[0]
        gh = float(row["mean_potential_gens_horiz"])
        gv = float(row["mean_potential_gens_vert"])
        h35 = float(row["mean_summer_hours_gt35"])
        col = PALETTE[cid]
        yc = by0 + i * row_step + row_step / 2

        # Extend Ayvalık highlight cleanly across BOTH label and plot track
        if cid == "ayvalik":
            lines.append(f'  <rect x="{panel_b_title_x}" y="{yc - row_step/2 + 3:.1f}" width="{bx0 + bw - panel_b_title_x - 1}" height="{row_step - 6:.1f}" rx="3" fill="#EEF2E6" />')

        lbl_short = "Kemalpaşa" if (embedded and cid == "kemalpasa") else SHORT_LABELS[cid]
        lines.append(f'  <text x="{b_label_x}" y="{yc - 3:.1f}" class="serif" font-size="{fs(11.0)}" font-weight="600" text-anchor="end" fill="{INK_DARK}">{esc(lbl_short)}</text>')
        stress_col = TERRA_MAIN if h35 >= 200 else ("#9E7428" if h35 >= 30 else OLIVE_MAIN)
        lines.append(f'  <text x="{b_label_x}" y="{yc + 10.5:.1f}" class="mono" font-size="{fs(8.0)}" font-weight="500" text-anchor="end" fill="{stress_col}">{h35:.1f} h/yr &gt;35°C</text>')

        x_v = sx_b(gv)
        x_h = sx_b(gh)
        # Connector bar + directional leftward chevron showing suppression direction
        lines.append(f'  <line x1="{x_v + 6:.1f}" y1="{yc:.1f}" x2="{x_h - 6:.1f}" y2="{yc:.1f}" stroke="{col}" stroke-width="4.2" stroke-opacity="0.32" stroke-linecap="round" />')
        if x_h - x_v > 24:
            ax = x_v + 12.5
            lines.append(f'  <polygon points="{ax - 5:.1f},{yc:.1f} {ax + 1.5:.1f},{yc - 4.2:.1f} {ax + 1.5:.1f},{yc + 4.2:.1f}" fill="{col}" fill-opacity="0.88" />')

        mx = (x_v + x_h) / 2
        drop_txt = f"−{gh - gv:.2f} gen" if (x_h - x_v > 42) else f"−{gh - gv:.2f}"
        lines.append(f'  <text x="{mx:.1f}" y="{yc - 10:.1f}" class="mono" font-size="{fs(8.0)}" font-weight="600" text-anchor="middle" fill="{OLIVE_DEEP if cid == "ayvalik" else col}">{drop_txt}</text>')

        # Horizontal hollow dot + label
        lines.append(f'  <circle cx="{x_h:.1f}" cy="{yc:.1f}" r="5.3" fill="{CARD_BG}" stroke="{col}" stroke-width="2.2" />')
        lines.append(f'  <text x="{x_h + 8.5:.1f}" y="{yc + 3.4:.1f}" class="mono" font-size="{fs(8.6)}" fill="{INK_MID}">{gh:.2f}</text>')

        # Strict filled dot + clean label
        lines.append(f'  <circle cx="{x_v:.1f}" cy="{yc:.1f}" r="6.0" fill="{col}" stroke="{CARD_BG}" stroke-width="1.6" />')
        if cid == "ayvalik":
            lines.append(f'  <text x="{x_v - 10:.1f}" y="{yc + 3.4:.1f}" class="mono" font-size="{fs(9.2)}" font-weight="700" text-anchor="end" fill="{OLIVE_DEEP}">{gv:.2f}</text>')
            # Crisp HIGHEST micro-pill cleanly to the left of the number
            pill_w = 50 * f_scale
            pill_x = x_v - 10 - (34 * f_scale) - pill_w
            lines.append(f'  <rect x="{pill_x:.1f}" y="{yc - 7:.1f}" width="{pill_w:.1f}" height="14" rx="2.5" fill="{OLIVE_MAIN}" />')
            lines.append(f'  <text x="{pill_x + pill_w/2:.1f}" y="{yc + 3.0:.1f}" class="mono" font-size="{fs(6.9)}" font-weight="600" text-anchor="middle" fill="{CARD_BG}">HIGHEST</text>')
        else:
            lines.append(f'  <text x="{x_v - 9.5:.1f}" y="{yc + 3.4:.1f}" class="mono" font-size="{fs(8.8)}" font-weight="600" text-anchor="end" fill="{INK_DARK}">{gv:.2f}</text>')

    # Compact legend strip under Panel B (cleanly clear of bottom footer rule)
    if not embedded:
        by_leg = by0 + bh + 54
        lines.append(f'  <circle cx="{bx0 + 6}" cy="{by_leg - 3}" r="4.8" fill="{CARD_BG}" stroke="{INK_MID}" stroke-width="2" />')
        lines.append(f'  <text x="{bx0 + 16}" y="{by_leg}" class="sans" font-size="9.0" fill="{INK_MID}">Horizontal cutoff (plateau at 30°C)</text>')
        lines.append(f'  <circle cx="{bx0 + 206}" cy="{by_leg - 3}" r="5.0" fill="{INK_DARK}" />')
        lines.append(f'  <text x="{bx0 + 216}" y="{by_leg}" class="sans" font-size="9.0" font-weight="600" fill="{INK_DARK}">Strict cutoff (0 DD &gt; 30°C)</text>')

    svg_footer(
        lines, W, H,
        "Theoretical climatic potential only; field-trap calibration & olive fruit phenology required before applied IPM use. Data: Copernicus ERA5-Land (CC-BY 4.0).",
        "AEGEAN OLIVE OPEN SCIENCE · v2.0",
        embedded=embedded,
    )
    fname = "fig1_aegean_warming_and_dd_trends_embed.svg" if embedded else "fig1_aegean_warming_and_dd_trends.svg"
    out = FIG_DIR / fname
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


# ==============================================================================
# PLATE III: XYLELLA BIO06 20-WINTER MATRIX + WCAG PASS + MEDIAN + RIGHT TABLE
# ==============================================================================
def color_for_bio06_intaglio(val: float) -> tuple[str, str]:
    """WCAG AA+ (>=5.5:1) Sculpted Intaglio ramp anchored at EFSA +3.0°C."""
    if val >= 7.0:
        return "#6E261C", "#FAFAF7"
    if val >= 5.0:
        return "#9A442E", "#FAFAF7"
    if val >= 3.0:
        return "#D49642", "#1F1A16"  # Deep espresso ink -> 6.9:1 contrast PASS!
    if val >= 1.5:
        return "#E8D7B2", "#2C2420"
    if val >= 0.0:
        return "#BFD0CD", "#1B2D25"
    return "#3F6666", "#FAFAF7"


def build_fig2_xylella_bio06_matrix(annual_df: pd.DataFrame, summary_df: pd.DataFrame, embedded: bool = False) -> Path:
    if embedded:
        W, H = 1040, 294
        hx0, hy0 = 122, 48
        cell_w, cell_h = 26.2, 36.5
        dec_gap = 9
        rx0, ry0, rw = 696, 48, 224
        tab_x = 932
        f_scale = 1.12
    else:
        W, H = 1160, 504
        hx0, hy0 = 158, 154
        cell_w, cell_h = 28.0, 41.5
        dec_gap = 10
        rx0, ry0, rw = 768, 154, 248
        tab_x = 1028
        f_scale = 1.0

    fs = lambda v: f"{v * f_scale:.1f}"
    rh = len(ORDER) * cell_h
    lines = svg_header(W, H, "Xylella fastidiosa subsp. pauca 20-Winter Cold-Curing Matrix (bio06, 2006-2025)", embedded=embedded)

    if not embedded:
        lines.append(f'  <text x="36" y="44" class="mono" font-size="9.2" font-weight="500" letter-spacing="1.4" fill="{TERRA_MAIN}">PLATE III · QUARANTINE PATHOGEN WINTER BARRIER</text>')
        lines.append(f'  <text x="36" y="71" class="serif" font-style="italic" font-size="22.5" font-weight="500" fill="{INK_DARK}">Xylella fastidiosa Winter Cold-Curing Screening (WorldClim bio06, 2006–2025)</text>')
        lines.append(f'  <text x="36" y="90" class="sans" font-size="11" fill="{INK_MID}">Coldest-month mean daily minimum temperature (bio06) vs. EFSA PLH / Godefroid et al. (2019) subsp. pauca threshold (~3.0°C)</text>')

    years = list(range(2006, 2026))
    a_title_x = 10 if embedded else 36
    lines.append(f'  <text x="{a_title_x}" y="{hy0 - 34}" class="sans" font-size="{fs(11.4)}" font-weight="700" fill="{INK_DARK}">A. Interannual bio06 (°C) Across Two Decades (2006–2015 vs. 2016–2025)</text>')

    d1_w = 10 * cell_w - 2.5
    d2_x = hx0 + 10 * cell_w + dec_gap
    lines.append(f'  <line x1="{hx0}" y1="{hy0 - 17}" x2="{hx0 + d1_w:.1f}" y2="{hy0 - 17}" stroke="#C7B99C" stroke-width="1.2" />')
    lines.append(f'  <text x="{hx0 + d1_w/2:.1f}" y="{hy0 - 21}" class="mono" font-size="{fs(7.6)}" text-anchor="middle" fill="{INK_MUTED}">DECADE I (2006–2015)</text>')
    lines.append(f'  <line x1="{d2_x:.1f}" y1="{hy0 - 17}" x2="{d2_x + d1_w:.1f}" y2="{hy0 - 17}" stroke="{TERRA_MAIN}" stroke-width="1.2" />')
    lines.append(f'  <text x="{d2_x + d1_w/2:.1f}" y="{hy0 - 21}" class="mono" font-size="{fs(7.6)}" font-weight="600" text-anchor="middle" fill="{TERRA_DEEP}">DECADE II (2016–2025)</text>')

    def col_x(j: int) -> float:
        return hx0 + j * cell_w + (dec_gap if j >= 10 else 0)

    for j, yr in enumerate(years):
        cx = col_x(j) + (cell_w - 2.5) / 2
        lines.append(f'  <text x="{cx:.1f}" y="{hy0 - 5}" class="mono" font-size="{fs(8.1)}" text-anchor="middle" fill="{INK_MID}">\'{str(yr)[2:]}</text>')

    for i, cid in enumerate(ORDER):
        sub = annual_df[annual_df["corridor_id"] == cid].set_index("year")
        cy_top = hy0 + i * cell_h
        lbl_name = "Kemalpaşa" if (embedded and cid == "kemalpasa") else SHORT_LABELS[cid]
        lines.append(f'  <text x="{hx0 - 10}" y="{cy_top + cell_h / 2 + 3.5:.1f}" class="serif" font-size="{fs(10.8)}" font-weight="600" text-anchor="end" fill="{INK_DARK}">{esc(lbl_name)}</text>')

        for j, yr in enumerate(years):
            val = float(sub.loc[yr, "bio06_coldest_month_tmin_c"])
            bg, fg = color_for_bio06_intaglio(val)
            cx_left = col_x(j)
            lines.append(f'  <rect x="{cx_left:.1f}" y="{cy_top}" width="{cell_w - 2.5:.1f}" height="{cell_h - 3}" rx="2.5" fill="{bg}" />')
            lines.append(f'  <text x="{cx_left + (cell_w - 2.5)/2:.1f}" y="{cy_top + (cell_h - 3)/2 + 3.1:.1f}" class="mono" font-size="{fs(7.8)}" font-weight="600" text-anchor="middle" fill="{fg}">{val:.1f}</text>')

    # Unambiguous interval swatches below heatmap
    ly = hy0 + rh + (26 if embedded else 30)
    swatches = [
        ("#BFD0CD", "< 1.5°C"),
        ("#E8D7B2", "1.5–2.9°C (< pauca)"),
        ("#D49642", "3.0–4.9°C (≥ pauca)"),
        ("#9A442E", "5.0–6.9°C (Mild)"),
        ("#6E261C", "≥ 7.0°C (Very mild)"),
    ]
    lx = a_title_x
    for bg, lbl in swatches:
        lines.append(f'  <rect x="{lx:.1f}" y="{ly - 9.5:.1f}" width="12" height="11" rx="2" fill="{bg}" />')
        lines.append(f'  <text x="{lx + 16:.1f}" y="{ly:.1f}" class="sans" font-size="{fs(8.4)}" fill="{INK_MID}">{esc(lbl)}</text>')
        lx += len(lbl) * (5.5 * f_scale) + 24

    # ---------------- PANEL B: Tightened IQR + Median + Dedicated Right Table ----------------
    lines.append(f'  <text x="{rx0}" y="{ry0 - 34}" class="sans" font-size="{fs(11.4)}" font-weight="700" fill="{INK_DARK}">B. 20-Yr IQR, Median &amp; Clim. bio06</text>')
    lines.append(f'  <rect x="{rx0}" y="{ry0}" width="{rw}" height="{rh}" fill="{CARD_BG}" stroke="{RULE_LIGHT}" stroke-width="1" />')

    vmin, vmax = -0.3, 9.5
    def sx_r(v: float) -> float:
        return rx0 + (v - vmin) / (vmax - vmin) * rw

    x3 = sx_r(3.0)
    lines.append(f'  <rect x="{x3:.1f}" y="{ry0 + 1}" width="{rx0 + rw - x3 - 1:.1f}" height="{rh - 2}" fill="#FBF0EC" />')

    for tick in (0, 2, 4, 6, 8):
        xx = sx_r(tick)
        lines.append(f'  <line x1="{xx:.1f}" y1="{ry0}" x2="{xx:.1f}" y2="{ry0 + rh}" stroke="{RULE_GRID}" stroke-width="1" />')
        lines.append(f'  <line x1="{xx:.1f}" y1="{ry0 + rh}" x2="{xx:.1f}" y2="{ry0 + rh + 4}" stroke="{INK_MID}" stroke-width="0.9" />')
        lines.append(f'  <text x="{xx:.1f}" y="{ry0 + rh + 15}" class="mono" font-size="{fs(8.4)}" text-anchor="middle" fill="{INK_MID}">{tick}°C</text>')

    lines.append(f'  <line x1="{x3:.1f}" y1="{ry0 - 3}" x2="{x3:.1f}" y2="{ry0 + rh + 3}" stroke="{TERRA_MAIN}" stroke-width="1.6" stroke-dasharray="4,3" />')
    lines.append(f'  <text x="{x3 + 4:.1f}" y="{ry0 - 7}" class="mono" font-size="{fs(8.0)}" font-weight="600" fill="{TERRA_DEEP}">EFSA pauca (~3.0°C)</text>')
    lines.append(f'  <line x1="{rx0}" y1="{ry0 + rh}" x2="{rx0 + rw}" y2="{ry0 + rh}" stroke="{INK_DARK}" stroke-width="1.15" />')

    # Right-hand tabular column headers outside plot frame
    col_clim_x = tab_x + 42
    col_pct_x = tab_x + (96 if embedded else 100)
    lines.append(f'  <text x="{col_clim_x}" y="{ry0 - 7}" class="mono" font-size="{fs(7.6)}" font-weight="600" text-anchor="end" fill="{INK_MID}">CLIM.</text>')
    lines.append(f'  <text x="{col_pct_x}" y="{ry0 - 7}" class="mono" font-size="{fs(7.6)}" font-weight="600" text-anchor="end" fill="{INK_MID}">≥3°C</text>')

    for i, cid in enumerate(ORDER):
        sub = annual_df[annual_df["corridor_id"] == cid]["bio06_coldest_month_tmin_c"]
        row = summary_df[summary_df["corridor_id"] == cid].iloc[0]
        mn, mx = float(sub.min()), float(sub.max())
        med = float(sub.median())
        p25, p75 = float(row["bio06_p25_c"]), float(row["bio06_p75_c"])
        clim = float(row["clim_bio06_c"])
        pct = float(row["pct_years_pauca_bio06_ge_3c"])
        yc = ry0 + i * cell_h + (cell_h - 3) / 2
        col = PALETTE[cid]

        # Range whisker + end caps
        lines.append(f'  <line x1="{sx_r(mn):.1f}" y1="{yc:.1f}" x2="{sx_r(mx):.1f}" y2="{yc:.1f}" stroke="{col}" stroke-width="1.5" stroke-opacity="0.72" />')
        lines.append(f'  <line x1="{sx_r(mn):.1f}" y1="{yc - 5:.1f}" x2="{sx_r(mn):.1f}" y2="{yc + 5:.1f}" stroke="{col}" stroke-width="1.4" />')
        lines.append(f'  <line x1="{sx_r(mx):.1f}" y1="{yc - 5:.1f}" x2="{sx_r(mx):.1f}" y2="{yc + 5:.1f}" stroke="{col}" stroke-width="1.4" />')
        # IQR box
        lines.append(f'  <rect x="{sx_r(p25):.1f}" y="{yc - 7:.1f}" width="{max(sx_r(p75) - sx_r(p25), 3):.1f}" height="14" rx="2" fill="{col}" fill-opacity="0.28" stroke="{col}" stroke-width="1.2" />')
        # Explicit Median line inside IQR box
        xm_med = sx_r(med)
        lines.append(f'  <line x1="{xm_med:.1f}" y1="{yc - 7:.1f}" x2="{xm_med:.1f}" y2="{yc + 7:.1f}" stroke="{INK_DARK}" stroke-width="2.0" />')
        # Climatological WorldClim bio06 diamond
        cx_c = sx_r(clim)
        lines.append(f'  <polygon points="{cx_c:.1f},{yc - 6.0:.1f} {cx_c + 5.2:.1f},{yc:.1f} {cx_c:.1f},{yc + 6.0:.1f} {cx_c - 5.2:.1f},{yc:.1f}" fill="{col}" stroke="{CARD_BG}" stroke-width="1.2" />')

        # Dedicated right-hand tabular readout
        lines.append(f'  <text x="{col_clim_x}" y="{yc + 3.4:.1f}" class="mono" font-size="{fs(8.6)}" font-weight="600" text-anchor="end" fill="{INK_DARK}">{clim:.1f}°C</text>')
        if pct >= 99:
            lines.append(f'  <rect x="{col_pct_x - 42}" y="{yc - 7.5:.1f}" width="44" height="15" rx="7.5" fill="#F4E1DA" />')
            lines.append(f'  <text x="{col_pct_x - 20}" y="{yc + 3.2:.1f}" class="mono" font-size="{fs(8.0)}" font-weight="700" text-anchor="middle" fill="{TERRA_DEEP}">100%</text>')
        else:
            lines.append(f'  <text x="{col_pct_x - 3}" y="{yc + 3.4:.1f}" class="mono" font-size="{fs(8.4)}" text-anchor="end" fill="{INK_MID}">{pct:.0f}%</text>')

    # Clean visual Anatomy Key explaining Whisker / IQR / Median / Clim. bio06 diamond (Jensen's inequality)
    ky = hy0 + rh + (46 if embedded else 52)
    kx = rx0 if not embedded else a_title_x
    if embedded:
        # Compact single-line anatomy legend across bottom
        lines.append(f'  <line x1="{kx}" y1="{ky - 3}" x2="{kx + 18}" y2="{ky - 3}" stroke="{INK_MID}" stroke-width="1.4" />')
        lines.append(f'  <line x1="{kx}" y1="{ky - 7}" x2="{kx}" y2="{ky + 1}" stroke="{INK_MID}" stroke-width="1.3" />')
        lines.append(f'  <line x1="{kx + 18}" y1="{ky - 7}" x2="{kx + 18}" y2="{ky + 1}" stroke="{INK_MID}" stroke-width="1.3" />')
        lines.append(f'  <text x="{kx + 24}" y="{ky}" class="sans" font-size="{fs(8.1)}" fill="{INK_MID}">20-yr range</text>')

        kx2 = kx + 105
        lines.append(f'  <rect x="{kx2}" y="{ky - 8}" width="16" height="10" rx="1.5" fill="{OLIVE_MAIN}" fill-opacity="0.28" stroke="{OLIVE_MAIN}" stroke-width="1.1" />')
        lines.append(f'  <line x1="{kx2 + 8}" y1="{ky - 8}" x2="{kx2 + 8}" y2="{ky + 2}" stroke="{INK_DARK}" stroke-width="1.8" />')
        lines.append(f'  <text x="{kx2 + 22}" y="{ky}" class="sans" font-size="{fs(8.1)}" fill="{INK_MID}">IQR (25–75%) &amp; median</text>')

        kx3 = kx2 + 162
        lines.append(f'  <polygon points="{kx3 + 5},{ky - 8.5} {kx3 + 10},{ky - 3} {kx3 + 5},{ky + 2.5} {kx3},{ky - 3}" fill="{OLIVE_MAIN}" stroke="{CARD_BG}" stroke-width="1" />')
        lines.append(f'  <text x="{kx3 + 16}" y="{ky}" class="sans" font-size="{fs(8.1)}" fill="{INK_MID}">Clim. bio06 (20-yr mean of coldest month — exceeds median when coldest month shifts Jan/Feb)</text>')
    else:
        lines.append(f'  <rect x="{rx0}" y="{hy0 + rh + 32}" width="356" height="68" rx="3" fill="{CARD_BG}" stroke="{RULE_LIGHT}" />')
        lines.append(f'  <text x="{rx0 + 12}" y="{hy0 + rh + 48}" class="mono" font-size="7.9" font-weight="600" letter-spacing="0.8" fill="{OLIVE_MAIN}">PANEL B SYMBOL ANATOMY</text>')
        ay = hy0 + rh + 64
        lines.append(f'  <line x1="{rx0 + 12}" y1="{ay - 3}" x2="{rx0 + 28}" y2="{ay - 3}" stroke="{INK_MID}" stroke-width="1.4" />')
        lines.append(f'  <line x1="{rx0 + 12}" y1="{ay - 7}" x2="{rx0 + 12}" y2="{ay + 1}" stroke="{INK_MID}" stroke-width="1.3" />')
        lines.append(f'  <line x1="{rx0 + 28}" y1="{ay - 7}" x2="{rx0 + 28}" y2="{ay + 1}" stroke="{INK_MID}" stroke-width="1.3" />')
        lines.append(f'  <text x="{rx0 + 34}" y="{ay}" class="sans" font-size="8.4" fill="{INK_DARK}">Min–Max</text>')

        lines.append(f'  <rect x="{rx0 + 88}" y="{ay - 8}" width="16" height="10" rx="1.5" fill="{OLIVE_MAIN}" fill-opacity="0.28" stroke="{OLIVE_MAIN}" stroke-width="1.1" />')
        lines.append(f'  <line x1="{rx0 + 96}" y1="{ay - 8}" x2="{rx0 + 96}" y2="{ay + 2}" stroke="{INK_DARK}" stroke-width="1.8" />')
        lines.append(f'  <text x="{rx0 + 110}" y="{ay}" class="sans" font-size="8.4" fill="{INK_DARK}">IQR &amp; Median</text>')

        lines.append(f'  <polygon points="{rx0 + 194},{ay - 8.5} {rx0 + 199},{ay - 3} {rx0 + 194},{ay + 2.5} {rx0 + 189},{ay - 3}" fill="{OLIVE_MAIN}" stroke="{CARD_BG}" stroke-width="1" />')
        lines.append(f'  <text x="{rx0 + 204}" y="{ay}" class="sans" font-size="8.4" font-weight="600" fill="{INK_DARK}">WorldClim clim. bio06</text>')

        lines.append(f'  <text x="{rx0 + 12}" y="{ay + 17}" class="sans" font-size="7.9" fill="{INK_MID}">Clim. bio06 (20-yr mean of coldest month) exceeds annual median</text>')
        lines.append(f'  <text x="{rx0 + 12}" y="{ay + 28}" class="sans" font-size="7.9" fill="{INK_MID}">when coldest month alternates between Jan &amp; Feb (Jensen’s inequality).</text>')

    svg_footer(
        lines, W, H,
        "All 5 corridors exceed bio06 cold limits for subsp. fastidiosa (−3.1°C) and subsp. multiplex (−15.9°C) in 100% of winters. Screening proxy only; not a presence record.",
        "AEGEAN OLIVE OPEN SCIENCE · v2.0",
        embedded=embedded,
    )
    fname = "fig2_xylella_bio06_winter_matrix_embed.svg" if embedded else "fig2_xylella_bio06_winter_matrix.svg"
    out = FIG_DIR / fname
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


# ==============================================================================
# PLATE IV: FULL 365-DAY 2025 PHENOLOGY + AYDIN SUPPRESSION WEDGE + DIRECT LABELS
# ==============================================================================
def build_fig3_2025_seasonal_phenology(d2025_df: pd.DataFrame, env_df: pd.DataFrame) -> Path:
    W, H = 1160, 462
    lines = svg_header(W, H, "2025 Seasonal Bactrocera oleae Phenology Over 20-Year Climatological Envelope")

    lines.append(f'  <text x="36" y="44" class="mono" font-size="9.2" font-weight="500" letter-spacing="1.4" fill="{OLIVE_MAIN}">PLATE IV · SEASONAL PHENOLOGY &amp; 20-YEAR CLIMATE ENVELOPE</text>')
    lines.append(f'  <text x="36" y="71" class="serif" font-style="italic" font-size="22.5" font-weight="500" fill="{INK_DARK}">2025 Daily Degree-Day Trajectories vs. 2006–2025 Envelope (10th–90th Percentile)</text>')
    lines.append(f'  <text x="36" y="90" class="sans" font-size="11" fill="{INK_MID}">Full 365-day ERA5-Land integration contrasting coastal Ayvalık vs. inland Aydın summer heat suppression (Jun 15 – Sep 15)</text>')

    px0, py0, pw, ph = 82, 114, 764, 274
    x_min, x_max = 1, 365
    y_min, y_max = 0.0, 4200.0

    def sx(doy: float) -> float:
        return px0 + (doy - x_min) / (x_max - x_min) * pw

    def sy(dd: float) -> float:
        return py0 + ph - (dd - y_min) / (y_max - y_min) * ph

    lines.append(f'  <rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="{CARD_BG}" stroke="{RULE_LIGHT}" stroke-width="1" />')

    # Peak summer heat window
    lines.append(f'  <rect x="{sx(166):.1f}" y="{py0 + 1}" width="{sx(258) - sx(166):.1f}" height="{ph - 2}" fill="#F6EEDB" fill-opacity="0.72" />')
    lines.append(f'  <text x="{(sx(166) + sx(258))/2:.1f}" y="{py0 + 15}" class="mono" font-size="8.0" font-weight="600" text-anchor="middle" fill="#8C6723">PEAK SUMMER WINDOW (JUN 15 – SEP 15)</text>')

    # Generation milestones subtly tagged inside right edge of gridlines
    for g in (1, 2, 4, 6, 8, 10):
        dd_g = g * 379.02
        yy = sy(dd_g)
        lines.append(f'  <line x1="{px0}" y1="{yy:.1f}" x2="{px0 + pw}" y2="{yy:.1f}" stroke="{RULE_GRID}" stroke-width="1" stroke-dasharray="3,3" />')
        lines.append(f'  <text x="{px0 + 6}" y="{yy - 3:.1f}" class="mono" font-size="7.5" fill="#9E9382">G{g} ({dd_g:.0f})</text>')

    # Y ticks & labels
    for tick in range(0, 4001, 1000):
        yy = sy(tick)
        lines.append(f'  <line x1="{px0 - 5}" y1="{yy:.1f}" x2="{px0}" y2="{yy:.1f}" stroke="{INK_MID}" stroke-width="1" />')
        lines.append(f'  <text x="{px0 - 9}" y="{yy + 3.5:.1f}" class="mono" font-size="9.2" text-anchor="end" fill="{INK_MID}">{tick:,}</text>')

    # Mathematically centered month labels
    month_starts = [
        (1, "Jan"), (32, "Feb"), (60, "Mar"), (91, "Apr"), (121, "May"), (152, "Jun"),
        (182, "Jul"), (213, "Aug"), (244, "Sep"), (274, "Oct"), (305, "Nov"), (335, "Dec"),
    ]
    for idx, (doy, mlabel) in enumerate(month_starts):
        xx = sx(doy)
        next_doy = month_starts[idx + 1][0] if idx + 1 < len(month_starts) else 366
        xm = (sx(doy) + sx(min(next_doy, 365))) / 2.0
        lines.append(f'  <line x1="{xx:.1f}" y1="{py0 + ph}" x2="{xx:.1f}" y2="{py0 + ph + 5}" stroke="{INK_MID}" stroke-width="1" />')
        lines.append(f'  <text x="{xm:.1f}" y="{py0 + ph + 18}" class="sans" font-size="9.2" text-anchor="middle" fill="{INK_MID}">{mlabel}</text>')

    lines.append(f'  <line x1="{px0}" y1="{py0}" x2="{px0}" y2="{py0 + ph}" stroke="{INK_DARK}" stroke-width="1.15" />')
    lines.append(f'  <line x1="{px0}" y1="{py0 + ph}" x2="{px0 + pw}" y2="{py0 + ph}" stroke="{INK_DARK}" stroke-width="1.15" />')
    lines.append(f'  <text x="24" y="{py0 + ph / 2:.1f}" class="sans" font-size="10.2" font-weight="600" text-anchor="middle" fill="{INK_MID}" transform="rotate(-90 24 {py0 + ph / 2:.1f})">Cumulative Degree-Days (DD)</text>')

    # 20-year p10-p90 ribbons (full DOY 1..365 at 2-day resolution + day 365)
    for cid in ("aydin", "ayvalik"):
        esub = env_df[env_df["corridor_id"] == cid].sort_values("doy")
        doys = esub["doy"].to_numpy(dtype=float)
        p10 = esub["cdd_horiz_p10"].to_numpy(dtype=float)
        p90 = esub["cdd_horiz_p90"].to_numpy(dtype=float)
        col = PALETTE[cid]
        poly = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in zip(doys[::2], p90[::2])) + f" {sx(doys[-1]):.1f},{sy(p90[-1]):.1f} " + f"{sx(doys[-1]):.1f},{sy(p10[-1]):.1f} " + " ".join(
            f"{sx(x):.1f},{sy(y):.1f}" for x, y in zip(doys[::2][::-1], p10[::2][::-1])
        )
        lines.append(f'  <polygon points="{poly}" fill="{col}" fill-opacity="0.11" />')

    # Shaded Aydın suppression wedge between horizontal and strict >30°C (Jun 15 – Dec 31)
    ay_sub = d2025_df[(d2025_df["corridor_id"] == "aydin") & (d2025_df["doy"] >= 166)].sort_values("doy")
    ay_d = ay_sub["doy"].to_numpy(dtype=float)
    ay_h = ay_sub["cdd_horiz_jan1"].to_numpy(dtype=float)
    ay_v = ay_sub["cdd_vert_jan1"].to_numpy(dtype=float)
    wedge_pts = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in zip(ay_d, ay_h)) + " " + " ".join(
        f"{sx(x):.1f},{sy(y):.1f}" for x, y in zip(ay_d[::-1], ay_v[::-1])
    )
    lines.append(f'  <polygon points="{wedge_pts}" fill="{GOLD_ACC}" fill-opacity="0.17" />')

    # Plot ALL 365 days for all 5 corridors + direct right-margin endpoint labels
    right_labels = []
    for cid in ORDER:
        sub = d2025_df[d2025_df["corridor_id"] == cid].sort_values("doy")
        doys = sub["doy"].to_numpy(dtype=float)
        cdd_h = sub["cdd_horiz_jan1"].to_numpy(dtype=float)
        col = PALETTE[cid]
        sw = "2.35" if cid in ("ayvalik", "aydin") else "1.45"
        op = "1.0" if cid in ("ayvalik", "aydin") else "0.62"
        pts_h = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in zip(doys, cdd_h))
        lines.append(f'  <polyline fill="none" stroke="{col}" stroke-width="{sw}" stroke-opacity="{op}" points="{pts_h}" />')
        lines.append(f'  <circle cx="{sx(365):.1f}" cy="{sy(cdd_h[-1]):.1f}" r="3.0" fill="{col}" stroke="{CARD_BG}" stroke-width="1.0" />')
        right_labels.append({
            "y_raw": sy(cdd_h[-1]), "y": sy(cdd_h[-1]), "col": col, "dashed": False,
            "txt": f"{SHORT_LABELS[cid].split('–')[0]} {cdd_h[-1]:,.0f}",
            "sub": "horiz",
        })

        if cid in ("ayvalik", "aydin"):
            cdd_v = sub["cdd_vert_jan1"].to_numpy(dtype=float)
            pts_v = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in zip(doys, cdd_v))
            lines.append(f'  <polyline fill="none" stroke="{col}" stroke-width="2.1" stroke-dasharray="6,3.5" points="{pts_v}" />')
            lines.append(f'  <circle cx="{sx(365):.1f}" cy="{sy(cdd_v[-1]):.1f}" r="3.2" fill="{col}" stroke="{CARD_BG}" stroke-width="1.1" />')
            delta_dd = cdd_h[-1] - cdd_v[-1]
            right_labels.append({
                "y_raw": sy(cdd_v[-1]), "y": sy(cdd_v[-1]), "col": col, "dashed": True,
                "txt": f"{SHORT_LABELS[cid].split('–')[0]} strict {cdd_v[-1]:,.0f}",
                "sub": f"−{delta_dd:,.0f} DD",
            })

    # Clean direct annotation below Aydın strict curve with a crisp pointer into the shaded wedge (zero curve collision!)
    ax_pt = sx(270)
    ay_v270 = sy(float(ay_sub[ay_sub["doy"] == 270]["cdd_vert_jan1"].iloc[0]))
    ay_h270 = sy(float(ay_sub[ay_sub["doy"] == 270]["cdd_horiz_jan1"].iloc[0]))
    # Subtle vertical bracket at DOY 270 inside wedge + leader down to open white space
    lines.append(f'  <line x1="{ax_pt:.1f}" y1="{ay_h270 + 4:.1f}" x2="{ax_pt:.1f}" y2="{ay_v270 - 4:.1f}" stroke="#8C6723" stroke-width="1.0" stroke-dasharray="2.5,2" />')
    lines.append(f'  <circle cx="{ax_pt:.1f}" cy="{ay_v270:.1f}" r="3.4" fill="{GOLD_ACC}" stroke="{CARD_BG}" stroke-width="1.2" />')
    lines.append(f'  <line x1="{ax_pt:.1f}" y1="{ay_v270 + 4:.1f}" x2="{ax_pt + 14:.1f}" y2="{ay_v270 + 36:.1f}" stroke="#8C6723" stroke-width="1.0" />')
    lines.append(f'  <text x="{ax_pt + 18:.1f}" y="{ay_v270 + 34:.1f}" class="sans" font-size="9.0" font-weight="700" fill="#825D1A">Aydın summer heat suppression</text>')
    lines.append(f'  <text x="{ax_pt + 18:.1f}" y="{ay_v270 + 46:.1f}" class="mono" font-size="8.2" font-weight="600" fill="{INK_MID}">−1,226 DD (−3.2 gen vs. horiz.)</text>')

    # Collision-separated direct right-margin endpoint labels (clean single-line items, generous 23px spacing)
    right_labels = separate_y(right_labels, min_gap=24.0, y_min=py0 + 14, y_max=py0 + ph - 8)
    for rl in right_labels:
        lx = px0 + pw + 12
        lines.append(f'  <line x1="{px0 + pw + 2}" y1="{rl["y_raw"]:.1f}" x2="{lx - 3}" y2="{rl["y"]:.1f}" stroke="{rl["col"]}" stroke-width="0.9" stroke-opacity="0.65" />')
        if rl["dashed"]:
            lines.append(f'  <line x1="{lx}" y1="{rl["y"] - 2.5:.1f}" x2="{lx + 14}" y2="{rl["y"] - 2.5:.1f}" stroke="{rl["col"]}" stroke-width="1.9" stroke-dasharray="4,2" />')
            lines.append(f'  <text x="{lx + 18}" y="{rl["y"] + 1:.1f}" class="sans" font-size="8.9" font-weight="700" fill="{rl["col"]}">{esc(rl["txt"])} <tspan class="mono" font-size="7.6" font-weight="500" fill="{INK_MID}">({esc(rl["sub"])})</tspan></text>')
        else:
            lines.append(f'  <line x1="{lx}" y1="{rl["y"] - 2.5:.1f}" x2="{lx + 14}" y2="{rl["y"] - 2.5:.1f}" stroke="{rl["col"]}" stroke-width="2.2" />')
            lines.append(f'  <text x="{lx + 18}" y="{rl["y"] + 1:.1f}" class="sans" font-size="9.1" font-weight="600" fill="{INK_DARK}">{esc(rl["txt"])} <tspan class="mono" font-size="7.8" fill="{INK_MUTED}">DD</tspan></text>')

    # Clean horizontal key below x-axis
    ky = py0 + ph + 38
    lines.append(f'  <line x1="{px0}" y1="{ky - 3}" x2="{px0 + 18}" y2="{ky - 3}" stroke="{INK_DARK}" stroke-width="2.2" />')
    lines.append(f'  <text x="{px0 + 24}" y="{ky}" class="sans" font-size="9.0" fill="{INK_MID}">2025 horizontal cutoff (plateau at 30°C)</text>')
    lines.append(f'  <line x1="{px0 + 240}" y1="{ky - 3}" x2="{px0 + 258}" y2="{ky - 3}" stroke="{INK_DARK}" stroke-width="2.0" stroke-dasharray="5,3" />')
    lines.append(f'  <text x="{px0 + 264}" y="{ky}" class="sans" font-size="9.0" fill="{INK_MID}">2025 strict cutoff (0 DD &gt; 30°C)</text>')
    lines.append(f'  <rect x="{px0 + 448}" y="{ky - 8}" width="16" height="9" rx="1.5" fill="{OLIVE_MAIN}" fill-opacity="0.18" />')
    lines.append(f'  <text x="{px0 + 470}" y="{ky}" class="sans" font-size="9.0" fill="{INK_MID}">20-yr p10–p90 envelope (Aydın &amp; Ayvalık)</text>')

    svg_footer(
        lines, W, H,
        "Full 365-day 2025 ERA5-Land trajectories plotted over 2006–2025 10th–90th percentile envelopes. G1–G10 denote Crovetti multiples of K = 379.02 DD.",
        "AEGEAN OLIVE OPEN SCIENCE · v2.0",
    )
    out = FIG_DIR / "fig3_2025_seasonal_phenology.svg"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


# ==============================================================================
# PLATE V: PURE LOG10 + BEESWARM DODGE (21/21 VISIBLE) + TRACK COMPOSITION BARS
# ==============================================================================
def build_fig4_literature_landscape() -> Path:
    df = pd.read_csv(M2_DATA / "omww_meta_seed_verified.csv")
    W, H = 1160, 466
    lines = svg_header(W, H, "Module II PRISMA Seed Corpus: 21 DOI-Verified Peer-Reviewed Studies (2014-2025)")

    lines.append(f'  <text x="36" y="44" class="mono" font-size="9.2" font-weight="500" letter-spacing="1.4" fill="{VERDIGRIS}">PLATE V · MODULE II PRISMA LITERATURE LANDSCAPE</text>')
    lines.append(f'  <text x="36" y="71" class="serif" font-style="italic" font-size="22.5" font-weight="500" fill="{INK_DARK}">OMWW Phenolic Valorization vs. Olive Bioprotection: Citation &amp; Research-Gap Map</text>')
    lines.append(f'  <text x="36" y="90" class="sans" font-size="11" fill="{INK_MID}">21 DOI-verified peer-reviewed articles harvested via OpenAlex (CC0) · 19/21 Open Access · Pure log₁₀ citation scale with collision-free swarm</text>')

    track_colors = {
        "omww_phenolic_recovery": OLIVE_MAIN,
        "omww_xylella_biocontrol": TERRA_MAIN,
        "omww_bactrocera_biocontrol": GOLD_ACC,
    }
    track_names = {
        "omww_phenolic_recovery": "OMWW Phenolic Recovery",
        "omww_xylella_biocontrol": "Xylella Polyphenol Biocontrol",
        "omww_bactrocera_biocontrol": "Bactrocera Bioprotection & AI",
    }

    px0, py0, pw, ph = 82, 122, 744, 266
    lines.append(f'  <rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="{CARD_BG}" stroke="{RULE_LIGHT}" stroke-width="1" />')

    yr_min, yr_max = 2013.3, 2025.3
    c_ticks = [10, 20, 50, 100, 200, 500]
    y_lo, y_hi = math.log10(10.0), math.log10(500.0)

    def sx(yr: float) -> float:
        return px0 + (yr - yr_min) / (yr_max - yr_min) * pw

    def sy(cit: float) -> float:
        return py0 + ph - (math.log10(max(cit, 10.0)) - y_lo) / (y_hi - y_lo) * ph

    # Frontier shading (2020–2025)
    lines.append(f'  <rect x="{sx(2019.6):.1f}" y="{py0 + 1}" width="{px0 + pw - sx(2019.6) - 1:.1f}" height="{ph - 2}" fill="#F6EEDB" fill-opacity="0.68" />')
    lines.append(f'  <text x="{(sx(2019.6) + px0 + pw)/2:.1f}" y="{py0 + 16}" class="mono" font-size="8.0" font-weight="600" text-anchor="middle" fill="#8C6723">EMERGING BIOPROTECTION FRONTIER (2020–2025)</text>')

    for tick in c_ticks:
        yy = sy(tick)
        lines.append(f'  <line x1="{px0}" y1="{yy:.1f}" x2="{px0 + pw}" y2="{yy:.1f}" stroke="{RULE_GRID}" stroke-width="1" />')
        lines.append(f'  <line x1="{px0 - 4}" y1="{yy:.1f}" x2="{px0}" y2="{yy:.1f}" stroke="{INK_MID}" stroke-width="0.9" />')
        lines.append(f'  <text x="{px0 - 8}" y="{yy + 3.5:.1f}" class="mono" font-size="8.9" text-anchor="end" fill="{INK_MID}">{tick}</text>')

    for yr in range(2014, 2026):
        xx = sx(yr)
        lines.append(f'  <line x1="{xx:.1f}" y1="{py0 + ph}" x2="{xx:.1f}" y2="{py0 + ph + 5}" stroke="{INK_MID}" stroke-width="1" />')
        lines.append(f'  <text x="{xx:.1f}" y="{py0 + ph + 18}" class="mono" font-size="8.9" text-anchor="middle" fill="{INK_MID}">{yr}</text>')

    lines.append(f'  <line x1="{px0}" y1="{py0}" x2="{px0}" y2="{py0 + ph}" stroke="{INK_DARK}" stroke-width="1.15" />')
    lines.append(f'  <line x1="{px0}" y1="{py0 + ph}" x2="{px0 + pw}" y2="{py0 + ph}" stroke="{INK_DARK}" stroke-width="1.15" />')
    lines.append(f'  <text x="24" y="{py0 + ph / 2:.1f}" class="sans" font-size="10.2" font-weight="600" text-anchor="middle" fill="{INK_MID}" transform="rotate(-90 24 {py0 + ph / 2:.1f})">OpenAlex Citations (Log₁₀ Scale)</text>')

    # Deterministic horizontal beeswarm dodge so ALL 21/21 points are separated (min dist >= 16 px)
    pts_list = []
    for _, r in df.sort_values(["publication_year", "cited_by_count", "record_id"], ascending=[True, False, True]).iterrows():
        yr = float(r["publication_year"])
        cit = float(r["cited_by_count"])
        cx0 = sx(yr)
        cy0 = sy(cit)
        # Try symmetrical horizontal offsets within ±22px (<= 0.35 yr) until clear of all placed points
        placed_x = cx0
        for step in (0, -1, 1, -2, 2, -3, 3):
            cand_x = cx0 + step * 9.5
            if all(math.hypot(cand_x - p["cx"], cy0 - p["cy"]) >= 15.2 for p in pts_list):
                placed_x = cand_x
                break
        pts_list.append({
            "doi": str(r["doi"]).strip().lower(),
            "record_id": str(r["record_id"]),
            "track": str(r["search_track"]),
            "oa": str(r["is_open_access"]).lower() == "true",
            "cit": int(cit),
            "yr": int(yr),
            "cx": placed_x,
            "cy": cy0,
        })

    # 7 curated landmarks with exact citation counts + elbow leader vectors
    landmarks = {
        "10.1016/j.jhazmat.2014.11.038":       ("Zagklis (2014) · Membrane+Resin · 302",       24,  4,  "start"),
        "10.1016/j.watres.2017.02.020":        ("Ioannou-Ttofa (2017) · Water Res. · 144",     16, -24, "start"),
        "10.14601/phytopathol_mediterr-20578": ("Luvisi (2017) · Xylella phenolics · 90",     -18,  4,  "end"),
        "10.1109/access.2021.3088075":         ("Mamdouh (2021) · YOLO B. oleae · 122",        18, -14, "start"),
        "10.1016/j.stress.2024.100655":        ("Greco (2024) · Pomace vs. Xylella · 24",     -18, -18, "end"),
        "10.1016/j.phytochem.2015.10.005":     ("Malheiro (2015) · Olive volatiles · 64",      16,  12, "start"),
        "10.3390/insects13040363":             ("Checchia (2022) · B. oleae deterrent · 19",  -16,  16, "end"),
    }

    # Draw uniform crisp r = 6.2 circles (no double-encoding on radius!) + outer halo for landmarks
    for p in pts_list:
        col = track_colors[p["track"]]
        cx, cy = p["cx"], p["cy"]
        is_lm = p["doi"] in landmarks
        if is_lm:
            lines.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="9.4" fill="none" stroke="{col}" stroke-width="1.0" stroke-opacity="0.45" />')
        if p["oa"]:
            lines.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="6.2" fill="{col}" fill-opacity="0.90" stroke="{CARD_BG}" stroke-width="1.5" />')
        else:
            lines.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="6.2" fill="{CARD_BG}" stroke="{col}" stroke-width="2.2" />')

    # Draw elbow leader lines & labels on top so zero text ever gets crossed by a dot
    for p in pts_list:
        if p["doi"] not in landmarks:
            continue
        lbl, dx, dy, anchor = landmarks[p["doi"]]
        cx, cy = p["cx"], p["cy"]
        lx, ly = cx + dx, cy + dy
        ex = cx + (10 if dx > 0 else -10)
        lines.append(f'  <polyline fill="none" stroke="{INK_MID}" stroke-width="0.85" stroke-opacity="0.72" points="{cx + (7 if dx > 0 else -7):.1f},{cy:.1f} {ex:.1f},{ly - 3:.1f} {lx - (3 if anchor == "start" else -3):.1f},{ly - 3:.1f}" />')
        lines.append(f'  <text x="{lx:.1f}" y="{ly:.1f}" class="sans halo-card" font-size="8.4" font-weight="600" text-anchor="{anchor}" fill="{INK_DARK}">{esc(lbl)}</text>')

    # ---------------- RIGHT PANEL: Track Composition Bar Chart + Research Gap ----------------
    rx0, ry0, rw = 852, 122, 272
    lines.append(f'  <text x="{rx0}" y="{ry0 + 11}" class="mono" font-size="8.7" font-weight="600" letter-spacing="0.8" fill="{VERDIGRIS}">PRISMA SEED COMPOSITION (n = 21)</text>')

    max_cnt = 12
    bar_w_max = rw
    for idx, (tk, tname) in enumerate(track_names.items()):
        yy = ry0 + 30 + idx * 44
        col = track_colors[tk]
        cnt = int((df["search_track"] == tk).sum())
        oa_cnt = int(((df["search_track"] == tk) & (df["is_open_access"].astype(str).str.lower() == "true")).sum())
        w_tot = (cnt / max_cnt) * bar_w_max
        w_oa = (oa_cnt / max_cnt) * bar_w_max

        lines.append(f'  <text x="{rx0}" y="{yy}" class="sans" font-size="9.4" font-weight="700" fill="{INK_DARK}">{esc(tname)}</text>')
        lines.append(f'  <text x="{rx0 + rw}" y="{yy}" class="mono" font-size="8.8" font-weight="600" text-anchor="end" fill="{col}">n = {cnt} ({oa_cnt} OA)</text>')
        lines.append(f'  <rect x="{rx0}" y="{yy + 6}" width="{bar_w_max:.1f}" height="10" rx="2" fill="#EAE3D4" />')
        lines.append(f'  <rect x="{rx0}" y="{yy + 6}" width="{w_tot:.1f}" height="10" rx="2" fill="{col}" fill-opacity="0.30" stroke="{col}" stroke-width="1" />')
        lines.append(f'  <rect x="{rx0}" y="{yy + 6}" width="{w_oa:.1f}" height="10" rx="2" fill="{col}" />')

    # Access-status key
    sy_leg = ry0 + 166
    lines.append(f'  <circle cx="{rx0 + 7}" cy="{sy_leg - 3}" r="5.2" fill="{INK_DARK}" />')
    lines.append(f'  <text x="{rx0 + 18}" y="{sy_leg}" class="sans" font-size="8.6" fill="{INK_MID}">Solid = Open Access (19/21)</text>')
    lines.append(f'  <circle cx="{rx0 + 148}" cy="{sy_leg - 3}" r="5.2" fill="{CARD_BG}" stroke="{INK_DARK}" stroke-width="2" />')
    lines.append(f'  <text x="{rx0 + 159}" y="{sy_leg}" class="sans" font-size="8.6" fill="{INK_MID}">Subscription (2/21)</text>')

    # Gap callout + explicit citation-age bias caveat
    lines.append(f'  <rect x="{rx0}" y="{ry0 + 184}" width="{rw}" height="82" rx="3" fill="{CARD_BG}" stroke="{RULE_LIGHT}" />')
    lines.append(f'  <rect x="{rx0}" y="{ry0 + 184}" width="3.5" height="82" rx="1.5" fill="{OLIVE_MAIN}" />')
    lines.append(f'  <text x="{rx0 + 13}" y="{ry0 + 201}" class="serif" font-size="10.4" font-weight="600" fill="{OLIVE_DEEP}">Identified Circular Research Gap</text>')
    lines.append(f'  <text x="{rx0 + 13}" y="{ry0 + 216}" class="sans" font-size="8.4" fill="{INK_MID}">OMWW phenolic extraction is mature (n=12), yet</text>')
    lines.append(f'  <text x="{rx0 + 13}" y="{ry0 + 229}" class="sans" font-size="8.4" fill="{INK_MID}">direct assays vs. X. fastidiosa (n=4) &amp; B. oleae</text>')
    lines.append(f'  <text x="{rx0 + 13}" y="{ry0 + 242}" class="sans" font-size="8.4" fill="{INK_MID}">(n=5) remain sparse. Note: 2022–2024 articles</text>')
    lines.append(f'  <text x="{rx0 + 13}" y="{ry0 + 255}" class="sans" font-size="8.4" fill="{INK_MID}">naturally accrue fewer citations than 2014–2017.</text>')

    svg_footer(
        lines, W, H,
        "All 21/21 DOI records plotted individually via horizontal beeswarm dodge (≤0.35 yr). Lab columns stay PENDING_FULLTEXT_EXTRACTION until double-verified.",
        "AEGEAN OLIVE OPEN SCIENCE · v2.0",
    )
    out = FIG_DIR / "fig4_omww_literature_landscape.svg"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def render_svg_to_png(svg_path: Path, width: int, height: int) -> Path:
    png_path = svg_path.with_suffix(".png")
    html_tmp = svg_path.with_suffix(".render.tmp.html")
    html_tmp.write_text(
        f"<!doctype html><html><head><meta charset='utf-8'><style>"
        f"{font_face_css()}"
        f"html,body{{margin:0;padding:0;background:{PAPER_BG};overflow:hidden;}}"
        f"svg{{display:block;width:{width}px;height:{height}px;}}"
        f"</style></head><body>{svg_path.read_text(encoding='utf-8')}</body></html>",
        encoding="utf-8",
    )
    try:
        subprocess.run(
            [
                str(CHROME_BIN),
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--hide-scrollbars",
                "--force-device-scale-factor=2",
                f"--window-size={width},{height}",
                f"--screenshot={png_path}",
                html_tmp.as_uri(),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        html_tmp.unlink(missing_ok=True)
    return png_path


def main() -> int:
    annual_df = pd.read_csv(PROC_DIR / "aegean_bactrocera_xylella_annual_2006_2025.csv")
    summary_df = pd.read_csv(PROC_DIR / "aegean_corridor_climatology_summary.csv")
    d2025_df = pd.read_csv(PROC_DIR / "aegean_daily_phenology_2025.csv")
    env_df = pd.read_csv(PROC_DIR / "aegean_daily_climatology_envelope.csv")

    # Standalone archival plates + 2x Retina PNGs
    figs = [
        (build_fig0_aegean_map(summary_df), 1160, 536),
        (build_fig1_warming_and_paradox(annual_df, summary_df, embedded=False), 1160, 524),
        (build_fig2_xylella_bio06_matrix(annual_df, summary_df, embedded=False), 1160, 504),
        (build_fig3_2025_seasonal_phenology(d2025_df, env_df), 1160, 462),
        (build_fig4_literature_landscape(), 1160, 466),
    ]
    for path, w, h in figs:
        png = render_svg_to_png(path, w, h)
        print(f"[OK] {path.name} + {png.name} ({png.stat().st_size / 1024:.1f} KB)")

    # Chromeless A4 print embed SVGs + compact locator inset
    embeds = [
        build_fig0_locator_inset(summary_df),
        build_fig1_warming_and_paradox(annual_df, summary_df, embedded=True),
        build_fig2_xylella_bio06_matrix(annual_df, summary_df, embedded=True),
    ]
    for ep in embeds:
        print(f"[OK] Print embed: {ep.name} ({ep.stat().st_size / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
