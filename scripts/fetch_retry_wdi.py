import json, os, urllib.request, pandas as pd

RAW_DIR = r"d:\Research grants\IHS-AI-and-the-Workforce\manuscripts\data\raw"
RETRY = {
    "vuln_empl_pct": "SL.EMP.VULN.ZS",
    "broad_money_growth": "FM.LBL.BMNY.ZG",
    "gov_expense_pct_gdp": "GC.XPN.TOTL.GD.ZS",
    "fdi_inflows_pct": "BX.KLT.DINV.WD.GD.ZS",
}
for name, code in RETRY.items():
    try:
        url = f"https://api.worldbank.org/v2/country/all/indicator/{code}?format=json&per_page=25000&date=2015:2025"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=50) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        rows = [
            {"iso3": it["countryiso3code"], "year": int(it["date"]), name: float(it["value"])}
            for it in payload[1]
            if len(it.get("countryiso3code") or "") == 3 and it.get("value") is not None
        ]
        df = pd.DataFrame(rows)
        df.to_csv(os.path.join(RAW_DIR, f"wb_{name}.csv"), index=False)
        n_iso = df["iso3"].nunique()
        print(f"OK {name}: {n_iso} economies, {len(df)} obs")
    except Exception as e:
        print(f"ERR {name}: {e}")
