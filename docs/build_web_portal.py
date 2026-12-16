#!/usr/bin/env python3
"""
Build the v5.5 Polished Aegean Olive Climate Atlas (docs/index.html) — a bespoke, anti-slop,
museum-grade interactive open-science monograph in 4 languages (EN / TR / IT / ES).

v5.5 Polish & Elevation Pass (grounded in `impeccable/polish`, `impeccable/delight`,
`emil-design-eng`, and `apple-design`):
  - Act I (Living Aegean Field): Engraved latitude scale & 100 km hydrographic scale bar on canvas,
    cursor-reactive thermal sheen, 5-corridor quick-selector strip inside specimen dock with
    blur-bridge readout transition, dynamic filled timeline scrubber track with clickable year
    milestones + live thermal anomaly badge vs. 20-year mean, and crisp no-wrap mobile coordinates.
  - Act II (Coastal Heat Paradox): Interactive dual-basin thesis spread (click Ayvalık or Aydın),
    true 450ms WAAPI/CSS FLIP smooth row-reordering animation on Ranking Inversion (watch Ayvalık
    physically glide from #3 to #1!), Crovetti G2–G10 guides & Aydın −1,226 DD wedge callout in
    2025 Daily Curve, and series reset affordance.
  - Act III (Nocturnal Xylella Observatory): Decade I vs. Decade II live average comparison strip,
    column/row focus highlight, and mobile horizontal scroll hint.
  - Act IV (Living PRISMA Constellation): Always-legible landmark study anchors, explicit axis titles
    & emerging frontier label, Prev/Next monograph folio pager (01 / 21), and helpful empty-search
    recovery state with one-click filter reset.
  - Act V (Museum Exhibition & Colophon): Balanced archival specification ledger inside the dark
    espresso 2-Page A4 PDF feature slab, CLS-safe image framing, Lightbox plate counter + keyboard
    hint + focus restoration, and custom palette-themed scrollbars.

Strict separation: zero commercial brand references, zero fabricated scientific data.
"""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = ROOT / "docs"
M1_RAW = ROOT / "module1_biosecurity_phenology" / "data" / "raw"
M1_PROC = ROOT / "module1_biosecurity_phenology" / "data" / "processed"
M1_FIG = ROOT / "module1_biosecurity_phenology" / "figures"
M2_DATA = ROOT / "module2_omww_meta_dataset" / "data"

WEB_FIGS = DOCS_DIR / "assets" / "figures"
WEB_DATA = DOCS_DIR / "assets" / "data"
WEB_FIGS.mkdir(parents=True, exist_ok=True)
WEB_DATA.mkdir(parents=True, exist_ok=True)


def stage_assets() -> None:
    for p in M1_FIG.glob("fig*.svg"):
        if not p.name.endswith("_embed.svg") and p.name != "fig0_locator_inset.svg":
            shutil.copy2(p, WEB_FIGS / p.name)
    for p in M1_FIG.glob("fig*.png"):
        shutil.copy2(p, WEB_FIGS / p.name)
    for p in (
        M1_PROC / "aegean_corridor_climatology_summary.csv",
        M1_PROC / "aegean_bactrocera_xylella_annual_2006_2025.csv",
        M1_PROC / "aegean_daily_climatology_envelope.csv",
        M1_PROC / "aegean_daily_phenology_2025.csv",
        M2_DATA / "omww_meta_seed_verified.csv",
    ):
        shutil.copy2(p, WEB_DATA / p.name)


def compact_aegean_polygons() -> list[dict]:
    raw = json.loads((M1_RAW / "aegean_coastline_ne10m.json").read_text(encoding="utf-8"))
    out = []
    for poly in raw["polygons"]:
        pts = poly["exterior"]
        step = 2 if len(pts) > 220 else 1
        comp = [[round(p[0], 3), round(p[1], 3)] for p in pts[::step]]
        if len(comp) >= 4:
            out.append({"iso": poly["iso"], "pts": comp})
    return out


def build_daily_envelope_payload() -> dict:
    d25 = pd.read_csv(M1_PROC / "aegean_daily_phenology_2025.csv")
    env = pd.read_csv(M1_PROC / "aegean_daily_climatology_envelope.csv")
    doys = sorted(set(list(range(1, 366, 5)) + [365]))
    payload: dict[str, dict] = {"doys": doys, "corridors": {}}
    for cid in ("edremit", "ayvalik", "kemalpasa", "aydin", "milas"):
        s25 = d25[d25["corridor_id"] == cid].set_index("doy")
        senv = env[env["corridor_id"] == cid].set_index("doy")
        payload["corridors"][cid] = {
            "h25": [round(float(s25.loc[d, "cdd_horiz_jan1"]), 1) for d in doys],
            "v25": [round(float(s25.loc[d, "cdd_vert_jan1"]), 1) for d in doys],
            "p10": [round(float(senv.loc[d, "cdd_horiz_p10"]), 1) for d in doys],
            "p90": [round(float(senv.loc[d, "cdd_horiz_p90"]), 1) for d in doys],
        }
    return payload


