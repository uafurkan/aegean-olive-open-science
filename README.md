# Aegean Olive Open Science Initiative

**Reproducible Bioclimatic Modeling (*Bactrocera oleae* & *Xylella fastidiosa*) and PRISMA-Aligned Olive Mill Wastewater (OMWW) Circular Valorization Meta-Dataset**

[![Code License: MIT](https://img.shields.io/badge/Code-MIT-1B8A6B.svg)](LICENSE)
[![Data License: CC-BY 4.0](https://img.shields.io/badge/Data-CC--BY%204.0-2B5B84.svg)](DATA_LICENSE.md)
[![Non-Commercial](https://img.shields.io/badge/Status-Non--Commercial%20Open%20Science-374151.svg)](ETHICS_AND_NON_COMMERCIAL_STATEMENT.md)
[![Live Atlas](https://img.shields.io/badge/Live%20Atlas-EN%20%C2%B7%20TR%20%C2%B7%20IT%20%C2%B7%20ES-556B2F.svg)](https://uafurkan.github.io/aegean-olive-open-science/)

- **Interactive 4-Language Climate Atlas (`EN · TR · IT · ES`):** [https://uafurkan.github.io/aegean-olive-open-science/](https://uafurkan.github.io/aegean-olive-open-science/)
- **2-Page A4 Academic Concept Note (PDF):** [docs/Aegean_Olive_Open_Science_Concept_Note.pdf](docs/Aegean_Olive_Open_Science_Concept_Note.pdf)

> **Non-Commercial Open Science Charter:** This repository is a strictly non-commercial, independent open-science initiative. All code (`MIT`) and processed datasets (`CC-BY 4.0`) are open-access and designed for transparent collaboration with accredited university laboratories and public agricultural research institutes. See [ETHICS_AND_NON_COMMERCIAL_STATEMENT.md](ETHICS_AND_NON_COMMERCIAL_STATEMENT.md).

---

## Overview / Proje Özeti

Mediterranean and Western Anatolian (Aegean) olive agroecosystems face two tightly linked sustainability challenges:
1. **Plant Biosecurity & Pest Dynamics (Module I):** Climate-driven shifts in olive fruit fly (*Bactrocera oleae*) phenology and elevated quarantine establishment risk for *Xylella fastidiosa* across mild-winter coastal corridors.
2. **Circular Agro-Industrial Valorization (Module II):** High-COD, phenolic-rich olive mill wastewater (OMWW / *zeytin karasuyu*) pollution — and the emerging circular bioeconomy opportunity to recover bioactive polyphenols (hydroxytyrosol, tyrosol) as antimicrobial or biotechnical plant-protection agents.

---

## Verified Initial Findings (Module I — 20-Year Copernicus ERA5-Land, 2006–2025)

Using `876,600` hourly ECMWF **ERA5-Land** (`0.1°` / ~9 km) observations (`175,320` hours × 5 Aegean olive corridors, 2006–2025) with published Crovetti et al. (1982) / Gutierrez–Ponti thermal thresholds ($T_b = 8.99\,^\circ\text{C}$, $T_u = 30.0\,^\circ\text{C}$, $K = 379.02\text{ DD}$) and EFSA / Godefroid et al. (2019) *X. fastidiosa* `bio06` winter cold limits:

| Aegean Olive Corridor | Mean T (°C) | Warming (°C/dec) | Annual DD (Horiz.) | Pot. Gen. (Horiz.) | Pot. Gen. (Strict >30°C) | Summer >35°C (h/yr) | Clim. `bio06` (°C) | Years `bio06 ≥ 3°C` (*pauca*) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Edremit (Balıkesir)** | 16.48 | +0.63 | 2,980.9 | 7.87 | 6.77 | 43.4 | 3.72 | 60% (12/20) |
| **Ayvalık (Balıkesir)** | 17.40 | +0.57 | 3,181.8 | 8.39 | **7.93** | **0.6** | **7.38** | **100% (20/20)** |
| **Kemalpaşa–Bornova (İzmir)** | 17.25 | +0.59 | 3,172.4 | 8.37 | 6.40 | 234.2 | 3.13 | 35% (7/20) |
| **Aydın (Büyük Menderes)** | 18.79 | **+0.74** | 3,573.2 | 9.43 | 6.70 | **464.2** | 3.34 | 30% (6/20) |
| **Milas (Muğla)** | 19.43 | +0.49 | 3,727.3 | 9.83 | 7.07 | 451.8 | **5.89** | **100% (20/20)** |

### Key Scientific Signals Requiring Academic Calibration
1. **Coastal–Inland Heat-Suppression Paradox:** Under strict upper-threshold suppression ($>30\,^\circ\text{C}$), maritime **Ayvalık** (`0.6 h/yr > 35°C`) sustains the **highest** strict theoretical generation potential (`7.93 gen/yr`), surpassing warmer inland **Aydın** (`6.70`, `464.2 h/yr > 35°C`) and **Milas** (`7.07`, `451.8 h/yr > 35°C`).
2. **Spring Phenological Advance:** Across all five corridors, March-1-biofix first-generation completion shifted earlier by **`−2.23` to `−3.90` days per decade** (strongest in Aydın).
3. **Coastal *Xylella* subsp. *pauca* Winter-Suitability Gradient:** Coastal **Ayvalık** (`bio06 = 7.38°C`, `100%` of winters $\ge 3.0\,^\circ\text{C}$) and **Milas** (`5.89°C`, `100%`) lack winter cold-curing thresholds in every modeled year (2006–2025), whereas inland **Kemalpaşa–Bornova** (`35%`) and **Aydın** (`30%`) remain interannually borderline.

> *Disclaimer:* All Module I outputs reflect **theoretical climatic potential** and are **not** agronomic spraying advisories or disease presence records. Local field-trap calibration and cultivar/fruit phenology integration with university/institute partners are required before applied use.

---

## Module II — PRISMA 2020 OMWW Phenolic Recovery & Bioprotection Meta-Dataset

- **Protocol:** [module2_omww_meta_dataset/PRISMA_PROTOCOL.md](module2_omww_meta_dataset/PRISMA_PROTOCOL.md)
- **Schema:** [module2_omww_meta_dataset/schema/omww_study_schema.json](module2_omww_meta_dataset/schema/omww_study_schema.json)
- **Verified Seed Dataset:** `21` DOI-verified peer-reviewed articles (`19/21` Open Access) harvested cleanly from OpenAlex (`12` OMWW phenolic recovery, `4` *Xylella* phenolic/antimicrobial biocontrol, `5` *Bactrocera oleae* bioprotection/modeling).
- **Zero-Hallucination Guardrail:** All quantitative wet-lab fields remain strictly coded `PENDING_FULLTEXT_EXTRACTION` until double-extracted from published full texts with collaborating researchers (enforced automatically by `validate_omww_dataset.py`).

---

## Reproduce Everything From Scratch

```bash
pip install -r requirements.txt

# Module I: Fetch/cache Natural Earth 1:10m coastlines + 20-yr ERA5-Land hourly data, analyze & render Plates I–V
python3 module1_biosecurity_phenology/scripts/fetch_aegean_geometry.py
python3 module1_biosecurity_phenology/scripts/fetch_era5_land.py
python3 module1_biosecurity_phenology/scripts/analyze_phenology_and_xylella.py
python3 module1_biosecurity_phenology/scripts/render_figures.py

# Module II: Harvest DOI-verified OpenAlex seed records & run schema/integrity audit
python3 module2_omww_meta_dataset/scripts/harvest_openalex_seed.py
python3 module2_omww_meta_dataset/scripts/validate_omww_dataset.py

# Editorial Deliverables: Rebuild the 2-page A4 Concept Note PDF & interactive GitHub Pages portal
python3 docs/build_concept_note_pdf.py
python3 docs/build_web_portal.py
```

---

## Repository Layout

- `module1_biosecurity_phenology/` — Natural Earth 1:10m Aegean cartography, ERA5-Land scripts, cached provenance, processed CSVs + SHA-256 manifest, and 5 archival vector plates (`fig0`–`fig4`, SVG + Retina PNG).
- `module2_omww_meta_dataset/` — PRISMA 2020 protocol, JSON Schema, OpenAlex harvester, automated validator, and verified 21-DOI seed CSV.
- `docs/` — Reproducible 2-page A4 Academic Concept Note (`Aegean_Olive_Open_Science_Concept_Note.pdf`) and GitHub-Pages-ready interactive Open Science Portal (`docs/index.html`).
