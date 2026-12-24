"""
Master TFSC-Grade Empirical, Econometric, ML & Simulation Engine
Integrates:
  1. ILO 2025 GenAI ISCO-08 Task/Occupation Exposure (3,265 tasks, 427 occs)
     x ILOSTAT EMP_TEMP_SEX_OCU_NB_A (ISCO-08 1-digit employment by country)
     -> Real country-level GenAI Exposure Index (2023 & 2025)
  2. IMF AI Preparedness Index (AIPI, 4 sub-pillars, 165 matched economies)
  3. World Bank WDI Cross-Section & 2015-2025 Panel (20+ indicators)

Produces:
  - data/processed/country_panel_tfsc_master.csv
  - data/processed/ilo_country_exposure_2025.csv
  - data/processed/panel_2015_2024_tfsc.csv
  - data/processed/tfsc_full_results.json
  - data/processed/tfsc_regime_country_list.csv
  - data/processed/tfsc_scenarios_2026_2035.csv
"""

import json
import os
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.metrics import silhouette_score, calinski_harabasz_score, davies_bouldin_score, adjusted_rand_score

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
PROC_DIR = os.path.join(BASE_DIR, "data", "processed")
os.makedirs(PROC_DIR, exist_ok=True)


# ------------------------------------------------------------------------------
# 1. Helper: Exact OLS + HC3 Robust SE + VIF Diagnostics
# ------------------------------------------------------------------------------
def compute_vifs(X_no_const: np.ndarray, names: list) -> dict:
    vifs = {}
    k = X_no_const.shape[1]
    if k < 2:
        return {n: 1.0 for n in names}
    for j in range(k):
        y_j = X_no_const[:, j]
        others = np.delete(X_no_const, j, axis=1)
        Xo = np.column_stack([np.ones(len(y_j)), others])
        beta = np.linalg.pinv(Xo.T @ Xo) @ (Xo.T @ y_j)
        resid = y_j - Xo @ beta
        denom = np.sum((y_j - y_j.mean()) ** 2)
        r2_j = 1.0 - np.sum(resid ** 2) / denom if denom > 0 else 0.0
        vifs[names[j]] = round(float(1.0 / max(1.0 - r2_j, 1e-9)), 3)
    return vifs


def ols_hc3(y: np.ndarray, X_no_const: np.ndarray, feat_names: list) -> dict:
    n = len(y)
    X = np.column_stack([np.ones(n), X_no_const])
    col_names = ["intercept"] + feat_names
    k = X.shape[1]
    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    resid = y - X @ beta
    h = np.clip(np.sum((X @ XtX_inv) * X, axis=1), 0.0, 0.9999)
    w = (resid / (1.0 - h)) ** 2
    cov_hc3 = XtX_inv @ (X.T @ (X * w[:, None])) @ XtX_inv
    se = np.sqrt(np.maximum(np.diag(cov_hc3), 1e-18))
    t_stats = beta / se
    p_vals = 2.0 * (1.0 - stats.t.cdf(np.abs(t_stats), df=max(n - k, 1)))
    ss_res = np.sum(resid ** 2)
    ss_tot = np.sum((y - y.mean()) ** 2)
    r2 = 1.0 - ss_res / ss_tot
    adj_r2 = 1.0 - (1.0 - r2) * (n - 1) / max(n - k, 1)
    return {
        "n": int(n),
        "r2": round(float(r2), 4),
        "adj_r2": round(float(adj_r2), 4),
        "vifs": compute_vifs(X_no_const, feat_names),
        "params": {
            nm: {
                "coef": round(float(b), 4),
                "se_hc3": round(float(s), 4),
                "t_stat": round(float(t), 3),
                "p_val": round(float(p), 5),
            }
            for nm, b, s, t, p in zip(col_names, beta, se, t_stats, p_vals)
        },
    }


