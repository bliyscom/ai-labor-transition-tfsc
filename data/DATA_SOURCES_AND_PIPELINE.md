# Data Sources & Reproducible Pipeline

All raw datasets are stored in `data/raw/` and harmonized outputs are written to `data/processed/`.

## 1. Automated Open API Downloads (Already Included via `scripts/fetch_data.py`)

Source: **World Bank World Development Indicators (WDI) API v2** (`https://api.worldbank.org/v2/`)

| Column | WDI Indicator Code | Economic Role in Model |
| :--- | :--- | :--- |
| `tax_to_gdp` | `GC.TAX.TOTL.GD.ZS` | Fiscal capacity ($\tau$) for transfer financing |
| `gdp_pc_ppp` | `NY.GDP.PCAP.PP.CD` | Real per-capita income baseline (North vs. South) |
| `inflation_cpi` | `FP.CPI.TOTL.ZG` | Baseline inflation vulnerability |
| `internet_users_pct` | `IT.NET.USER.ZS` | Digital connectivity proxy |
| `rd_pct_gdp` | `GB.XPD.RSDV.GD.ZS` | Task-reinstatement R&D capacity |
| `ict_service_exports_pct` | `BX.GSR.CCIS.ZS` | External digital/BPO export-exposure proxy |
| `central_gov_debt_pct` | `GC.DOD.TOTL.GD.ZS` | Sovereign debt constraint on deficit-financed transfers |
| `population` | `SP.POP.TOTL` | Population weights |

To refresh all WDI data at any time:
```bash
python scripts/fetch_data.py
```

## 2. Optional Static International Releases (Drop-In Auto-Merge)

When downloaded from their official release pages, place these files in `data/raw/` with an `iso3` column (ISO-3166 alpha-3 country codes) and re-run `scripts/fetch_data.py` to merge them automatically:

1. **`ilo_exposure.csv`** — ILO–World Bank *Generative AI and Jobs: Refined Global Index of Occupational Exposure (2025/2026)*  
   URL: https://www.ilo.org/publications/generative-ai-and-jobs-refined-global-index-occupational-exposure
2. **`imf_aipi.csv`** — IMF *AI Preparedness Index (AIPI)* (174 economies across 4 pillars)  
   URL: https://www.imf.org/external/datamapper/datasets/AIPI
3. **`wb_4cs_compute.csv`** — World Bank *Digital Progress and Trends Report 2025 ("4Cs" Framework)* (data-center MW/million, connectivity, competency, context)  
   URL: https://www.worldbank.org/en/publication/dptr2025-ai-foundations
