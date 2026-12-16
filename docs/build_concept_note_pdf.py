#!/usr/bin/env python3
"""
Build a Swiss-monograph, full-bleed Warm Archival Paper 2-page A4 Academic Concept Note PDF
(docs/Aegean_Olive_Open_Science_Concept_Note.pdf):
  - Expanded editorial margins (11.5mm 13.5mm 10.5mm 13.5mm), ragged-right 8.0pt/1.35 prose,
    true typographic minus signs (−), booktabs grouped-spanner table, and 2-column bibliography.
  - Embeds chromeless high-legibility vector SVGs (fig0_locator_inset.svg in Page 1 masthead,
    fig1_aegean_warming_and_dd_trends_embed.svg on Page 1, fig2_xylella_bio06_winter_matrix_embed.svg on Page 2).
  - Strictly 2 exact A4 pages with zero browser headers/footers.
"""

from __future__ import annotations

import html
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = ROOT / "docs"
M1_PROC = ROOT / "module1_biosecurity_phenology" / "data" / "processed"
M1_FIG = ROOT / "module1_biosecurity_phenology" / "figures"
M2_DATA = ROOT / "module2_omww_meta_dataset" / "data"
CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def esc(v: object) -> str:
    return html.escape(str(v), quote=True)


def fmt_minus(val: float, fmt: str = ".1f") -> str:
    s = format(val, fmt)
    return s.replace("-", "\u2212")


def font_css() -> str:
    return (
        "@font-face { font-family: 'Playfair Display'; src: url('assets/fonts/PlayfairDisplay.ttf') format('truetype'); font-weight: 400 700; font-style: normal; }\n"
        "@font-face { font-family: 'Playfair Display'; src: url('assets/fonts/PlayfairDisplay-Italic.ttf') format('truetype'); font-weight: 400 700; font-style: italic; }\n"
        "@font-face { font-family: 'Instrument Sans'; src: url('assets/fonts/InstrumentSans.ttf') format('truetype'); font-weight: 400 700; font-style: normal; }\n"
        "@font-face { font-family: 'IBM Plex Mono'; src: url('assets/fonts/IBMPlexMono-Regular.ttf') format('truetype'); font-weight: 400; font-style: normal; }\n"
        "@font-face { font-family: 'IBM Plex Mono'; src: url('assets/fonts/IBMPlexMono-Medium.ttf') format('truetype'); font-weight: 500 700; font-style: normal; }\n"
    )


def inline_svg(svg_path: Path, prefix: str) -> str:
    raw = svg_path.read_text(encoding="utf-8").strip()
    # Scope clipPath IDs so multiple inlined SVGs never collide
    raw = raw.replace('id="locClip"', f'id="{prefix}_locClip"').replace('url(#locClip)', f'url(#{prefix}_locClip)')
    raw = raw.replace('id="mapClip"', f'id="{prefix}_mapClip"').replace('url(#mapClip)', f'url(#{prefix}_mapClip)')
    raw = re.sub(r'width="\d+"\s+height="\d+"', 'style="width:100%;height:auto;display:block;"', raw, count=1)
    return raw


def build_html() -> str:
    summary = json.loads((M1_PROC / "aegean_corridor_climatology_summary.json").read_text(encoding="utf-8"))
    omww_meta = json.loads((M2_DATA / "omww_seed_provenance.json").read_text(encoding="utf-8"))

    loc_svg = inline_svg(M1_FIG / "fig0_locator_inset.svg", "p1loc")
    fig1_svg = inline_svg(M1_FIG / "fig1_aegean_warming_and_dd_trends_embed.svg", "p1fig1")
    fig2_svg = inline_svg(M1_FIG / "fig2_xylella_bio06_winter_matrix_embed.svg", "p2fig2")
    tracks = omww_meta["tracks"]

    table_rows = []
    for r in summary:
        cid = r["corridor_id"]
        hi_row = ' class="hi-row"' if cid == "ayvalik" else ""
        pct = float(r["pct_years_pauca_bio06_ge_3c"])
        pct_cls = ' class="mono accent-terra bold"' if pct >= 99 else ' class="mono"'
        h35 = float(r["mean_summer_hours_gt35"])
        h35_cls = ' class="mono accent-olive bold"' if h35 < 5 else (' class="mono accent-terra"' if h35 >= 200 else ' class="mono"')
        g1_str = fmt_minus(float(r["gen1_mar1_trend_days_per_decade"]), ".1f")
        table_rows.append(
            f"""
            <tr{hi_row}>
              <td class="left serif-name">{esc(r['corridor_name'])}</td>
              <td class="mono">{r['mean_annual_temp_c']:.2f}</td>
              <td class="mono">+{r['temp_trend_c_per_decade']:.2f}</td>
              <td class="mono">{r['mean_annual_dd_horiz']:,.0f}</td>
              <td class="mono">{r['mean_potential_gens_horiz']:.2f}</td>
              <td class="mono bold">{r['mean_potential_gens_vert']:.2f}</td>
              <td{h35_cls}>{h35:.1f}</td>
              <td class="mono">{g1_str} d</td>
              <td class="mono bold">{r['clim_bio06_c']:.2f}</td>
              <td{pct_cls}>{pct:.0f}%</td>
            </tr>
            """
        )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Aegean Olive Open Science — Research Concept Note</title>