def twoway_fe_clustered(df_p: pd.DataFrame, y_col: str, x_cols: list, entity_col="iso3", time_col="year") -> dict:
    """Two-Way Fixed Effects (entity + time demeaned via iterative projection) with entity-clustered SEs."""
    sub = df_p[[entity_col, time_col, y_col] + x_cols].dropna().copy()
    # Keep entities with >= 3 observations
    counts = sub.groupby(entity_col)[time_col].count()
    keep = counts[counts >= 3].index
    sub = sub[sub[entity_col].isin(keep)].copy()

    # Exact two-way dummy projection using entity demeaning + explicit time dummies
    entities = sub[entity_col].values
    years = sorted(sub[time_col].unique())[1:]  # drop first year as reference
    year_dummies = np.column_stack([(sub[time_col].values == yr).astype(float) for yr in years])
    raw_M = np.column_stack([sub[y_col].values, sub[x_cols].values, year_dummies])

    # Demean within entity
    ent_df = pd.DataFrame(raw_M)
    ent_df["_ent"] = entities
    demeaned = ent_df.groupby("_ent").transform(lambda g: g - g.mean()).values

    y = demeaned[:, 0]
    X_x = demeaned[:, 1:1 + len(x_cols)]
    X_yr = demeaned[:, 1 + len(x_cols):]
    X = np.column_stack([X_x, X_yr])

    n, k_x = len(y), len(x_cols)
    n_ent = sub[entity_col].nunique()
    k_eff = X.shape[1] + n_ent  # total parameters including entity FE

    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    resid = y - X @ beta

    # Entity-clustered sandwich covariance
    meat = np.zeros((X.shape[1], X.shape[1]))
    uniq_ent = sub[entity_col].unique()
    for e in uniq_ent:
        mask = (entities == e)
        score_e = X[mask].T @ resid[mask]
        meat += np.outer(score_e, score_e)

    # Small-sample cluster adjustment
    adj = (n_ent / max(n_ent - 1, 1)) * ((n - 1) / max(n - k_eff, 1))
    cov_cl = adj * (XtX_inv @ meat @ XtX_inv)
    se = np.sqrt(np.maximum(np.diag(cov_cl), 1e-18))

    ss_res = np.sum(resid ** 2)
    ss_tot = np.sum((y - y.mean()) ** 2)
    r2_within = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0

    params = {}
    for j, nm in enumerate(x_cols):
        t_val = beta[j] / se[j]
        p_val = 2.0 * (1.0 - stats.t.cdf(abs(t_val), df=max(n_ent - 1, 1)))
        params[nm] = {
            "coef": round(float(beta[j]), 4),
            "se_cluster": round(float(se[j]), 4),
            "t_stat": round(float(t_val), 3),
            "p_val": round(float(p_val), 5),
        }

    return {
        "n_obs": int(n),
        "n_countries": int(n_ent),
        "years": f"{int(sub[time_col].min())}-{int(sub[time_col].max())}",
        "r2_within": round(float(r2_within), 4),
        "params": params,
    }


