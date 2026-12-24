# Adaptive Capacity, Fiscal Limits, and Asymmetric Spillovers in the Global AI Labor Transition

Replication package for the manuscript submitted to *Technological Forecasting and Social Change* (Elsevier).

## Contents

- `scripts/`
  - `fetch_data.py` — Downloads baseline World Bank WDI indicators (API v2).
  - `fetch_extended_data.py` — Downloads ILOSTAT ISCO-08 occupational employment (`EMP_TEMP_SEX_OCU_NB_A`, 2018–2025) and extended WDI panel indicators (2015–2025).
  - `run_tfsc_full_analysis.py` — Computes country-level ILO 2025 GenAI exposure (`n = 152` matched sovereign economies), Welch selection-bias tests, non-tautological PCA, multi-metric `k`-means validation (with 50-run bootstrap ARI and Ward concordance), HC3-robust OLS with VIFs, Two-Way Fixed-Effects panel regression (`2016–2024`, 980 obs, 132 countries), Monte Carlo sensitivity (1,000 draws), and 2026–2035 scenario simulations.
  - `generate_tfsc_figures.py` — Generates all five publication figures (`figures/tfsc_fig1_*.png` through `tfsc_fig5_*.png`).
  - `verify_dois_crossref.py` / `verify_dois_openalex.py` — Reference DOI verification utilities.
  - `audit_manuscript.py` — Automated formatting and citation-hygiene checks.
- `data/processed/` — Harmonized country-level master panels, ILO 2025 country exposure scores, cluster assignments, scenario outputs, and full econometric/ML results (`tfsc_full_results.json`).
- `data/DATA_SOURCES_AND_PIPELINE.md` — Source URLs and instructions for raw datasets.
- `figures/` — All five 300-DPI manuscript figures.

## Data Sources

1. **World Bank World Development Indicators (WDI) API v2** (`https://api.worldbank.org/v2/`)
2. **ILOSTAT Occupational Employment** (`EMP_TEMP_SEX_OCU_NB_A`, `https://rplumber.ilo.org/`)
3. **ILO–World Bank 2025 Generative AI ISCO-08 Scores** (Gmyrek et al., 2025; `https://doi.org/10.54394/HETP0387`, `https://github.com/pgmyrek/2025_GenAI_scores_ISCO08`)
4. **IMF AI Preparedness Index (AIPI)** (`https://www.imf.org/external/datamapper/datasets/AIPI`)

## Reproduction

```bash
python scripts/fetch_data.py
python scripts/fetch_extended_data.py
python scripts/run_tfsc_full_analysis.py
python scripts/generate_tfsc_figures.py
```

## License

Code and processed documentation are released for academic reproducibility and peer review. Underlying third-party datasets remain subject to the terms of their respective source institutions (World Bank, ILO, IMF).