def build_portal() -> Path:
    stage_assets()

    summary = json.loads((M1_PROC / "aegean_corridor_climatology_summary.json").read_text(encoding="utf-8"))
    annual_df = pd.read_csv(M1_PROC / "aegean_bactrocera_xylella_annual_2006_2025.csv")
    annual_records = annual_df[
        [
            "corridor_id",
            "year",
            "mean_temp_c",
            "annual_dd_horiz",
            "annual_dd_vert",
            "potential_generations_horiz",
            "potential_generations_vert",
            "summer_hours_gt30",
            "summer_hours_gt35",
            "winter_hours_le0",
            "bio06_coldest_month_tmin_c",
            "pauca_bio06_above_3c",
        ]
    ].to_dict(orient="records")

    daily_env = build_daily_envelope_payload()

    omww_meta = json.loads((M2_DATA / "omww_seed_provenance.json").read_text(encoding="utf-8"))
    with (M2_DATA / "omww_meta_seed_verified.csv").open("r", encoding="utf-8", newline="") as f:
        papers = list(csv.DictReader(f))

    aegean_polys = compact_aegean_polygons()
    tracks = omww_meta["tracks"]
    n_total = omww_meta["total_verified_records"]
    n_oa = omww_meta["open_access_count"]

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Aegean Olive Climate Atlas — Open Biosecurity &amp; Circular Ecology</title>
<meta name="description" content="Independent, non-commercial open-science atlas in EN, TR, IT, and ES: 20-year Copernicus ERA5-Land modeling of Bactrocera oleae and Xylella fastidiosa paired with a 21-DOI PRISMA OMWW phenolic valorization corpus.">
<style>
  @font-face {{ font-family: 'Playfair Display'; src: url('assets/fonts/PlayfairDisplay.ttf') format('truetype'); font-weight: 400 700; font-style: normal; font-display: swap; }}
  @font-face {{ font-family: 'Playfair Display'; src: url('assets/fonts/PlayfairDisplay-Italic.ttf') format('truetype'); font-weight: 400 700; font-style: italic; font-display: swap; }}
  @font-face {{ font-family: 'Newsreader'; src: url('assets/fonts/Newsreader.ttf') format('truetype'); font-weight: 400 600; font-style: normal; font-display: swap; }}
  @font-face {{ font-family: 'Newsreader'; src: url('assets/fonts/Newsreader-Italic.ttf') format('truetype'); font-weight: 400 600; font-style: italic; font-display: swap; }}
  @font-face {{ font-family: 'Instrument Sans'; src: url('assets/fonts/InstrumentSans.ttf') format('truetype'); font-weight: 400 700; font-style: normal; font-display: swap; }}
  @font-face {{ font-family: 'IBM Plex Mono'; src: url('assets/fonts/IBMPlexMono-Regular.ttf') format('truetype'); font-weight: 400; font-style: normal; font-display: swap; }}
  @font-face {{ font-family: 'IBM Plex Mono'; src: url('assets/fonts/IBMPlexMono-Medium.ttf') format('truetype'); font-weight: 500 700; font-style: normal; font-display: swap; }}

  :root {{
    --paper: #F3EEE4;
    --paper-warm: #EBE3D4;
    --paper-light: #F8F5EE;
    --ink: #241D1A;
    --ink-soft: #594F46;
    --ink-muted: #72675B;
    --hairline: rgba(36, 29, 26, 0.14);
    --hairline-soft: rgba(36, 29, 26, 0.08);
    --cypress: #2F4723;
    --olive: #556B2F;
    --terra: #9A3A2C;
    --ochre: #B68A35;
    --verdigris: #385E5E;
    --abyss: #081326;
    --abyss-deep: #050C19;
    --bone: #F2EDE2;
    --bone-soft: rgba(242, 237, 226, 0.74);
    --bone-line: rgba(242, 237, 226, 0.14);
    --gold-night: #DBA948;

    --ease-out: cubic-bezier(0.23, 1, 0.32, 1);
    --ease-io: cubic-bezier(0.77, 0, 0.175, 1);
    --pad: clamp(20px, 4.8vw, 76px);
    --maxw: 1360px;

    --display: 'Playfair Display', Georgia, serif;
    --editorial: 'Newsreader', Georgia, serif;
    --ui: 'Instrument Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    --data: 'IBM Plex Mono', ui-monospace, Menlo, monospace;
  }}

  * {{ box-sizing: border-box; }}
  html {{ scroll-behavior: smooth; overflow-x: hidden; background: var(--paper); scrollbar-color: rgba(89,79,70,0.35) var(--paper); }}
  body {{
    margin: 0;
    background: var(--paper);
    color: var(--ink);
    font-family: var(--editorial);
    font-size: 17.5px;
    line-height: 1.66;
    overflow-x: hidden;
    -webkit-font-smoothing: antialiased;
    text-rendering: optimizeLegibility;
  }}

  ::-webkit-scrollbar {{ width: 9px; height: 8px; }}
  ::-webkit-scrollbar-track {{ background: var(--paper); }}
  ::-webkit-scrollbar-thumb {{ background: rgba(89, 79, 70, 0.28); border-radius: 999px; border: 2px solid var(--paper); }}
  ::-webkit-scrollbar-thumb:hover {{ background: rgba(47, 71, 35, 0.55); }}

  ::selection {{ background: rgba(85, 107, 47, 0.22); color: var(--ink); }}
  .abyss-stage ::selection {{ background: rgba(219, 169, 72, 0.28); color: var(--bone); }}
  :focus-visible {{ outline: 2px solid var(--olive); outline-offset: 3px; border-radius: 2px; }}
  .abyss-stage :focus-visible {{ outline-color: var(--gold-night); }}

  a {{ color: inherit; text-decoration-color: rgba(36, 29, 26, 0.34); text-underline-offset: 4px; text-decoration-thickness: 1px; transition: color 180ms ease, text-decoration-color 180ms ease; }}
  a:hover {{ color: var(--cypress); text-decoration-color: var(--cypress); }}

  button {{ font-family: inherit; }}
  button:active, .btn-primary:active, .monograph-btn:active {{ transform: scale(0.97); }}

  /* ── FLOATING WHISPER HEADER ── */
  .site-header {{
    position: fixed;
    top: 0; left: 0; right: 0;
    z-index: 80;
    transition: background-color 300ms var(--ease-out), border-color 300ms ease, color 300ms ease;
    border-bottom: 1px solid transparent;
  }}
  .site-header.scrolled {{
    background: rgba(243, 238, 228, 0.85);
    -webkit-backdrop-filter: blur(18px) saturate(1.15);
    backdrop-filter: blur(18px) saturate(1.15);
    border-bottom-color: var(--hairline-soft);
  }}
  body.in-abyss .site-header {{ color: var(--bone); }}
  body.in-abyss .site-header.scrolled {{
    background: rgba(8, 19, 38, 0.88);
    border-bottom-color: var(--bone-line);
  }}
  .header-inner {{
    max-width: var(--maxw);
    margin: 0 auto;
    padding: 16px var(--pad);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 24px;
  }}
  .wordmark {{
    text-decoration: none;
    font-family: var(--display);
    font-style: italic;
    font-size: 20px;
    font-weight: 500;
    letter-spacing: -0.015em;
    white-space: nowrap;
  }}
  .header-nav {{
    display: flex;
    align-items: center;
    gap: clamp(16px, 2.2vw, 34px);
  }}
  .header-nav a {{
    text-decoration: none;
    font-family: var(--ui);
    font-size: 13.5px;
    font-weight: 500;
    color: var(--ink-soft);
    padding: 4px 0;
    position: relative;
    transition: color 180ms ease;
  }}
  .header-nav a::after {{
    content: '';
    position: absolute;
    left: 0; right: 0; bottom: -1px;
    height: 1.5px;
    background: var(--cypress);
    transform: scaleX(0);
    transform-origin: left;
    transition: transform 240ms var(--ease-out);
  }}
  .header-nav a:hover, .header-nav a.active {{ color: var(--ink); }}
  .header-nav a.active::after {{ transform: scaleX(1); }}
  body.in-abyss .header-nav a {{ color: var(--bone-soft); }}
  body.in-abyss .header-nav a:hover, body.in-abyss .header-nav a.active {{ color: var(--bone); }}
  body.in-abyss .header-nav a::after {{ background: var(--gold-night); }}

  .lang-switch {{
    display: inline-flex;
    align-items: center;
    gap: 15px;
    white-space: nowrap;
  }}
  .lang-switch button {{
    border: 0;
    background-color: transparent;
    background-repeat: no-repeat;
    background-position: left calc(100% - 1px);
    background-size: 0% 2px;
    padding: 5px 0 7px;
    cursor: pointer;
    font-family: var(--ui);
    font-size: 11.5px;
    font-weight: 600;
    letter-spacing: 0.14em;
    color: var(--ink-muted);
    transition: color 180ms ease, background-size 260ms var(--ease-out), transform 120ms ease-out;
  }}
  .lang-switch button[data-lang="en"] {{ background-image: linear-gradient(90deg, #2E3F5C 0 28.57%, #9A3A2C 28.57% 42.86%, #FBF8F2 42.86% 57.14%, #9A3A2C 57.14% 71.43%, #FBF8F2 71.43% 85.71%, #9A3A2C 85.71%); }}
  .lang-switch button[data-lang="tr"] {{ background-image: linear-gradient(90deg, #9A3A2C 0 38%, #FBF8F2 38% 62%, #9A3A2C 62%); }}
  .lang-switch button[data-lang="it"] {{ background-image: linear-gradient(90deg, #556B2F 0 33.33%, #FBF8F2 33.33% 66.67%, #9A3A2C 66.67%); }}
  .lang-switch button[data-lang="es"] {{ background-image: linear-gradient(90deg, #9A3A2C 0 25%, #C9A23F 25% 75%, #9A3A2C 75%); }}
  .lang-switch button:hover {{ color: var(--ink); background-size: 60% 2px; }}
  .lang-switch button.active {{ color: var(--ink); background-size: 100% 2px; }}
  body.in-abyss .lang-switch button {{ color: var(--bone-soft); }}
  body.in-abyss .lang-switch button:hover, body.in-abyss .lang-switch button.active {{ color: var(--bone); }}

  .mobile-subnav {{
    display: none;
    padding: 0 var(--pad) 10px;
    overflow-x: auto;
    scrollbar-width: none;
    white-space: nowrap;
  }}
  .mobile-subnav::-webkit-scrollbar {{ display: none; }}
  .mobile-subnav-inner {{ display: inline-flex; gap: 18px; }}
  .mobile-subnav a {{
    text-decoration: none;
    font-family: var(--ui);
    font-size: 12.5px;
    font-weight: 500;
    color: var(--ink-soft);
    padding-bottom: 3px;
    border-bottom: 1.5px solid transparent;
  }}
  .mobile-subnav a.active {{ color: var(--ink); border-bottom-color: var(--cypress); }}
  body.in-abyss .mobile-subnav a {{ color: var(--bone-soft); }}
  body.in-abyss .mobile-subnav a.active {{ color: var(--gold-night); border-bottom-color: var(--gold-night); }}

  /* ── ACT I: FULL-VIEWPORT LIVING AEGEAN THERMAL FIELD HERO (100svh) ── */
  .hero-theatre {{
    position: relative;
    min-height: 100svh;
    min-height: 700px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    overflow: hidden;
    background: linear-gradient(112deg, #F3EEE4 0%, #EFE9DC 42%, #D4E1DD 100%);
    border-bottom: 1px solid var(--hairline);
  }}
  .hero-field-layer {{
    position: absolute;
    inset: 0;
    z-index: 1;
    overflow: hidden;
  }}
  #aegean-field-canvas {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
    z-index: 1;
  }}
  .hero-scrim {{
    position: absolute;
    inset: 0;
    z-index: 2;
    pointer-events: none;
    background: linear-gradient(96deg, rgba(243,238,228,0.95) 0%, rgba(243,238,228,0.84) 35%, rgba(243,238,228,0.22) 56%, rgba(243,238,228,0.02) 78%);
  }}
  .hero-interactive-svg {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    z-index: 3;
    pointer-events: none;
  }}
  .hero-interactive-svg .field-node {{ pointer-events: auto; cursor: pointer; }}

  .hero-content {{
    position: relative;
    z-index: 5;
    max-width: var(--maxw);
    width: 100%;
    margin: 0 auto;
    padding: clamp(96px, 11.5vh, 136px) var(--pad) 20px;
    display: grid;
    grid-template-columns: minmax(0, 520px) 1fr;
    align-items: start;
    gap: 32px;
    pointer-events: none;
  }}
  .hero-copy {{ pointer-events: auto; }}
  .hero-h1 {{
    margin: 0;
    font-family: var(--display);
    font-style: normal;
    font-weight: 400;
    font-size: clamp(46px, 5.7vw, 86px);
    line-height: 1.02;
    letter-spacing: -0.032em;
    color: var(--ink);
  }}
  .hero-h1 span {{ display: block; }}
  .hero-lead {{
    margin: 22px 0 0;
    max-width: 44ch;
    font-family: var(--editorial);
    font-size: clamp(16.8px, 1.3vw, 19.5px);
    line-height: 1.58;
    color: var(--ink-soft);
  }}
  .hero-actions {{
    margin-top: 26px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 20px;
  }}
  .btn-primary {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    height: 44px;
    padding: 0 24px;
    border-radius: 999px;
    background: var(--ink);
    color: var(--paper-light);
    border: 1px solid var(--ink);
    text-decoration: none;
    cursor: pointer;
    font-family: var(--ui);
    font-size: 13px;
    font-weight: 500;
    letter-spacing: 0.01em;
    transition: background-color 200ms var(--ease-out), border-color 200ms ease, transform 120ms ease-out;
  }}
  .btn-primary:hover {{ background: var(--cypress); border-color: var(--cypress); color: var(--paper-light); }}
  .btn-text {{
    font-family: var(--ui);
    font-size: 13.5px;
    font-weight: 500;
    color: var(--ink);
    text-decoration: underline;
    text-underline-offset: 5px;
    text-decoration-color: rgba(36,29,26,0.34);
  }}
  .btn-text:hover {{ color: var(--cypress); text-decoration-color: var(--cypress); }}

  /* Specimen Dock with Tactile 5-Corridor Quick-Switch Strip & Blur-Bridge Transition */
  .specimen-dock {{
    margin-top: 26px;
    padding-top: 16px;
    border-top: 1px solid var(--hairline);
    max-width: 468px;
  }}
  .spec-switcher {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 14px;
  }}
  .spec-tab {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    border: 1px solid var(--hairline);
    background: rgba(248, 245, 238, 0.55);
    color: var(--ink-soft);
    cursor: pointer;
    font-family: var(--ui);
    font-size: 11.5px;
    font-weight: 500;
    transition: background-color 180ms ease, color 180ms ease, border-color 180ms ease, transform 120ms ease-out;
  }}
  .spec-tab:hover {{ color: var(--ink); border-color: rgba(36,29,26,0.35); }}
  .spec-tab.active {{ background: var(--ink); border-color: var(--ink); color: var(--paper-light); }}
  .spec-tab i {{ width: 6px; height: 6px; border-radius: 50%; display: inline-block; }}

  .spec-body {{
    transition: opacity 160ms ease, filter 160ms ease;
  }}
  .spec-body.swapping {{ opacity: 0.45; filter: blur(1.5px); }}
  .spec-row-top {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: baseline;
    gap: 6px 14px;
  }}
  .spec-name {{
    font-family: var(--display);
    font-style: italic;
    font-size: 22px;
    color: var(--ink);
    margin: 0;
  }}
  .spec-coords {{
    font-family: var(--data);
    font-size: 11px;
    color: var(--ink-muted);
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
  }}
  .spec-desc {{
    margin: 6px 0 12px;
    font-size: 14.5px;
    line-height: 1.5;
    color: var(--ink-soft);
  }}
  .spec-numbers {{
    display: flex;
    flex-wrap: wrap;
    gap: 18px;
    font-family: var(--data);
    font-size: 12.5px;
    font-variant-numeric: tabular-nums;
  }}
  .spec-numbers span {{ color: var(--ink-muted); font-family: var(--ui); font-size: 11px; display: block; }}
  .spec-numbers strong {{ color: var(--ink); font-weight: 600; font-size: 14.2px; }}

  /* Bottom 20-Year Living Timeline Scrubber Bar with Filled Track & Thermal Anomaly Chip */
  .hero-timeline-bar {{
    position: relative;
    z-index: 6;
    max-width: var(--maxw);
    width: 100%;
    margin: 0 auto;
    padding: 0 var(--pad) 24px;
  }}
  .timeline-surface {{
    display: grid;
    grid-template-columns: auto auto auto 1fr auto;
    align-items: center;
    gap: 16px;
    padding: 12px 20px;
    background: rgba(248, 245, 238, 0.86);
    -webkit-backdrop-filter: blur(18px) saturate(1.2);
    backdrop-filter: blur(18px) saturate(1.2);
    border: 1px solid rgba(36, 29, 26, 0.14);
    border-radius: 14px;
    box-shadow: 0 14px 36px rgba(36, 29, 26, 0.08);
  }}
  .play-btn {{
    width: 34px; height: 34px;
    border-radius: 50%;
    border: 1px solid var(--hairline);
    background: var(--ink);
    color: var(--paper-light);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    transition: background-color 180ms ease, transform 120ms ease-out;
  }}
  .play-btn:hover {{ background: var(--cypress); }}
  .tl-year {{
    font-family: var(--display);
    font-size: 26px;
    line-height: 1;
    min-width: 56px;
    color: var(--ink);
    font-variant-numeric: tabular-nums;
  }}
  .tl-anom {{
    font-family: var(--data);
    font-size: 11px;
    font-weight: 500;
    padding: 4px 9px;
    border-radius: 999px;
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
  }}
  .tl-anom.warm {{ background: rgba(154, 58, 44, 0.12); color: #7C2B1F; }}
  .tl-anom.cool {{ background: rgba(56, 94, 94, 0.14); color: #244646; }}
  .tl-slider-wrap {{
    display: flex;
    flex-direction: column;
    gap: 4px;
  }}
  .tl-range {{
    -webkit-appearance: none;
    appearance: none;
    width: 100%;
    height: 4px;
    border-radius: 2px;
    background: linear-gradient(90deg, var(--cypress) 0%, var(--ochre) var(--tl-pct, 100%), rgba(36, 29, 26, 0.16) var(--tl-pct, 100%));
    outline: none;
    cursor: pointer;
  }}
  .tl-range::-webkit-slider-thumb {{
    -webkit-appearance: none;
    width: 16px; height: 16px;
    border-radius: 50%;
    background: var(--cypress);
    border: 2.5px solid var(--paper-light);
    box-shadow: 0 2px 8px rgba(36,29,26,0.28);
    cursor: grab;
    transition: transform 140ms var(--ease-out);
  }}
  .tl-range::-webkit-slider-thumb:hover {{ transform: scale(1.18); }}
  .tl-years-scale {{
    display: flex;
    justify-content: space-between;
  }}
  .tl-years-scale button {{
    border: 0;
    background: transparent;
    padding: 0;
    cursor: pointer;
    font-family: var(--data);
    font-size: 10px;
    color: var(--ink-muted);
    transition: color 140ms ease;
  }}
  .tl-years-scale button:hover {{ color: var(--ink); }}
  .tl-live-readout {{
    font-family: var(--data);
    font-size: 11.5px;
    color: var(--ink-soft);
    text-align: right;
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
  }}

  /* ── ACT II: MONUMENTAL HEAT PARADOX SPREAD & FRAMELESS INTERACTIVE STAGE ── */
  .paradox-chapter {{
    max-width: var(--maxw);
    margin: 0 auto;
    padding: clamp(84px, 11vh, 132px) var(--pad) clamp(76px, 10vh, 118px);
  }}
  .chapter-intro {{
    max-width: 780px;
    margin: 0 auto clamp(44px, 6vh, 68px);
    text-align: center;
  }}
  .chapter-h2 {{
    margin: 0;
    font-family: var(--display);
    font-weight: 400;
    font-size: clamp(34px, 4.2vw, 56px);
    line-height: 1.05;
    letter-spacing: -0.025em;
    color: var(--ink);
  }}
  .chapter-lead {{
    margin: 18px auto 0;
    max-width: 60ch;
    font-family: var(--editorial);
    font-size: 18.8px;
    line-height: 1.62;
    color: var(--ink-soft);
  }}

  /* Interactive Dual-Basin Typographic Thesis Spread */
  .duel-spread {{
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    gap: clamp(20px, 4vw, 56px);
    align-items: center;
    padding: clamp(28px, 4vh, 48px) 0;
    border-top: 1px solid var(--hairline);
    border-bottom: 1px solid var(--hairline);
    margin-bottom: clamp(44px, 6vh, 70px);
  }}
  .duel-side {{
    border: 0;
    background: transparent;
    text-align: center;
    cursor: pointer;
    padding: 14px 16px;
    border-radius: 12px;
    transition: background-color 220ms var(--ease-out), transform 120ms ease-out;
  }}
  @media (hover: hover) and (pointer: fine) {{
    .duel-side:hover {{ background: rgba(36, 29, 26, 0.032); }}
  }}
  .duel-side.active-side {{ background: rgba(85, 107, 47, 0.06); }}
  .duel-place {{
    font-family: var(--ui);
    font-size: 14px;
    font-weight: 600;
    color: var(--ink);
    margin-bottom: 8px;
  }}
  .duel-big {{
    font-family: var(--display);
    font-size: clamp(54px, 6.6vw, 96px);
    line-height: 0.94;
    letter-spacing: -0.03em;
    font-variant-numeric: tabular-nums;
  }}
  .duel-big.cool {{ color: var(--cypress); }}
  .duel-big.hot {{ color: var(--terra); }}
  .duel-unit {{
    margin-top: 10px;
    font-family: var(--editorial);
    font-style: italic;
    font-size: 17px;
    color: var(--ink-soft);
  }}
  .duel-result {{
    margin-top: 10px;
    font-family: var(--data);
    font-size: 12.5px;
    color: var(--ink);
  }}
  .duel-divider {{
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
    color: var(--ink-muted);
    font-family: var(--display);
    font-style: italic;
    font-size: 22px;
  }}
  .duel-divider::before, .duel-divider::after {{
    content: '';
    width: 1px;
    height: 48px;
    background: var(--hairline);
  }}

  /* Frameless Interactive Stage */
  .stage-controls {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 14px;
    margin-bottom: 20px;
  }}
  .seg-group {{
    display: inline-flex;
    flex-wrap: wrap;
    gap: 4px;
    background: var(--paper-warm);
    padding: 4px;
    border-radius: 999px;
  }}
  .seg-btn {{
    border: 0;
    background: transparent;
    color: var(--ink-soft);
    padding: 8px 16px;
    border-radius: 999px;
    cursor: pointer;
    font-family: var(--ui);
    font-size: 13px;
    font-weight: 500;
    transition: background-color 200ms var(--ease-out), color 180ms ease, transform 120ms ease-out;
  }}
  .seg-btn:hover {{ color: var(--ink); }}
  .seg-btn.active {{ background: var(--ink); color: var(--paper-light); }}

  .stage-aux {{
    display: flex;
    align-items: center;
    gap: 14px;
    flex-wrap: wrap;
  }}
  .chip-toggle {{
    border: 1px solid var(--hairline);
    background: transparent;
    color: var(--ink-soft);
    padding: 7px 14px;
    border-radius: 999px;
    cursor: pointer;
    font-family: var(--ui);
    font-size: 12.5px;
    font-weight: 500;
    transition: background-color 180ms ease, color 180ms ease, border-color 180ms ease, transform 120ms ease-out;
  }}
  .chip-toggle:hover:not(:disabled) {{ color: var(--ink); border-color: rgba(36,29,26,0.34); }}
  .chip-toggle.active {{ background: var(--cypress); border-color: var(--cypress); color: var(--paper-light); }}
  .chip-toggle:disabled {{ opacity: 0.35; cursor: not-allowed; }}

  .stage-readout {{
    font-family: var(--data);
    font-size: 12.5px;
    color: var(--cypress);
    font-variant-numeric: tabular-nums;
  }}
  .frameless-chart {{
    width: 100%;
    border-top: 1px solid var(--hairline);
    border-bottom: 1px solid var(--hairline);
    padding: 20px 0 16px;
  }}
  .frameless-chart svg {{ width: 100%; height: auto; display: block; overflow: visible; touch-action: pan-y; }}

  .corridor-pills {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
    margin-top: 16px;
  }}
  .pill-row {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
  .c-pill {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 13px;
    border-radius: 999px;
    border: 1px solid var(--hairline);
    background: transparent;
    color: var(--ink);
    cursor: pointer;
    font-family: var(--ui);
    font-size: 12.5px;
    font-weight: 500;
    transition: opacity 180ms ease, background-color 180ms ease, transform 120ms ease-out;
  }}
  .c-pill.focused {{ background: var(--paper-warm); border-color: var(--ink); }}
  .c-pill.dim {{ opacity: 0.32; }}
  .c-dot {{ width: 8px; height: 8px; border-radius: 50%; display: inline-block; }}

  /* True FLIP-Animated Ranking Inversion Stage */
  .inversion-stage {{ padding: 10px 0 6px; }}
  .inversion-bar {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 14px;
    margin-bottom: 18px;
  }}
  .inversion-explain {{
    font-family: var(--editorial);
    font-size: 16.5px;
    color: var(--ink-soft);
    margin: 0;
  }}
  .inv-axis {{
    display: grid;
    grid-template-columns: 200px 1fr 164px;
    gap: 18px;
    padding: 0 12px 8px;
    border-bottom: 1px solid var(--hairline);
    font-family: var(--data);
    font-size: 10.5px;
    color: var(--ink-muted);
  }}
  .inv-scale {{ position: relative; height: 15px; }}
  .inv-scale span {{ position: absolute; transform: translateX(-50%); top: 0; }}
  .inv-rows {{ position: relative; }}
  .inv-row {{
    display: grid;
    grid-template-columns: 200px 1fr 164px;
    gap: 18px;
    align-items: center;
    padding: 16px 12px;
    border-bottom: 1px solid var(--hairline-soft);
    border-radius: 8px;
    will-change: transform;
    transition: background-color 240ms ease;
  }}
  .inv-row.leader {{ background: rgba(85, 107, 47, 0.08); }}
  .inv-rank {{
    font-family: var(--data);
    font-size: 11px;
    color: var(--ink-muted);
    margin-right: 8px;
  }}
  .inv-row.leader .inv-rank {{ color: var(--cypress); font-weight: 600; }}
  .inv-name {{ font-family: var(--display); font-size: 19px; color: var(--ink); }}
  .inv-sub {{ display: block; font-family: var(--data); font-size: 11px; color: var(--ink-muted); margin-top: 2px; }}
  .inv-track {{ position: relative; height: 28px; }}
  .inv-grid {{ position: absolute; top: -16px; bottom: -16px; width: 1px; background: var(--hairline-soft); pointer-events: none; }}
  .inv-bar-fill {{
    position: absolute;
    left: 0; top: 10px; height: 8px;
    border-radius: 4px;
    transition: width 480ms var(--ease-out), opacity 280ms ease;
  }}
  .inv-ghost-dot {{
    position: absolute;
    top: 7px; width: 14px; height: 14px;
    margin-left: -7px;
    border-radius: 50%;
    background: var(--paper);
    border: 2px solid;
    transition: left 480ms var(--ease-out), opacity 280ms ease;
  }}
  .inv-live-dot {{
    position: absolute;
    top: 6px; width: 16px; height: 16px;
    margin-left: -8px;
    border-radius: 50%;
    border: 2.5px solid var(--paper);
    transition: left 480ms var(--ease-out);
  }}
  .inv-val {{
    text-align: right;
    font-family: var(--data);
    font-size: 13.5px;
    font-variant-numeric: tabular-nums;
  }}

  /* ── ACT III: FULL-BLEED ABYSSAL NOCTURNAL XYLELLA OBSERVATORY ── */
  .abyss-stage {{
    position: relative;
    background: radial-gradient(ellipse 75% 50% at 50% 0%, #102446 0%, var(--abyss) 52%, var(--abyss-deep) 100%);
    color: var(--bone);
    padding: clamp(86px, 11vh, 136px) 0;
    overflow: hidden;
  }}
  .abyss-inner {{
    max-width: var(--maxw);
    margin: 0 auto;
    padding: 0 var(--pad);
    position: relative;
    z-index: 2;
  }}
  .abyss-head {{
    display: grid;
    grid-template-columns: 1.15fr 1fr;
    gap: clamp(24px, 4vw, 64px);
    align-items: end;
    margin-bottom: clamp(38px, 5vh, 58px);
  }}
  .abyss-stage .chapter-h2 {{ color: var(--bone); text-align: left; }}
  .abyss-lead {{
    margin: 0;
    font-family: var(--editorial);
    font-size: 18px;
    line-height: 1.62;
    color: var(--bone-soft);
  }}

  .vernier-wrap {{
    position: relative;
    padding-top: 26px;
    margin-bottom: 24px;
  }}
  .vernier-live-row {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 12px;
    margin-bottom: 16px;
    font-family: var(--data);
    font-size: 12.5px;
    color: var(--gold-night);
    font-variant-numeric: tabular-nums;
  }}
  .vernier-pill {{
    position: absolute;
    top: 0;
    left: 73.8%;
    transform: translateX(-50%);
    background: var(--bone);
    color: var(--abyss-deep);
    font-family: var(--data);
    font-size: 10.5px;
    font-weight: 600;
    padding: 3px 9px;
    border-radius: 4px;
    white-space: nowrap;
    transition: left 240ms var(--ease-out);
  }}
  .vernier-rail {{
    position: relative;
    height: 28px;
    background: rgba(255, 255, 255, 0.05);
    border-top: 1px solid var(--bone-line);
    border-bottom: 1px solid var(--bone-line);
  }}
  .vernier-risk-zone {{
    position: absolute;
    left: 30%; right: 0; top: 0; bottom: 0;
    background: linear-gradient(90deg, rgba(219,169,72,0.18) 0%, rgba(168,68,40,0.28) 55%, rgba(123,31,25,0.34) 100%);
    border-left: 2px dashed var(--gold-night);
  }}
  .vernier-threshold-lbl {{
    position: absolute;
    left: calc(30% + 10px);
    top: 50%;
    transform: translateY(-50%);
    font-family: var(--ui);
    font-size: 11.5px;
    font-weight: 600;
    color: var(--gold-night);
    pointer-events: none;
    white-space: nowrap;
  }}
  .vernier-needle {{
    position: absolute;
    top: -3px; bottom: -3px;
    width: 3px;
    background: #FFFFFF;
    border-radius: 2px;
    left: 73.8%;
    transform: translateX(-50%);
    transition: left 240ms var(--ease-out);
    box-shadow: 0 0 14px rgba(255,255,255,0.8);
  }}
  .vernier-ticks {{
    position: relative;
    height: 18px;
    margin-top: 6px;
    font-family: var(--data);
    font-size: 10px;
    color: var(--bone-soft);
  }}
  .vernier-ticks span {{ position: absolute; transform: translateX(-50%); }}
  .vernier-ticks span:first-child {{ transform: none; left: 0; }}
  .vernier-ticks span:last-child {{ transform: translateX(-100%); left: 100%; }}

  .hm-mobile-hint {{
    display: none;
    font-family: var(--data);
    font-size: 10.5px;
    color: var(--gold-night);
    text-align: right;
    margin-bottom: 6px;
  }}
  .hm-scroll {{ overflow-x: auto; padding-bottom: 4px; }}
  .hm-decades {{
    display: grid;
    grid-template-columns: 185px 10fr 16px 10fr 62px;
    gap: 3px;
    min-width: 780px;
    margin-bottom: 6px;
    font-family: var(--ui);
    font-size: 11px;
    font-weight: 500;
    color: var(--bone-soft);
  }}
  .hm-dec-bar {{ text-align: center; padding-bottom: 5px; border-bottom: 1px solid rgba(242,237,226,0.2); }}
  .hm-dec-bar.d2 {{ border-bottom-color: var(--gold-night); color: var(--gold-night); }}
  .hm-grid {{
    display: grid;
    grid-template-columns: 185px repeat(10, minmax(26px, 1fr)) 16px repeat(10, minmax(26px, 1fr)) 62px;
    gap: 3px;
    align-items: center;
    min-width: 780px;
  }}
  .hm-yr {{
    font-family: var(--data);
    font-size: 10px;
    color: var(--bone-soft);
    text-align: center;
    padding-bottom: 6px;
  }}
  .hm-yr.hi {{ color: var(--gold-night); font-weight: 600; }}
  .hm-label {{
    font-family: var(--display);
    font-size: 17px;
    color: var(--bone);
    padding-right: 12px;
    white-space: nowrap;
  }}
  .hm-label.focused {{ color: var(--gold-night); }}
  .hm-cell {{
    border: 0;
    padding: 0;
    height: 44px;
    border-radius: 3px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: var(--data);
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
    transition: box-shadow 140ms ease, filter 140ms ease, opacity 140ms ease, transform 120ms ease-out;
    font-variant-numeric: tabular-nums;
  }}
  .hm-cell:hover, .hm-cell.pinned {{
    box-shadow: inset 0 0 0 2px #FFFFFF;
    filter: brightness(1.1);
  }}
  .hm-pct {{
    font-family: var(--data);
    font-size: 12.5px;
    text-align: right;
    padding-left: 10px;
    color: var(--bone-soft);
    font-variant-numeric: tabular-nums;
  }}
  .hm-pct.hot {{ color: var(--gold-night); font-weight: 600; }}

  .decade-summary-row {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 14px;
    margin-top: 24px;
    padding-top: 18px;
    border-top: 1px solid var(--bone-line);
  }}
  .dec-card {{
    display: flex;
    flex-direction: column;
    gap: 3px;
  }}
  .dec-card-name {{ font-family: var(--display); font-size: 15px; color: var(--bone); }}
  .dec-card-vals {{ font-family: var(--data); font-size: 11.5px; color: var(--bone-soft); font-variant-numeric: tabular-nums; }}
  .dec-card-vals strong {{ color: var(--gold-night); font-weight: 500; }}

  .abyss-footer-row {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    margin-top: 20px;
    padding-top: 16px;
    border-top: 1px solid var(--bone-line);
    font-family: var(--ui);
    font-size: 12px;
    color: var(--bone-soft);
  }}
  .hm-swatches {{ display: flex; flex-wrap: wrap; gap: 16px; }}
  .hm-sw {{ display: inline-flex; align-items: center; gap: 7px; }}
  .hm-sw i {{ width: 12px; height: 12px; border-radius: 2px; display: inline-block; }}

  /* ── ACT IV: INTERACTIVE 21-DOI PRISMA CITATION CONSTELLATION ── */
  .corpus-chapter {{
    max-width: var(--maxw);
    margin: 0 auto;
    padding: clamp(84px, 11vh, 132px) var(--pad);
    border-bottom: 1px solid var(--hairline);
  }}
  .corpus-top {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-end;
    gap: 24px;
    margin-bottom: 32px;
  }}
  .corpus-top .chapter-h2 {{ text-align: left; max-width: 16ch; }}
  .corpus-top-note {{
    max-width: 48ch;
    margin: 0;
    font-family: var(--editorial);
    font-size: 17.5px;
    color: var(--ink-soft);
  }}

  .constellation-grid {{
    display: grid;
    grid-template-columns: 1.55fr 1fr;
    gap: clamp(24px, 3.6vw, 56px);
    align-items: start;
    border-top: 1px solid var(--hairline);
    padding-top: 24px;
  }}
  .constellation-filters {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 14px;
  }}
  .constellation-svg {{ width: 100%; height: auto; display: block; overflow: visible; }}
  .c-node {{ cursor: pointer; transition: opacity 200ms ease; }}

  .reading-folio {{
    padding-top: 8px;
    border-top: 2px solid var(--ink);
  }}
  .folio-pager-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    margin-bottom: 12px;
  }}
  .folio-track-lbl {{
    font-family: var(--ui);
    font-size: 12.5px;
    font-weight: 600;
  }}
  .folio-pager {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-family: var(--data);
    font-size: 11px;
    color: var(--ink-muted);
  }}
  .pager-btn {{
    width: 28px; height: 28px;
    border-radius: 50%;
    border: 1px solid var(--hairline);
    background: transparent;
    color: var(--ink);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    font-size: 14px;
    transition: background-color 160ms ease, color 160ms ease, transform 120ms ease-out;
  }}
  .pager-btn:hover {{ background: var(--ink); color: var(--paper-light); border-color: var(--ink); }}

  .folio-title {{
    margin: 0 0 12px;
    font-family: var(--display);
    font-weight: 400;
    font-size: clamp(21px, 2vw, 26px);
    line-height: 1.24;
    color: var(--ink);
  }}
  .folio-authors {{
    font-family: var(--editorial);
    font-style: italic;
    font-size: 16px;
    color: var(--ink-soft);
    margin: 0 0 18px;
  }}
  .folio-stats {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    padding: 14px 0;
    border-top: 1px solid var(--hairline-soft);
    border-bottom: 1px solid var(--hairline-soft);
    margin-bottom: 16px;
    font-family: var(--data);
    font-size: 13px;
  }}
  .folio-stats span {{ display: block; font-family: var(--ui); font-size: 11px; color: var(--ink-muted); margin-bottom: 2px; }}
  .folio-note {{
    font-size: 14px;
    line-height: 1.55;
    color: var(--ink-muted);
    margin: 0 0 18px;
  }}

  /* Collapsible Bibliographic Index Drawer */
  .index-disclosure {{
    margin-top: 34px;
    border-top: 1px solid var(--hairline);
    padding-top: 18px;
  }}
  .disclosure-bar {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 14px;
  }}
  .index-body {{ display: none; margin-top: 18px; }}
  .index-body.open {{ display: block; }}
  .index-search-row {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 12px;
  }}
  .bare-input {{
    border: 0;
    border-bottom: 1px solid var(--hairline);
    background: transparent;
    padding: 7px 2px;
    min-width: 240px;
    font-family: var(--ui);
    font-size: 14px;
    color: var(--ink);
    outline: none;
  }}
  .bare-input:focus {{ border-bottom-color: var(--ink); }}
  .bib-row {{
    display: grid;
    grid-template-columns: 62px 1fr 150px 76px 56px;
    gap: 14px;
    align-items: baseline;
    padding: 12px 4px;
    border-bottom: 1px solid var(--hairline-soft);
  }}
  .bib-yr {{ font-family: var(--data); font-size: 12px; color: var(--ink-muted); }}
  .bib-title {{ font-family: var(--editorial); font-size: 16.5px; color: var(--ink); text-decoration: none; display: block; line-height: 1.35; }}
  .bib-sub {{ font-family: var(--ui); font-size: 12.5px; color: var(--ink-muted); margin-top: 2px; }}
  .bib-track {{ font-family: var(--ui); font-size: 12px; font-weight: 500; }}
  .bib-cit {{ font-family: var(--data); font-size: 12px; text-align: right; color: var(--ink-soft); }}
  .bib-doi {{ font-family: var(--ui); font-size: 12px; font-weight: 600; text-align: right; }}
  .empty-state {{
    padding: 28px 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
    font-family: var(--ui);
    font-size: 13.5px;
    color: var(--ink-soft);
  }}

  /* ── ACT V: ASYMMETRIC MUSEUM EXHIBITION PROOF-ROOM & COLOPHON ── */
  .gallery-chapter {{
    max-width: var(--maxw);
    margin: 0 auto;
    padding: clamp(84px, 11vh, 130px) var(--pad) clamp(56px, 7vh, 84px);
  }}
  .exhibition-lead-row {{
    display: grid;
    grid-template-columns: 1.45fr 1fr;
    gap: clamp(24px, 3.6vw, 48px);
    align-items: stretch;
    margin-top: 38px;
    margin-bottom: 28px;
  }}
  .proof-frame {{
    display: flex;
    flex-direction: column;
  }}
  .proof-mat {{
    position: relative;
    border: 0;
    padding: clamp(14px, 1.8vw, 24px);
    background: var(--paper-warm);
    cursor: zoom-in;
    overflow: hidden;
    display: block;
    width: 100%;
    text-align: left;
  }}
  .proof-mat img {{
    width: 100%;
    height: auto;
    aspect-ratio: 1160 / 504;
    object-fit: contain;
    display: block;
    box-shadow: 0 12px 32px rgba(36, 29, 26, 0.10);
    transition: transform 420ms var(--ease-out);
  }}
  .proof-mat.plate-1 img {{ aspect-ratio: 1160 / 536; }}
  @media (hover: hover) and (pointer: fine) {{
    .proof-mat:hover img {{ transform: scale(1.022); }}
  }}
  .proof-caption {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 12px;
    padding-top: 12px;
  }}
  .proof-title {{ font-family: var(--display); font-size: 17.5px; color: var(--ink); margin: 0; }}
  .proof-links {{ display: inline-flex; gap: 14px; font-family: var(--ui); font-size: 12.5px; font-weight: 500; white-space: nowrap; }}

  /* Dedicated Print Monograph Feature Slab with Archival Spec Ledger */
  .monograph-feature {{
    background: var(--ink);
    color: var(--bone);
    padding: clamp(26px, 3vw, 38px);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 20px;
  }}
  .monograph-feature h3 {{
    margin: 0;
    font-family: var(--display);
    font-weight: 400;
    font-size: clamp(24px, 2.3vw, 31px);
    line-height: 1.15;
    color: var(--bone);
  }}
  .monograph-feature p {{
    margin: 12px 0 0;
    font-family: var(--editorial);
    font-size: 15.8px;
    line-height: 1.56;
    color: var(--bone-soft);
  }}
  .mono-specs {{
    border-top: 1px solid var(--bone-line);
    margin: 4px 0;
  }}
  .mono-specs div {{
    display: flex;
    justify-content: space-between;
    gap: 12px;
    padding: 8px 0;
    border-bottom: 1px solid var(--bone-line);
    font-family: var(--ui);
    font-size: 12px;
    color: var(--bone-soft);
  }}
  .mono-specs strong {{ font-family: var(--data); font-size: 11.5px; font-weight: 500; color: var(--bone); }}
  .monograph-btn {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    height: 44px;
    padding: 0 22px;
    border-radius: 999px;
    background: var(--bone);
    color: var(--ink);
    text-decoration: none;
    font-family: var(--ui);
    font-size: 13px;
    font-weight: 600;
    transition: background-color 180ms ease, transform 120ms ease-out;
    align-self: flex-start;
  }}
  .monograph-btn:hover {{ background: var(--gold-night); color: var(--abyss-deep); }}

  .proof-grid-2 {{
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: clamp(22px, 3vw, 40px);
  }}

  /* Quiet Archival Colophon */
  .colophon {{
    max-width: var(--maxw);
    margin: 0 auto;
    padding: 46px var(--pad) 68px;
    border-top: 1.5px solid var(--ink);
  }}
  .colophon-grid {{
    display: grid;
    grid-template-columns: 1.3fr 1fr 1.15fr;
    gap: clamp(24px, 4vw, 56px);
    align-items: start;
  }}
  .col-title {{
    margin: 0 0 12px;
    font-family: var(--display);
    font-style: italic;
    font-size: 21px;
    font-weight: 400;
    color: var(--ink);
  }}
  .col-text {{ font-size: 15px; line-height: 1.62; color: var(--ink-soft); margin: 0 0 12px; }}
  .col-links {{ list-style: none; padding: 0; margin: 0; font-family: var(--ui); font-size: 13.5px; line-height: 2.15; }}
  pre.bibtex {{
    background: var(--paper-warm);
    padding: 14px 16px;
    font-family: var(--data);
    font-size: 11px;
    line-height: 1.55;
    overflow-x: auto;
    margin: 0 0 12px;
    color: var(--ink);
    border-radius: 6px;
  }}
  .colophon-legal {{
    margin-top: 34px;
    padding-top: 18px;
    border-top: 1px solid var(--hairline-soft);
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 12px;
    font-family: var(--ui);
    font-size: 12px;
    color: var(--ink-muted);
  }}

  /* Full Darkroom Archival Lightbox */
  .lightbox {{
    position: fixed;
    inset: 0;
    z-index: 140;
    background: rgba(5, 12, 25, 0.94);
    -webkit-backdrop-filter: blur(14px);
    backdrop-filter: blur(14px);
    display: none;
    flex-direction: column;
    color: var(--bone);
  }}
  .lightbox.open {{ display: flex; }}
  .lb-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 14px;
    padding: 14px var(--pad);
    border-bottom: 1px solid var(--bone-line);
  }}
  .lb-head-left {{ display: flex; align-items: baseline; gap: 14px; flex-wrap: wrap; }}
  .lb-counter {{ font-family: var(--data); font-size: 11.5px; color: var(--gold-night); }}
  .lb-title {{ font-family: var(--display); font-style: italic; font-size: 18.5px; color: var(--bone); }}
  .lb-acts {{ display: flex; gap: 10px; align-items: center; }}
  .lb-btn {{
    background: rgba(255,255,255,0.08);
    border: 1px solid var(--bone-line);
    color: var(--bone);
    padding: 7px 14px;
    border-radius: 999px;
    cursor: pointer;
    font-family: var(--ui);
    font-size: 12px;
    font-weight: 500;
    text-decoration: none;
    transition: background-color 160ms ease, color 160ms ease;
  }}
  .lb-btn:hover {{ background: var(--gold-night); color: var(--abyss-deep); border-color: var(--gold-night); }}
  .lb-stage {{
    flex: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
    padding: 20px 68px;
    min-height: 0;
  }}
  .lb-stage img {{
    max-width: 100%; max-height: 100%;
    object-fit: contain;
    box-shadow: 0 28px 80px rgba(0,0,0,0.6);
    transition: opacity 180ms ease;
  }}
  .lb-nav {{
    position: absolute;
    top: 50%; transform: translateY(-50%);
    width: 44px; height: 44px;
    border-radius: 50%;
    border: 1px solid var(--bone-line);
    background: rgba(8, 19, 38, 0.85);
    color: var(--bone);
    font-size: 20px;
    cursor: pointer;
  }}
  .lb-nav:hover {{ background: var(--gold-night); color: var(--abyss-deep); }}
  .lb-prev {{ left: 16px; }}
  .lb-next {{ right: 16px; }}

  @media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{ transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; scroll-behavior: auto !important; }}
  }}

  @media (max-width: 1024px) {{
    .header-nav {{ display: none; }}
    .mobile-subnav {{ display: block; }}
    .hero-theatre {{ min-height: auto; background: var(--paper); }}
    .hero-content {{ grid-template-columns: 1fr; padding-top: 112px; padding-bottom: 24px; order: 1; }}
    .hero-field-layer {{ position: relative; height: 360px; width: 100%; order: 2; border-top: 1px solid var(--hairline); border-bottom: 1px solid var(--hairline); }}
    .hero-scrim {{ display: none; }}
    .hero-timeline-bar {{ order: 3; padding-top: 18px; }}
    .timeline-surface {{ grid-template-columns: auto auto auto 1fr; }}
    .tl-live-readout {{ grid-column: 1 / -1; text-align: left; white-space: normal; }}
    .duel-spread {{ grid-template-columns: 1fr; gap: 22px; }}
    .duel-divider {{ flex-direction: row; }}
    .duel-divider::before, .duel-divider::after {{ width: 48px; height: 1px; }}
    .abyss-head, .constellation-grid, .exhibition-lead-row, .proof-grid-2, .colophon-grid {{ grid-template-columns: 1fr; }}
    .decade-summary-row {{ grid-template-columns: repeat(2, 1fr); }}
    .hm-mobile-hint {{ display: block; }}
    .inv-axis {{ display: none; }}
    .inv-row {{ grid-template-columns: 1fr; gap: 8px; }}
    .inv-val {{ text-align: left; }}
    .bib-row {{ grid-template-columns: 54px 1fr; gap: 4px 12px; }}
    .bib-track, .bib-cit, .bib-doi {{ grid-column: 2; text-align: left; }}
  }}
  @media (max-width: 600px) {{
    .wordmark {{ font-size: 17.5px; }}
    .lang-switch {{ gap: 11px; }}
    .hero-h1 {{ font-size: clamp(38px, 11vw, 52px); }}
    .timeline-surface {{ grid-template-columns: auto auto 1fr; padding: 12px 14px; gap: 10px 12px; }}
    .tl-anom {{ display: none; }}
    .tl-live-readout {{ font-size: 11px; line-height: 1.4; }}
    .lb-stage {{ padding: 12px; }}
    .lb-nav {{ width: 34px; height: 34px; font-size: 16px; }}
  }}