# ------------------------------------------------------------------------------
# 2. Compute Real Country-Level ILO 2025 GenAI Occupational Exposure
# ------------------------------------------------------------------------------
def build_ilo_country_exposure() -> tuple:
    ilo_xlsx = os.path.join(RAW_DIR, "Final_Scores_ISCO08_Gmyrek_et_al_2025.xlsx")
    raw_tasks = pd.read_excel(ilo_xlsx)
    occ = raw_tasks.drop_duplicates("ISCO_08").copy()

    # Extract 1-digit ISCO-08 code (1..9)
    occ["isco1"] = occ["label1d"].astype(str).str.strip().str[0]
    occ = occ[occ["isco1"].isin([str(i) for i in range(1, 10)])].copy()

    # Indicator for Exposed (Gradients 1-4) and High Exposure (Gradients 3-4)
    p25 = occ["potential25"].astype(str)
    occ["is_exposed_25"] = p25.str.startswith("Exposed:").astype(float)
    occ["is_high_exp_25"] = p25.isin(["Exposed: Gradient 3", "Exposed: Gradient 4"]).astype(float)
    occ["is_minimal_25"] = (p25 == "Minimal Exposure").astype(float)

    # 1-digit occupational summary table (real data from 427 occupations / 3,265 tasks)
    isco1_scores = occ.groupby("isco1").agg(
        label1d=("label1d", "first"),
        n_occs_4d=("ISCO_08", "count"),
        mean_score_2023=("mean_score_2023", "mean"),
        mean_score_2025=("mean_score_2025", "mean"),
        sd_2025=("SD_2025", "mean"),
        exposed_share_25=("is_exposed_25", "mean"),
        high_exp_share_25=("is_high_exp_25", "mean"),
        minimal_share_25=("is_minimal_25", "mean"),
    ).reset_index()
    isco1_scores.to_csv(os.path.join(PROC_DIR, "ilo_isco08_1digit_scores.csv"), index=False)

    # Load ILOSTAT employment by ISCO-08 1-digit (EMP_TEMP_SEX_OCU_NB_A)
    emp_path = os.path.join(RAW_DIR, "ilostat_emp_isco08.csv")
    emp = pd.read_csv(emp_path)
    keep_codes = [f"OCU_ISCO08_{i}" for i in range(1, 10)]
    emp = emp[emp["classif1"].isin(keep_codes)].copy()
    emp["isco1"] = emp["classif1"].str.replace("OCU_ISCO08_", "", regex=False)
    emp["obs_value"] = pd.to_numeric(emp["obs_value"], errors="coerce")
    emp = emp.dropna(subset=["obs_value", "ref_area", "time"])

    # Keep latest year per country where at least 7 of 9 major ISCO groups are reported
    yr_counts = emp.groupby(["ref_area", "time"])["isco1"].nunique().reset_index(name="n_groups")
    yr_counts = yr_counts[yr_counts["n_groups"] >= 7]
    latest_yr = yr_counts.sort_values(["ref_area", "time"], ascending=[True, False]).drop_duplicates("ref_area")

    emp_latest = emp.merge(latest_yr[["ref_area", "time"]], on=["ref_area", "time"], how="inner")
    emp_latest = emp_latest.merge(isco1_scores, on="isco1", how="left")

    # Compute employment-weighted exposure metrics per country
    rows = []
    for iso3, g in emp_latest.groupby("ref_area"):
        tot = g["obs_value"].sum()
        if tot <= 0:
            continue
        w = g["obs_value"] / tot
        s25 = float(np.sum(w * g["mean_score_2025"]))
        s23 = float(np.sum(w * g["mean_score_2023"]))
        exp_sh = float(np.sum(w * g["exposed_share_25"])) * 100.0
        high_sh = float(np.sum(w * g["high_exp_share_25"])) * 100.0
        min_sh = float(np.sum(w * g["minimal_share_25"])) * 100.0
        # Major occupational group shares
        sh_map = {str(r["isco1"]): float(r["obs_value"] / tot * 100.0) for _, r in g.iterrows()}
        rows.append({
            "iso3": str(iso3).strip().upper(),
            "ilo_emp_year": int(g["time"].iloc[0]),
            "ilo_total_emp_k": round(float(tot), 1),
            "ilo_exp_score_2025": round(s25, 4),
            "ilo_exp_score_2023": round(s23, 4),
            "ilo_exp_delta_23_25": round(s25 - s23, 4),
            "ilo_exposed_emp_pct": round(exp_sh, 2),
            "ilo_high_exp_pct": round(high_sh, 2),
            "ilo_minimal_exp_pct": round(min_sh, 2),
            "ilo_mgr_prof_tech_pct": round(sh_map.get("1", 0) + sh_map.get("2", 0) + sh_map.get("3", 0), 2),
            "ilo_clerical_pct": round(sh_map.get("4", 0), 2),
            "ilo_service_sales_pct": round(sh_map.get("5", 0), 2),
            "ilo_agri_pct": round(sh_map.get("6", 0), 2),
        })

    ilo_country = pd.DataFrame(rows)
    ilo_country.to_csv(os.path.join(PROC_DIR, "ilo_country_exposure_2025.csv"), index=False)
    print(f"Computed real ILO 2025 country-level GenAI exposure: {len(ilo_country)} countries/areas")

    # Task-level summary metadata
    task_meta = {
        "total_tasks": int(len(raw_tasks)),
        "total_occ_4d": int(raw_tasks["ISCO_08"].nunique()),
        "mean_task_score_2023": round(float(pd.to_numeric(raw_tasks["score_2023"], errors="coerce").mean()), 4),
        "mean_task_score_2025": round(float(pd.to_numeric(raw_tasks["score_2025"], errors="coerce").mean()), 4),
        "occ_potential25_counts": occ["potential25"].value_counts().to_dict(),
        "isco1_table": isco1_scores.round(4).to_dict(orient="records"),
    }
    return ilo_country, task_meta


# ------------------------------------------------------------------------------
# 3. Assemble Latest Cross-Section & 2015-2025 Panel
# ------------------------------------------------------------------------------
def load_latest_wdi(name: str) -> pd.DataFrame:
    path = os.path.join(RAW_DIR, f"wb_{name}.csv")
    if not os.path.exists(path):
        return pd.DataFrame(columns=["iso3", name])
    df = pd.read_csv(path)
    if name not in df.columns:
        return pd.DataFrame(columns=["iso3", name])
    df = df.sort_values(["iso3", "year"], ascending=[True, False]).drop_duplicates("iso3", keep="first")
    return df[["iso3", name]]


