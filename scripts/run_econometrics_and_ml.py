"""
Quantitative Data Science & Econometric Analysis on the World Bank WDI Panel
(data/processed/country_panel_wdi.csv):
  1. Standardized PCA to construct an objective Adaptive Capacity Index (no arbitrary weights).
  2. K-Means clustering (k=4) with Silhouette score validation.
  3. OLS regressions with HC3 heteroskedasticity-robust standard errors:
       - inflation_cpi ~ tax_to_gdp + log_gdp_pc_ppp + internet_users_pct
       - log_rd_pct_gdp ~ log_gdp_pc_ppp + internet_users_pct + tax_to_gdp
  4. Saves numeric results to data/processed/empirical_results.json and cluster CSV.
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
PROC_DIR = os.path.join(BASE_DIR, "data", "processed")
CSV_PATH = os.path.join(PROC_DIR, "country_panel_wdi.csv")


def ols_hc3(y: np.ndarray, X: np.ndarray, col_names: list):
    """Exact OLS with MacKinnon-White HC3 heteroskedasticity-robust SEs."""
    n, k = X.shape
    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    resid = y - X @ beta
    h = np.sum((X @ XtX_inv) * X, axis=1)
    h = np.clip(h, 0.0, 0.9999)
    # HC3 sandwich covariance
    w = (resid / (1.0 - h)) ** 2
    meat = X.T @ (X * w[:, None])
    cov_hc3 = XtX_inv @ meat @ XtX_inv
    se = np.sqrt(np.diag(cov_hc3))
    t_stats = beta / se
    ss_res = np.sum(resid ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    r2 = 1.0 - ss_res / ss_tot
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


def main():
    df = pd.read_csv(CSV_PATH)
    df["log_gdp_pc_ppp"] = np.log(df["gdp_pc_ppp"].clip(lower=1.0))

    # 1. PCA Adaptive Capacity Index (4 core pillars with strong coverage)
    pca_cols = ["tax_to_gdp", "log_gdp_pc_ppp", "internet_users_pct", "rd_pct_gdp"]
    pca_df = df[["iso3", "country", "income_level", "inflation_cpi", "ict_service_exports_pct"] + pca_cols].dropna().copy()

    scaler = StandardScaler()
    X_std = scaler.fit_transform(pca_df[pca_cols].values)

    pca = PCA(n_components=4)
    comps = pca.fit_transform(X_std)
    # Ensure PC1 loads positively on GDP/Internet/R&D
    if pca.components_[0, 1] < 0:
        comps[:, 0] = -comps[:, 0]
        pca.components_[0] = -pca.components_[0]

    pca_df["adaptive_capacity_pc1"] = comps[:, 0]
    pca_df["pc2"] = comps[:, 1]

    # 2. K-Means clustering (k=4) + Silhouette check across k=2..6
    sil_scores = {}
    for k in range(2, 7):
        km_k = KMeans(n_clusters=k, n_init=25, random_state=42).fit(X_std)
        sil_scores[str(k)] = round(float(silhouette_score(X_std, km_k.labels_)), 4)

    km4 = KMeans(n_clusters=4, n_init=25, random_state=42).fit(X_std)
    pca_df["cluster_k4"] = km4.labels_

    cluster_summary = (
        pca_df.groupby("cluster_k4")[pca_cols + ["inflation_cpi", "ict_service_exports_pct", "adaptive_capacity_pc1"]]
        .agg(["count", "mean"])
        .round(2)
    )
    pca_df.to_csv(os.path.join(PROC_DIR, "wdi_pca_clusters.csv"), index=False)

    # 3. OLS Regressions (HC3 robust SEs)
    # Model A: CPI Inflation (capped to |inf|<50 to avoid hyperinflation outliers)
    reg_a = df.dropna(subset=["inflation_cpi", "tax_to_gdp", "log_gdp_pc_ppp", "internet_users_pct"]).copy()
    reg_a = reg_a[(reg_a["inflation_cpi"] > -5) & (reg_a["inflation_cpi"] < 50)]
    Xa = np.column_stack([
        np.ones(len(reg_a)),
        reg_a["tax_to_gdp"].values,
        reg_a["log_gdp_pc_ppp"].values,
        reg_a["internet_users_pct"].values,
    ])
    res_a = ols_hc3(
        reg_a["inflation_cpi"].values,
        Xa,
        ["intercept", "tax_to_gdp", "log_gdp_pc_ppp", "internet_users_pct"],
    )

    # Model B: R&D (% GDP) as task-reinstatement capacity
    reg_b = df.dropna(subset=["rd_pct_gdp", "log_gdp_pc_ppp", "internet_users_pct", "tax_to_gdp"]).copy()
    Xb = np.column_stack([
        np.ones(len(reg_b)),
        reg_b["log_gdp_pc_ppp"].values,
        reg_b["internet_users_pct"].values,
        reg_b["tax_to_gdp"].values,
    ])
    res_b = ols_hc3(
        reg_b["rd_pct_gdp"].values,
        Xb,
        ["intercept", "log_gdp_pc_ppp", "internet_users_pct", "tax_to_gdp"],
    )

    results = {
        "pca_n": int(len(pca_df)),
        "pca_explained_variance_ratio": [round(float(v), 4) for v in pca.explained_variance_ratio_],
        "pca_pc1_loadings": {c: round(float(l), 4) for c, l in zip(pca_cols, pca.components_[0])},
        "kmeans_silhouette_scores": sil_scores,
        "ols_model_a_inflation": res_a,
        "ols_model_b_rd_intensity": res_b,
    }

    out_json = os.path.join(PROC_DIR, "empirical_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(json.dumps(results, indent=2))
    print("\n--- K=4 Cluster Means ---")
    print(pca_df.groupby("cluster_k4")[["tax_to_gdp", "log_gdp_pc_ppp", "internet_users_pct", "rd_pct_gdp", "inflation_cpi", "adaptive_capacity_pc1"]].mean().round(2).to_string())


if __name__ == "__main__":
    main()