</style>
</head>
<body>

<header class="site-header" id="site-header">
  <div class="header-inner">
    <a class="wordmark" href="#field" id="t-brand">Aegean Olive Atlas</a>
    <nav class="header-nav" aria-label="Primary navigation">
      <a href="#field" data-sec="field" id="t-nav1">Atlas</a>
      <a href="#paradox" data-sec="paradox" id="t-nav2">Paradox</a>
      <a href="#winter" data-sec="winter" id="t-nav3">Winter</a>
      <a href="#literature" data-sec="literature" id="t-nav4">Literature</a>
      <a href="#plates" data-sec="plates" id="t-nav5">Plates</a>
    </nav>
    <div class="lang-switch" role="group" aria-label="Language">
      <button type="button" data-lang="en" onclick="setLang('en')">EN</button>
      <button type="button" data-lang="tr" onclick="setLang('tr')">TR</button>
      <button type="button" data-lang="it" onclick="setLang('it')">IT</button>
      <button type="button" data-lang="es" onclick="setLang('es')">ES</button>
    </div>
  </div>
  <nav class="mobile-subnav" aria-label="Mobile sections">
    <div class="mobile-subnav-inner">
      <a href="#field" data-sec="field" id="t-mnav1">Atlas</a>
      <a href="#paradox" data-sec="paradox" id="t-mnav2">Paradox</a>
      <a href="#winter" data-sec="winter" id="t-mnav3">Winter</a>
      <a href="#literature" data-sec="literature" id="t-mnav4">Literature</a>
      <a href="#plates" data-sec="plates" id="t-mnav5">Plates</a>
    </div>
  </nav>
</header>

<main>
  <!-- ════════ ACT I: FULL-VIEWPORT LIVING AEGEAN THERMAL FIELD ════════ -->
  <section class="hero-theatre" id="field">
    <div class="hero-field-layer" id="hero-field-layer">
      <canvas id="aegean-field-canvas" aria-hidden="true"></canvas>
      <div class="hero-scrim" aria-hidden="true"></div>
      <svg class="hero-interactive-svg" id="hero-nodes-svg" role="img" aria-label="Interactive five Aegean olive corridors over real Natural Earth coastline"></svg>
    </div>

    <div class="hero-content">
      <div class="hero-copy">
        <h1 class="hero-h1" id="t-hero"></h1>
        <p class="hero-lead" id="t-lead"></p>
        <div class="hero-actions">
          <a class="btn-primary" href="Aegean_Olive_Open_Science_Concept_Note.pdf" target="_blank" rel="noopener" id="t-cta-pdf">Read Concept Note (PDF)</a>
          <a class="btn-text" href="#paradox" id="t-cta-explore">Explore 20-year data</a>
        </div>

        <div class="specimen-dock">
          <div class="spec-switcher" id="spec-switcher" role="tablist" aria-label="Select Aegean corridor"></div>
          <div class="spec-body" id="specimen-body"></div>
        </div>
      </div>
    </div>

    <div class="hero-timeline-bar">
      <div class="timeline-surface">
        <button type="button" class="play-btn" id="tl-play-btn" onclick="toggleTimelinePlay()" aria-label="Play 2006 to 2025 thermal progression">
          <svg id="tl-play-icon" width="12" height="12" viewBox="0 0 12 12" fill="currentColor"><polygon points="2,1 11,6 2,11"/></svg>
        </button>
        <div class="tl-year" id="tl-year-display">2025</div>
        <div class="tl-anom warm" id="tl-anom-chip">+0.5°C</div>
        <div class="tl-slider-wrap">
          <input type="range" id="tl-range" class="tl-range" min="2006" max="2025" step="1" value="2025" style="--tl-pct:100%" aria-label="Select climate year between 2006 and 2025">
          <div class="tl-years-scale">
            <button type="button" onclick="jumpYear(2006)">2006</button>
            <button type="button" onclick="jumpYear(2010)">2010</button>
            <button type="button" onclick="jumpYear(2015)">2015</button>
            <button type="button" onclick="jumpYear(2020)">2020</button>
            <button type="button" onclick="jumpYear(2025)">2025</button>
          </div>
        </div>
        <div class="tl-live-readout" id="tl-live-readout"></div>
      </div>
    </div>
  </section>

  <!-- ════════ ACT II: THE COASTAL HEAT PARADOX ════════ -->
  <section class="paradox-chapter" id="paradox">
    <div class="chapter-intro">
      <h2 class="chapter-h2" id="t-p-h2"></h2>
      <p class="chapter-lead" id="t-p-lead"></p>
    </div>

    <div class="duel-spread" id="t-duel"></div>

    <div class="stage-controls">
      <div class="seg-group" role="tablist" id="stage-tabs"></div>
      <div class="stage-aux">
        <button type="button" class="chip-toggle" id="ols-btn" aria-pressed="false" onclick="toggleOls()"></button>
        <div class="stage-readout" id="stage-readout"></div>
      </div>
    </div>

    <div class="frameless-chart" id="frameless-stage"></div>

    <div class="corridor-pills">
      <div class="pill-row" id="stage-pills"></div>
      <span style="font-family:var(--ui);font-size:12px;color:var(--ink-muted);" id="t-crovetti-note"></span>
    </div>
  </section>

  <!-- ════════ ACT III: FULL-BLEED ABYSSAL WINTER OBSERVATORY ════════ -->
  <section class="abyss-stage" id="winter">
    <div class="abyss-inner">
      <div class="abyss-head">
        <h2 class="chapter-h2" id="t-w-h2"></h2>
        <p class="abyss-lead" id="t-w-lead"></p>
      </div>

      <div class="vernier-live-row">
        <span id="hm-telemetry"></span>
        <span id="t-efsa-ref" style="color:var(--bone-soft);font-family:var(--ui);font-size:12px;"></span>
      </div>

      <div class="vernier-wrap" aria-label="EFSA bio06 thermal scale">
        <div class="vernier-pill" id="vernier-pill">7.38°C</div>
        <div class="vernier-rail">
          <div class="vernier-risk-zone"></div>
          <div class="vernier-threshold-lbl" id="t-v-mid">3.0°C EFSA subsp. pauca</div>
          <div class="vernier-needle" id="vernier-needle"></div>
        </div>
        <div class="vernier-ticks">
          <span style="left:0%">0°C</span>
          <span style="left:20%">2°C</span>
          <span style="left:30%;color:var(--gold-night);font-weight:600;">3°C</span>
          <span style="left:40%">4°C</span>
          <span style="left:60%">6°C</span>
          <span style="left:80%">8°C</span>
          <span style="left:100%">10°C</span>
        </div>
      </div>

      <div class="hm-mobile-hint" id="t-hm-swipe">← 2006 – 2025 →</div>
      <div class="hm-scroll">
        <div class="hm-decades" id="hm-decades"></div>
        <div class="hm-grid" id="live-heatmap"></div>
      </div>

      <div class="decade-summary-row" id="decade-summary-row"></div>

      <div class="abyss-footer-row">
        <div class="hm-swatches" id="t-hm-swatches"></div>
        <span id="t-hm-foot"></span>
      </div>
    </div>
  </section>

  <!-- ════════ ACT IV: INTERACTIVE 21-DOI PRISMA CITATION CONSTELLATION ════════ -->
  <section class="corpus-chapter" id="literature">
    <div class="corpus-top">
      <h2 class="chapter-h2" id="t-l-h2"></h2>
      <p class="corpus-top-note" id="t-l-lead"></p>
    </div>

    <div class="constellation-grid">
      <div>
        <div class="constellation-filters" id="constellation-filters"></div>
        <svg id="constellation-svg" class="constellation-svg" viewBox="0 0 720 368" role="img" aria-label="Interactive citation landscape of 21 DOI-verified OMWW and olive bioprotection studies"></svg>
      </div>

      <aside class="reading-folio" id="reading-folio" aria-live="polite"></aside>
    </div>

    <div class="index-disclosure">
      <div class="disclosure-bar">
        <button type="button" class="chip-toggle" id="toggle-index-btn" aria-expanded="false" onclick="toggleBibIndex()"></button>
        <span style="font-family:var(--ui);font-size:12.5px;color:var(--ink-muted);" id="t-zero-fab"></span>
      </div>
      <div class="index-body" id="bib-index-body">
        <div class="index-search-row">
          <input type="search" id="bib-search" class="bare-input" placeholder="">
          <div class="seg-group" id="bib-sort-group"></div>
        </div>
        <div id="bib-index-list"></div>
      </div>
    </div>
  </section>

  <!-- ════════ ACT V: ASYMMETRIC MUSEUM EXHIBITION PROOF-ROOM ════════ -->
  <section class="gallery-chapter" id="plates">
    <div class="chapter-intro" style="margin-bottom:0;">
      <h2 class="chapter-h2" id="t-g-h2"></h2>
      <p class="chapter-lead" id="t-g-lead"></p>
    </div>

    <div class="exhibition-lead-row" id="exhibition-lead"></div>
    <div class="proof-grid-2" id="exhibition-rest"></div>
  </section>
</main>