def load_panel_wdi(name: str, col_rename=None) -> pd.DataFrame:
    path = os.path.join(RAW_DIR, f"wb_{name}.csv")
    if not os.path.exists(path):
        return pd.DataFrame(columns=["iso3", "year", col_rename or name])
    df = pd.read_csv(path)
    if col_rename and name in df.columns:
        df = df.rename(columns={name: col_rename})
    return df[["iso3", "year", col_rename or name]]


def build_datasets():
    base = pd.read_csv(os.path.join(PROC_DIR, "country_panel_master.csv"))
    extra_cols = [
        "vuln_empl_pct", "agr_empl_pct", "ind_empl_pct", "srv_empl_pct",
        "electricity_pct", "fixed_bb_per100", "broad_money_pct_gdp",
        "broad_money_growth", "gov_expense_pct_gdp", "gross_cap_form_pct",
        "tertiary_enroll", "urban_pct", "domestic_credit_pct", "fdi_inflows_pct",
    ]
    for c in extra_cols:
        ex = load_latest_wdi(c)
        if len(ex) > 0:
            base = base.merge(ex, on="iso3", how="left")

    ilo_country, task_meta = build_ilo_country_exposure()
    master = base.merge(ilo_country, on="iso3", how="left")
    master["log_gdp_pc_ppp"] = np.log(master["gdp_pc_ppp"].clip(lower=1.0))

    # Build 2015-2024 panel for Two-Way FE regression
    p_inf = load_panel_wdi("inflation_cpi_panel", "inflation_cpi")
    p_tax = load_panel_wdi("tax_to_gdp_panel", "tax_to_gdp")
    p_gdp = load_panel_wdi("gdp_pc_ppp_panel", "gdp_pc_ppp")
    p_gr = load_panel_wdi("gdp_growth_panel", "gdp_growth")
    p_m2g = load_panel_wdi("broad_money_growth", "broad_money_growth")
    p_m2 = load_panel_wdi("broad_money_pct_gdp", "broad_money_pct_gdp")
    p_exp = load_panel_wdi("gov_expense_pct_gdp", "gov_expense_pct_gdp")

    panel = p_inf.merge(p_tax, on=["iso3", "year"], how="left")
    for other in [p_gdp, p_gr, p_m2g, p_m2, p_exp]:
        if len(other) > 0:
            panel = panel.merge(other, on=["iso3", "year"], how="left")
    panel = panel[panel["year"] <= 2024].copy()
    panel["log_gdp_pc_ppp"] = np.log(panel["gdp_pc_ppp"].clip(lower=1.0))
    # Derive Δ(Broad Money / GDP) from panel when direct M2 growth endpoint times out
    panel = panel.sort_values(["iso3", "year"])
    if "broad_money_pct_gdp" in panel.columns:
        panel["delta_m2_gdp"] = panel.groupby("iso3")["broad_money_pct_gdp"].diff()
    # Restrict extreme hyperinflation outliers (>60%) for clean baseline estimation
    panel_trim = panel[(panel["inflation_cpi"] > -10) & (panel["inflation_cpi"] < 60)].copy()
    if "broad_money_growth" in panel_trim.columns:
        panel_trim = panel_trim[(panel_trim["broad_money_growth"].isna()) | ((panel_trim["broad_money_growth"] > -40) & (panel_trim["broad_money_growth"] < 120))]
    if "delta_m2_gdp" in panel_trim.columns:
        panel_trim = panel_trim[(panel_trim["delta_m2_gdp"].isna()) | (panel_trim["delta_m2_gdp"].abs() < 40)]

    master.to_csv(os.path.join(PROC_DIR, "country_panel_tfsc_master.csv"), index=False)
    panel.to_csv(os.path.join(PROC_DIR, "panel_2015_2024_tfsc.csv"), index=False)
    return master, panel_trim, task_meta


