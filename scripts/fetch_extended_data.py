"""
Downloads extended open datasets for the TFSC-grade revision:
  1. ILOSTAT bulk ISCO-08 1-digit employment by country (EMP_TEMP_SEX_OCU_NB_A, 2018-2025)
  2. 14 additional World Bank WDI panel indicators (2015-2025), including
     vulnerable employment (informality proxy), electricity access, fixed broadband,
     broad money growth, fiscal expense, capital formation, tertiary enrollment,
     urbanization, domestic credit, FDI, and sectoral employment shares.
  3. Also backfills inflation_cpi and tax_to_gdp to 2015-2025 for panel FE econometrics.
"""

import json
import os
import urllib.request
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)

EXTRA_WDI = {
    "vuln_empl_pct": "SL.EMP.VULN.ZS",          # Vulnerable employment (% of total) - informality proxy
    "agr_empl_pct": "SL.AGR.EMPL.ZS",           # Agriculture employment share (%)
    "ind_empl_pct": "SL.IND.EMPL.ZS",           # Industry employment share (%)
    "srv_empl_pct": "SL.SRV.EMPL.ZS",           # Services employment share (%)
    "electricity_pct": "EG.ELC.ACCS.ZS",        # Access to electricity (% of pop)
    "fixed_bb_per100": "IT.NET.BBND.P2",        # Fixed broadband subscriptions (per 100)
    "broad_money_pct_gdp": "FM.LBL.BMNY.GD.ZS", # Broad money (% of GDP)
    "broad_money_growth": "FM.LBL.BMNY.ZG",     # Broad money growth (annual %)
    "gov_expense_pct_gdp": "GC.XPN.TOTL.GD.ZS", # Government expense (% of GDP)
    "gross_cap_form_pct": "NE.GDI.TOTL.ZS",     # Gross capital formation (% of GDP)
    "tertiary_enroll": "SE.TER.ENRR",           # Tertiary school enrollment (% gross)
    "urban_pct": "SP.URB.TOTL.IN.ZS",           # Urban population (% of total)
    "domestic_credit_pct": "FS.AST.PRVT.GD.ZS", # Domestic credit to private sector (% GDP)
    "fdi_inflows_pct": "BX.KLT.DINV.WD.GD.ZS",  # FDI net inflows (% of GDP)
    "inflation_cpi_panel": "FP.CPI.TOTL.ZG",    # 2015-2025 panel
    "tax_to_gdp_panel": "GC.TAX.TOTL.GD.ZS",    # 2015-2025 panel
    "gdp_pc_ppp_panel": "NY.GDP.PCAP.PP.CD",    # 2015-2025 panel
    "gdp_growth_panel": "NY.GDP.MKTP.KD.ZG",    # GDP growth (annual %)
}


def download_ilostat_isco08():
    out_path = os.path.join(RAW_DIR, "ilostat_emp_isco08.csv")
    url = "https://rplumber.ilo.org/data/indicator/?id=EMP_TEMP_SEX_OCU_NB_A&sex=SEX_T&timefrom=2018&timeto=2025&format=.csv"
    print("Downloading ILOSTAT EMP_TEMP_SEX_OCU_NB_A (2018-2025) ...")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw_bytes = resp.read()
    with open(out_path, "wb") as f:
        f.write(raw_bytes)
    df = pd.read_csv(out_path)
    n_c = df["ref_area"].nunique() if "ref_area" in df.columns else 0
    print(f"  -> Saved {out_path} ({len(df)} rows, {n_c} countries/areas)")


def download_wdi_panel(name: str, code: str):
    url = f"https://api.worldbank.org/v2/country/all/indicator/{code}?format=json&per_page=20000&date=2015:2025"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    rows = []
    if isinstance(payload, list) and len(payload) >= 2 and payload[1]:
        for item in payload[1]:
            iso3 = item.get("countryiso3code") or ""
            val = item.get("value")
            if len(iso3) == 3 and val is not None:
                rows.append({"iso3": iso3, "year": int(item["date"]), name: float(val)})
    df = pd.DataFrame(rows)
    if len(df) > 0:
        out_path = os.path.join(RAW_DIR, f"wb_{name}.csv")
        df.to_csv(out_path, index=False)
        n_c = df["iso3"].nunique()
        print(f"  -> OK {name}: {n_c} economies, {len(df)} obs")
    else:
        print(f"  -> EMPTY {name}")


def main():
    try:
        download_ilostat_isco08()
    except Exception as exc:
        print(f"  [ERROR] ILOSTAT failed: {exc}")

    print("\nDownloading extended World Bank WDI panel indicators (2015-2025) ...")
    for name, code in EXTRA_WDI.items():
        try:
            download_wdi_panel(name, code)
        except Exception as exc:
            print(f"  [ERROR] {name} ({code}): {exc}")


if __name__ == "__main__":
    main()