<!-- QUIET ARCHIVAL COLOPHON -->
<footer class="colophon">
  <div class="colophon-grid">
    <div>
      <h3 class="col-title" id="t-c1-h"></h3>
      <p class="col-text" id="t-c1-p1"></p>
      <p class="col-text" id="t-c1-p2"></p>
    </div>
    <div>
      <h3 class="col-title" id="t-c2-h"></h3>
      <ul class="col-links" id="t-c2-links"></ul>
    </div>
    <div>
      <h3 class="col-title" id="t-c3-h"></h3>
      <pre class="bibtex" id="bibtex-block">@software{{hulako2026aegeanolive,
  author  = {{Hulako, Furkan}},
  title   = {{Aegean Olive Climate Atlas: ERA5-Land Biosecurity Modeling and OMWW Valorization Corpus}},
  version = {{2.0.0}},
  year    = {{2026}},
  url     = {{https://github.com/uafurkan/aegean-olive-open-science}},
  license = {{MIT and CC-BY-4.0}}
}}</pre>
      <button type="button" class="chip-toggle" id="copy-bib-btn" onclick="copyBibtex()"></button>
    </div>
  </div>
  <div class="colophon-legal">
    <span id="t-legal-l"></span>
    <span>MIT Code / CC-BY 4.0 Data / Copernicus ERA5-Land / Natural Earth 1:10m / OpenAlex</span>
  </div>
</footer>

<!-- FULL DARKROOM LIGHTBOX -->
<div class="lightbox" id="lightbox" role="dialog" aria-modal="true" aria-label="Archival plate viewer" onclick="if(event.target===this)closePlate()">
  <div class="lb-bar">
    <div class="lb-head-left">
      <span class="lb-counter" id="lb-counter">1 / 5</span>
      <span class="lb-title" id="lb-title"></span>
    </div>
    <div class="lb-acts">
      <a class="lb-btn" id="lb-svg" href="#" target="_blank" rel="noopener">Vector SVG</a>
      <a class="lb-btn" id="lb-png" href="#" download>Retina PNG</a>
      <button type="button" class="lb-btn" onclick="closePlate()" id="lb-close">Close</button>
    </div>
  </div>
  <div class="lb-stage">
    <button type="button" class="lb-nav lb-prev" onclick="stepPlate(-1)" aria-label="Previous plate">&lsaquo;</button>
    <img id="lightbox-img" src="" alt="Expanded archival plate">
    <button type="button" class="lb-nav lb-next" onclick="stepPlate(1)" aria-label="Next plate">&rsaquo;</button>
  </div>
</div>

<script>
const CORRIDORS = {json.dumps(summary, ensure_ascii=False)};
const ANNUAL = {json.dumps(annual_records, ensure_ascii=False)};
const DAILY_ENV = {json.dumps(daily_env, ensure_ascii=False)};
const PAPERS = {json.dumps(papers, ensure_ascii=False)};
const POLYS = {json.dumps(aegean_polys, ensure_ascii=False)};
const TRACK_COUNTS = {json.dumps(tracks, ensure_ascii=False)};
const N_TOTAL = {n_total};
const N_OA = {n_oa};

const COLORS = {{
  edremit: '#385E5E',
  ayvalik: '#4E672A',
  kemalpasa: '#625646',
  aydin: '#B68A35',
  milas: '#9A3A2C'
}};

const SHORT = {{
  edremit: 'Edremit',
  ayvalik: 'Ayvalık',
  kemalpasa: 'Kemalpaşa–Bornova',
  aydin: 'Aydın',
  milas: 'Milas'
}};

const I18N = {{
  en: {{
    locale: 'en-US',
    docTitle: 'Aegean Olive Climate Atlas — Open Biosecurity & Circular Ecology',
    brand: 'Aegean Olive Atlas',
    nav: ['Atlas', 'Paradox', 'Winter', 'Literature', 'Plates'],
    hero: '<span>Aegean Olive</span><span>Climate Atlas</span>',
    lead: 'Twenty years of hourly Copernicus ERA5-Land reanalysis (876,600 observations across five Western Anatolian olive corridors) combined with published Bactrocera oleae phenology, EFSA Xylella fastidiosa cold-curing thresholds, and a 21-DOI olive mill wastewater corpus.',
    ctaPdf: 'Read Concept Note (PDF)',
    ctaExplore: 'Explore 20-year data',
    seaLbl: 'Aegean Sea',
    landLbl: 'Western Anatolia',
    anomSuffix: 'vs. 20-yr mean',
    specStats: ['Annual mean', 'Summer >35°C', 'Strict gen/yr', 'Winters ≥3°C'],
    notes: {{
      edremit: 'Northern gulf plain (34 m). Moderate summer stress and 60% of winters exceeding the 3.0°C Xylella subsp. pauca threshold.',
      ayvalik: 'Maritime coastal anomaly (7 m). Nearly zero extreme summer heat yields the highest strict >30°C B. oleae potential while all 20 winters remain mild.',
      kemalpasa: 'Central İzmir research basin (211 m). Marked summer suppression (−1.97 gen) paired with intermittent cold-curing winters (35% ≥3°C).',
      aydin: 'Fastest warming corridor (+0.74°C/decade) with the sharpest spring advance (−3.9 days/decade) and heaviest summer stress above 35°C.',
      milas: 'Southern Memecik corridor (57 m). Highest raw heat accumulation, steep summer suppression (−2.76 gen), and 20/20 mild winters.'
    }},
    pH2: 'The Coastal Heat Paradox',
    pLead: 'Hotter inland valleys accumulate more raw heat, yet sustained afternoons above 30–35°C suppress Bactrocera oleae development—inverting the geographic ranking between coast and interior.',
    duelLeftPlace: 'Coastal Ayvalık (7 m)',
    duelLeftUnit: 'hours per year above 35°C',
    duelLeftRes: '7.93 strict generations / yr (highest)',
    duelRightPlace: 'Inland Aydın Valley (75 m)',
    duelRightUnit: 'hours per year above 35°C',
    duelRightRes: '6.70 strict generations / yr (−2.73 drop)',
    stageTabs: [
      ['annual_dd_horiz', 'Degree-Days (2006–2025)'],
      ['daily_2025', '2025 Daily Curve'],
      ['inversion', 'Ranking Inversion'],
      ['summer_hours_gt35', 'Hours >35°C']
    ],
    olsBtn: 'OLS Trendlines',
    resetSeries: 'Show all',
    wedgeLbl: 'Aydın suppression −1,226 DD (−3.2 gen)',
    crovettiNote: 'Crovetti (1982) / Gutierrez–Ponti: Tb = 8.99°C, Tu = 30.0°C, K = 379.02 DD. Climatic potential only.',
    months: ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],
    invExplain: 'Toggle between the raw horizontal plateau and the strict >30°C summer cutoff to watch coastal Ayvalık glide past Aydın and Milas.',
    invBtns: ['Raw Horizontal Cutoff', 'Strict >30°C Cutoff'],
    invCols: ['Corridor', 'Generations / Year'],
    wH2: 'Twenty Winters Without Cold-Curing',
    wLead: 'Cold-curing—the natural clearance of systemic Xylella fastidiosa during sub-threshold winter nights—is screened here via WorldClim bio06 (coldest-month mean daily minimum). Click any winter to pin its frost telemetry.',
    efsaRef: 'EFSA PLH / Godefroid et al. (2019) screening proxy — not a field presence claim',
    vMid: '3.0°C EFSA subsp. pauca threshold',
    hmDec1: 'Decade I (2006–2015)',
    hmDec2: 'Decade II (2016–2025)',
    decLabel: 'D1 → D2 mean',
    hmSw: ['< 1.5°C', '1.5–2.9°C (< pauca)', '3.0–4.9°C (≥ pauca)', '5.0–6.9°C', '≥ 7.0°C'],
    hmFoot: 'Coastal Ayvalık and Milas stayed above 3.0°C in 20 of 20 winters.',
    hmExceeds: 'Exceeds subsp. pauca (~3°C)',
    hmBelow: 'Below subsp. pauca limit',
    frostLbl: 'Frost ≤0°C',
    lH2: 'Circular Valorization Literature',
    lLead: 'Twenty-one DOI-verified peer-reviewed studies harvested via OpenAlex map a clear gap: phenolic extraction from olive mill wastewater (OMWW) is mature, yet direct bioprotection assays against Xylella fastidiosa and Bactrocera oleae remain sparse.',
    lFilters: [
      ['all', `All (${{N_TOTAL}})`],
      ['omww_phenolic_recovery', `OMWW Recovery (${{TRACK_COUNTS.omww_phenolic_recovery}})`],
      ['omww_xylella_biocontrol', `Xylella (${{TRACK_COUNTS.omww_xylella_biocontrol}})`],
      ['omww_bactrocera_biocontrol', `Bactrocera (${{TRACK_COUNTS.omww_bactrocera_biocontrol}})`],
      ['oa_only', `Open Access (${{N_OA}})`]
    ],
    frontierLbl: 'Bioprotection frontier (2020–2025)',
    yAxisLit: 'Citations (log₁₀)',
    tracks: {{ omww_phenolic_recovery: 'OMWW Phenolic Recovery', omww_xylella_biocontrol: 'Xylella Biocontrol', omww_bactrocera_biocontrol: 'Bactrocera IPM' }},
    folioStats: ['Year', 'OpenAlex Citations', 'Access'],
    oaYes: 'Open Access', oaNo: 'Subscription',
    folioProto: 'Quantitative wet-lab extraction metrics remain strictly unpopulated (PENDING_FULLTEXT_EXTRACTION) in the CSV until double-verified from full texts with partner laboratories.',
    openDoi: 'Open original DOI',
    toggleIdxOpen: `Hide complete ${{N_TOTAL}}-study index`,
    toggleIdxClosed: `Browse complete ${{N_TOTAL}}-study bibliographic index`,
    zeroFab: 'Zero fabricated metrics — 19 of 21 studies are Open Access.',
    searchPh: 'Filter by author, journal, year, or DOI…',
    noMatch: 'No studies match your filter.',
    clearFilter: 'Clear filter',
    sortBtns: [['cit', 'Citations'], ['yr', 'Year'], ['track', 'Track']],
    gH2: 'Archival Plates & Print Monograph',
    gLead: 'Every graphic is generated directly from SHA-256 verified datasets as standalone vector SVG, 2× Retina PNG, and a two-page A4 academic concept note.',
    monoTitle: 'Two-Page A4 Research Concept Note',
    monoDesc: 'Structured for immediate university and public-institute review with conformal corridor cartography, booktabs 20-year climatology table, chromeless vector figures, methodological caveats, and two-column references.',
    monoSpecs: [['Format', '2 Pages · A4 Print'], ['Climate span', '876,600 ERA5-Land hrs'], ['Literature', '21 verified DOIs'], ['Licenses', 'MIT & CC-BY 4.0']],
    monoBtn: 'Open 2-Page A4 PDF',
    plates: [
      ['Plate I — Conformal Aegean Corridor Map & Thermal Ledger', 'fig0_aegean_corridor_map'],
      ['Plate II — 20-Year Degree-Day Trends & Heat Paradox', 'fig1_aegean_warming_and_dd_trends'],
      ['Plate III — Xylella fastidiosa 20-Winter bio06 Matrix', 'fig2_xylella_bio06_winter_matrix'],
      ['Plate IV — 2025 Daily Phenology Over 20-Year Envelope', 'fig3_2025_seasonal_phenology'],
      ['Plate V — OMWW Citation Landscape & Research Gap', 'fig4_omww_literature_landscape']
    ],
    closeBtn: 'Close',
    c1H: 'Independence & Caveats',
    c1P1: 'Initiated independently without commercial affiliation. ERA5-Land (~9 km) provides climatic baselines—never orchard spray advisories or Xylella field surveys.',
    c1P2: 'Field-trap calibration, wet-lab assays, and any institutional grant or computing program pathways remain strictly under collaborating university Principal Investigators.',
    c2H: 'Open Data Downloads',
    c2Links: [
      ['Concept Note (2-Page A4 PDF)', 'Aegean_Olive_Open_Science_Concept_Note.pdf'],
      ['Corridor Climatology Summary (CSV)', 'assets/data/aegean_corridor_climatology_summary.csv'],
      ['Annual Phenology 2006–2025 (CSV)', 'assets/data/aegean_bactrocera_xylella_annual_2006_2025.csv'],
      ['PRISMA 21-DOI Seed Corpus (CSV)', 'assets/data/omww_meta_seed_verified.csv']
    ],
    c3H: 'Cite This Atlas',
    copyBtn: 'Copy BibTeX', copiedBtn: 'Copied to clipboard',
    legalL: 'Aegean Olive Climate Atlas — Independent Non-Commercial Open Science'
  }},
  tr: {{
    locale: 'tr-TR',
    docTitle: 'Ege Zeytin İklim Atlası — Açık Biyogüvenlik & Döngüsel Ekoloji',
    brand: 'Ege Zeytin Atlası',
    nav: ['Atlas', 'Paradoks', 'Kış Eşiği', 'Literatür', 'Levhalar'],
    hero: '<span>Ege Zeytin</span><span>İklim Atlası</span>',
    lead: 'Batı Anadolu’nun beş zeytin koridorunda 20 yıllık saatlik Copernicus ERA5-Land yeniden analizi (876.600 gözlem); hakemli Bactrocera oleae fenolojisi, EFSA Xylella fastidiosa kış eşikleri ve 21 DOI’lik zeytin karasuyu derlemesiyle bir arada.',
    ctaPdf: 'Konsept Notunu Oku (PDF)',
    ctaExplore: '20 yıllık veriyi incele',
    seaLbl: 'Ege Denizi',
    landLbl: 'Batı Anadolu',
    anomSuffix: '20y ort. farkı',
    specStats: ['Yıllık ort.', 'Yaz >35°C', 'Sıkı nesil/yıl', 'Kış ≥3°C'],
    notes: {{
      edremit: 'Kuzey Ege körfez ovası (34 m). Orta düzey yaz stresi; kışların %60’ı 3.0°C Xylella subsp. pauca eşiğini aşıyor.',
      ayvalik: 'Denizel kıyı anomalisi (7 m). Neredeyse sıfır aşırı yaz sıcağı sayesinde en yüksek sıkı >30°C B. oleae potansiyeli; 20 kışın tamamı ılıman.',
      kemalpasa: 'İzmir/Bornova araştırma havzası (211 m). Belirgin yaz baskılanması (−1.97 nesil) ve dönemsel soğuk kışlar (%35 ≥3°C).',
      aydin: 'En hızlı ısınan koridor (+0.74°C/10y); en sert ilkbahar kayması (−3.9 gün/10y) ve 35°C üzeri en yoğun yaz stresi.',
      milas: 'Güney Memecik koridoru (57 m). En yüksek ham ısı birikimi, sert yaz baskılanması (−2.76 nesil) ve 20/20 ılıman kış.'
    }},
    pH2: 'Kıyı Sıcaklık Paradoksu',
    pLead: 'Daha sıcak iç vadiler daha fazla ham ısı biriktirir; ancak 30–35°C üzerindeki yaz öğleden sonraları zeytin sineği (Bactrocera oleae) gelişimini baskılayarak kıyı ile iç kesim sıralamasını tersine çevirir.',
    duelLeftPlace: 'Kıyı Ayvalık (7 m)',
    duelLeftUnit: 'yılda 35°C üzeri saat',
    duelLeftRes: '7.93 sıkı nesil / yıl (en yüksek)',
    duelRightPlace: 'İç Kesim Aydın Ovası (75 m)',
    duelRightUnit: 'yılda 35°C üzeri saat',
    duelRightRes: '6.70 sıkı nesil / yıl (−2.73 düşüş)',
    stageTabs: [
      ['annual_dd_horiz', 'Derece-Gün (2006–2025)'],
      ['daily_2025', '2025 Günlük Eğri'],
      ['inversion', 'Sıralama Tersinmesi'],
      ['summer_hours_gt35', '>35°C Saatleri']
    ],
    olsBtn: 'OLS Eğilimleri',
    resetSeries: 'Tümünü göster',
    wedgeLbl: 'Aydın baskılanması −1.226 DD (−3.2 nesil)',
    crovettiNote: 'Crovetti (1982) / Gutierrez–Ponti: Tb = 8.99°C, Tu = 30.0°C, K = 379.02 DD. Yalnızca iklim potansiyelidir.',
    months: ['Oca','Şub','Mar','Nis','May','Haz','Tem','Ağu','Eyl','Eki','Kas','Ara'],
    invExplain: 'Ham yatay kesme ile sıkı >30°C yaz kesmesi arasında geçiş yaparak kıyı Ayvalık’ın Aydın ve Milas’ı canlı olarak sollayışını izleyin.',
    invBtns: ['Ham Yatay Kesme', 'Sıkı >30°C Kesme'],
    invCols: ['Koridor', 'Nesil / Yıl'],
    wH2: 'Soğuk İyileşmesiz Yirmi Kış',
    wLead: 'Kış soğuk-iyileşmesi (sistemik Xylella fastidiosa enfeksiyonunun soğuk gecelerde doğal temizlenmesi), burada WorldClim bio06 (en soğuk ay günlük minimum ortalaması) üzerinden taranır. Sabitlemek için bir kışa tıklayın.',
    efsaRef: 'EFSA PLH / Godefroid vd. (2019) termal tarama göstergesi — hastalık varlık kaydı değildir',
    vMid: '3.0°C EFSA subsp. pauca eşiği',
    hmDec1: 'I. On Yıl (2006–2015)',
    hmDec2: 'II. On Yıl (2016–2025)',
    decLabel: '1. → 2. on yıl ort.',
    hmSw: ['< 1.5°C', '1.5–2.9°C (< pauca)', '3.0–4.9°C (≥ pauca)', '5.0–6.9°C', '≥ 7.0°C'],
    hmFoot: 'Kıyı Ayvalık ve Milas 20 kışın 20’sinde de 3.0°C üzerinde kaldı.',
    hmExceeds: 'subsp. pauca (~3°C) üzerinde',
    hmBelow: 'subsp. pauca eşiğinin altında',
    frostLbl: 'Don ≤0°C',
    lH2: 'Döngüsel Karasu Literatürü',
    lLead: 'OpenAlex üzerinden derlenen 21 DOI-doğrulanmış hakemli çalışma net bir araştırma boşluğunu ortaya koyar: zeytin karasuyundan (OMWW) fenolik geri kazanım olgunlaşmıştır; buna karşın Xylella fastidiosa ve Bactrocera oleae’ye karşı doğrudan biyokoruma deneyleri hâlâ seyrektir.',
    lFilters: [
      ['all', `Tümü (${{N_TOTAL}})`],
      ['omww_phenolic_recovery', `Karasu Geri Kazanım (${{TRACK_COUNTS.omww_phenolic_recovery}})`],
      ['omww_xylella_biocontrol', `Xylella (${{TRACK_COUNTS.omww_xylella_biocontrol}})`],
      ['omww_bactrocera_biocontrol', `Zeytin Sineği (${{TRACK_COUNTS.omww_bactrocera_biocontrol}})`],
      ['oa_only', `Açık Erişim (${{N_OA}})`]
    ],
    frontierLbl: 'Biyokoruma sınırı (2020–2025)',
    yAxisLit: 'Atıf (log₁₀)',
    tracks: {{ omww_phenolic_recovery: 'Karasu Fenolik Geri Kazanım', omww_xylella_biocontrol: 'Xylella Biyokontrol', omww_bactrocera_biocontrol: 'Zeytin Sineği IPM' }},
    folioStats: ['Yıl', 'OpenAlex Atıf', 'Erişim'],
    oaYes: 'Açık Erişim', oaNo: 'Abonelik',
    folioProto: 'Deneysel laboratuvar ölçüm sütunları, ortak akademisyenlerle tam metinden çift doğrulama yapılana kadar CSV’de bilinçli olarak PENDING_FULLTEXT_EXTRACTION durumunda tutulur.',
    openDoi: 'Orijinal DOI bağlantısını aç',
    toggleIdxOpen: `Tüm ${{N_TOTAL}} çalışmalık dizini gizle`,
    toggleIdxClosed: `Tüm ${{N_TOTAL}} çalışmalık bibliyografik dizini aç`,
    zeroFab: 'Sıfır uydurma veri — 21 makalenin 19’u Açık Erişimdir.',
    searchPh: 'Yazar, dergi, yıl veya DOI ile filtrele…',
    noMatch: 'Filtrenizle eşleşen çalışma bulunamadı.',
    clearFilter: 'Filtreyi temizle',
    sortBtns: [['cit', 'Atıf'], ['yr', 'Yıl'], ['track', 'Başlık']],
    gH2: 'Arşiv Levhaları & Baskı Monografisi',
    gLead: 'Her grafik doğrudan SHA-256 doğrulamalı veri setlerinden bağımsız vektör SVG, 2× Retina PNG ve iki sayfalık A4 akademik konsept notu olarak üretilmiştir.',
    monoTitle: 'İki Sayfalık A4 Araştırma Konsept Notu',
    monoDesc: 'Üniversite ve kamu enstitüsü incelemesi için hazırlandı: konformal koridor haritası, booktabs 20 yıllık klimatoloji tablosu, gömülü vektör figürler, yöntemsel sınırlar ve iki sütunlu kaynakça içerir.',
    monoSpecs: [['Biçim', '2 Sayfa · A4 Baskı'], ['İklim verisi', '876.600 ERA5-Land saat'], ['Literatür', '21 doğrulanmış DOI'], ['Lisans', 'MIT & CC-BY 4.0']],
    monoBtn: '2 Sayfalık A4 PDF’i Aç',
    plates: [
      ['Levha I — Konformal Ege Koridor Haritası & Termal Cetvel', 'fig0_aegean_corridor_map'],
      ['Levha II — 20 Yıllık Derece-Gün Eğilimleri & Kıyı Paradoksu', 'fig1_aegean_warming_and_dd_trends'],
      ['Levha III — Xylella fastidiosa 20 Kışlık bio06 Matrisi', 'fig2_xylella_bio06_winter_matrix'],
      ['Levha IV — 20 Yıllık İklim Zarfı Üzerinde 2025 Günlük Fenoloji', 'fig3_2025_seasonal_phenology'],
      ['Levha V — Karasu Atıf Haritası & Araştırma Boşluğu', 'fig4_omww_literature_landscape']
    ],
    closeBtn: 'Kapat',
    c1H: 'Bağımsızlık & Sınırlar',
    c1P1: 'Herhangi bir ticari marka bağı olmadan bağımsız başlatılmıştır. ERA5-Land (~9 km) teorik iklim baz çizgisidir — tarımsal ilaçlama tavsiyesi veya Xylella saha tespiti değildir.',
    c1P2: 'Saha tuzak kalibrasyonu, ıslak laboratuvar deneyleri ve her türlü kurumsal fon/program süreci yalnızca ortak üniversite Baş Araştırmacıları (PI) yönetiminde yürütülür.',
    c2H: 'Açık Veri İndirmeleri',
    c2Links: [
      ['Konsept Notu (2 Sayfa A4 PDF)', 'Aegean_Olive_Open_Science_Concept_Note.pdf'],
      ['Koridor Klimatoloji Özeti (CSV)', 'assets/data/aegean_corridor_climatology_summary.csv'],
      ['Yıllık Fenoloji 2006–2025 (CSV)', 'assets/data/aegean_bactrocera_xylella_annual_2006_2025.csv'],
      ['PRISMA 21-DOI Çekirdek Veri (CSV)', 'assets/data/omww_meta_seed_verified.csv']
    ],
    c3H: 'Bu Atlası Kaynak Göster',
    copyBtn: 'BibTeX Kopyala', copiedBtn: 'Panoya kopyalandı',
    legalL: 'Ege Zeytin İklim Atlası — Bağımsız, Ticari Olmayan Açık Bilim'
  }},
  it: {{
    locale: 'it-IT',
    docTitle: 'Atlante Climatico dell’Olivo Egeo — Biosicurezza Aperta & Ecologia Circolare',
    brand: 'Atlante Olivo Egeo',
    nav: ['Atlante', 'Paradosso', 'Inverno', 'Letteratura', 'Tavole'],
    hero: '<span>Atlante Climatico</span><span>dell’Olivo Egeo</span>',
    lead: 'Vent’anni di rianalisi oraria Copernicus ERA5-Land (876.600 osservazioni in cinque corridoi olivicoli dell’Anatolia occidentale) con fenologia di Bactrocera oleae, soglie invernali EFSA per Xylella fastidiosa e 21 studi DOI sulle acque di vegetazione olearie.',
    ctaPdf: 'Leggi la Nota Concettuale (PDF)',
    ctaExplore: 'Esplora i dati 2006–2025',
    seaLbl: 'Mar Egeo',
    landLbl: 'Anatolia Occidentale',
    anomSuffix: 'vs. media 20a',
    specStats: ['Media annua', 'Estate >35°C', 'Gen. strette', 'Inverni ≥3°C'],
    notes: {{
      edremit: 'Piana del Golfo settentrionale (34 m). Stress estivo moderato; 60% degli inverni sopra la soglia di 3.0°C per Xylella subsp. pauca.',
      ayvalik: 'Anomalia costiera marittima (7 m). Caldo estremo quasi nullo e massimo potenziale stretto >30°C per B. oleae, con 20 inverni miti su 20.',
      kemalpasa: 'Bacino di ricerca di Smirne/Bornova (211 m). Forte soppressione estiva (−1.97 gen) e inverni freddi intermittenti (35% ≥3°C).',
      aydin: 'Corridoio dal riscaldamento più rapido (+0.74°C/dec), massimo anticipo primaverile (−3.9 g/dec) e massimo stress estivo oltre 35°C.',
      milas: 'Corridoio meridionale Memecik (57 m). Massimo accumulo termico grezzo, forte calo estivo (−2.76 gen) e 20/20 inverni miti.'
    }},
    pH2: 'Il Paradosso Termico Costiero',
    pLead: 'Le valli interne più calde accumulano più calore grezzo, ma i pomeriggi prolungati oltre 30–35°C sopprimono lo sviluppo di Bactrocera oleae, ribaltando la classifica tra costa ed entroterra.',
    duelLeftPlace: 'Ayvalık Costiera (7 m)',
    duelLeftUnit: 'ore all’anno oltre 35°C',
    duelLeftRes: '7.93 generazioni strette / anno (massimo)',
    duelRightPlace: 'Valle Interna di Aydın (75 m)',
    duelRightUnit: 'ore all’anno oltre 35°C',
    duelRightRes: '6.70 generazioni strette / anno (−2.73)',
    stageTabs: [
      ['annual_dd_horiz', 'Gradi-Giorno (2006–2025)'],
      ['daily_2025', 'Curva Giornaliera 2025'],
      ['inversion', 'Inversione di Classifica'],
      ['summer_hours_gt35', 'Ore >35°C']
    ],
    olsBtn: 'Trend OLS',
    resetSeries: 'Mostra tutti',
    wedgeLbl: 'Soppressione Aydın −1.226 DD (−3.2 gen)',
    crovettiNote: 'Crovetti (1982) / Gutierrez–Ponti: Tb = 8.99°C, Tu = 30.0°C, K = 379.02 DD. Solo potenziale climatico.',
    months: ['Gen','Feb','Mar','Apr','Mag','Giu','Lug','Ago','Set','Ott','Nov','Dic'],
    invExplain: 'Alterna tra soglia orizzontale e taglio estivo stretto >30°C per osservare Ayvalık superare Aydın e Milas.',
    invBtns: ['Soglia Orizzontale', 'Taglio Stretto >30°C'],
    invCols: ['Corridoio', 'Generazioni / Anno'],
    wH2: 'Venti Inverni Senza Cold-Curing',
    wLead: 'Il cold-curing — l’eliminazione naturale di Xylella fastidiosa durante notti invernali fredde — è valutato qui tramite WorldClim bio06. Clicca su un inverno per fissarne la telemetria.',
    efsaRef: 'Proxy climatico EFSA PLH / Godefroid et al. (2019) — non segnalazione di presenza',
    vMid: 'Soglia 3.0°C EFSA subsp. pauca',
    hmDec1: 'Decennio I (2006–2015)',
    hmDec2: 'Decennio II (2016–2025)',
    decLabel: 'Media D1 → D2',
    hmSw: ['< 1.5°C', '1.5–2.9°C (< pauca)', '3.0–4.9°C (≥ pauca)', '5.0–6.9°C', '≥ 7.0°C'],
    hmFoot: 'Ayvalık e Milas sono rimasti sopra 3.0°C in 20 inverni su 20.',
    hmExceeds: 'Supera subsp. pauca (~3°C)',
    hmBelow: 'Sotto la soglia subsp. pauca',
    frostLbl: 'Gelo ≤0°C',
    lH2: 'Letteratura sulla Valorizzazione OMWW',
    lLead: 'Ventuno studi peer-reviewed con DOI verificato da OpenAlex evidenziano un divario netto: il recupero fenolico dalle acque di vegetazione è maturo, ma i saggi diretti contro Xylella fastidiosa e Bactrocera oleae restano rari.',
    lFilters: [
      ['all', `Tutti (${{N_TOTAL}})`],
      ['omww_phenolic_recovery', `Recupero OMWW (${{TRACK_COUNTS.omww_phenolic_recovery}})`],
      ['omww_xylella_biocontrol', `Xylella (${{TRACK_COUNTS.omww_xylella_biocontrol}})`],
      ['omww_bactrocera_biocontrol', `Bactrocera (${{TRACK_COUNTS.omww_bactrocera_biocontrol}})`],
      ['oa_only', `Accesso Aperto (${{N_OA}})`]
    ],
    frontierLbl: 'Frontiera bioprotezione (2020–2025)',
    yAxisLit: 'Citazioni (log₁₀)',
    tracks: {{ omww_phenolic_recovery: 'Recupero Fenolico OMWW', omww_xylella_biocontrol: 'Biocontrollo Xylella', omww_bactrocera_biocontrol: 'Bactrocera IPM' }},
    folioStats: ['Anno', 'Citazioni OpenAlex', 'Accesso'],
    oaYes: 'Accesso Aperto', oaNo: 'Abbonamento',
    folioProto: 'I dati quantitativi di laboratorio restano non compilati (PENDING_FULLTEXT_EXTRACTION) nel CSV fino a doppia verifica dal testo completo con i laboratori partner.',
    openDoi: 'Apri DOI originale',
    toggleIdxOpen: `Nascondi l’indice completo (${{N_TOTAL}} studi)`,
    toggleIdxClosed: `Apri l’indice bibliografico completo (${{N_TOTAL}} studi)`,
    zeroFab: 'Zero dati inventati — 19 studi su 21 sono in Accesso Aperto.',
    searchPh: 'Filtra per autore, rivista, anno o DOI…',
    noMatch: 'Nessuno studio corrisponde al filtro.',
    clearFilter: 'Azzera filtro',
    sortBtns: [['cit', 'Citazioni'], ['yr', 'Anno'], ['track', 'Tema']],
    gH2: 'Tavole d’Archivio & Monografia A4',
    gLead: 'Ogni tavola è generata direttamente da dataset verificati SHA-256 in formato SVG vettoriale, PNG 2× e nota concettuale stampabile in due pagine A4.',
    monoTitle: 'Nota Concettuale A4 (2 Pagine)',
    monoDesc: 'Pronta per la revisione universitaria: mappa conforme, tabella climatologica booktabs, figure vettoriali pulite, limiti metodologici e bibliografia su due colonne.',
    monoSpecs: [['Formato', '2 Pagine · A4'], ['Clima', '876.600 ore ERA5-Land'], ['Letteratura', '21 DOI verificati'], ['Licenze', 'MIT & CC-BY 4.0']],
    monoBtn: 'Apri PDF A4 (2 Pagine)',
    plates: [
      ['Tavola I — Mappa Conforme dell’Egeo & Registro Termico', 'fig0_aegean_corridor_map'],
      ['Tavola II — Trend Gradi-Giorno 20 Anni & Paradosso Termico', 'fig1_aegean_warming_and_dd_trends'],
      ['Tavola III — Matrice Invernale bio06 per Xylella fastidiosa', 'fig2_xylella_bio06_winter_matrix'],
      ['Tavola IV — Fenologia Giornaliera 2025 sull’Inviluppo 20 Anni', 'fig3_2025_seasonal_phenology'],
      ['Tavola V — Panorama Citazionale OMWW & Divario di Ricerca', 'fig4_omww_literature_landscape']
    ],
    closeBtn: 'Chiudi',
    c1H: 'Indipendenza & Limiti',
    c1P1: 'Iniziativa indipendente senza legami commerciali. ERA5-Land (~9 km) fornisce basi climatiche teoriche, mai prescrizioni fitosanitarie né rilievi di presenza di Xylella.',
    c1P2: 'Calibrazione su trappole, prove di laboratorio e bandi istituzionali restano sotto la guida esclusiva dei Principal Investigator accademici.',
    c2H: 'Download Dati Aperti',
    c2Links: [
      ['Nota Concettuale (PDF A4, 2 pagine)', 'Aegean_Olive_Open_Science_Concept_Note.pdf'],
      ['Riepilogo Climatologico (CSV)', 'assets/data/aegean_corridor_climatology_summary.csv'],
      ['Fenologia Annuale 2006–2025 (CSV)', 'assets/data/aegean_bactrocera_xylella_annual_2006_2025.csv'],
      ['Corpus PRISMA 21-DOI (CSV)', 'assets/data/omww_meta_seed_verified.csv']
    ],
    c3H: 'Cita Questo Atlante',
    copyBtn: 'Copia BibTeX', copiedBtn: 'Copiato negli appunti',
    legalL: 'Atlante Climatico dell’Olivo Egeo — Scienza Aperta Non Commerciale'
  }},
  es: {{
    locale: 'es-ES',
    docTitle: 'Atlas Climático del Olivo Egeo — Bioseguridad Abierta y Ecología Circular',
    brand: 'Atlas Olivo Egeo',
    nav: ['Atlas', 'Paradoja', 'Invierno', 'Literatura', 'Láminas'],
    hero: '<span>Atlas Climático</span><span>del Olivo Egeo</span>',
    lead: 'Veinte años de reanálisis horario Copernicus ERA5-Land (876.600 observaciones en cinco corredores olivareros de Anatolia occidental) junto con fenología de Bactrocera oleae, umbrales EFSA para Xylella fastidiosa y 21 estudios DOI sobre alpechín.',
    ctaPdf: 'Leer Nota Conceptual (PDF)',
    ctaExplore: 'Explorar datos 2006–2025',
    seaLbl: 'Mar Egeo',
    landLbl: 'Anatolia Occidental',
    anomSuffix: 'vs. media 20a',
    specStats: ['Media anual', 'Verano >35°C', 'Gen. estrictas', 'Inviernos ≥3°C'],
    notes: {{
      edremit: 'Llanura del golfo norte (34 m). Estrés estival moderado; 60% de los inviernos superan el umbral de 3.0°C para Xylella subsp. pauca.',
      ayvalik: 'Anomalía costera marítima (7 m). Calor extremo casi nulo y mayor potencial estricto >30°C para B. oleae, con 20 de 20 inviernos suaves.',
      kemalpasa: 'Cuenca de investigación de Esmirna/Bornova (211 m). Clara supresión estival (−1.97 gen) e inviernos fríos intermitentes (35% ≥3°C).',
      aydin: 'Corredor de mayor calentamiento (+0.74°C/dec), adelanto primaveral más acusado (−3.9 d/dec) y máximo estrés estival >35°C.',
      milas: 'Corredor meridional Memecik (57 m). Máxima acumulación térmica bruta, fuerte supresión estival (−2.76 gen) y 20/20 inviernos suaves.'
    }},
    pH2: 'La Paradoja Térmica Costera',
    pLead: 'Los valles interiores más cálidos acumulan más calor bruto, pero las tardes sostenidas por encima de 30–35°C suprimen el desarrollo de Bactrocera oleae e invierten la clasificación entre costa e interior.',
    duelLeftPlace: 'Ayvalık Costero (7 m)',
    duelLeftUnit: 'horas al año sobre 35°C',
    duelLeftRes: '7.93 generaciones estrictas / año (máximo)',
    duelRightPlace: 'Valle Interior de Aydın (75 m)',
    duelRightUnit: 'horas al año sobre 35°C',
    duelRightRes: '6.70 generaciones estrictas / año (−2.73)',
    stageTabs: [
      ['annual_dd_horiz', 'Grados-Día (2006–2025)'],
      ['daily_2025', 'Curva Diaria 2025'],
      ['inversion', 'Inversión de Rango'],
      ['summer_hours_gt35', 'Horas >35°C']
    ],
    olsBtn: 'Tendencias OLS',
    resetSeries: 'Mostrar todos',
    wedgeLbl: 'Supresión Aydın −1.226 DD (−3.2 gen)',
    crovettiNote: 'Crovetti (1982) / Gutierrez–Ponti: Tb = 8.99°C, Tu = 30.0°C, K = 379.02 DD. Solo potencial climático.',
    months: ['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic'],
    invExplain: 'Alterna entre el corte horizontal y el corte estricto >30°C para observar cómo Ayvalık supera a Aydın y Milas.',
    invBtns: ['Corte Horizontal', 'Corte Estricto >30°C'],
    invCols: ['Corredor', 'Generaciones / Año'],
    wH2: 'Veinte Inviernos Sin Curación Fría',
    wLead: 'La curación fría — eliminación natural de Xylella fastidiosa durante noches invernales bajo umbral — se evalúa mediante WorldClim bio06. Haz clic en cualquier invierno para fijar su telemetría.',
    efsaRef: 'Indicador climático EFSA PLH / Godefroid et al. (2019) — no es un registro de presencia',
    vMid: 'Umbral 3.0°C EFSA subsp. pauca',
    hmDec1: 'Década I (2006–2015)',
    hmDec2: 'Década II (2016–2025)',
    decLabel: 'Media D1 → D2',
    hmSw: ['< 1.5°C', '1.5–2.9°C (< pauca)', '3.0–4.9°C (≥ pauca)', '5.0–6.9°C', '≥ 7.0°C'],
    hmFoot: 'Ayvalık y Milas se mantuvieron sobre 3.0°C en 20 de 20 inviernos.',
    hmExceeds: 'Supera subsp. pauca (~3°C)',
    hmBelow: 'Bajo el límite subsp. pauca',
    frostLbl: 'Helada ≤0°C',
    lH2: 'Literatura de Valorización Circular',
    lLead: 'Veintiún estudios revisados por pares con DOI verificado de OpenAlex muestran una brecha clara: la extracción fenólica del alpechín (OMWW) está consolidada, pero los ensayos directos contra Xylella fastidiosa y Bactrocera oleae siguen siendo escasos.',
    lFilters: [
      ['all', `Todos (${{N_TOTAL}})`],
      ['omww_phenolic_recovery', `Recuperación OMWW (${{TRACK_COUNTS.omww_phenolic_recovery}})`],
      ['omww_xylella_biocontrol', `Xylella (${{TRACK_COUNTS.omww_xylella_biocontrol}})`],
      ['omww_bactrocera_biocontrol', `Bactrocera (${{TRACK_COUNTS.omww_bactrocera_biocontrol}})`],
      ['oa_only', `Acceso Abierto (${{N_OA}})`]
    ],
    frontierLbl: 'Frontera de bioprotección (2020–2025)',
    yAxisLit: 'Citas (log₁₀)',
    tracks: {{ omww_phenolic_recovery: 'Recuperación Fenólica OMWW', omww_xylella_biocontrol: 'Biocontrol Xylella', omww_bactrocera_biocontrol: 'Bactrocera IPM' }},
    folioStats: ['Año', 'Citas OpenAlex', 'Acceso'],
    oaYes: 'Acceso Abierto', oaNo: 'Suscripción',
    folioProto: 'Las métricas experimentales de laboratorio permanecen sin rellenar (PENDING_FULLTEXT_EXTRACTION) en el CSV hasta su doble verificación a texto completo con laboratorios socios.',
    openDoi: 'Abrir DOI original',
    toggleIdxOpen: `Ocultar el índice completo (${{N_TOTAL}} estudios)`,
    toggleIdxClosed: `Explorar el índice bibliográfico completo (${{N_TOTAL}} estudios)`,
    zeroFab: 'Cero datos inventados — 19 de 21 estudios son de Acceso Abierto.',
    searchPh: 'Filtrar por autor, revista, año o DOI…',
    noMatch: 'Ningún estudio coincide con el filtro.',
    clearFilter: 'Limpiar filtro',
    sortBtns: [['cit', 'Citas'], ['yr', 'Año'], ['track', 'Tema']],
    gH2: 'Láminas de Archivo y Monografía A4',
    gLead: 'Cada figura se genera directamente desde conjuntos verificados con SHA-256 en SVG vectorial, PNG 2× y una nota conceptual A4 de dos páginas.',
    monoTitle: 'Nota Conceptual A4 (2 Páginas)',
    monoDesc: 'Diseñada para revisión universitaria: mapa conforme, tabla climatológica booktabs, gráficos vectoriales limpios, limitaciones metodológicas y referencias en dos columnas.',
    monoSpecs: [['Formato', '2 Páginas · A4'], ['Clima', '876.600 h ERA5-Land'], ['Literatura', '21 DOIs verificados'], ['Licencias', 'MIT y CC-BY 4.0']],
    monoBtn: 'Abrir PDF A4 (2 Páginas)',
    plates: [
      ['Lámina I — Mapa Conforme del Egeo y Registro Térmico', 'fig0_aegean_corridor_map'],
      ['Lámina II — Tendencias de Grados-Día y Paradoja Térmica', 'fig1_aegean_warming_and_dd_trends'],
      ['Lámina III — Matriz Invernal bio06 para Xylella fastidiosa', 'fig2_xylella_bio06_winter_matrix'],
      ['Lámina IV — Fenología Diaria 2025 sobre Envolvente de 20 Años', 'fig3_2025_seasonal_phenology'],
      ['Lámina V — Panorama de Citas OMWW y Brecha de Bioprotección', 'fig4_omww_literature_landscape']
    ],
    closeBtn: 'Cerrar',
    c1H: 'Independencia y Limitaciones',
    c1P1: 'Iniciativa independiente sin vínculos comerciales. ERA5-Land (~9 km) ofrece líneas base climáticas, nunca avisos de tratamiento ni muestreos de presencia de Xylella.',
    c1P2: 'La calibración con trampas, los ensayos de laboratorio y las solicitudes institucionales quedan bajo investigadores principales (PI) acreditados.',
    c2H: 'Descargas de Datos Abiertos',
    c2Links: [
      ['Nota Conceptual (PDF A4, 2 páginas)', 'Aegean_Olive_Open_Science_Concept_Note.pdf'],
      ['Resumen Climatológico (CSV)', 'assets/data/aegean_corridor_climatology_summary.csv'],
      ['Fenología Anual 2006–2025 (CSV)', 'assets/data/aegean_bactrocera_xylella_annual_2006_2025.csv'],
      ['Corpus PRISMA 21-DOI (CSV)', 'assets/data/omww_meta_seed_verified.csv']
    ],
    c3H: 'Citar Este Atlas',
    copyBtn: 'Copiar BibTeX', copiedBtn: 'Copiado al portapapeles',
    legalL: 'Atlas Climático del Olivo Egeo — Ciencia Abierta Sin Fines Comerciales'
  }}
}};

let currentLang = 'en';
let selectedCid = 'ayvalik';
let activeYear = 2025;
let playingTimeline = false;
let playTimer = null;

let stageMode = 'annual_dd_horiz';
let showOls = false;
let inversionStrict = true;
let hiddenSeries = new Set();

let pinnedCell = null;
let litFilter = 'all';
let selectedPaperId = PAPERS[0].record_id;
let bibOpen = false;
let bibSort = 'cit';
let activePlateIdx = 0;
let lastFocusBeforeLightbox = null;
let pointerHero = {{ x: -999, y: -999, active: false }};

function t() {{ return I18N[currentLang] || I18N.en; }}
function fmtNum(v, dec = 0) {{
  return new Intl.NumberFormat(t().locale, {{ minimumFractionDigits: dec, maximumFractionDigits: dec }}).format(v);
}}
function computeOls(xs, ys) {{
  const n = xs.length;
  const mx = xs.reduce((a, b) => a + b, 0) / n;
  const my = ys.reduce((a, b) => a + b, 0) / n;
  let num = 0, den = 0;
  for (let i = 0; i < n; i++) {{ num += (xs[i] - mx) * (ys[i] - my); den += (xs[i] - mx) ** 2; }}
  const slope = den ? num / den : 0;
  const intercept = my - slope * mx;
  return {{ slope, intercept, yAt: x => slope * x + intercept }};
}}
function niceScale(minVal, maxVal, targetTicks = 5, forceZero = false) {{
  const lo = forceZero ? 0 : minVal;
  const range = Math.max(maxVal - lo, 1e-6);
  const roughStep = range / Math.max(targetTicks - 1, 1);
  const mag = Math.pow(10, Math.floor(Math.log10(roughStep)));
  const norm = roughStep / mag;
  const step = (norm <= 1.2 ? 1 : norm <= 2.2 ? 2 : norm <= 3.0 ? 2.5 : norm <= 5.5 ? 5 : 10) * mag;
  const niceMin = forceZero ? 0 : Math.floor(lo / step) * step;
  const niceMax = Math.ceil(maxVal / step) * step;
  const ticks = [];
  for (let v = niceMin; v <= niceMax + step * 1e-6; v += step) ticks.push(Number(v.toFixed(6)));
  return {{ min: niceMin, max: niceMax, ticks }};
}}

/* ════════ ACT I: LIVING AEGEAN THERMAL FIELD CANVAS + HYDROGRAPHIC SCALE ════════ */
let fieldPhase = 0;
let fieldVisible = true;
const reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
let coastCache = null;
let coastCacheKey = '';

function getHeroProjection(W, H) {{
  const cosLat = Math.cos(38.4 * Math.PI / 180);
  const isNarrow = window.innerWidth <= 1024;
  const latMin = 36.55, latMax = 40.35;
  const dLat = latMax - latMin;
  const spanH = isNarrow ? H * 0.86 : H * 0.94;
  const pxPerDegLat = spanH / dLat;
  const pxPerDegLon = pxPerDegLat * cosLat;
  const anchorX = isNarrow ? W * 0.45 : W * 0.68;
  const anchorY = isNarrow ? H * 0.50 : H * 0.49;
  const px = lon => anchorX + (lon - 27.25) * pxPerDegLon;
  const py = lat => anchorY - (lat - 38.45) * pxPerDegLat;
  return {{ px, py, pxPerDegLon, pxPerDegLat }};
}}

function getYearMapData(yr) {{
  return CORRIDORS.map(c => ({{ ...c, yrRow: ANNUAL.find(r => r.corridor_id === c.corridor_id && r.year === yr) }}));
}}

function ensureCoastCache(W, H, dpr, px, py) {{
  const key = `${{Math.round(W)}}x${{Math.round(H)}}@${{dpr}}`;
  if (coastCache && coastCacheKey === key) return coastCache;
  const off = document.createElement('canvas');
  off.width = Math.round(W * dpr);
  off.height = Math.round(H * dpr);
  const octx = off.getContext('2d');
  octx.setTransform(dpr, 0, 0, dpr, 0, 0);

  [[9, 'rgba(63, 102, 102, 0.10)'], [3.8, 'rgba(63, 102, 102, 0.22)']].forEach(([lw, st]) => {{
    octx.save();
    octx.strokeStyle = st;
    octx.lineWidth = lw;
    octx.lineJoin = 'round';
    POLYS.forEach(p => {{
      octx.beginPath();
      p.pts.forEach((pt, i) => i === 0 ? octx.moveTo(px(pt[0]), py(pt[1])) : octx.lineTo(px(pt[0]), py(pt[1])));
      octx.closePath();
      octx.stroke();
    }});
    octx.restore();
  }});

  POLYS.forEach(p => {{
    octx.beginPath();
    p.pts.forEach((pt, i) => i === 0 ? octx.moveTo(px(pt[0]), py(pt[1])) : octx.lineTo(px(pt[0]), py(pt[1])));
    octx.closePath();
    octx.fillStyle = p.iso === 'TUR' ? '#F5F0E5' : '#EAE3D4';
    octx.fill();
    octx.strokeStyle = p.iso === 'TUR' ? 'rgba(92, 81, 68, 0.62)' : 'rgba(130, 120, 104, 0.42)';
    octx.lineWidth = p.iso === 'TUR' ? 1.15 : 0.75;
    octx.stroke();
  }});

  coastCache = off;
  coastCacheKey = key;
  return off;
}}

function drawAegeanField() {{
  const canvas = document.getElementById('aegean-field-canvas');
  if (!canvas) return;
  const rect = canvas.getBoundingClientRect();
  if (!rect.width || !rect.height) return;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const W = rect.width, H = rect.height;
  if (canvas.width !== Math.round(W * dpr) || canvas.height !== Math.round(H * dpr)) {{
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
  }}
  const ctx = canvas.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  const seaGrad = ctx.createLinearGradient(0, 0, W, H);
  seaGrad.addColorStop(0, '#EEE8DB');
  seaGrad.addColorStop(0.45, '#DFEAE6');
  seaGrad.addColorStop(1, '#CADAD5');
  ctx.fillStyle = seaGrad;
  ctx.fillRect(0, 0, W, H);

  const proj = getHeroProjection(W, H);
  const {{ px, py }} = proj;
  const yearData = getYearMapData(activeYear);

  // Graticule hairlines across full viewport
  ctx.save();
  ctx.strokeStyle = 'rgba(56, 94, 94, 0.13)';
  ctx.lineWidth = 0.75;
  ctx.setLineDash([3, 5]);
  for (let lon = 22; lon <= 32; lon++) {{
    const x = px(lon);
    if (x < 0 || x > W) continue;
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke();
  }}
  for (let lat = 36; lat <= 41; lat++) {{
    const y = py(lat);
    if (y < 0 || y > H) continue;
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
  }}
  ctx.restore();

  // Blit cached Natural Earth 1:10m coastlines at 60fps
  ctx.drawImage(ensureCoastCache(W, H, dpr, px, py), 0, 0, W, H);

  // Real-data driven atmospheric thermal blooms around each corridor for activeYear
  yearData.forEach(item => {{
    const cx = px(item.grid_lon), cy = py(item.grid_lat);
    const temp = Number(item.yrRow.mean_temp_c);
    const normT = Math.max(0, Math.min(1, (temp - 15.2) / 5.2));
    const r = 88 + normT * 130 + (reduceMotion ? 0 : Math.sin(fieldPhase * 0.7 + item.grid_lat) * 5.5);
    const g = ctx.createRadialGradient(cx, cy, 4, cx, cy, r);
    const isHot = normT > 0.58;
    const rgb = isHot ? '182, 108, 56' : '85, 107, 47';
    g.addColorStop(0, `rgba(${{rgb}}, ${{(0.16 + normT * 0.13).toFixed(3)}})`);
    g.addColorStop(0.55, `rgba(${{rgb}}, ${{(0.06 + normT * 0.05).toFixed(3)}})`);
    g.addColorStop(1, `rgba(${{rgb}}, 0)`);
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.fill();
  }});

  // Subtle cursor-reactive atmospheric sheen over Aegean Sea
  if (pointerHero.active && window.innerWidth > 1024 && !reduceMotion) {{
    const gPtr = ctx.createRadialGradient(pointerHero.x, pointerHero.y, 2, pointerHero.x, pointerHero.y, 150);
    gPtr.addColorStop(0, 'rgba(255, 252, 244, 0.22)');
    gPtr.addColorStop(1, 'rgba(255, 252, 244, 0)');
    ctx.fillStyle = gPtr;
    ctx.beginPath(); ctx.arc(pointerHero.x, pointerHero.y, 150, 0, Math.PI * 2); ctx.fill();
  }}

  // Gently breathing isothermal contour rings radiating from active corridor
  const selItem = yearData.find(x => x.corridor_id === selectedCid) || yearData[1];
  const scx = px(selItem.grid_lon), scy = py(selItem.grid_lat);
  const ddScale = (Number(selItem.yrRow.annual_dd_horiz) - 2400) / 1700;
  ctx.save();
  for (let k = 1; k <= 4; k++) {{
    const rr = (24 + k * 28 + ddScale * 22) + (reduceMotion ? 0 : Math.sin(fieldPhase - k * 0.6) * 3.2);
    ctx.beginPath();
    ctx.arc(scx, scy, rr, 0, Math.PI * 2);
    ctx.strokeStyle = k === 1 ? 'rgba(47, 71, 35, 0.34)' : `rgba(85, 107, 47, ${{(0.22 - k * 0.04).toFixed(2)}})`;
    ctx.lineWidth = k === 1 ? 1.2 : 0.85;
    if (k % 2 === 0) ctx.setLineDash([4, 5]); else ctx.setLineDash([]);
    ctx.stroke();
  }}
  ctx.restore();

  // Flowing Mediterranean thermal breeze streamlines
  ctx.save();
  ctx.strokeStyle = 'rgba(56, 94, 94, 0.24)';
  ctx.lineWidth = 0.9;
  for (let s = 0; s < 14; s++) {{
    const baseLat = 36.9 + (s * 0.23);
    const baseLon = 24.4 + ((s * 0.73 + (reduceMotion ? 0 : fieldPhase * 0.08)) % 2.2);
    ctx.beginPath();
    for (let step = 0; step < 12; step++) {{
      const lo = baseLon + step * 0.065;
      const la = baseLat - Math.sin(lo * 1.4 + s) * 0.14 - step * 0.025;
      const x = px(lo), y = py(la);
      step === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
    }}
    ctx.stroke();
  }}
  ctx.restore();
}}

function renderHeroSvgNodes() {{
  const svg = document.getElementById('hero-nodes-svg');
  const layer = document.getElementById('hero-field-layer');
  if (!svg || !layer) return;
  const W = layer.clientWidth || 1440, H = layer.clientHeight || 860;
  const isNarrow = window.innerWidth <= 1024;
  svg.setAttribute('viewBox', `0 0 ${{W}} ${{H}}`);
  const {{ px, py, pxPerDegLon }} = getHeroProjection(W, H);
  const d = t();
  const yearData = getYearMapData(activeYear);

  let out = `<text x="${{px(25.35).toFixed(1)}}" y="${{py(38.18).toFixed(1)}}" font-family="Playfair Display" font-style="italic" font-size="${{isNarrow ? 12 : 16}}" letter-spacing="2.4" fill="rgba(56,94,94,0.58)" text-anchor="middle">${{d.seaLbl}}</text>`;
  if (!isNarrow) {{
    out += `<text x="${{px(29.05).toFixed(1)}}" y="${{py(38.95).toFixed(1)}}" font-family="Instrument Sans" font-size="10.5" font-weight="600" letter-spacing="3.2" fill="rgba(120,109,97,0.55)" text-anchor="middle">${{d.landLbl.toUpperCase()}}</text>`;
    // Subtle engraved latitude ticks at right edge + 100 km cartographic scale bar
    [37, 38, 39, 40].forEach(lat => {{
      const y = py(lat);
      if (y > 76 && y < H - 108) {{
        out += `<line x1="${{W - 18}}" y1="${{y.toFixed(1)}}" x2="${{W - 8}}" y2="${{y.toFixed(1)}}" stroke="rgba(56,94,94,0.45)" stroke-width="0.9"/>`;
        out += `<text x="${{W - 24}}" y="${{(y + 3).toFixed(1)}}" font-family="IBM Plex Mono" font-size="9.5" text-anchor="end" fill="rgba(89,79,70,0.65)">${{lat}}°N</text>`;
      }}
    }});
    const sbW = 1.14625 * pxPerDegLon; // exact 100 km at 38.4°N
    const sbx = W - 76 - sbW, sby = H - 104;
    out += `<line x1="${{sbx.toFixed(1)}}" y1="${{sby}}" x2="${{(sbx + sbW).toFixed(1)}}" y2="${{sby}}" stroke="rgba(36,29,26,0.55)" stroke-width="1.4"/>`;
    out += `<line x1="${{sbx.toFixed(1)}}" y1="${{sby - 4}}" x2="${{sbx.toFixed(1)}}" y2="${{sby + 2}}" stroke="rgba(36,29,26,0.55)" stroke-width="1.1"/>`;
    out += `<line x1="${{(sbx + sbW).toFixed(1)}}" y1="${{sby - 4}}" x2="${{(sbx + sbW).toFixed(1)}}" y2="${{sby + 2}}" stroke="rgba(36,29,26,0.55)" stroke-width="1.1"/>`;
    out += `<text x="${{(sbx + sbW / 2).toFixed(1)}}" y="${{sby - 6}}" font-family="IBM Plex Mono" font-size="9.5" text-anchor="middle" fill="rgba(36,29,26,0.65)">100 km</text>`;
  }}

  const offs = {{ edremit: [14, -10, 'start'], ayvalik: [-14, -10, 'end'], kemalpasa: [14, -8, 'start'], aydin: [14, 4, 'start'], milas: [14, 6, 'start'] }};
  yearData.forEach(item => {{
    const cx = px(item.grid_lon), cy = py(item.grid_lat);
    const col = COLORS[item.corridor_id];
    const act = item.corridor_id === selectedCid;
    const mild = Number(item.yrRow.bio06_coldest_month_tmin_c) >= 3.0;
    const [dx, dy, anch] = offs[item.corridor_id];

    out += `<g class="field-node" tabindex="0" role="button" aria-label="${{SHORT[item.corridor_id]}} ${{activeYear}}" onclick="selectCorridor('${{item.corridor_id}}')" onkeydown="if(event.key==='Enter'||event.key===' '){{event.preventDefault();selectCorridor('${{item.corridor_id}}');}}">`;
    if (mild) {{
      out += `<circle cx="${{cx.toFixed(1)}}" cy="${{cy.toFixed(1)}}" r="${{act ? 18 : 13}}" fill="${{col}}" fill-opacity="${{act ? 0.18 : 0.10}}" stroke="${{col}}" stroke-width="1.15" stroke-dasharray="3,2.5"/>`;
    }}
    out += `<circle cx="${{cx.toFixed(1)}}" cy="${{cy.toFixed(1)}}" r="${{act ? 8.8 : 6.2}}" fill="${{col}}" stroke="#F8F5EE" stroke-width="2"/>`;
    out += `<text x="${{(cx + dx).toFixed(1)}}" y="${{(cy + dy).toFixed(1)}}" font-family="Instrument Sans" font-size="${{isNarrow ? (act ? 11.5 : 10.2) : (act ? 13 : 11.5)}}" font-weight="${{act ? 700 : 600}}" text-anchor="${{anch}}" fill="#241D1A" style="paint-order:stroke;stroke:#F3EEE4;stroke-width:3.8px;stroke-linejoin:round;">${{SHORT[item.corridor_id].split('–')[0]}}</text>`;
    const subTxt = isNarrow ? `${{Number(item.yrRow.mean_temp_c).toFixed(1)}}°C` : `${{Number(item.yrRow.mean_temp_c).toFixed(1)}}°C · bio06 ${{Number(item.yrRow.bio06_coldest_month_tmin_c).toFixed(1)}}°`;
    out += `<text x="${{(cx + dx).toFixed(1)}}" y="${{(cy + dy + (isNarrow ? 11 : 13)).toFixed(1)}}" font-family="IBM Plex Mono" font-size="${{isNarrow ? 9 : 10}}" font-weight="500" text-anchor="${{anch}}" fill="#594F46" style="paint-order:stroke;stroke:#F3EEE4;stroke-width:3.2px;stroke-linejoin:round;">${{subTxt}}</text>`;
    out += `</g>`;
  }});
  svg.innerHTML = out;
}}

function renderSpecimenDock(animateSwap = false) {{
  const d = t();
  document.getElementById('spec-switcher').innerHTML = CORRIDORS.map(c => `
    <button type="button" role="tab" aria-selected="${{c.corridor_id === selectedCid ? 'true' : 'false'}}" class="spec-tab ${{c.corridor_id === selectedCid ? 'active' : ''}}" onclick="selectCorridor('${{c.corridor_id}}')">
      <i style="background:${{c.corridor_id === selectedCid ? '#F8F5EE' : COLORS[c.corridor_id]}}"></i>${{SHORT[c.corridor_id].split('–')[0]}}
    </button>
  `).join('');

  const c = CORRIDORS.find(x => x.corridor_id === selectedCid) || CORRIDORS[1];
  const yrRow = ANNUAL.find(r => r.corridor_id === selectedCid && r.year === activeYear);
  const body = document.getElementById('specimen-body');
  const writeBody = () => {{
    body.innerHTML = `
      <div class="spec-row-top">
        <h2 class="spec-name">${{c.corridor_name}}</h2>
        <span class="spec-coords">${{c.grid_lat.toFixed(2)}}°N, ${{c.grid_lon.toFixed(2)}}°E · ${{c.grid_elev_m.toFixed(0)}} m</span>
      </div>
      <p class="spec-desc">${{d.notes[c.corridor_id]}}</p>
      <div class="spec-numbers">
        <div><span>${{d.specStats[0]}}</span><strong>${{c.mean_annual_temp_c.toFixed(2)}}°C</strong></div>
        <div><span>${{d.specStats[1]}}</span><strong style="color:${{c.mean_summer_hours_gt35 > 200 ? 'var(--terra)' : 'var(--cypress)'}}">${{c.mean_summer_hours_gt35.toFixed(1)}} h</strong></div>
        <div><span>${{d.specStats[2]}}</span><strong>${{c.mean_potential_gens_vert.toFixed(2)}}</strong></div>
        <div><span>${{d.specStats[3]}}</span><strong>${{c.pct_years_pauca_bio06_ge_3c.toFixed(0)}}%</strong></div>
      </div>
    `;
  }};
  if (animateSwap && !reduceMotion) {{
    body.classList.add('swapping');
    setTimeout(() => {{ writeBody(); body.classList.remove('swapping'); }}, 90);
  }} else {{
    writeBody();
  }}

  // Update timeline display, track fill & real thermal anomaly vs 20-yr mean
  const anom = Number(yrRow.mean_temp_c) - Number(c.mean_annual_temp_c);
  const anomStr = `${{anom >= 0 ? '+' : '−'}}${{Math.abs(anom).toFixed(2)}}°C`;
  const anomEl = document.getElementById('tl-anom-chip');
  anomEl.textContent = `${{anomStr}} ${{d.anomSuffix}}`;
  anomEl.className = `tl-anom ${{anom >= 0 ? 'warm' : 'cool'}}`;

  const pct = ((activeYear - 2006) / 19) * 100;
  const rng = document.getElementById('tl-range');
  rng.value = activeYear;
  rng.style.setProperty('--tl-pct', `${{pct.toFixed(1)}}%`);
  document.getElementById('tl-year-display').textContent = activeYear;
  document.getElementById('tl-live-readout').textContent =
    `${{SHORT[c.corridor_id]}} (${{activeYear}}) · ${{Number(yrRow.mean_temp_c).toFixed(1)}}°C · ${{fmtNum(Number(yrRow.annual_dd_horiz), 0)}} DD · bio06 ${{Number(yrRow.bio06_coldest_month_tmin_c).toFixed(1)}}°C`;
}}

function setActiveYear(yr) {{
  activeYear = Math.max(2006, Math.min(2025, Number(yr)));
  renderSpecimenDock(false);
  renderHeroSvgNodes();
  drawAegeanField();
}}
function jumpYear(yr) {{
  if (playingTimeline) toggleTimelinePlay();
  setActiveYear(yr);
}}
function toggleTimelinePlay() {{
  playingTimeline = !playingTimeline;
  const icon = document.getElementById('tl-play-icon');
  if (playingTimeline) {{
    icon.innerHTML = '<rect x="2" y="1.5" width="3" height="9"/><rect x="7" y="1.5" width="3" height="9"/>';
    if (activeYear >= 2025) activeYear = 2005;
    playTimer = setInterval(() => {{
      const nxt = activeYear >= 2025 ? 2006 : activeYear + 1;
      setActiveYear(nxt);
    }}, 650);
  }} else {{
    icon.innerHTML = '<polygon points="2,1 11,6 2,11"/>';
    clearInterval(playTimer);
  }}
}}
function animateFieldLoop() {{
  if (fieldVisible && !reduceMotion) {{
    fieldPhase += 0.024;
    drawAegeanField();
  }}
  requestAnimationFrame(animateFieldLoop);
}}

/* ════════ ACT II: FRAMELESS INTERACTIVE PARADOX STAGE + TRUE FLIP INVERSION ════════ */
let stageCtx = null;

function renderDuel() {{
  const d = t();
  document.getElementById('t-duel').innerHTML = `
    <button type="button" class="duel-side ${{selectedCid === 'ayvalik' ? 'active-side' : ''}}" onclick="selectCorridor('ayvalik')">
      <div class="duel-place">${{d.duelLeftPlace}}</div>
      <div class="duel-big cool">0.6</div>
      <div class="duel-unit">${{d.duelLeftUnit}}</div>
      <div class="duel-result">${{d.duelLeftRes}}</div>
    </button>
    <div class="duel-divider" aria-hidden="true">vs.</div>
    <button type="button" class="duel-side ${{selectedCid === 'aydin' ? 'active-side' : ''}}" onclick="selectCorridor('aydin')">
      <div class="duel-place">${{d.duelRightPlace}}</div>
      <div class="duel-big hot">464.2</div>
      <div class="duel-unit">${{d.duelRightUnit}}</div>
      <div class="duel-result">${{d.duelRightRes}}</div>
    </button>
  `;
}}

function renderStageTabs() {{
  const d = t();
  document.getElementById('stage-tabs').innerHTML = d.stageTabs.map(([k, lbl]) =>
    `<button type="button" role="tab" aria-selected="${{k === stageMode ? 'true' : 'false'}}" class="seg-btn ${{k === stageMode ? 'active' : ''}}" onclick="setStageMode('${{k}}')">${{lbl}}</button>`
  ).join('');
  const olsBtn = document.getElementById('ols-btn');
  const canOls = stageMode === 'annual_dd_horiz' || stageMode === 'summer_hours_gt35';
  olsBtn.disabled = !canOls;
  olsBtn.classList.toggle('active', showOls && canOls);
  olsBtn.setAttribute('aria-pressed', (showOls && canOls) ? 'true' : 'false');
}}
function setStageMode(m) {{ stageMode = m; renderStageTabs(); renderFramelessStage(); }}
function toggleOls() {{ showOls = !showOls; renderStageTabs(); renderFramelessStage(); }}

function renderFramelessStage() {{
  const d = t();
  const host = document.getElementById('frameless-stage');
  if (stageMode === 'inversion') {{
    renderInversionStage(host, d, false);
    renderStagePills();
    return;
  }}

  const W = 1140, H = 374, ml = 68, mr = 122, mt = 20, mb = 38;
  const pw = W - ml - mr, ph = H - mt - mb;

  if (stageMode === 'daily_2025') {{
    const sx = doy => ml + (doy - 1) / 364 * pw;
    const sy = v => mt + ph - (v / 4200) * ph;
    stageCtx = {{ mode: 'daily', ml, mr, mt, pw, ph, sx, sy }};

    let svg = `<svg id="stage-svg" viewBox="0 0 ${{W}} ${{H}}">`;
    svg += `<rect x="${{sx(166).toFixed(1)}}" y="${{mt}}" width="${{(sx(258) - sx(166)).toFixed(1)}}" height="${{ph}}" fill="rgba(182,138,53,0.11)"/>`;
    // Crovetti generation milestone hairlines (G2, G4, G6, G8, G10)
    [2, 4, 6, 8, 10].forEach(g => {{
      const gy = sy(g * 379.02);
      svg += `<line x1="${{ml}}" y1="${{gy.toFixed(1)}}" x2="${{W - mr}}" y2="${{gy.toFixed(1)}}" stroke="rgba(36,29,26,0.06)" stroke-dasharray="3,4"/>`;
      svg += `<text x="${{ml + 8}}" y="${{(gy - 4).toFixed(1)}}" font-family="IBM Plex Mono" font-size="9" fill="rgba(114,103,91,0.7)">G${{g}}</text>`;
    }});
    [0, 1000, 2000, 3000, 4000].forEach(v => {{
      const y = sy(v).toFixed(1);
      svg += `<line x1="${{ml}}" y1="${{y}}" x2="${{W - mr}}" y2="${{y}}" stroke="rgba(36,29,26,0.08)" stroke-width="1"/>`;
      svg += `<text x="${{ml - 12}}" y="${{(sy(v) + 4).toFixed(1)}}" font-family="IBM Plex Mono" font-size="11" text-anchor="end" fill="#594F46">${{fmtNum(v, 0)}}</text>`;
    }});
    const mStarts = [1,32,60,91,121,152,182,213,244,274,305,335];
    mStarts.forEach((doy, idx) => {{
      const nxt = idx + 1 < 12 ? mStarts[idx + 1] : 365;
      svg += `<text x="${{((sx(doy) + sx(nxt)) / 2).toFixed(1)}}" y="${{H - 12}}" font-family="Instrument Sans" font-size="11.5" text-anchor="middle" fill="#594F46">${{d.months[idx]}}</text>`;
    }});
    svg += `<line x1="${{ml}}" y1="${{mt + ph}}" x2="${{W - mr}}" y2="${{mt + ph}}" stroke="#241D1A" stroke-width="1"/>`;

    const doys = DAILY_ENV.doys;
    if (!hiddenSeries.has('aydin')) {{
      const ay = DAILY_ENV.corridors.aydin;
      const wIdx = doys.map((dy, i) => dy >= 166 ? i : -1).filter(i => i >= 0);
      const topW = wIdx.map(i => `${{sx(doys[i]).toFixed(1)}},${{sy(ay.h25[i]).toFixed(1)}}`).join(' ');
      const botW = wIdx.slice().reverse().map(i => `${{sx(doys[i]).toFixed(1)}},${{sy(ay.v25[i]).toFixed(1)}}`).join(' ');
      svg += `<polygon points="${{topW}} ${{botW}}" fill="rgba(182,138,53,0.16)"/>`;
      // Direct suppression callout below Aydın strict curve
      const callX = sx(275), callY = sy(1740);
      svg += `<text x="${{callX.toFixed(1)}}" y="${{callY.toFixed(1)}}" font-family="Instrument Sans" font-size="11" font-weight="600" fill="#825D1A" text-anchor="middle">${{d.wedgeLbl}}</text>`;
    }}

    if (!hiddenSeries.has(selectedCid)) {{
      const cd = DAILY_ENV.corridors[selectedCid];
      const topP = doys.map((dy, i) => `${{sx(dy).toFixed(1)}},${{sy(cd.p90[i]).toFixed(1)}}`).join(' ');
      const botP = doys.slice().reverse().map((dy, i) => `${{sx(dy).toFixed(1)}},${{sy(cd.p10[doys.length - 1 - i]).toFixed(1)}}`).join(' ');
      svg += `<polygon points="${{topP}} ${{botP}}" fill="${{COLORS[selectedCid]}}" fill-opacity="0.13"/>`;
    }}

    const ends = [];
    CORRIDORS.forEach(c => {{
      if (hiddenSeries.has(c.corridor_id)) return;
      const cd = DAILY_ENV.corridors[c.corridor_id];
      const col = COLORS[c.corridor_id];
      const isSel = c.corridor_id === selectedCid;
      const ptsH = doys.map((dy, i) => `${{sx(dy).toFixed(1)}},${{sy(cd.h25[i]).toFixed(1)}}`).join(' ');
      svg += `<polyline fill="none" stroke="${{col}}" stroke-width="${{isSel ? 2.6 : 1.5}}" stroke-opacity="${{isSel ? 1 : 0.6}}" points="${{ptsH}}"/>`;
      ends.push({{ y: sy(cd.h25[doys.length - 1]), col, txt: SHORT[c.corridor_id].split('–')[0], isSel }});
      if (isSel || c.corridor_id === 'aydin' || c.corridor_id === 'ayvalik') {{
        const ptsV = doys.map((dy, i) => `${{sx(dy).toFixed(1)}},${{sy(cd.v25[i]).toFixed(1)}}`).join(' ');
        svg += `<polyline fill="none" stroke="${{col}}" stroke-width="${{isSel ? 2.3 : 1.8}}" stroke-dasharray="6,4" points="${{ptsV}}"/>`;
        if (c.corridor_id === 'aydin' || c.corridor_id === 'ayvalik') {{
          ends.push({{ y: sy(cd.v25[doys.length - 1]), col, txt: SHORT[c.corridor_id] + ' >30°C', isSel }});
        }}
      }}
    }});
    ends.sort((a,b) => a.y - b.y);
    for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i-1].y < 16) ends[i].y = ends[i-1].y + 16;
    ends.forEach(l => svg += `<text x="${{W - mr + 12}}" y="${{(l.y + 4).toFixed(1)}}" font-family="Instrument Sans" font-size="${{l.isSel ? 12 : 11}}" font-weight="${{l.isSel ? 700 : 500}}" fill="${{l.col}}">${{l.txt}}</text>`);

    svg += `<line id="st-guide" x1="0" y1="${{mt}}" x2="0" y2="${{mt + ph}}" stroke="#241D1A" stroke-width="1" stroke-dasharray="3,3" opacity="0"/>`;
    svg += `<g id="st-dots"></g>`;
    svg += `<rect id="st-hit" x="${{ml}}" y="${{mt}}" width="${{pw}}" height="${{ph}}" fill="transparent" style="cursor:crosshair"/>`;
    svg += `</svg>`;
    host.innerHTML = svg;
    attachStagePointer();
    scrubStageDaily(doys.length - 1);
    renderStagePills();
    return;
  }}

  const metricKey = stageMode;
  const activeRows = ANNUAL.filter(r => !hiddenSeries.has(r.corridor_id));
  const vals = activeRows.map(r => Number(r[metricKey]));
  const scale = niceScale(Math.min(...vals), Math.max(...vals), 5, metricKey === 'summer_hours_gt35');
  const sx = yr => ml + (yr - 2006) / 19 * pw;
  const sy = v => mt + ph - (v - scale.min) / Math.max(scale.max - scale.min, 1e-6) * ph;
  stageCtx = {{ mode: 'annual', metricKey, ml, mr, mt, pw, ph, sx, sy }};

  let svg = `<svg id="stage-svg" viewBox="0 0 ${{W}} ${{H}}">`;
  scale.ticks.forEach(v => {{
    const y = sy(v).toFixed(1);
    svg += `<line x1="${{ml}}" y1="${{y}}" x2="${{W - mr}}" y2="${{y}}" stroke="rgba(36,29,26,0.08)" stroke-width="1"/>`;
    svg += `<text x="${{ml - 12}}" y="${{(sy(v) + 4).toFixed(1)}}" font-family="IBM Plex Mono" font-size="11" text-anchor="end" fill="#594F46">${{fmtNum(v, 0)}}</text>`;
  }});
  [2006, 2009, 2012, 2015, 2018, 2021, 2025].forEach(yr => {{
    const x = sx(yr).toFixed(1);
    svg += `<text x="${{x}}" y="${{H - 12}}" font-family="IBM Plex Mono" font-size="11" text-anchor="middle" fill="#594F46">${{yr}}</text>`;
  }});
  svg += `<line x1="${{ml}}" y1="${{mt + ph}}" x2="${{W - mr}}" y2="${{mt + ph}}" stroke="#241D1A" stroke-width="1"/>`;

  const ends = [];
  CORRIDORS.forEach(c => {{
    if (hiddenSeries.has(c.corridor_id)) return;
    const rows = ANNUAL.filter(r => r.corridor_id === c.corridor_id).sort((a,b) => a.year - b.year);
    const col = COLORS[c.corridor_id];
    const isSel = c.corridor_id === selectedCid;
    const pts = rows.map(r => `${{sx(r.year).toFixed(1)}},${{sy(Number(r[metricKey])).toFixed(1)}}`).join(' ');
    svg += `<polyline fill="none" stroke="${{col}}" stroke-width="${{showOls ? (isSel ? 1.7 : 1.2) : (isSel ? 2.8 : 1.75)}}" stroke-opacity="${{showOls ? 0.45 : (isSel ? 1 : 0.72)}}" points="${{pts}}"/>`;
    let endV = Number(rows[rows.length - 1][metricKey]);
    if (showOls) {{
      const ols = computeOls(rows.map(r => r.year), rows.map(r => Number(r[metricKey])));
      svg += `<line x1="${{sx(2006).toFixed(1)}}" y1="${{sy(ols.yAt(2006)).toFixed(1)}}" x2="${{sx(2025).toFixed(1)}}" y2="${{sy(ols.yAt(2025)).toFixed(1)}}" stroke="${{col}}" stroke-width="${{isSel ? 2.6 : 2.0}}" stroke-dasharray="6,4"/>`;
      endV = ols.yAt(2025);
    }}
    svg += `<circle cx="${{sx(2025).toFixed(1)}}" cy="${{sy(endV).toFixed(1)}}" r="${{isSel ? 4.2 : 3.2}}" fill="${{col}}" stroke="#F3EEE4" stroke-width="1.5"/>`;
    ends.push({{ y: sy(endV), col, txt: SHORT[c.corridor_id].split('–')[0], isSel }});
  }});
  ends.sort((a,b) => a.y - b.y);
  for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i-1].y < 17) ends[i].y = ends[i-1].y + 17;
  ends.forEach(l => svg += `<text x="${{W - mr + 12}}" y="${{(l.y + 4).toFixed(1)}}" font-family="Instrument Sans" font-size="${{l.isSel ? 12.5 : 11.2}}" font-weight="${{l.isSel ? 700 : 500}}" fill="${{l.col}}">${{l.txt}}</text>`);

  svg += `<line id="st-guide" x1="0" y1="${{mt}}" x2="0" y2="${{mt + ph}}" stroke="#241D1A" stroke-width="1" stroke-dasharray="3,3" opacity="0"/>`;
  svg += `<g id="st-dots"></g>`;
  svg += `<rect id="st-hit" x="${{ml}}" y="${{mt}}" width="${{pw}}" height="${{ph}}" fill="transparent" style="cursor:crosshair"/>`;
  svg += `</svg>`;
  host.innerHTML = svg;
  attachStagePointer();
  scrubStageAnnual(2025);
  renderStagePills();
}}