# ------------------------------------------------------------------------------
# 4. Numerically Solved Dynamic Simulation & 2026-2035 Scenario Forecasting
# ------------------------------------------------------------------------------
def simulate_scenarios_and_mc(cluster_summary: pd.DataFrame) -> tuple:
    """
    Solves the coupled dynamic system for Propositions 1-3 across 2026-2035 (10 years)
    for 4 scenarios x 2 representative regional archetypes (North AE & South LIC)
    plus a 1,000-run Monte Carlo sensitivity analysis of Proposition 1 wage paths.
    """
    rng = np.random.default_rng(42)
    T = 10
    dt = 0.25
    steps = int(T / dt) + 1
    t_grid = np.linspace(0, T, steps)

    # Proposition 1 Monte Carlo sensitivity (n=1,000 draws around parameter priors)
    n_mc = 1000
    sigma = rng.uniform(0.6, 1.8, n_mc)          # Task CES elasticity
    delta = rng.uniform(0.03, 0.12, n_mc)        # Annual AI displacement rate
    ell = rng.uniform(0.01, 0.08, n_mc)          # Crowding inflow rate into non-AI
    g_y = rng.uniform(0.015, 0.055, n_mc)        # Aggregate AI productivity growth
    rho_flex = rng.uniform(0.04, 0.11, n_mc)     # High task reinstatement (flexible market)
    rho_rigid = rng.uniform(0.005, 0.035, n_mc)  # Low task reinstatement (rigid market)

    dw_flex = (1.0 / sigma) * (g_y - ell) + ((sigma - 1.0) / sigma) * (rho_flex - delta)
    dw_rigid = (1.0 / sigma) * (g_y - ell) + ((sigma - 1.0) / sigma) * (rho_rigid - delta)
    p_comp_flex = float(np.mean(dw_flex < 0))
    p_comp_rigid = float(np.mean(dw_rigid < 0))

    # Build 2026-2035 trajectory table (annual) for 4 scenarios
    years = list(range(2026, 2036))
    scenarios = {
        "S1_Baseline": {"delta_N": 0.055, "rho_N": 0.042, "g_N": 0.028, "delta_S": 0.025, "rho_S": 0.018, "g_S": 0.025, "tau_transfer_S": 0.00, "theta_m_S": 0.0, "compute_boost_S": 0.00},
        "S2_Accelerated_AI": {"delta_N": 0.105, "rho_N": 0.048, "g_N": 0.050, "delta_S": 0.060, "rho_S": 0.015, "g_S": 0.016, "tau_transfer_S": 0.00, "theta_m_S": 0.0, "compute_boost_S": 0.00},
        "S3_Naive_Transfer_Reskill": {"delta_N": 0.085, "rho_N": 0.035, "g_N": 0.035, "delta_S": 0.050, "rho_S": 0.014, "g_S": 0.015, "tau_transfer_S": 0.06, "theta_m_S": 0.65, "compute_boost_S": 0.00},
        "S4_Institutional_Compute_CoDev": {"delta_N": 0.085, "rho_N": 0.075, "g_N": 0.048, "delta_S": 0.045, "rho_S": 0.048, "g_S": 0.044, "tau_transfer_S": 0.02, "theta_m_S": 0.05, "compute_boost_S": 0.025},
    }

    scen_rows = []
    eps_nt_S = 0.35   # Low non-tradable supply elasticity in South
    omega_nt = 0.45   # Non-tradable share in household basket
    for sname, p in scenarios.items():
        w_N, w_S, y_N, y_S = 100.0, 100.0, 100.0, 100.0
        for idx, yr in enumerate(years):
            if idx > 0:
                sig = 1.25
                ell_N = 0.45 * p["delta_N"] * (1.15 if sname == "S3_Naive_Transfer_Reskill" else 1.0)
                ell_S = 0.40 * p["delta_S"] * (1.15 if sname == "S3_Naive_Transfer_Reskill" else 1.0)
                dw_N_dt = (1 / sig) * (p["g_N"] - ell_N) + ((sig - 1) / sig) * (p["rho_N"] - p["delta_N"])
                dw_S_dt = (1 / sig) * (p["g_S"] - ell_S) + ((sig - 1) / sig) * (p["rho_S"] - p["delta_S"])
                # Non-tradable inflation erosion from deficit/money-financed transfer
                pi_nt_S = (p["theta_m_S"] * p["tau_transfer_S"]) / eps_nt_S
                erosion_S = omega_nt * pi_nt_S
                # External BPO terms-of-trade drag minus compute co-dev offset
                bpo_drag = 0.22 * p["delta_N"] - p["compute_boost_S"]
                w_N *= (1.0 + dw_N_dt)
                w_S *= (1.0 + dw_S_dt - erosion_S - 0.5 * max(bpo_drag, 0.0))
                y_N *= (1.0 + p["g_N"])
                y_S *= (1.0 + p["g_S"] + p["compute_boost_S"] - 0.35 * max(bpo_drag, 0.0))
            scen_rows.append({
                "scenario": sname,
                "year": yr,
                "real_wage_North": round(w_N, 2),
                "real_wage_South": round(w_S, 2),
                "real_gdp_North": round(y_N, 2),
                "real_gdp_South": round(y_S, 2),
                "north_south_income_ratio": round(y_N / y_S, 3),
            })

    scen_df = pd.DataFrame(scen_rows)
    scen_df.to_csv(os.path.join(PROC_DIR, "tfsc_scenarios_2026_2035.csv"), index=False)

    mc_summary = {
        "n_draws": n_mc,
        "prob_wage_compression_flexible": round(p_comp_flex, 4),
        "prob_wage_compression_rigid": round(p_comp_rigid, 4),
        "median_dw_flexible_pct": round(float(np.median(dw_flex) * 100), 3),
        "median_dw_rigid_pct": round(float(np.median(dw_rigid) * 100), 3),
        "p5_dw_rigid_pct": round(float(np.percentile(dw_rigid, 5) * 100), 3),
        "p95_dw_flexible_pct": round(float(np.percentile(dw_flex, 95) * 100), 3),
    }
    return scen_df, mc_summary


