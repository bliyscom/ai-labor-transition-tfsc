"""
Builds the unified master panel merging:
  1. World Bank WDI API panel (217 sovereign economies)
  2. IMF AI Preparedness Index (aipidata.xlsx, 174 economies, 4 sub-pillars)

Then runs:
  - PCA Adaptive Capacity Index (using AIPI pillars + fiscal/macro indicators)
  - K-Means Clustering (k=2..6 silhouette validation, k=4 regime assignment)
  - HC3-robust OLS regressions
"""

import json
import os
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
PROC_DIR = os.path.join(BASE_DIR, "data", "processed")


def ols_hc3(y: np.ndarray, X: np.ndarray, col_names: list):
    n, k = X.shape
    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    resid = y - X @ beta
    h = np.clip(np.sum((X @ XtX_inv) * X, axis=1), 0.0, 0.9999)
    w = (resid / (1.0 - h)) ** 2
    cov_hc3 = XtX_inv @ (X.T @ (X * w[:, None])) @ XtX_inv
    se = np.sqrt(np.diag(cov_hc3))
    t_stats = beta / se
    r2 = 1.0 - np.sum(resid ** 2) / np.sum((y - np.mean(y)) ** 2)
    adj_r2 = 1.0 - (1.0 - r2) * (n - 1) / (n - k)
    return {
        "n": int(n),
        "r2": round(float(r2), 4),
        "adj_r2": round(float(adj_r2), 4),
        "params": {
            name: {
                "coef": round(float(b), 4),
                "se_hc3": round(float(s), 4),
                "t_stat": round(float(t), 3),
            }
            for name, b, s, t in zip(col_names, beta, se, t_stats)
        },
    }


def load_imf_aipi() -> pd.DataFrame:
    path = os.path.join(RAW_DIR, "aipidata.xlsx")
    raw = pd.read_excel(path, sheet_name="AIPI", header=1)
    df = raw.rename(columns={
        "Country": "imf_country",
        "iso3": "iso3",
        "type": "imf_group",
        "AIPI": "aipi_total",
        "Digitial Infrastructure": "aipi_digital_infra",
        "Innovation and Economic Integration": "aipi_innovation",
        "Human Capital and Labor Market Policies": "aipi_human_capital",
        "Regulation and Ethics": "aipi_regulation",
    })
    df["iso3"] = df["iso3"].astype(str).str.strip().str.upper()
    num_cols = ["aipi_total", "aipi_digital_infra", "aipi_innovation", "aipi_human_capital", "aipi_regulation"]
    for c in num_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["iso3", "aipi_total"])
    df.to_csv(os.path.join(RAW_DIR, "imf_aipi.csv"), index=False)
    print(f"Cleaned IMF AIPI saved: {len(df)} countries")
    return df