/* True FLIP Row-Reordering Animation for Horizontal <-> Strict Ranking Inversion */
function renderInversionStage(host, d, animateFlip = false) {{
  const minG = 5.5, maxG = 10.2;
  const pct = g => ((g - minG) / (maxG - minG) * 100);
  const ticks = [6, 7, 8, 9, 10];
  const sorted = [...CORRIDORS].sort((a, b) =>
    inversionStrict ? b.mean_potential_gens_vert - a.mean_potential_gens_vert : b.mean_potential_gens_horiz - a.mean_potential_gens_horiz
  );

  // Measure previous Y positions before DOM reorder if FLIP requested
  const firstRects = new Map();
  if (animateFlip && !reduceMotion) {{
    host.querySelectorAll('.inv-row[data-cid]').forEach(el => {{
      firstRects.set(el.dataset.cid, el.getBoundingClientRect().top);
    }});
  }}

  const gridHtml = ticks.map(tk => `<div class="inv-grid" style="left:${{pct(tk).toFixed(2)}}%"></div>`).join('');
  host.innerHTML = `
    <div class="inversion-stage">
      <div class="inversion-bar">
        <p class="inversion-explain">${{d.invExplain}}</p>
        <div class="seg-group">
          <button type="button" class="seg-btn ${{!inversionStrict ? 'active' : ''}}" onclick="setInversionMode(false)">${{d.invBtns[0]}}</button>
          <button type="button" class="seg-btn ${{inversionStrict ? 'active' : ''}}" onclick="setInversionMode(true)">${{d.invBtns[1]}}</button>
        </div>
      </div>
      <div class="inv-axis">
        <span>${{d.invCols[0]}}</span>
        <div class="inv-scale">${{ticks.map(tk => `<span style="left:${{pct(tk).toFixed(2)}}%">${{tk}}.0</span>`).join('')}}</div>
        <span style="text-align:right;">${{d.invCols[1]}}</span>
      </div>
      <div class="inv-rows">
        ${{sorted.map((c, rank) => {{
          const col = COLORS[c.corridor_id];
          const val = inversionStrict ? c.mean_potential_gens_vert : c.mean_potential_gens_horiz;
          const pNow = pct(val);
          const pHoriz = pct(c.mean_potential_gens_horiz);
          const drop = (c.mean_potential_gens_horiz - c.mean_potential_gens_vert).toFixed(2);
          return `
            <div class="inv-row ${{rank === 0 ? 'leader' : ''}}" data-cid="${{c.corridor_id}}" onclick="selectCorridor('${{c.corridor_id}}')" style="cursor:pointer;">
              <div>
                <span class="inv-rank">#${{rank + 1}}</span><span class="inv-name">${{SHORT[c.corridor_id]}}</span>
                <span class="inv-sub">${{c.mean_summer_hours_gt35.toFixed(1)}} h/yr &gt;35°C</span>
              </div>
              <div class="inv-track">
                ${{gridHtml}}
                <div class="inv-bar-fill" style="width:${{pNow.toFixed(2)}}%;background:${{col}};opacity:${{rank === 0 ? 0.86 : 0.42}};"></div>
                <div class="inv-ghost-dot" style="left:${{pHoriz.toFixed(2)}}%;border-color:${{col}};opacity:${{inversionStrict ? 0.9 : 0}};"></div>
                <div class="inv-live-dot" style="left:${{pNow.toFixed(2)}}%;background:${{col}};"></div>
              </div>
              <div class="inv-val" style="color:${{rank === 0 ? 'var(--cypress)' : 'var(--ink)'}}">
                <strong>${{val.toFixed(2)}}</strong> <span style="color:var(--ink-muted);font-size:11.5px;">${{inversionStrict ? `(−${{drop}})` : ''}}</span>
              </div>
            </div>
          `;
        }}).join('')}}
      </div>
    </div>
  `;

  // Execute smooth WAAPI FLIP animation on each row
  if (firstRects.size > 0 && !reduceMotion) {{
    host.querySelectorAll('.inv-row[data-cid]').forEach(el => {{
      const prevTop = firstRects.get(el.dataset.cid);
      if (prevTop === undefined) return;
      const dy = prevTop - el.getBoundingClientRect().top;
      if (Math.abs(dy) > 1 && el.animate) {{
        el.animate(
          [{{ transform: `translateY(${{dy}}px)` }}, {{ transform: 'translateY(0)' }}],
          {{ duration: 480, easing: 'cubic-bezier(0.23, 1, 0.32, 1)' }}
        );
      }}
    }});
  }}

  const top = sorted[0];
  document.getElementById('stage-readout').textContent = `#1 ${{SHORT[top.corridor_id]}} (${{(inversionStrict ? top.mean_potential_gens_vert : top.mean_potential_gens_horiz).toFixed(2)}} gen/yr)`;
}}