# ------------------------------------------------------------------------------
# 5. Main Execution Pipeline
# ------------------------------------------------------------------------------
def main():
    master, panel_trim, task_meta = build_datasets()
    print(f"Master table: {len(master)} economies | IMF AIPI: {master['aipi_total'].notna().sum()} | ILO 2025 Exposure: {master['ilo_exp_score_2025'].notna().sum()}")

    # --- A. Non-Tautological Adaptive Capacity PCA (WDI Only — no double-counting AIPI!) ---
    wdi_pca_cols = ["log_gdp_pc_ppp", "tax_to_gdp", "internet_users_pct", "electricity_pct", "rd_pct_gdp", "tertiary_enroll"]
    # Also compute a higher-coverage 4-pillar non-tautological PCA (no R&D missingness loss!)
    core_cols = ["log_gdp_pc_ppp", "tax_to_gdp", "electricity_pct", "internet_users_pct", "ilo_exposed_emp_pct"]
    c_df = master[["iso3", "country", "region", "income_level", "imf_group", "aipi_total", "inflation_cpi", "ict_service_exports_pct", "ilo_exp_score_2025", "ilo_exp_delta_23_25", "ilo_high_exp_pct"] + core_cols].dropna().copy()

    # Selection-bias diagnostics: Included (c_df) vs. Excluded sovereign economies
    inc_set = set(c_df["iso3"])
    sel_diag = {}
    for col in ["log_gdp_pc_ppp", "internet_users_pct", "electricity_pct", "inflation_cpi"]:
        v_in = master[master["iso3"].isin(inc_set)][col].dropna()
        v_out = master[~master["iso3"].isin(inc_set)][col].dropna()
        t_s, p_v = stats.ttest_ind(v_in, v_out, equal_var=False)
        sel_diag[col] = {
            "mean_included": round(float(v_in.mean()), 2),
            "mean_excluded": round(float(v_out.mean()), 2),
            "n_in": int(len(v_in)),
            "n_out": int(len(v_out)),
            "welch_t": round(float(t_s), 3),
            "p_val": round(float(p_v), 5),
        }

    # PCA on Adaptive Capacity (4 non-AIPI pillars) for clean orthogonal separation from ILO Exposure!
    ac_cols = ["log_gdp_pc_ppp", "tax_to_gdp", "electricity_pct", "internet_users_pct"]
    X_ac = StandardScaler().fit_transform(c_df[ac_cols].values)
    pca_ac = PCA(n_components=4)
    comps_ac = pca_ac.fit_transform(X_ac)
    if pca_ac.components_[0, 0] < 0:
        comps_ac[:, 0] = -comps_ac[:, 0]
        pca_ac.components_[0] = -pca_ac.components_[0]
    c_df["adaptive_cap_pc1"] = comps_ac[:, 0]
    c_df["adaptive_cap_pc2"] = comps_ac[:, 1]

    # Full 5D clustering space: Adaptive Capacity (4) + ILO Exposed Employment Share (1)
    X_cl = StandardScaler().fit_transform(c_df[core_cols].values)

    # Multi-metric validation k=2..6 + Bootstrap ARI Stability (50 resamples)
    cluster_metrics = {}
    rng = np.random.default_rng(42)
    for k in range(2, 7):
        km_full = KMeans(n_clusters=k, n_init=30, random_state=42).fit(X_cl)
        lbl_full = km_full.labels_
        # Bootstrap 80% subsample ARI stability
        aris = []
        n_sub = int(0.8 * len(X_cl))
        for _ in range(50):
            idx = rng.choice(len(X_cl), size=n_sub, replace=False)
            km_b = KMeans(n_clusters=k, n_init=15, random_state=int(rng.integers(0, 10000))).fit(X_cl[idx])
            aris.append(adjusted_rand_score(lbl_full[idx], km_b.labels_))
        # Agreement with Ward Hierarchical clustering
        ward_lbl = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(X_cl)
        ari_ward = adjusted_rand_score(lbl_full, ward_lbl)

        cluster_metrics[str(k)] = {
            "silhouette": round(float(silhouette_score(X_cl, lbl_full)), 4),
            "calinski_harabasz": round(float(calinski_harabasz_score(X_cl, lbl_full)), 2),
            "davies_bouldin": round(float(davies_bouldin_score(X_cl, lbl_full)), 4),
            "bootstrap_ari_mean": round(float(np.mean(aris)), 4),
            "bootstrap_ari_sd": round(float(np.std(aris)), 4),
            "kmeans_vs_ward_ari": round(float(ari_ward), 4),
        }

    # Fit final k=4 typology and label regimes deterministically by mean exposure & capacity
    km4 = KMeans(n_clusters=4, n_init=50, random_state=42).fit(X_cl)
    c_df["cluster_k4"] = km4.labels_

    c_sum = c_df.groupby("cluster_k4").agg(
        n=("iso3", "count"),
        mean_exp_pct=("ilo_exposed_emp_pct", "mean"),
        mean_exp_score25=("ilo_exp_score_2025", "mean"),
        mean_tax_gdp=("tax_to_gdp", "mean"),
        mean_log_gdp=("log_gdp_pc_ppp", "mean"),
        mean_elec=("electricity_pct", "mean"),
        mean_internet=("internet_users_pct", "mean"),
        mean_inflation=("inflation_cpi", "mean"),
        mean_aipi=("aipi_total", "mean"),
        mean_pc1=("adaptive_cap_pc1", "mean"),
        mean_ict_exp=("ict_service_exports_pct", "mean"),
    ).round(3)

    # Save country-level regime list
    c_df.sort_values(["cluster_k4", "ilo_exposed_emp_pct"], ascending=[True, False]).to_csv(
        os.path.join(PROC_DIR, "tfsc_regime_country_list.csv"), index=False
    )

    # --- B. Cross-Sectional Exposure Regression (Non-Tautological!) ---
    exp_cols = ["log_gdp_pc_ppp", "tertiary_enroll", "electricity_pct", "urban_pct", "ict_service_exports_pct"]
    e_sub = master[["ilo_exposed_emp_pct"] + exp_cols].dropna()
    ols_exp = ols_hc3(e_sub["ilo_exposed_emp_pct"].values, e_sub[exp_cols].values, exp_cols)

    # Also test adding vulnerable employment if downloaded
    ols_exp_vuln = None
    if "vuln_empl_pct" in master.columns and master["vuln_empl_pct"].notna().sum() > 50:
        ev_cols = ["log_gdp_pc_ppp", "vuln_empl_pct", "tertiary_enroll", "urban_pct"]
        ev_sub = master[["ilo_exposed_emp_pct"] + ev_cols].dropna()
        ols_exp_vuln = ols_hc3(ev_sub["ilo_exposed_emp_pct"].values, ev_sub[ev_cols].values, ev_cols)

    # --- C. Two-Way Fixed Effects Panel Regression on Inflation (2015-2024) ---
    fe_cols = ["tax_to_gdp", "gdp_growth", "log_gdp_pc_ppp"]
    if "broad_money_growth" in panel_trim.columns and panel_trim["broad_money_growth"].notna().sum() > 200:
        fe_cols = ["broad_money_growth"] + fe_cols
    elif "delta_m2_gdp" in panel_trim.columns and panel_trim["delta_m2_gdp"].notna().sum() > 200:
        fe_cols = ["delta_m2_gdp"] + fe_cols
    fe_inflation = twoway_fe_clustered(panel_trim, "inflation_cpi", fe_cols)

    # Cross-section non-tautological check: R&D % GDP ~ log_gdp + tax + tertiary_enroll
    rd_cols = ["log_gdp_pc_ppp", "tax_to_gdp", "tertiary_enroll", "fixed_bb_per100"]
    r_sub = master[["rd_pct_gdp"] + rd_cols].dropna()
    ols_rd = ols_hc3(r_sub["rd_pct_gdp"].values, r_sub[rd_cols].values, rd_cols)

    # --- D. ILO Exposure summary by Income Group ---
    ilo_inc_sum = master.dropna(subset=["ilo_exposed_emp_pct", "income_level"]).groupby("income_level").agg(
        n=("iso3", "count"),
        mean_score_2025=("ilo_exp_score_2025", "mean"),
        mean_score_2023=("ilo_exp_score_2023", "mean"),
        mean_exposed_pct=("ilo_exposed_emp_pct", "mean"),
        mean_high_exp_pct=("ilo_high_exp_pct", "mean"),
        mean_clerical_pct=("ilo_clerical_pct", "mean"),
        mean_agri_pct=("ilo_agri_pct", "mean"),
    ).round(3)
    ilo_inc_sum.to_csv(os.path.join(PROC_DIR, "ilo_exposure_by_income.csv"))

    # --- E. Monte Carlo & 2026-2035 Scenario Forecasts ---
    scen_df, mc_summary = simulate_scenarios_and_mc(c_sum)

    # Save complete structured JSON
    results = {
        "counts": {
            "wdi_economies": int(len(master)),
            "imf_aipi_matched": int(master["aipi_total"].notna().sum()),
            "ilo_country_exposure_matched": int(master["ilo_exposed_emp_pct"].notna().sum()),
            "full_clustering_complete_cases": int(len(c_df)),
        },
        "ilo_task_meta": task_meta,
        "ilo_by_income_group": ilo_inc_sum.to_dict(orient="index"),
        "selection_bias_diagnostics": sel_diag,
        "pca_adaptive_capacity_wdi_only": {
            "n": int(len(c_df)),
            "cols": ac_cols,
            "explained_variance_ratio": [round(float(v), 4) for v in pca_ac.explained_variance_ratio_],
            "eigenvalues": [round(float(v), 4) for v in pca_ac.explained_variance_],
            "pc1_loadings": {c: round(float(l), 4) for c, l in zip(ac_cols, pca_ac.components_[0])},
        },
        "clustering_metrics_k2_to_k6": cluster_metrics,
        "k4_cluster_summary": c_sum.to_dict(orient="index"),
        "ols_ilo_exposure_determinants": ols_exp,
        "ols_ilo_exposure_with_informality": ols_exp_vuln,
        "ols_rd_reinstatement_capacity": ols_rd,
        "twoway_fe_panel_inflation": fe_inflation,
        "monte_carlo_prop1": mc_summary,
    }
    with open(os.path.join(PROC_DIR, "tfsc_full_results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print("\n================ TFSC FULL RESULTS SUMMARY ================")
    print(f"ILO Matched: {results['counts']['ilo_country_exposure_matched']} | Clustering Complete Cases: {results['counts']['full_clustering_complete_cases']}")
    print("\n--- ILO 2025 Exposure by World Bank Income Group ---")
    print(ilo_inc_sum.to_string())
    print("\n--- K=2..6 Multi-Metric Cluster Validation ---")
    print(pd.DataFrame(cluster_metrics).T.to_string())
    print("\n--- K=4 Cluster Means ---")
    print(c_sum.to_string())
    print("\n--- Two-Way FE Panel: Inflation ---")
    print(json.dumps(fe_inflation, indent=2))
    print("\n--- OLS: ILO Exposed Emp % Determinants ---")
    print(json.dumps(ols_exp, indent=2))
    if ols_exp_vuln:
        print("\n--- OLS: ILO Exposed Emp % + Informality ---")
        print(json.dumps(ols_exp_vuln, indent=2))
    print("\n--- OLS: R&D Reinstatement Capacity ---")
    print(json.dumps(ols_rd, indent=2))
    print("\n--- Monte Carlo Prop 1 ---")
    print(json.dumps(mc_summary, indent=2))


if __name__ == "__main__":
    main()