def main():
    wdi = pd.read_csv(os.path.join(PROC_DIR, "country_panel_wdi.csv"))
    aipi = load_imf_aipi()

    master = wdi.merge(
        aipi[["iso3", "imf_group", "aipi_total", "aipi_digital_infra", "aipi_innovation", "aipi_human_capital", "aipi_regulation"]],
        on="iso3",
        how="left",
    )
    master["log_gdp_pc_ppp"] = np.log(master["gdp_pc_ppp"].clip(lower=1.0))

    master_path = os.path.join(PROC_DIR, "country_panel_master.csv")
    master.to_csv(master_path, index=False)
    matched = master["aipi_total"].notna().sum()
    print(f"Master panel saved: {master_path} ({len(master)} WDI economies, {matched} matched with IMF AIPI)")

    # Summary by IMF Group (AE / EM / LIDCs)
    imf_sum = (
        master.dropna(subset=["imf_group"])
        .groupby("imf_group")[["aipi_total", "aipi_digital_infra", "aipi_innovation", "aipi_human_capital", "aipi_regulation", "tax_to_gdp", "inflation_cpi", "internet_users_pct", "rd_pct_gdp", "ict_service_exports_pct"]]
        .median()
        .round(3)
    )
    imf_counts = master.dropna(subset=["imf_group"]).groupby("imf_group")["iso3"].count()
    imf_sum.insert(0, "n_countries", imf_counts)
    imf_sum.to_csv(os.path.join(PROC_DIR, "summary_by_imf_group.csv"))
    print("\n--- Summary by IMF Group (Medians) ---")
    print(imf_sum.to_string())

    # PCA & K-Means on AIPI + Fiscal Capacity (n ~ 140+!)
    pca_cols = ["aipi_digital_infra", "aipi_innovation", "aipi_human_capital", "aipi_regulation", "tax_to_gdp"]
    p_df = master[["iso3", "country", "imf_group", "income_level", "aipi_total", "inflation_cpi", "ict_service_exports_pct", "log_gdp_pc_ppp"] + pca_cols].dropna().copy()

    X_std = StandardScaler().fit_transform(p_df[pca_cols].values)
    pca = PCA(n_components=5)
    comps = pca.fit_transform(X_std)
    if pca.components_[0, 0] < 0:
        comps[:, 0] = -comps[:, 0]
        pca.components_[0] = -pca.components_[0]

    p_df["adaptive_capacity_pc1"] = comps[:, 0]
    p_df["pc2"] = comps[:, 1]

    sil_scores = {}
    for k in range(2, 7):
        km_k = KMeans(n_clusters=k, n_init=25, random_state=42).fit(X_std)
        sil_scores[str(k)] = round(float(silhouette_score(X_std, km_k.labels_)), 4)

    km4 = KMeans(n_clusters=4, n_init=25, random_state=42).fit(X_std)
    p_df["cluster_k4"] = km4.labels_
    p_df.to_csv(os.path.join(PROC_DIR, "master_pca_clusters.csv"), index=False)

    # HC3 OLS: CPI Inflation ~ aipi_total + tax_to_gdp + log_gdp_pc_ppp
    reg_a = master.dropna(subset=["inflation_cpi", "aipi_total", "tax_to_gdp", "log_gdp_pc_ppp"]).copy()
    reg_a = reg_a[(reg_a["inflation_cpi"] > -5) & (reg_a["inflation_cpi"] < 50)]
    Xa = np.column_stack([np.ones(len(reg_a)), reg_a["aipi_total"], reg_a["tax_to_gdp"], reg_a["log_gdp_pc_ppp"]])
    res_a = ols_hc3(reg_a["inflation_cpi"].values, Xa, ["intercept", "aipi_total", "tax_to_gdp", "log_gdp_pc_ppp"])

    # HC3 OLS: aipi_total ~ log_gdp_pc_ppp + tax_to_gdp + internet_users_pct
    reg_b = master.dropna(subset=["aipi_total", "log_gdp_pc_ppp", "tax_to_gdp", "internet_users_pct"]).copy()
    Xb = np.column_stack([np.ones(len(reg_b)), reg_b["log_gdp_pc_ppp"], reg_b["tax_to_gdp"], reg_b["internet_users_pct"]])
    res_b = ols_hc3(reg_b["aipi_total"].values, Xb, ["intercept", "log_gdp_pc_ppp", "tax_to_gdp", "internet_users_pct"])

    out = {
        "master_matched_imf_aipi": int(matched),
        "pca_n": int(len(p_df)),
        "pca_explained_variance_ratio": [round(float(v), 4) for v in pca.explained_variance_ratio_],
        "pca_pc1_loadings": {c: round(float(l), 4) for c, l in zip(pca_cols, pca.components_[0])},
        "kmeans_silhouette_scores": sil_scores,
        "ols_model_a_inflation": res_a,
        "ols_model_b_aipi_determinants": res_b,
    }
    with open(os.path.join(PROC_DIR, "master_empirical_results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print("\n--- Master Empirical Results (WDI + IMF AIPI) ---")
    print(json.dumps(out, indent=2))
    print("\n--- K=4 Cluster Means ---")
    print(p_df.groupby("cluster_k4")[["aipi_total", "tax_to_gdp", "inflation_cpi", "ict_service_exports_pct", "adaptive_capacity_pc1"]].mean().round(3).to_string())


if __name__ == "__main__":
    main()
