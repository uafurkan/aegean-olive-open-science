# PRISMA 2020 Protocol — Olive Mill Wastewater (OMWW) Phenolic Valorization & Circular Olive Bioprotection

**Protocol Version:** `0.1.0-draft` (Pre-Registration Draft for Academic Co-Authorship Review)  
**Target Standard:** PRISMA 2020 Statement (Page et al., 2021)  
**License:** CC-BY 4.0

---

## 1. Review Objectives & PICO-Style Framing

| Dimension | Specification |
|---|---|
| **Substrate / Stream** | Olive mill wastewater (OMWW / *zeytin karasuyu*) from two-phase or three-phase Mediterranean olive oil extraction mills |
| **Interventions** | (a) Physicochemical or biological phenolic recovery & treatment processes (MF/UF/NF membrane filtration, resin/biopolymer adsorption, liquid-liquid extraction, Fenton / Photo-Fenton / ozonation, fungal/enzymatic dephenolization via laccase/tannase, phytoremediation, anaerobic co-digestion); and (b) application of OMWW-derived phenolic fractions (hydroxytyrosol, tyrosol, oleuropein derivatives) as antimicrobial or biotechnical agents |
| **Comparators** | Untreated OMWW baseline (raw COD, raw total phenolics); cross-method comparison by scale (laboratory vs. pilot vs. industrial) and mill type (2-phase vs. 3-phase) |
| **Primary Outcomes** | (1) COD removal efficiency (%), (2) Total phenolic removal or recovery efficiency (%), (3) Specific hydroxytyrosol / tyrosol yield (mg/L or mg/g), (4) Post-treatment phytotoxicity (germination index %), (5) Documented *in vitro* / *in vivo* bioactivity against *Xylella fastidiosa* or *Bactrocera oleae* |

---

## 2. Information Sources & Search Strategy

1. **Automated Open Bibliographic Harvesting (Phase 0 Seed):** OpenAlex REST API (`api.openalex.org/works`) filtered to peer-reviewed journal articles (`type:article`, DOI required, publication year `2010–2026`).
2. **Academic Expansion (Phase 1 with University PI Library Access):** Web of Science Core Collection, Scopus, ScienceDirect, PubMed, and TR Dizin / DergiPark (for Turkish-language Aegean regional theses and peer-reviewed papers).

### Core Boolean Search Strings
- **Query Set A (Phenolic Recovery & Treatment):**
  `("olive mill wastewater" OR "OMWW") AND ("phenolic recovery" OR "polyphenol recovery" OR "hydroxytyrosol") AND ("membrane" OR "adsorption" OR "Fenton" OR "enzymatic" OR "laccase" OR "biorefinery")`
- **Query Set B (Circular Bioprotection Intersection):**
  `("olive mill wastewater" OR "olive by-product" OR "olive mill waste") AND ("Xylella fastidiosa" OR "Bactrocera oleae" OR "biopesticide" OR "antimicrobial" OR "phytopathogen")`

---

## 3. Eligibility Criteria

### Inclusion Criteria
- Peer-reviewed journal articles (`2010–2026`) with a valid persistent DOI.
- Reports original experimental measurements on real or well-characterized OMWW streams (or directly derived OMWW phenolic extracts).
- Reports at least one quantitative primary outcome (COD removal %, phenolic recovery/removal %, hydroxytyrosol concentration, phytotoxicity index, or *X. fastidiosa* / *B. oleae* bioassay metric).

### Exclusion Criteria
- Purely secondary opinion/editorial pieces lacking extractable primary metrics (narrative reviews may be tagged `review_reference` for citation snowballing only, excluded from primary quantitative pooling).
- Synthetic single-compound phenol solutions without real OMWW matrix validation (unless flagged explicitly as `synthetic_matrix_control`).
- Duplicate records across databases (deduplicated strictly by normalized lowercase DOI).

---

## 4. Data Integrity & Anti-Hallucination Extraction Rule

> **Mandatory Provenance Rule:** Automated API harvesting populates **only** verifiable bibliographic metadata (`doi`, `title`, `publication_year`, `first_author`, `journal`, `open_access_status`, `cited_by_count`, `openalex_id`, `search_track`). All quantitative wet-lab measurement columns (`raw_cod_mg_l`, `cod_removal_pct`, `phenol_recovery_pct`, `hydroxytyrosol_mg_l`, `biocontrol_activity_summary`, etc.) MUST remain explicitly coded as `PENDING_FULLTEXT_EXTRACTION` until two human reviewers (or an academic collaborator + open reviewer) independently extract and verify each value directly from the published PDF/tables.