function setInversionMode(strict) {{
  if (inversionStrict === strict) return;
  inversionStrict = strict;
  renderInversionStage(document.getElementById('frameless-stage'), t(), true);
}}

function attachStagePointer() {{
  const hit = document.getElementById('st-hit');
  const svg = document.getElementById('stage-svg');
  if (!hit || !svg || !stageCtx) return;
  const fn = e => {{
    const pt = svg.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY;
    const ctm = svg.getScreenCTM(); if (!ctm) return;
    const loc = pt.matrixTransform(ctm.inverse());
    const frac = Math.max(0, Math.min(1, (loc.x - stageCtx.ml) / stageCtx.pw));
    if (stageCtx.mode === 'annual') scrubStageAnnual(Math.round(2006 + frac * 19));
    else scrubStageDaily(Math.round(frac * (DAILY_ENV.doys.length - 1)));
  }};
  hit.addEventListener('pointermove', fn);
  hit.addEventListener('pointerdown', fn);
}}

function scrubStageAnnual(yr) {{
  if (!stageCtx || stageCtx.mode !== 'annual') return;
  const x = stageCtx.sx(yr).toFixed(1);
  const g = document.getElementById('st-guide');
  if (g) {{ g.setAttribute('x1', x); g.setAttribute('x2', x); g.setAttribute('opacity', '0.45'); }}
  let dots = '';
  const unit = stageCtx.metricKey === 'summer_hours_gt35' ? 'h' : 'DD';
  const parts = CORRIDORS.filter(c => !hiddenSeries.has(c.corridor_id)).map(c => {{
    const row = ANNUAL.find(r => r.corridor_id === c.corridor_id && r.year === yr);
    const val = Number(row[stageCtx.metricKey]);
    dots += `<circle cx="${{x}}" cy="${{stageCtx.sy(val).toFixed(1)}}" r="5" fill="${{COLORS[c.corridor_id]}}" stroke="#F3EEE4" stroke-width="1.8"/>`;
    return `${{SHORT[c.corridor_id].split('–')[0]}} ${{fmtNum(val, 0)}}`;
  }});
  const dg = document.getElementById('st-dots'); if (dg) dg.innerHTML = dots;
  document.getElementById('stage-readout').textContent = `${{yr}} — ${{parts.join(' / ')}} ${{unit}}`;
}}

