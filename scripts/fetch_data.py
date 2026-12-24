"""
Reproducible data pipeline for the AI Economic Transition manuscript.

Downloads open country-level macroeconomic, fiscal, digital-infrastructure,
and trade indicators from the World Bank WDI API and merges them into a
harmonized cross-country panel. Also automatically merges any static CSV/XLSX
files placed in data/raw/ for ILO Exposure, IMF AIPI, and World Bank 4Cs.
"""

import json
import os
import urllib.request
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
PROC_DIR = os.path.join(BASE_DIR, "data", "processed")
os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(PROC_DIR, exist_ok=True)

WB_INDICATORS = {
    "tax_to_gdp": "GC.TAX.TOTL.GD.ZS",          # Tax revenue (% of GDP) - Fiscal capacity tau
    "gdp_pc_ppp": "NY.GDP.PCAP.PP.CD",          # GDP per capita, PPP (current international $)
    "inflation_cpi": "FP.CPI.TOTL.ZG",          # Inflation, consumer prices (annual %)
    "internet_users_pct": "IT.NET.USER.ZS",     # Individuals using the Internet (% of population)
    "rd_pct_gdp": "GB.XPD.RSDV.GD.ZS",          # Research and development expenditure (% of GDP)
    "ict_service_exports_pct": "BX.GSR.CCIS.ZS",# ICT service exports (% of service exports, BoP)
    "central_gov_debt_pct": "GC.DOD.TOTL.GD.ZS",# Central government debt, total (% of GDP)
    "population": "SP.POP.TOTL",                # Total population
}


def fetch_wb_indicator(col_name: str, code: str, date_range: str = "2018:2025") -> pd.DataFrame:
    """Fetch most recent non-null value per country from the World Bank WDI API."""
    url = (
        f"https://api.worldbank.org/v2/country/all/indicator/{code}"
        f"?format=json&per_page=20000&date={date_range}"
    )
    print(f"Fetching {col_name} ({code}) ...")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
        print(f"  [WARN] No data returned for {code}")
        return pd.DataFrame(columns=["iso3", "country", col_name, f"{col_name}_year"])

    rows = []
    for item in payload[1]:
        iso3 = item.get("countryiso3code") or ""
        val = item.get("value")
        year = item.get("date")
        country = item.get("country", {}).get("value", "")
        if len(iso3) == 3 and val is not None:
            rows.append({"iso3": iso3, "country": country, "year": int(year), col_name: float(val)})

    if not rows:
        return pd.DataFrame(columns=["iso3", "country", col_name, f"{col_name}_year"])

    df = pd.DataFrame(rows)
    # Save raw time-series
    df.to_csv(os.path.join(RAW_DIR, f"wb_{col_name}.csv"), index=False)

    # Keep latest non-null observation per country
    df_latest = (
        df.sort_values(["iso3", "year"], ascending=[True, False])
        .drop_duplicates(subset=["iso3"], keep="first")
        .rename(columns={"year": f"{col_name}_year"})
    )
    print(f"  -> Saved {len(df_latest)} countries (latest non-null in {date_range})")
    return df_latest


def fetch_wb_country_metadata() -> pd.DataFrame:
    """Fetch ISO3, region, and income-level metadata from World Bank API."""
    url = "https://api.worldbank.org/v2/country?format=json&per_page=400"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    rows = []
    for item in payload[1]:
        # Exclude regional aggregates
        if item.get("region", {}).get("id") == "NA":
            continue
        iso3 = item.get("id", "")
        if len(iso3) == 3:
            rows.append({
                "iso3": iso3,
                "country": item.get("name", ""),
                "region": item.get("region", {}).get("value", ""),
                "income_level": item.get("incomeLevel", {}).get("value", ""),
            })
    meta = pd.DataFrame(rows)
    meta.to_csv(os.path.join(RAW_DIR, "wb_country_metadata.csv"), index=False)
    print(f"Saved metadata for {len(meta)} sovereign economies.")
    return meta


def main():
    meta = fetch_wb_country_metadata()
    panel = meta.copy()

    for col_name, code in WB_INDICATORS.items():
        try:
            df_ind = fetch_wb_indicator(col_name, code)
            panel = panel.merge(
                df_ind[["iso3", col_name, f"{col_name}_year"]],
                on="iso3",
                how="left",
            )
        except Exception as exc:
            print(f"  [ERROR] Failed to fetch {col_name} ({code}): {exc}")

    # Optionally merge external static files if the user places them in data/raw/
    optional_files = {
        "ilo_exposure.csv": "iso3",
        "imf_aipi.csv": "iso3",
        "wb_4cs_compute.csv": "iso3",
    }
    for fname, key in optional_files.items():
        fpath = os.path.join(RAW_DIR, fname)
        if os.path.exists(fpath):
            ext = pd.read_csv(fpath)
            if key in ext.columns:
                panel = panel.merge(ext, on=key, how="left")
                print(f"Merged optional dataset: {fname} ({len(ext)} rows)")

    out_csv = os.path.join(PROC_DIR, "country_panel_wdi.csv")
    panel.to_csv(out_csv, index=False)
    print(f"\nHarmonized panel written to: {out_csv} ({len(panel)} countries, {panel.shape[1]} columns)")


if __name__ == "__main__":
    main()