<style>
  {font_css()}
  @page {{
    size: A4 portrait;
    margin: 0;
  }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    padding: 0;
    background: #F3EEE4;
    color: #2C2420;
    font-family: 'Instrument Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    font-size: 7.9pt;
    line-height: 1.35;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .page {{
    width: 210mm;
    height: 297mm;
    padding: 11mm 13.5mm 10mm 13.5mm;
    background: #F3EEE4;
    position: relative;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    page-break-after: always;
  }}
  .page:last-child {{
    page-break-after: auto;
  }}
  .top-rule {{
    border-top: 2.2px solid #556B2F;
    border-bottom: 0.7px solid #C7B99C;
    height: 5px;
    margin-bottom: 8px;
  }}

  /* Masthead with integrated top-right conformal Aegean locator inset */
  .masthead-grid {{
    display: grid;
    grid-template-columns: 1fr 56mm;
    gap: 10px;
    align-items: start;
    margin-bottom: 7px;
  }}
  .locator-frame {{
    background: #FAFAF7;
    border: 0.8px solid #C7B99C;
    border-radius: 2px;
    padding: 3px 3px 2px 3px;
  }}
  .locator-cap {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 5.7pt;
    color: #5E5544;
    text-align: center;
    padding-top: 2px;
    border-top: 0.5px solid #E5DEC9;
    margin-top: 2px;
    letter-spacing: 0.04em;
  }}

  .kicker {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 6.5pt;
    font-weight: 500;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #556B2F;
    margin-bottom: 3px;
  }}
  h1 {{
    font-family: 'Playfair Display', Georgia, serif;
    font-style: normal;
    font-weight: 500;
    font-size: 14.3pt;
    line-height: 1.16;
    letter-spacing: -0.015em;
    color: #2C2420;
    margin: 0 0 4px 0;
  }}
  h1 em {{
    font-style: italic;
    color: #2F4723;
  }}
  .subtitle {{
    font-size: 7.9pt;
    color: #5E5544;
    margin: 0 0 6px 0;
    line-height: 1.32;
  }}
  .meta-strip {{
    display: flex;
    justify-content: space-between;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 6.4pt;
    color: #5E5544;
    border-top: 0.7px solid #D5CCB9;
    border-bottom: 0.7px solid #D5CCB9;
    padding: 3.5px 0;
    margin-bottom: 6px;
  }}
  .kpi-row {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    border-bottom: 0.9px solid #C7B99C;
    padding-bottom: 4px;
  }}
  .kpi {{
    padding: 2px 7px 2px 7px;
    border-right: 0.6px solid #DFD7C8;
  }}
  .kpi:first-child {{ padding-left: 0; }}
  .kpi:last-child {{ border-right: 0; padding-right: 0; }}
  .kpi-val {{
    font-family: 'Playfair Display', Georgia, serif;
    font-size: 11.6pt;
    font-weight: 500;
    color: #2C2420;
    line-height: 1.1;
    font-variant-numeric: tabular-nums;
  }}
  .kpi-val.olive {{ color: #556B2F; }}
  .kpi-lbl {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 5.7pt;
    color: #6B6156;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-top: 2px;
  }}

  .tr-box {{
    background: #FAFAF7;
    border: 0.8px solid #DFD7C8;
    border-left: 3px solid #556B2F;
    border-radius: 2px;
    padding: 5.5px 9px;
    margin-bottom: 7px;
    font-size: 7.45pt;
    line-height: 1.34;
    color: #3A322C;
    text-align: left;
  }}
  .tr-box strong {{ color: #2F4723; }}

  h2 {{
    font-family: 'Playfair Display', Georgia, serif;
    font-style: italic;
    font-weight: 500;
    font-size: 10.6pt;
    color: #2C2420;
    margin: 7px 0 4px 0;
    padding-bottom: 2px;
    border-bottom: 0.8px solid #D5CCB9;
  }}
  h2 .sec-num {{
    font-family: 'IBM Plex Mono', monospace;
    font-style: normal;
    font-size: 7.3pt;
    color: #556B2F;
    margin-right: 5px;
    letter-spacing: 0.06em;
  }}
  h3 {{
    font-family: 'Playfair Display', Georgia, serif;
    font-weight: 600;
    font-size: 8.5pt;
    color: #2F4723;
    margin: 0 0 3px 0;
  }}
  p {{
    margin: 0 0 4.5px 0;
    text-align: left;
    color: #3A322C;
  }}
  .grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
    margin: 4px 0 6px 0;
  }}
  .card {{
    background: transparent;
    border: 0;
    border-top: 0.8px solid #C7B99C;
    padding: 5px 0 2px 0;
  }}
  ul {{
    margin: 2px 0 2px 0;
    padding-left: 12px;
  }}
  li {{
    margin-bottom: 2.2px;
    color: #3A322C;
    text-align: left;
  }}

  /* LaTeX Booktabs Table with Grouped Spanner Headers */
  table.booktabs {{
    width: 100%;
    border-collapse: collapse;
    font-size: 6.95pt;
    margin: 4px 0 7px 0;
    background: transparent;
    border-top: 1.4px solid #2C2420;
    border-bottom: 1.4px solid #2C2420;
  }}
  table.booktabs th {{
    background: transparent;
    color: #2C2420;
    font-weight: 600;
    padding: 3px 4px;
    text-align: right;
    font-size: 6.45pt;
    border: 0;
  }}
  table.booktabs tr.spanner-row th {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 6.0pt;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #556B2F;
    text-align: center;
    padding-top: 4px;
    padding-bottom: 2px;
  }}
  table.booktabs tr.spanner-row th.sp-grp {{
    border-bottom: 0.7px solid #B7AA94;
  }}
  table.booktabs tr.col-row th {{
    border-bottom: 0.9px solid #5E5544;
    padding-bottom: 4px;
  }}
  table.booktabs th.left, table.booktabs td.left {{ text-align: left; }}
  table.booktabs td {{
    padding: 3.3px 4px;
    border-bottom: 0.5px solid #E2DAC9;
    text-align: right;
    color: #2C2420;
  }}
  table.booktabs tbody tr:last-child td {{ border-bottom: 0; }}
  table.booktabs tr.hi-row td {{ background: #E9EFE0; }}

  .serif-name {{
    font-family: 'Playfair Display', Georgia, serif;
    font-weight: 600;
    font-size: 7.45pt;
  }}
  .mono {{
    font-family: 'IBM Plex Mono', monospace;
    font-variant-numeric: tabular-nums;
  }}
  .bold {{ font-weight: 600; }}
  .accent-olive {{ color: #2F4723; }}
  .accent-terra {{ color: #863422; }}

  .fig-box {{
    background: #FAFAF7;
    border: 0.8px solid #D5CCB9;
    border-radius: 2px;
    padding: 6px 7px 6px 7px;
    margin: 4px 0 5px 0;
  }}
  .fig-box svg {{
    width: 100%;
    height: auto;
    display: block;
  }}
  .fig-cap {{
    font-size: 7.15pt;
    color: #4E4539;
    margin-top: 5px;
    padding-top: 4px;
    border-top: 0.6px dashed #D5CCB9;
    line-height: 1.33;
    text-align: left;
  }}
  .fig-cap strong {{ color: #2C2420; }}

  .callout {{
    background: #FAFAF7;
    border: 0.8px solid #D5CCB9;
    border-left: 3px solid #B68A35;
    border-radius: 2px;
    padding: 6px 9px;
    font-size: 7.3pt;
    line-height: 1.34;
    color: #4A3E2A;
    margin: 4px 0 6px 0;
    text-align: left;
  }}

  /* 2-Column Nature-Style Bibliography */
  .ref-grid {{
    column-count: 2;
    column-gap: 16px;
    font-size: 6.95pt;
    color: #4A423C;
    line-height: 1.33;
    margin: 4px 0 0 0;
    padding: 0;
    list-style: none;
  }}
  .ref-grid li {{
    break-inside: avoid;
    margin-bottom: 4.5px;
    padding-left: 14px;
    text-indent: -14px;
  }}
  .ref-num {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 6.3pt;
    color: #556B2F;
    font-weight: 600;
    margin-right: 3px;
  }}
  .ref-grid code {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 6.3pt;
    color: #3F6666;
  }}

  .spacer {{ flex: 1; }}
  .footer-note {{
    padding-top: 5px;
    border-top: 0.8px solid #C7B99C;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 6.45pt;
    color: #6B6156;
    display: flex;
    justify-content: space-between;
  }}
</style>
</head>
<body>

<!-- ==================== PAGE 1 ==================== -->
<div class="page">
  <div class="top-rule"></div>

  <div class="masthead-grid">
    <div>
      <div class="kicker">Open Science Research Concept Note · Non-Commercial Collaboration</div>
      <h1>Eastern Mediterranean &amp; Aegean Olive Agroecosystems:<br>Climate <em>Biosecurity</em> &amp; Circular OMWW Valorization</h1>
      <div class="subtitle">Reproducible 20-Year Copernicus ERA5-Land Phenology Analysis (2006–2025) &amp; PRISMA 2020 Open Meta-Dataset</div>
      <div class="meta-strip">
        <span>FURKAN HULAKO · INDEPENDENT OPEN-SCIENCE INITIATOR</span>
        <span>MIT · CC-BY 4.0 · v2.0 · DEC 2026</span>
      </div>
      <div class="kpi-row">
        <div class="kpi"><div class="kpi-val olive">876,600</div><div class="kpi-lbl">ERA5-Land Hrs</div></div>
        <div class="kpi"><div class="kpi-val">5 Nodes</div><div class="kpi-lbl">37.3°–39.6°N</div></div>
        <div class="kpi"><div class="kpi-val">20 Years</div><div class="kpi-lbl">2006–2025 Span</div></div>
        <div class="kpi"><div class="kpi-val olive">{omww_meta['total_verified_records']} DOIs</div><div class="kpi-lbl">{omww_meta['open_access_count']}/{omww_meta['total_verified_records']} Open Access</div></div>
      </div>
    </div>

    <div class="locator-frame">
      {loc_svg}
      <div class="locator-cap">FIG. 0 · CONFORMAL 38.4°N STUDY CORRIDORS</div>
    </div>
  </div>

  <div class="tr-box">
    <strong>Türkçe Özet:</strong> Herhangi bir ticari marka veya ürünle ilişkili olmayan, tamamen açık bilim (<span class="mono">MIT / CC-BY 4.0</span>) ilkeleriyle başlatılmış bağımsız bir araştırma çerçevesidir. İki tamamlayıcı eksene odaklanır: (1) Copernicus ERA5-Land (2006–2025, 876.600 saatlik gözlem) verisiyle beş Ege zeytin koridorunda zeytin sineği (<em>Bactrocera oleae</em>) derece-gün fenolojisi ve <em>Xylella fastidiosa</em> kış eşiği (<span class="mono">bio06</span>) haritalaması; (2) zeytin karasuyundan (OMWW) fenolik geri kazanım ve döngüsel biyokoruma için PRISMA 2020 uyumlu açık meta-veri seti. Akredite üniversite ve kamu enstitüsü laboratuvarlarıyla biyolojik kalibrasyon ve açık erişimli ortak yayınlar hedeflenmektedir.
  </div>

  <h2><span class="sec-num">01</span>Scientific Motivation &amp; Dual-Module Architecture</h2>
  <div class="grid-2">
    <div class="card">
      <h3>Module I · Reproducible Biosecurity &amp; Phenology</h3>
      <ul>
        <li><strong>Dataset:</strong> Hourly ECMWF ERA5-Land (<span class="mono">0.1°</span>, ~9 km) via Open-Meteo for 5 Aegean corridors (2006–2025, SHA-256 archived).</li>
        <li><strong><em>B. oleae</em> Thermal Model:</strong> Crovetti et al. (1982) &amp; Gutierrez–Ponti (<span class="mono">T<sub>b</sub> = 8.99°C, T<sub>u</sub> = 30.0°C, K = 379.02 DD</span>), contrasting horizontal vs. strict <span class="mono">&gt;30°C</span> cutoff and <span class="mono">&gt;35°C</span> heat-stress hours.</li>
        <li><strong><em>Xylella</em> Barrier:</strong> WorldClim <span class="mono">bio06</span> &amp; <span class="mono">bio11</span> benchmarked against EFSA PLH / Godefroid et al. (2019) cold-curing thresholds (<span class="mono">~3.0°C</span> subsp. <em>pauca</em>).</li>
      </ul>
    </div>
    <div class="card">
      <h3>Module II · PRISMA OMWW &amp; Bioprotection Corpus</h3>
      <ul>
        <li><strong>Protocol:</strong> PRISMA 2020 search &amp; JSON-schema pipeline comparing MF/UF/NF membranes, adsorption, Fenton/ozone AOPs, fungal/enzymatic dephenolization, and bioprotection assays.</li>
        <li><strong>Verified Seed ({omww_meta['total_verified_records']} DOIs):</strong> OpenAlex harvest ({tracks['omww_phenolic_recovery']} OMWW recovery, {tracks['omww_xylella_biocontrol']} <em>Xylella</em> biocontrol, {tracks['omww_bactrocera_biocontrol']} <em>B. oleae</em>; {omww_meta['open_access_count']}/{omww_meta['total_verified_records']} Open Access).</li>
        <li><strong>Zero-Fabrication Rule:</strong> Wet-lab metric fields remain strictly coded <span class="mono">PENDING_FULLTEXT_EXTRACTION</span> until double-verified from full texts.</li>
      </ul>
    </div>
  </div>

  <h2><span class="sec-num">02</span>Preliminary 20-Year Aegean Climatology &amp; Heat-Suppression Paradox</h2>
  <table class="booktabs">
    <thead>
      <tr class="spanner-row">
        <th rowspan="2" class="left" style="vertical-align:bottom;border-bottom:0.9px solid #5E5544;padding-bottom:4px;color:#2C2420;font-family:'Instrument Sans',sans-serif;text-transform:none;letter-spacing:0;font-size:6.6pt;">Aegean Olive Corridor</th>
        <th colspan="2" class="sp-grp">Thermal Baseline</th>
        <th colspan="5" class="sp-grp"><em>B. oleae</em> (Crovetti · 2006–2025)</th>
        <th colspan="2" class="sp-grp"><em>Xylella</em> bio06</th>
      </tr>
      <tr class="col-row">
        <th>Mean (°C)</th>
        <th>/dec</th>
        <th>DD/yr</th>
        <th>Horiz.</th>
        <th>Strict</th>
        <th>&gt;35°C (h)</th>
        <th>G1 /dec</th>
        <th>Clim. (°C)</th>
        <th>≥3°C</th>
      </tr>
    </thead>
    <tbody>
      {"".join(table_rows)}
    </tbody>
  </table>

  <div class="fig-box">
    {fig1_svg}
    <div class="fig-cap">
      <strong>Figure 1 — The Coastal–Inland Heat Paradox (2006–2025):</strong> Inland Aydın (<span class="mono">+0.74°C/dec</span>) and Milas accumulate the highest raw horizontal degree-days, yet extreme summer heat (<span class="mono">&gt;450 h/yr &gt;35°C</span>) depresses theoretical generations under a strict <span class="mono">&gt;30°C</span> cutoff (filled circles). Maritime <strong>Ayvalık</strong> (<span class="mono">0.6 h/yr &gt;35°C</span>) sustains the highest strict generation potential (<strong>7.93 gen/yr</strong>), pointing to diverging seasonal trap schedules between coastal and inland basins.
    </div>
  </div>

  <div class="spacer"></div>
  <div class="footer-note">
    <span>AEGEAN OLIVE OPEN SCIENCE INITIATIVE · CONCEPT NOTE v2.0</span>
    <span>PAGE 01 / 02 · CODE: MIT · DATA: CC-BY 4.0</span>
  </div>
</div>

<!-- ==================== PAGE 2 ==================== -->
<div class="page">
  <div class="top-rule"></div>

  <h2 style="margin-top:0;"><span class="sec-num">03</span>Winter Cold-Curing Gradient for <em>Xylella fastidiosa</em> Quarantine Prioritization</h2>
  <p>
    Cold-curing—the elimination of systemic <em>Xylella fastidiosa</em> infections during sustained sub-threshold winter nights—acts as a primary climatic filter along the Northern Mediterranean margin. Below, we screen 20 individual winters (<span class="mono">2006–2025</span>) of ERA5-Land coldest-month mean daily minimum temperature (<span class="mono">bio06</span>) against the EFSA PLH / Godefroid et al. (2019) <span class="mono">~3.0°C</span> threshold for olive-virulent subsp. <em>pauca</em>.
  </p>
  <div class="fig-box">
    {fig2_svg}
    <div class="fig-cap">
      <strong>Figure 2 — Persistent Mild-Winter Coastal Vulnerability (WorldClim <span class="mono">bio06</span>):</strong> Coastal <strong>Ayvalık</strong> (<span class="mono">7.38°C</span>) and <strong>Milas</strong> (<span class="mono">5.89°C</span>) exceeded the <span class="mono">~3.0°C</span> subsp. <em>pauca</em> threshold in <strong>100% of winters (20/20)</strong>, whereas inland Kemalpaşa–Bornova (35%) and Aydın (30%) remain interannually borderline. All five corridors exceed subsp. <em>fastidiosa</em> (<span class="mono">−3.1°C</span>) and subsp. <em>multiplex</em> (<span class="mono">−15.9°C</span>) limits in 100% of winters.
    </div>
  </div>

  <h2><span class="sec-num">04</span>Proposed Academic Collaboration Scope &amp; Value Exchange</h2>
  <p>
    This open initiative is structured to <strong>reduce computational and open-data engineering overhead</strong> for university and public-institute teams while keeping biological calibration, field surveillance, and wet-lab validation strictly under academic Principal Investigator leadership:
  </p>
  <div class="grid-2">
    <div class="card">
      <h3>What This Open Initiative Contributes</h3>
      <ul>
        <li>Reproducible Python / ERA5-Land pipelines easily extensible to <strong>1991–2025</strong> (35-year WMO normal) and district-level grids across Western Türkiye.</li>
        <li>Automated OpenAlex / PRISMA screening code, JSON-schema validation, conformal Natural Earth 1:10m cartography, and Zenodo-ready open-data packaging.</li>
        <li>Transparent, non-commercial engineering support aligned with MSc/PhD theses, <strong>TÜBİTAK (1002/1001)</strong>, or <strong>EU PRIMA / Horizon (BeXyl-adjacent)</strong> work packages.</li>
      </ul>
    </div>
    <div class="card">
      <h3>Academic Guidance &amp; Validation Sought</h3>
      <ul>
        <li><strong>Entomology &amp; Plant Protection (Ege Univ., Bornova ZMAE, ZAE):</strong> Calibration against historical McPhail/pheromone trap series, cultivar fruit phenology (Ayvalık vs. Memecik), and biofix timing.</li>
        <li><strong>Environmental / Chemical / Food Eng. (İYTE, Ege Univ.):</strong> Methodological review of the PRISMA OMWW phenolic-recovery matrix and selection of priority bioprotection bioassay gaps.</li>
        <li><strong>Mediterranean Reference Centers (IPSP-CNR, IAS-CSIC):</strong> Alignment with EU EFSA / BeXyl bioclimatic benchmarks for the Eastern Mediterranean corridor.</li>
      </ul>
    </div>
  </div>

  <h2><span class="sec-num">05</span>Methodological Limitations, Ethics &amp; Institutional Governance</h2>
  <div class="callout">
    <strong>Explicit Scope &amp; Limitations Disclosure:</strong> (1) ERA5-Land (~9 km grid) does not resolve orchard-scale microtopography, irrigation humidity, or canopy shading; ground-station and field-trap calibration is mandatory prior to agronomic guidance. (2) The 2006–2025 window captures a 20-year recent warming span rather than a 30-year WMO normal. (3) The <span class="mono">bio06</span> matrix is strictly a winter thermal screening proxy—not a field survey or disease presence claim for <em>Xylella fastidiosa</em>. (4) Module II experimental fields stay withheld (<span class="mono">PENDING_FULLTEXT_EXTRACTION</span>) until double-verified by domain reviewers.
  </div>
  <ul>
    <li><strong>Open-Science Provenance:</strong> Raw API snapshots, processed CSV tables, SHA-256 manifests, schema validators, and all 5 archival vector plates (including conformal Aegean cartography &amp; Module II citation landscape) are publicly reproducible under <span class="mono">MIT</span> (code) and <span class="mono">CC-BY 4.0</span> (data).</li>
    <li><strong>Institutional &amp; Tooling Governance:</strong> The independent initiator claims no academic title, university affiliation, or PI status. Any institutional grants, laboratory approvals, or accredited academic research-computing plans remain exclusively governed by collaborating university or public-institute Principal Investigators.</li>
  </ul>

  <h2><span class="sec-num">06</span>Selected Peer-Reviewed Reference Anchors</h2>
  <ol class="ref-grid">
    <li><span class="ref-num">[1]</span><strong>Crovetti, A. et al. (1982) &amp; Gutierrez, A.P., Ponti, L., Cossu, Q.A. (2009).</strong> Thermal thresholds for <em>Bactrocera oleae</em> (T<sub>b</sub> = 8.99°C, T<sub>u</sub> = 30.0°C, K = 379.02 DD) &amp; physiologically based demographic modeling. <em>Climatic Change</em>.</li>
    <li><span class="ref-num">[2]</span><strong>Godefroid, M. et al. (2019) &amp; EFSA PLH Panel.</strong> Bioclimatic suitability &amp; winter cold-curing thresholds (<code>bio06</code>) of <em>Xylella fastidiosa</em> subspecies in Europe; EFSA Host Plant Database (Zenodo).</li>
    <li><span class="ref-num">[3]</span><strong>Zagklis, D.P. et al. (2014).</strong> Purification of OMWW phenols through membrane filtration &amp; resin adsorption/desorption. <em>J. Hazard. Mater.</em> <code>10.1016/j.jhazmat.2014.11.038</code></li>
    <li><span class="ref-num">[4]</span><strong>Ioannou-Ttofa, L. et al. (2017).</strong> Treatment efficiency &amp; economic feasibility of OMWW purification and valorization. <em>Water Res.</em> <code>10.1016/j.watres.2017.02.020</code></li>
    <li><span class="ref-num">[5]</span><strong>Greco, M. et al. (2024).</strong> Phenolic-enriched extract from two-phase olive pomace as broad-spectrum antimicrobial vs. <em>Xylella fastidiosa</em>. <em>Plant Stress</em> <code>10.1016/j.stress.2024.100655</code></li>
    <li><span class="ref-num">[6]</span><strong>Malheiro, R. et al. (2015) &amp; Checchia, I. et al. (2022).</strong> Olive leaf volatiles &amp; oviposition deterrents for <em>B. oleae</em> IPM. <em>Phytochem.</em> <code>10.1016/j.phytochem.2015.10.005</code> · <em>Insects</em> <code>10.3390/insects13040363</code></li>
  </ol>

  <div class="spacer"></div>
  <div class="footer-note">
    <span>CONTACT · FURKAN HULAKO · OPEN REPOSITORY &amp; FULL CODE AVAILABLE</span>
    <span>PAGE 02 / 02 · NON-COMMERCIAL OPEN SCIENCE</span>
  </div>
</div>

</body>
</html>
"""


def main() -> int:
    html_str = build_html()
    html_path = DOCS_DIR / "concept_note.html"
    pdf_path = DOCS_DIR / "Aegean_Olive_Open_Science_Concept_Note.pdf"
    html_path.write_text(html_str, encoding="utf-8")

    subprocess.run(
        [
            str(CHROME_BIN),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print(f"[OK] Generated {pdf_path} ({pdf_path.stat().st_size / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