function scrubStageDaily(idx) {{
  if (!stageCtx || stageCtx.mode !== 'daily') return;
  const doy = DAILY_ENV.doys[idx];
  const x = stageCtx.sx(doy).toFixed(1);
  const g = document.getElementById('st-guide');
  if (g) {{ g.setAttribute('x1', x); g.setAttribute('x2', x); g.setAttribute('opacity', '0.45'); }}
  const cd = DAILY_ENV.corridors[selectedCid];
  const hv = cd.h25[idx], vv = cd.v25[idx];
  const dt = new Date(Date.UTC(2025, 0, doy));
  const mLbl = `${{t().months[dt.getUTCMonth()]}} ${{dt.getUTCDate()}}`;
  const dg = document.getElementById('st-dots');
  if (dg) dg.innerHTML = `<circle cx="${{x}}" cy="${{stageCtx.sy(hv).toFixed(1)}}" r="5" fill="${{COLORS[selectedCid]}}" stroke="#F3EEE4" stroke-width="1.8"/><circle cx="${{x}}" cy="${{stageCtx.sy(vv).toFixed(1)}}" r="4.6" fill="${{COLORS[selectedCid]}}" stroke="#F3EEE4" stroke-width="1.8"/>`;
  document.getElementById('stage-readout').textContent = `${{SHORT[selectedCid]}} · 2025 ${{mLbl}} — ${{fmtNum(hv, 0)}} horiz / ${{fmtNum(vv, 0)}} strict DD`;
}}

function renderStagePills() {{
  const d = t();
  let html = CORRIDORS.map(c => {{
    const hid = hiddenSeries.has(c.corridor_id);
    const foc = c.corridor_id === selectedCid;
    return `<button type="button" class="c-pill ${{hid ? 'dim' : ''}} ${{foc ? 'focused' : ''}}" aria-pressed="${{!hid ? 'true' : 'false'}}" onclick="toggleSeries('${{c.corridor_id}}')">
      <i class="c-dot" style="background:${{COLORS[c.corridor_id]}}"></i>${{SHORT[c.corridor_id]}}
    </button>`;
  }}).join('');
  if (hiddenSeries.size > 0) {{
    html += `<button type="button" class="chip-toggle" onclick="resetSeries()">${{d.resetSeries}}</button>`;
  }}
  document.getElementById('stage-pills').innerHTML = html;
}}
function toggleSeries(cid) {{
  if (hiddenSeries.has(cid)) hiddenSeries.delete(cid);
  else if (hiddenSeries.size < CORRIDORS.length - 1) hiddenSeries.add(cid);
  renderFramelessStage();
}}
function resetSeries() {{ hiddenSeries.clear(); renderFramelessStage(); }}

/* ════════ ACT III: FULL-BLEED NOCTURNAL XYLELLA OBSERVATORY ════════ */
function hmColor(v) {{
  if (v >= 7.0) return ['#7B1F19', '#F2EDE2'];
  if (v >= 5.0) return ['#A84428', '#F2EDE2'];
  if (v >= 3.0) return ['#D6983C', '#14110E'];
  if (v >= 1.5) return ['#3C5E58', '#F2EDE2'];
  return ['#214258', '#F2EDE2'];
}}
function renderHeatmap() {{
  const d = t();
  document.getElementById('hm-decades').innerHTML =
    `<div></div><div class="hm-dec-bar">${{d.hmDec1}}</div><div></div><div class="hm-dec-bar d2">${{d.hmDec2}}</div><div></div>`;
  const y1 = Array.from({{length: 10}}, (_, i) => 2006 + i);
  const y2 = Array.from({{length: 10}}, (_, i) => 2016 + i);
  let html = `<div></div>`
    + y1.map(y => `<div class="hm-yr" data-yr="${{y}}">'${{String(y).slice(2)}}</div>`).join('')
    + `<div></div>`
    + y2.map(y => `<div class="hm-yr" data-yr="${{y}}">'${{String(y).slice(2)}}</div>`).join('')
    + `<div class="hm-yr" style="text-align:right;">≥3°C</div>`;

  CORRIDORS.forEach(c => {{
    html += `<div class="hm-label ${{c.corridor_id === selectedCid ? 'focused' : ''}}">${{SHORT[c.corridor_id]}}</div>`;
    const span = yrs => yrs.map(yr => {{
      const r = ANNUAL.find(x => x.corridor_id === c.corridor_id && x.year === yr);
      const v = Number(r.bio06_coldest_month_tmin_c);
      const [bg, fg] = hmColor(v);
      const pin = pinnedCell && pinnedCell.cid === c.corridor_id && pinnedCell.yr === yr;
      return `<button type="button" class="hm-cell ${{pin ? 'pinned' : ''}}" style="background:${{bg}};color:${{fg}}" onmouseenter="inspectWinter('${{c.corridor_id}}', ${{yr}})" onclick="togglePinWinter('${{c.corridor_id}}', ${{yr}})" aria-label="${{SHORT[c.corridor_id]}} ${{yr}} bio06 ${{v.toFixed(1)}}°C">${{v.toFixed(1)}}</button>`;
    }}).join('');
    html += span(y1) + `<div></div>` + span(y2);
    const hot = c.pct_years_pauca_bio06_ge_3c >= 99;
    html += `<div class="hm-pct ${{hot ? 'hot' : ''}}">${{c.pct_years_pauca_bio06_ge_3c.toFixed(0)}}%</div>`;
  }});
  document.getElementById('live-heatmap').innerHTML = html;

  // Decade I vs Decade II mean bio06 comparison strip
  document.getElementById('decade-summary-row').innerHTML = CORRIDORS.map(c => `
    <div class="dec-card">
      <span class="dec-card-name">${{SHORT[c.corridor_id].split('–')[0]}}</span>
      <span class="dec-card-vals">${{c.bio06_dec1_2006_2015_c.toFixed(2)}}° → <strong>${{c.bio06_dec2_2016_2025_c.toFixed(2)}}°C</strong></span>
      <span style="font-family:var(--ui);font-size:11px;color:var(--bone-soft);opacity:0.84;">${{d.decLabel}}</span>
    </div>
  `).join('');
}}
function updateVernier(v) {{
  const pct = Math.max(2, Math.min(98, (v / 10.0) * 100));
  document.getElementById('vernier-needle').style.left = `${{pct.toFixed(1)}}%`;
  const pill = document.getElementById('vernier-pill');
  pill.style.left = `${{Math.max(6, Math.min(94, pct)).toFixed(1)}}%`;
  pill.textContent = `${{v.toFixed(2)}}°C`;
}}
function resetWinterReadout() {{
  const c = CORRIDORS.find(x => x.corridor_id === selectedCid) || CORRIDORS[1];
  document.getElementById('hm-telemetry').textContent = `${{SHORT[c.corridor_id]}} — 20-yr bio06 ${{c.clim_bio06_c.toFixed(2)}}°C (${{c.pct_years_pauca_bio06_ge_3c.toFixed(0)}}% ≥ 3.0°C)`;
  updateVernier(c.clim_bio06_c);
}}
function inspectWinter(cid, yr) {{
  const d = t();
  const r = ANNUAL.find(x => x.corridor_id === cid && x.year === yr);
  const v = Number(r.bio06_coldest_month_tmin_c);
  document.getElementById('hm-telemetry').textContent =
    `${{SHORT[cid]}} (${{yr}}) — bio06 ${{v.toFixed(2)}}°C · ${{d.frostLbl}}: ${{r.winter_hours_le0}} h · ${{v >= 3.0 ? d.hmExceeds : d.hmBelow}}`;
  updateVernier(v);
  document.querySelectorAll('.hm-yr').forEach(el => el.classList.toggle('hi', Number(el.dataset.yr) === yr));
}}
function togglePinWinter(cid, yr) {{
  if (pinnedCell && pinnedCell.cid === cid && pinnedCell.yr === yr) {{
    pinnedCell = null; renderHeatmap(); resetWinterReadout();
  }} else {{
    pinnedCell = {{ cid, yr }}; renderHeatmap(); inspectWinter(cid, yr);
  }}
}}

/* ════════ ACT IV: INTERACTIVE 21-DOI PRISMA CITATION CONSTELLATION ════════ */
const TRACK_COL = {{
  omww_phenolic_recovery: '#4E672A',
  omww_xylella_biocontrol: '#9A3A2C',
  omww_bactrocera_biocontrol: '#B68A35'
}};
const LANDMARK_IDS = new Set(['OMWW-0001', 'OMWW-0003', 'OMWW-0016', 'OMWW-0017', 'OMWW-0021']);

function getFilteredPapers() {{
  return PAPERS.filter(p => {{
    const oa = String(p.is_open_access).toLowerCase() === 'true';
    if (litFilter === 'oa_only') return oa;
    if (litFilter !== 'all') return p.search_track === litFilter;
    return true;
  }});
}}

