# Replication Package: Adaptive Capacity, Fiscal Limits, and Asymmetric Spillovers in the Global AI Labor Transition

Official replication code, processed datasets, and publication figures for the manuscript submitted to *Technological Forecasting and Social Change* (Elsevier).

## Environment

- **Python:** 3.12.6
- **Dependencies:** pinned in [`requirements.txt`](requirements.txt)
- **Random Seeds:** fixed deterministically (`random_state=42`, `np.random.default_rng(42)`)

```bash
pip install -r requirements.txt
```

## Quick Start: Reproduce All Manuscript Figures (No Downloads Required)

All harmonized datasets and econometric/ML outputs are already included in `data/processed/`. From the repository root, run:

```bash
python scripts/generate_tfsc_figures.py
```

This regenerates all five 300-DPI figures (`figures/tfsc_fig1_*.png` through `figures/tfsc_fig5_*.png`) and prints the exact cluster memberships, selection-bias Welch *t*-tests, PCA eigenvalues/loadings, and 2035 scenario endpoints reported in Tables 2–7.

## Full From-Scratch Reproduction (Starting From Raw Data)

1. Place the two static raw files (`Final_Scores_ISCO08_Gmyrek_et_al_2025.xlsx` and `aipidata.xlsx`) into `data/raw/` using the official URLs and SHA-256 checksums listed in [`data/raw/README.md`](data/raw/README.md).
2. Run the five pipeline scripts in exact order:

```bash
python scripts/fetch_data.py              # 1. Baseline WDI indicators (217 economies)
python scripts/fetch_extended_data.py     # 2. ILOSTAT ISCO-08 employment + WDI 2015-2025 panel
python scripts/merge_imf_and_analyze.py   # 3. Clean & merge IMF AIPI (165 matched economies)
python scripts/run_tfsc_full_analysis.py  # 4. ILO 2025 exposure, PCA, clustering, OLS/VIF, TWFE, MC, scenarios
python scripts/generate_tfsc_figures.py   # 5. Generate Figures 1-5 and print summary tables
```

*Note on API retries:* If individual World Bank WDI API endpoints time out due to server throttling, re-running `fetch_extended_data.py` or increasing the HTTP timeout resolves the download. In the submitted run, `delta_m2_gdp` (annual change in M2/GDP) is derived directly from the `broad_money_pct_gdp` 2015–2024 panel (`FM.LBL.BMNY.GD.ZS`).

## Manuscript Table-to-File Mapping

| Manuscript Item | Exact Output File |
| :--- | :--- |
| **Table 1** (Data sources) | `data/DATA_SOURCES_AND_PIPELINE.md`, `data/raw/README.md` |
| **Table 2 & Figure 1** (ILO 2025 GenAI exposure, *n* = 152) | `data/processed/ilo_isco08_1digit_scores.csv`, `data/processed/ilo_exposure_by_income.csv`, `data/processed/ilo_country_exposure_2025.csv` |
| **Table 3** (Selection-bias Welch *t*-tests) | `data/processed/tfsc_full_results.json` (`selection_bias_diagnostics`) |
| **Section 5.1** (PCA eigenvalues & loadings, *n* = 105) | `data/processed/tfsc_full_results.json` (`pca_adaptive_capacity_wdi_only`) |
| **Table 4, Table 5 & Figure 2** (*k* = 2..6 validation & 4-regime map) | `data/processed/tfsc_full_results.json`, `data/processed/tfsc_regime_country_list.csv` |
| **Table 6 & Figure 3** (HC3 OLS + VIFs & TWFE panel) | `data/processed/tfsc_full_results.json`, `data/processed/panel_2015_2024_tfsc.csv` |
| **Figure 4** (1,000-draw Monte Carlo & Proposition 2 phase diagram) | `data/processed/tfsc_full_results.json` (`monte_carlo_prop1`) |
| **Table 7 & Figure 5** (2026–2035 policy scenarios) | `data/processed/tfsc_scenarios_2026_2035.csv` |

## Repository Structure

```text
.
├── LICENSE
├── README.md
├── requirements.txt
├── data/
│   ├── DATA_SOURCES_AND_PIPELINE.md
│   ├── raw/README.md                 # Official URLs & SHA-256 checksums
│   └── processed/                    # Harmonized panels, exposure scores, JSON results
├── figures/                          # Figures 1-5 (300 DPI PNG)
└── scripts/                          # 5 clean, self-contained pipeline scripts
```

## License

Code is released under the MIT License (`LICENSE`). Underlying third-party datasets remain subject to the terms of their respective source institutions (World Bank, ILO, IMF).