function renderConstellation() {{
  const d = t();
  document.getElementById('constellation-filters').innerHTML = d.lFilters.map(([k, lbl]) =>
    `<button type="button" class="chip-toggle ${{k === litFilter ? 'active' : ''}}" onclick="setLitFilter('${{k}}')">${{lbl}}</button>`
  ).join('');

  const W = 720, H = 368, ml = 54, mr = 22, mt = 26, mb = 40;
  const pw = W - ml - mr, ph = H - mt - mb;
  const sx = yr => ml + (yr - 2013.3) / (2025.3 - 2013.3) * pw;
  const yLo = Math.log10(10), yHi = Math.log10(500);
  const sy = cit => mt + ph - (Math.log10(Math.max(cit, 10)) - yLo) / (yHi - yLo) * ph;

  const sortedP = [...PAPERS].sort((a,b) => Number(a.publication_year) - Number(b.publication_year) || Number(b.cited_by_count) - Number(a.cited_by_count));
  const placed = [];
  sortedP.forEach(p => {{
    const cx0 = sx(Number(p.publication_year)), cy0 = sy(Number(p.cited_by_count));
    let cx = cx0;
    for (const step of [0, -1, 1, -2, 2, -3, 3]) {{
      const cand = cx0 + step * 11;
      if (placed.every(q => Math.hypot(cand - q.cx, cy0 - q.cy) >= 18)) {{ cx = cand; break; }}
    }}
    placed.push({{ p, cx, cy: cy0 }});
  }});

  const yAxisSvg = d.yAxisLit.replace('₁₀', '<tspan baseline-shift="sub" font-size="7.5">10</tspan>');
  let out = `<text x="${{ml}}" y="14" font-family="IBM Plex Mono" font-size="9.5" fill="#72675B">${{yAxisSvg}}</text>`;
  out += `<rect x="${{sx(2019.6).toFixed(1)}}" y="${{mt}}" width="${{(W - mr - sx(2019.6)).toFixed(1)}}" height="${{ph}}" fill="rgba(182,138,53,0.085)"/>`;
  out += `<text x="${{((sx(2019.6) + W - mr) / 2).toFixed(1)}}" y="${{mt + 16}}" font-family="Instrument Sans" font-size="10.5" font-weight="600" text-anchor="middle" fill="#8C6723">${{d.frontierLbl}}</text>`;

  [10, 20, 50, 100, 200, 500].forEach(tk => {{
    const y = sy(tk).toFixed(1);
    out += `<line x1="${{ml}}" y1="${{y}}" x2="${{W - mr}}" y2="${{y}}" stroke="rgba(36,29,26,0.08)"/>`;
    out += `<text x="${{ml - 10}}" y="${{(sy(tk) + 3.5).toFixed(1)}}" font-family="IBM Plex Mono" font-size="10.5" text-anchor="end" fill="#72675B">${{tk}}</text>`;
  }});
  for (let yr = 2014; yr <= 2025; yr += 2) {{
    out += `<text x="${{sx(yr).toFixed(1)}}" y="${{H - 12}}" font-family="IBM Plex Mono" font-size="10.5" text-anchor="middle" fill="#72675B">${{yr}}</text>`;
  }}
  out += `<line x1="${{ml}}" y1="${{mt + ph}}" x2="${{W - mr}}" y2="${{mt + ph}}" stroke="#241D1A" stroke-width="1"/>`;

  let nodesLayer = '', labelsLayer = '';
  placed.forEach(({{ p, cx, cy }}) => {{
    const oa = String(p.is_open_access).toLowerCase() === 'true';
    const match = litFilter === 'all' || (litFilter === 'oa_only' ? oa : p.search_track === litFilter);
    const isSel = p.record_id === selectedPaperId;
    const isLm = LANDMARK_IDS.has(p.record_id);
    const col = TRACK_COL[p.search_track];

    nodesLayer += `<g class="c-node" tabindex="0" role="button" aria-label="${{p.first_author}} (${{p.publication_year}})" style="opacity:${{match ? 1 : 0.16}}" onmouseenter="selectPaper('${{p.record_id}}')" onclick="selectPaper('${{p.record_id}}')" onkeydown="if(event.key==='Enter'||event.key===' '){{event.preventDefault();selectPaper('${{p.record_id}}');}}">`;
    if (isSel) {{
      nodesLayer += `<circle cx="${{cx.toFixed(1)}}" cy="${{cy.toFixed(1)}}" r="14" fill="${{col}}" fill-opacity="0.16" stroke="${{col}}" stroke-width="1.35"/>`;
    }}
    if (oa) {{
      nodesLayer += `<circle cx="${{cx.toFixed(1)}}" cy="${{cy.toFixed(1)}}" r="${{isSel ? 8.2 : 6.6}}" fill="${{col}}" stroke="#F3EEE4" stroke-width="1.8"/>`;
    }} else {{
      nodesLayer += `<circle cx="${{cx.toFixed(1)}}" cy="${{cy.toFixed(1)}}" r="${{isSel ? 8.2 : 6.6}}" fill="#F3EEE4" stroke="${{col}}" stroke-width="2.4"/>`;
    }}
    nodesLayer += `</g>`;

    if (match && (isSel || isLm)) {{
      const last = p.first_author.split(' ').slice(-1)[0];
      const anch = cx > W * 0.68 ? 'end' : 'start';
      const dx = anch === 'end' ? -13 : 13;
      const dy = p.record_id === 'OMWW-0003' ? -11 : (p.record_id === 'OMWW-0021' ? -11 : 4);
      labelsLayer += `<text x="${{(cx + dx).toFixed(1)}}" y="${{(cy + dy).toFixed(1)}}" font-family="Instrument Sans" font-size="${{isSel ? 11.5 : 9.8}}" font-weight="${{isSel ? 700 : 500}}" text-anchor="${{anch}}" fill="${{isSel ? '#241D1A' : '#594F46'}}" style="pointer-events:none;paint-order:stroke;stroke:#F3EEE4;stroke-width:3.4px;">${{last}} (${{p.publication_year}})</text>`;
    }}
  }});
  document.getElementById('constellation-svg').innerHTML = out + nodesLayer + labelsLayer;
  renderReadingFolio();
}}

function renderReadingFolio() {{
  const d = t();
  const pool = getFilteredPapers();
  let idx = pool.findIndex(x => x.record_id === selectedPaperId);
  if (idx < 0) {{ idx = 0; if (pool[0]) selectedPaperId = pool[0].record_id; }}
  const p = pool[idx] || PAPERS[0];
  const oa = String(p.is_open_access).toLowerCase() === 'true';
  const col = TRACK_COL[p.search_track];

  document.getElementById('reading-folio').innerHTML = `
    <div class="folio-pager-bar">
      <span class="folio-track-lbl" style="color:${{col}}">${{d.tracks[p.search_track]}}</span>
      <div class="folio-pager">
        <span>${{String(idx + 1).padStart(2, '0')}} / ${{String(pool.length).padStart(2, '0')}}</span>
        <button type="button" class="pager-btn" onclick="stepPaper(-1)" aria-label="Previous study">&lsaquo;</button>
        <button type="button" class="pager-btn" onclick="stepPaper(1)" aria-label="Next study">&rsaquo;</button>
      </div>
    </div>
    <h3 class="folio-title">${{p.title}}</h3>
    <p class="folio-authors">${{p.first_author}} — ${{p.journal}}</p>
    <div class="folio-stats">
      <div><span>${{d.folioStats[0]}}</span>${{p.publication_year}}</div>
      <div><span>${{d.folioStats[1]}}</span>${{fmtNum(Number(p.cited_by_count), 0)}}</div>
      <div><span>${{d.folioStats[2]}}</span>${{oa ? d.oaYes : d.oaNo}}</div>
    </div>
    <p class="folio-note">${{d.folioProto}}</p>
    <a class="btn-primary" href="https://doi.org/${{p.doi}}" target="_blank" rel="noopener">${{d.openDoi}}</a>
  `;
}}

function stepPaper(delta) {{
  const pool = getFilteredPapers();
  if (!pool.length) return;
  const idx = pool.findIndex(x => x.record_id === selectedPaperId);
  const nxt = pool[(idx + delta + pool.length) % pool.length];
  selectPaper(nxt.record_id);
}}
function selectPaper(rid) {{ selectedPaperId = rid; renderConstellation(); }}
function setLitFilter(k) {{
  litFilter = k;
  const pool = getFilteredPapers();
  if (pool.length && !pool.some(p => p.record_id === selectedPaperId)) selectedPaperId = pool[0].record_id;
  renderConstellation();
  renderBibIndex();
}}

function toggleBibIndex() {{
  bibOpen = !bibOpen;
  document.getElementById('bib-index-body').classList.toggle('open', bibOpen);
  const btn = document.getElementById('toggle-index-btn');
  btn.setAttribute('aria-expanded', bibOpen ? 'true' : 'false');
  btn.textContent = bibOpen ? t().toggleIdxOpen : t().toggleIdxClosed;
}}
function setBibSort(s) {{ bibSort = s; renderBibIndex(); }}
function clearBibSearch() {{
  document.getElementById('bib-search').value = '';
  litFilter = 'all';
  renderConstellation();
  renderBibIndex();
}}
function renderBibIndex() {{
  const d = t();
  document.getElementById('bib-sort-group').innerHTML = d.sortBtns.map(([k, lbl]) =>
    `<button type="button" class="seg-btn ${{k === bibSort ? 'active' : ''}}" onclick="setBibSort('${{k}}')">${{lbl}}</button>`
  ).join('');
  const q = (document.getElementById('bib-search').value || '').trim().toLowerCase();
  const rows = getFilteredPapers().filter(p => {{
    if (!q) return true;
    return [p.record_id, p.first_author, p.title, p.journal, p.doi, p.publication_year].join(' ').toLowerCase().includes(q);
  }});
  rows.sort((a,b) => bibSort === 'yr' ? Number(b.publication_year) - Number(a.publication_year) : bibSort === 'track' ? a.search_track.localeCompare(b.search_track) : Number(b.cited_by_count) - Number(a.cited_by_count));
  document.getElementById('bib-index-list').innerHTML = rows.length ? rows.map(p => `
    <div class="bib-row">
      <span class="bib-yr">${{p.publication_year}}</span>
      <div>
        <a class="bib-title" href="https://doi.org/${{p.doi}}" target="_blank" rel="noopener">${{p.title}}</a>
        <div class="bib-sub">${{p.first_author}} — <em>${{p.journal}}</em></div>
      </div>
      <span class="bib-track" style="color:${{TRACK_COL[p.search_track]}}">${{d.tracks[p.search_track]}}</span>
      <span class="bib-cit">${{fmtNum(Number(p.cited_by_count), 0)}}</span>
      <a class="bib-doi" href="https://doi.org/${{p.doi}}" target="_blank" rel="noopener">DOI</a>
    </div>
  `).join('') : `<div class="empty-state"><span>${{d.noMatch}}</span><button type="button" class="chip-toggle" onclick="clearBibSearch()">${{d.clearFilter}}</button></div>`;
}}
document.getElementById('bib-search').addEventListener('input', renderBibIndex);

/* ════════ ACT V: MUSEUM EXHIBITION & LIGHTBOX ════════ */
function renderExhibition() {{
  const d = t();
  const p0 = d.plates[0];
  document.getElementById('exhibition-lead').innerHTML = `
    <figure class="proof-frame" style="margin:0;">
      <button type="button" class="proof-mat plate-1" onclick="openPlate(0, this)" aria-label="${{p0[0]}}">
        <img src="assets/figures/${{p0[1]}}.png" alt="${{p0[0]}}" width="1160" height="536">
      </button>
      <figcaption class="proof-caption">
        <span class="proof-title">${{p0[0]}}</span>
        <span class="proof-links">
          <a href="assets/figures/${{p0[1]}}.svg" target="_blank" rel="noopener">SVG</a>
          <a href="assets/figures/${{p0[1]}}.png" download>PNG</a>
        </span>
      </figcaption>
    </figure>
    <div class="monograph-feature">
      <div>
        <h3>${{d.monoTitle}}</h3>
        <p>${{d.monoDesc}}</p>
      </div>
      <div class="mono-specs">
        ${{d.monoSpecs.map(([k, v]) => `<div><span>${{k}}</span><strong>${{v}}</strong></div>`).join('')}}
      </div>
      <a class="monograph-btn" href="Aegean_Olive_Open_Science_Concept_Note.pdf" target="_blank" rel="noopener">${{d.monoBtn}}</a>
    </div>
  `;

  document.getElementById('exhibition-rest').innerHTML = d.plates.slice(1).map((p, i) => `
    <figure class="proof-frame" style="margin:0;">
      <button type="button" class="proof-mat" onclick="openPlate(${{i + 1}}, this)" aria-label="${{p[0]}}">
        <img src="assets/figures/${{p[1]}}.png" alt="${{p[0]}}" width="1160" height="504" loading="lazy">
      </button>
      <figcaption class="proof-caption">
        <span class="proof-title">${{p[0]}}</span>
        <span class="proof-links">
          <a href="assets/figures/${{p[1]}}.svg" target="_blank" rel="noopener">SVG</a>
          <a href="assets/figures/${{p[1]}}.png" download>PNG</a>
        </span>
      </figcaption>
    </figure>
  `).join('');
}}

function openPlate(idx, triggerEl = null) {{
  lastFocusBeforeLightbox = triggerEl || document.activeElement;
  activePlateIdx = idx;
  updateLightbox(false);
  document.getElementById('lightbox').classList.add('open');
  document.body.style.overflow = 'hidden';
  document.getElementById('lb-close').focus();
}}
function updateLightbox(fade = true) {{
  const p = t().plates[activePlateIdx];
  const img = document.getElementById('lightbox-img');
  document.getElementById('lb-counter').textContent = `${{activePlateIdx + 1}} / 5`;
  document.getElementById('lb-title').textContent = p[0];
  document.getElementById('lb-svg').href = `assets/figures/${{p[1]}}.svg`;
  document.getElementById('lb-png').href = `assets/figures/${{p[1]}}.png`;
  if (fade && !reduceMotion) {{
    img.style.opacity = '0.35';
    setTimeout(() => {{ img.src = `assets/figures/${{p[1]}}.png`; img.alt = p[0]; img.style.opacity = '1'; }}, 90);
  }} else {{
    img.src = `assets/figures/${{p[1]}}.png`; img.alt = p[0]; img.style.opacity = '1';
  }}
}}
function stepPlate(delta) {{ activePlateIdx = (activePlateIdx + delta + 5) % 5; updateLightbox(true); }}
function closePlate() {{
  document.getElementById('lightbox').classList.remove('open');
  document.body.style.overflow = '';
  if (lastFocusBeforeLightbox && lastFocusBeforeLightbox.focus) lastFocusBeforeLightbox.focus();
}}
document.addEventListener('keydown', e => {{
  if (!document.getElementById('lightbox').classList.contains('open')) return;
  if (e.key === 'Escape') closePlate();
  if (e.key === 'ArrowRight') stepPlate(1);
  if (e.key === 'ArrowLeft') stepPlate(-1);
}});

/* ════════ GLOBAL CORRIDOR SYNC & LANGUAGE ENGINE ════════ */
function selectCorridor(cid) {{
  const changed = cid !== selectedCid;
  selectedCid = cid;
  renderSpecimenDock(changed);
  renderHeroSvgNodes();
  drawAegeanField();
  renderDuel();
  renderFramelessStage();
  renderHeatmap();
  if (!pinnedCell) resetWinterReadout();
}}

function setLang(l, updateUrl = true) {{
  if (!I18N[l]) l = 'en';
  currentLang = l;
  document.documentElement.lang = l;
  const d = t();
  document.title = d.docTitle;
  try {{ localStorage.setItem('aegean_atlas_lang', l); }} catch (e) {{}}
  if (updateUrl && history.replaceState) {{
    try {{ const u = new URL(window.location.href); u.searchParams.set('lang', l); history.replaceState(null, '', u.toString()); }} catch (e) {{}}
  }}

  document.querySelectorAll('.lang-switch button').forEach(b => {{
    const act = b.dataset.lang === l;
    b.classList.toggle('active', act);
    b.setAttribute('aria-pressed', act ? 'true' : 'false');
  }});

  document.getElementById('t-brand').textContent = d.brand;
  d.nav.forEach((txt, i) => {{
    document.getElementById('t-nav' + (i + 1)).textContent = txt;
    document.getElementById('t-mnav' + (i + 1)).textContent = txt;
  }});

  document.getElementById('t-hero').innerHTML = d.hero;
  document.getElementById('t-lead').textContent = d.lead;
  document.getElementById('t-cta-pdf').textContent = d.ctaPdf;
  document.getElementById('t-cta-explore').textContent = d.ctaExplore;

  document.getElementById('t-p-h2').textContent = d.pH2;
  document.getElementById('t-p-lead').textContent = d.pLead;
  renderDuel();
  document.getElementById('ols-btn').textContent = d.olsBtn;
  document.getElementById('t-crovetti-note').textContent = d.crovettiNote;

  document.getElementById('t-w-h2').textContent = d.wH2;
  document.getElementById('t-w-lead').textContent = d.wLead;
  document.getElementById('t-efsa-ref').textContent = d.efsaRef;
  document.getElementById('t-v-mid').textContent = d.vMid;
  const swCols = ['#214258', '#3C5E58', '#D6983C', '#A84428', '#7B1F19'];
  document.getElementById('t-hm-swatches').innerHTML = d.hmSw.map((lbl, i) => `<span class="hm-sw"><i style="background:${{swCols[i]}}"></i>${{lbl}}</span>`).join('');
  document.getElementById('t-hm-foot').textContent = d.hmFoot;

  document.getElementById('t-l-h2').textContent = d.lH2;
  document.getElementById('t-l-lead').textContent = d.lLead;
  document.getElementById('toggle-index-btn').textContent = bibOpen ? d.toggleIdxOpen : d.toggleIdxClosed;
  document.getElementById('t-zero-fab').textContent = d.zeroFab;
  document.getElementById('bib-search').placeholder = d.searchPh;

  document.getElementById('t-g-h2').textContent = d.gH2;
  document.getElementById('t-g-lead').textContent = d.gLead;
  document.getElementById('lb-close').textContent = d.closeBtn;

  document.getElementById('t-c1-h').textContent = d.c1H;
  document.getElementById('t-c1-p1').textContent = d.c1P1;
  document.getElementById('t-c1-p2').textContent = d.c1P2;
  document.getElementById('t-c2-h').textContent = d.c2H;
  document.getElementById('t-c2-links').innerHTML = d.c2Links.map(([lbl, href]) => `<li><a href="${{href}}" target="_blank" rel="noopener">${{lbl}}</a></li>`).join('');
  document.getElementById('t-c3-h').textContent = d.c3H;
  document.getElementById('copy-bib-btn').textContent = d.copyBtn;
  document.getElementById('t-legal-l').textContent = d.legalL;

  renderSpecimenDock(false);
  renderHeroSvgNodes();
  drawAegeanField();
  renderStageTabs();
  renderFramelessStage();
  renderHeatmap();
  if (pinnedCell) inspectWinter(pinnedCell.cid, pinnedCell.yr); else resetWinterReadout();
  renderConstellation();
  renderBibIndex();
  renderExhibition();
}}

function copyBibtex() {{
  const d = t();
  const txt = document.getElementById('bibtex-block').textContent;
  const done = () => {{
    const btn = document.getElementById('copy-bib-btn');
    btn.textContent = d.copiedBtn;
    setTimeout(() => btn.textContent = t().copyBtn, 1800);
  }};
  if (navigator.clipboard && navigator.clipboard.writeText) {{
    navigator.clipboard.writeText(txt).then(done).catch(() => fallbackCopy(txt, done));
  }} else fallbackCopy(txt, done);
}}
function fallbackCopy(txt, cb) {{
  const ta = document.createElement('textarea');
  ta.value = txt; ta.style.position = 'fixed'; ta.style.opacity = '0';
  document.body.appendChild(ta); ta.select();
  try {{ document.execCommand('copy'); cb(); }} catch (e) {{}}
  document.body.removeChild(ta);
}}

/* Events, cursor-reactive Aegean sheen & scrollspy */
window.addEventListener('scroll', () => {{
  document.getElementById('site-header').classList.toggle('scrolled', window.scrollY > 28);
}}, {{ passive: true }});
window.addEventListener('resize', () => {{ drawAegeanField(); renderHeroSvgNodes(); }});
document.getElementById('tl-range').addEventListener('input', e => {{
  if (playingTimeline) toggleTimelinePlay();
  setActiveYear(e.target.value);
}});
const heroLayer = document.getElementById('field');
heroLayer.addEventListener('pointermove', e => {{
  const r = heroLayer.getBoundingClientRect();
  pointerHero = {{ x: e.clientX - r.left, y: e.clientY - r.top, active: true }};
}}, {{ passive: true }});
heroLayer.addEventListener('pointerleave', () => {{ pointerHero.active = false; }});

function initObservers() {{
  if (!('IntersectionObserver' in window)) return;
  const heroEl = document.getElementById('field');
  new IntersectionObserver(es => {{ fieldVisible = es[0].isIntersecting; }}).observe(heroEl);

  const winterEl = document.getElementById('winter');
  new IntersectionObserver(es => {{
    document.body.classList.toggle('in-abyss', es[0].isIntersecting);
  }}, {{ rootMargin: '-48px 0px -86% 0px', threshold: 0 }}).observe(winterEl);

  ['field', 'paradox', 'winter', 'literature', 'plates'].forEach(id => {{
    const el = document.getElementById(id);
    if (!el) return;
    new IntersectionObserver(es => {{
      if (!es[0].isIntersecting) return;
      document.querySelectorAll('.header-nav a, .mobile-subnav a').forEach(a => {{
        const act = a.dataset.sec === id;
        a.classList.toggle('active', act);
        if (act) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
      }});
    }}, {{ rootMargin: '-28% 0px -58% 0px', threshold: 0 }}).observe(el);
  }});
}}

(function init() {{
  let initLang = 'en';
  try {{
    const p = new URLSearchParams(window.location.search).get('lang');
    const saved = localStorage.getItem('aegean_atlas_lang');
    if (p && I18N[p.toLowerCase()]) initLang = p.toLowerCase();
    else if (saved && I18N[saved]) initLang = saved;
  }} catch (e) {{}}
  setLang(initLang, false);
  initObservers();
  requestAnimationFrame(animateFieldLoop);
}})();
</script>
</body>
</html>
"""
    out = DOCS_DIR / "index.html"
    out.write_text(html_doc, encoding="utf-8")
    print(f"[OK] Built v5.5 polished Aegean Climate Atlas (EN/TR/IT/ES): {out} ({out.stat().st_size / 1024:.1f} KB)")
    return out


if __name__ == "__main__":
    build_portal()
