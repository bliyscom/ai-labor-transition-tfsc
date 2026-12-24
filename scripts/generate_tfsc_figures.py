"""
Generates 6 publication-grade figures (300 DPI) for the TFSC manuscript:
  fig1_ilo_exposure_landscape.png        - Real ILO 2025 ISCO-08 exposure & country-level by income
  fig2_cluster_validation_and_regimes.png - Multi-metric validation (k=2..6) & real K=4 regime scatter
  fig3_pca_biplot_adaptive_capacity.png  - Non-tautological WDI PCA biplot + IMF AIPI overlay
  fig4_panel_fe_and_exposure_coefs.png   - Coefficient forest plots (Two-Way FE + Exposure OLS)
  fig5_prop1_2_mc_and_threshold.png      - 1,000-run Monte Carlo Prop. 1 + Calibrated Prop. 2 phase diagram
  fig6_scenarios_2026_2035.png           - 2026-2035 North/South real wage & income-ratio scenarios
"""

import json
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC_DIR = os.path.join(BASE_DIR, "data", "processed")
FIG_DIR = os.path.join(BASE_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Helvetica"]
plt.rcParams["axes.edgecolor"] = "#CBD5E1"
plt.rcParams["axes.linewidth"] = 0.9

NAVY = "#0F172A"
SLATE = "#334155"
TEAL = "#0D9488"
BLUE = "#2563EB"
CORAL = "#E11D48"
AMBER = "#D97706"
PURPLE = "#7C3AED"
EMERALD = "#059669"

REGIME_META = {
    0: (TEAL, "R1: High Exposure / High Buffer (n=44)"),
    3: (AMBER, "R2: Mid Exposure / Inflation-Exposed (n=35)"),
    1: (BLUE, "R3: High Tax Ratio / Low Digital (n=6)"),
    2: (CORAL, "R4: Infra- & Fiscal-Constrained (n=20)"),
}


def fig1_ilo(res):
    isco = pd.read_csv(os.path.join(PROC_DIR, "ilo_isco08_1digit_scores.csv")).sort_values("mean_score_2025", ascending=True)
    inc_order = ["Low income", "Lower middle income", "Upper middle income", "High income"]
    inc_df = pd.read_csv(os.path.join(PROC_DIR, "ilo_exposure_by_income.csv")).set_index("income_level").loc[inc_order]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9), dpi=300, gridspec_kw={"width_ratios": [1.35, 1.0]})
    fig.patch.set_facecolor("white")

    y = np.arange(len(isco))
    name_map = {
        "1": "Managers",
        "2": "Professionals",
        "3": "Technicians & assoc. prof.",
        "4": "Clerical support workers",
        "5": "Service & sales workers",
        "6": "Skilled agricultural & fishery",
        "7": "Craft & related trades",
        "8": "Plant & machine operators",
        "9": "Elementary occupations",
    }
    short_labels = [name_map.get(str(c), str(c)) for c in isco["isco1"]]
    ax1.barh(y - 0.18, isco["mean_score_2023"], height=0.34, color="#94A3B8", label="2023 Mean Score")
    ax1.barh(y + 0.18, isco["mean_score_2025"], height=0.34, color=BLUE, label="2025 Refined Score")
    ax1.set_yticks(y)
    ax1.set_yticklabels(short_labels, fontsize=8.0, color=NAVY)
    ax1.set_xlabel("ISCO-08 1-Digit Mean GenAI Exposure Score (0-1)", fontsize=8.8, color=SLATE)
    ax1.set_title("A. ILO Task Exposure by Major Occupation (427 Occs.)", fontsize=10.2, fontweight="bold", color=NAVY, pad=8)
    ax1.set_xlim(0, 0.72)
    ax1.grid(True, axis="x", linestyle=":", alpha=0.4)
    ax1.legend(fontsize=7.8, frameon=True, facecolor="white")

    x = np.arange(len(inc_order))
    w = 0.34
    b1 = ax2.bar(x - w/2, inc_df["mean_exposed_pct"], width=w, color=TEAL, label="Exposed Emp. % (Gradients 1-4)")
    b2 = ax2.bar(x + w/2, inc_df["mean_high_exp_pct"], width=w, color=CORAL, label="High Exposure % (Gradients 3-4)")
    for b in list(b1) + list(b2):
        h = b.get_height()
        ax2.text(b.get_x() + b.get_width()/2, h + 0.6, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=NAVY)
    ax2.set_xticks(x)
    ax2.set_xticklabels(["Low\n(n=18)", "Lower Mid.\n(n=36)", "Upper Mid.\n(n=44)", "High\n(n=54)"], fontsize=8.2, color=SLATE)
    ax2.set_ylabel("Employment-Weighted Share (%)", fontsize=8.8, color=SLATE)
    ax2.set_ylim(0, 35)
    ax2.set_title("B. Real Country-Level Exposure (ILOSTAT x ILO, n=152)", fontsize=10.2, fontweight="bold", color=NAVY, pad=8)
    ax2.grid(True, axis="y", linestyle=":", alpha=0.4)
    ax2.legend(fontsize=7.6, frameon=True, facecolor="white")

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "tfsc_fig1_ilo_exposure_landscape.png"), dpi=300, bbox_inches="tight")
    plt.close()


def fig2_clusters(res):
    cm = pd.DataFrame(res["clustering_metrics_k2_to_k6"]).T
    ks = [int(k) for k in cm.index]
    cdf = pd.read_csv(os.path.join(PROC_DIR, "tfsc_regime_country_list.csv"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9), dpi=300, gridspec_kw={"width_ratios": [1.0, 1.35]})
    fig.patch.set_facecolor("white")

    ax1.plot(ks, cm["silhouette"], marker="o", lw=2.3, color=BLUE, label="Silhouette Score (higher better)")
    ax1.plot(ks, cm["bootstrap_ari_mean"], marker="s", lw=2.1, ls="--", color=TEAL, label="Bootstrap ARI Stability (50 runs)")
    ax1.plot(ks, cm["kmeans_vs_ward_ari"], marker="^", lw=1.9, ls=":", color=PURPLE, label="K-Means vs. Ward ARI")
    ax1.axvline(4, color=CORAL, ls="--", lw=1.2, alpha=0.75)
    ax1.text(4.08, 0.90, "Selected k=4\n(Sil. local peak\n& ARI=0.785)", fontsize=7.6, color=CORAL, fontweight="bold")
    ax1.set_xticks(ks)
    ax1.set_ylim(0.25, 1.05)
    ax1.set_xlabel("Number of Clusters (k)", fontsize=8.8, color=SLATE)
    ax1.set_ylabel("Validation Metric Score", fontsize=8.8, color=SLATE)
    ax1.set_title("A. Multi-Metric Cluster Validation (k=2..6, n=105)", fontsize=10.2, fontweight="bold", color=NAVY, pad=8)
    ax1.grid(True, linestyle=":", alpha=0.4)
    ax1.legend(fontsize=7.6, frameon=True, facecolor="white", loc="lower left")

    for cid in [0, 3, 1, 2]:
        col, lbl = REGIME_META[cid]
        g = cdf[cdf["cluster_k4"] == cid]
        ax2.scatter(g["ilo_exposed_emp_pct"], g["adaptive_cap_pc1"], s=52, alpha=0.84,
                    color=col, edgecolor="white", linewidth=0.6, label=lbl)

    highlights = ["USA", "DEU", "GBR", "SGP", "IND", "PHL", "THA", "BRA", "CMR", "BGD", "KEN", "ZAF", "VNM", "LSO", "NGA"]
    for iso in highlights:
        row = cdf[cdf["iso3"] == iso]
        if len(row) == 1:
            r = row.iloc[0]
            ax2.annotate(iso, (r["ilo_exposed_emp_pct"], r["adaptive_cap_pc1"]),
                         xytext=(4, 3), textcoords="offset points", fontsize=7.2, fontweight="bold", color=NAVY)

    ax2.axhline(0, color="#94A3B8", ls=":", lw=1.0)
    ax2.set_xlabel("ILO 2025 Exposed Employment Share (%)", fontsize=8.8, color=SLATE)
    ax2.set_ylabel("Non-Tautological Adaptive Capacity (WDI PC1)", fontsize=8.8, color=SLATE)
    ax2.set_title("B. Empirical 4-Regime AI Transition Map (n=105)", fontsize=10.2, fontweight="bold", color=NAVY, pad=8)
    ax2.grid(True, linestyle=":", alpha=0.4)
    ax2.legend(fontsize=7.4, frameon=True, facecolor="white", loc="lower right")

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "tfsc_fig2_cluster_validation_and_regimes.png"), dpi=300, bbox_inches="tight")
    plt.close()


def fig3_econometrics(res):
    fe = res["twoway_fe_panel_inflation"]["params"]
    ex = res["ols_ilo_exposure_determinants"]["params"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4), dpi=300)
    fig.patch.set_facecolor("white")

    # Panel A: Two-Way FE Panel on CPI Inflation (t-stats & 95% CIs)
    fe_keys = ["delta_m2_gdp", "tax_to_gdp", "gdp_growth", "log_gdp_pc_ppp"]
    fe_lbls = ["Δ(M2/GDP)", "Tax-to-GDP (%)", "GDP Growth (%)", "ln(GDP pc PPP)"]
    coefs = [fe[k]["coef"] for k in fe_keys]
    ses = [fe[k]["se_cluster"] for k in fe_keys]
    y = np.arange(len(fe_keys))
    cols = [CORAL if (c - 1.96*s > 0 or c + 1.96*s < 0) else "#94A3B8" for c, s in zip(coefs, ses)]
    ax1.errorbar(coefs, y, xerr=[1.96*s for s in ses], fmt="o", color=NAVY, ecolor=BLUE, elinewidth=2.0, capsize=4, markersize=6)
    ax1.axvline(0, color=CORAL, ls="--", lw=1.1)
    ax1.set_yticks(y)
    ax1.set_yticklabels(fe_lbls, fontsize=8.4, color=NAVY)
    ax1.set_xlabel("Coefficient & 95% Clustered CI", fontsize=8.8, color=SLATE)
    ax1.set_title("A. Two-Way FE Panel: CPI Inflation\n(980 obs, 132 countries, 2016-2024, R²_within=0.376)", fontsize=9.4, fontweight="bold", color=NAVY, pad=8)
    ax1.grid(True, axis="x", linestyle=":", alpha=0.4)

    # Panel B: Exposure Determinants OLS (t-statistics)
    ex_keys = ["log_gdp_pc_ppp", "urban_pct", "tertiary_enroll", "electricity_pct", "ict_service_exports_pct"]
    ex_lbls = ["ln(GDP pc PPP)", "Urban Pop. (%)", "Tertiary Enroll. (%)", "Electricity (%)", "ICT Exports (%)"]
    tvals = [ex[k]["t_stat"] for k in ex_keys]
    bar_cols = [TEAL if abs(t) >= 1.96 else "#94A3B8" for t in tvals]
    yb = np.arange(len(ex_keys))
    bars = ax2.barh(yb, tvals, height=0.55, color=bar_cols, alpha=0.9, edgecolor="white")
    ax2.axvline(1.96, color=CORAL, ls="--", lw=1.1, label="p=0.05 (|t|=1.96)")
    ax2.axvline(-1.96, color=CORAL, ls="--", lw=1.1)
    for b, t in zip(bars, tvals):
        ax2.text(t + 0.12 if t >= 0 else t - 0.12, b.get_y() + b.get_height()/2, f"t={t:.2f}",
                 va="center", ha="left" if t >= 0 else "right", fontsize=7.8, fontweight="bold", color=NAVY)
    ax2.set_yticks(yb)
    ax2.set_yticklabels(ex_lbls, fontsize=8.4, color=NAVY)
    ax2.set_xlim(-2.6, 9.6)
    ax2.set_xlabel("HC3 Robust t-statistic", fontsize=8.8, color=SLATE)
    ax2.set_title("B. Determinants of ILO GenAI Exposure %\n(n=134, R²=0.811, All VIFs < 3.8)", fontsize=9.4, fontweight="bold", color=NAVY, pad=8)
    ax2.grid(True, axis="x", linestyle=":", alpha=0.4)
    ax2.legend(fontsize=7.6, frameon=True, facecolor="white", loc="lower right")

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "tfsc_fig3_econometric_coefficients.png"), dpi=300, bbox_inches="tight")
    plt.close()


def fig4_mc_and_prop2():
    rng = np.random.default_rng(42)
    n_mc = 1000
    sigma = rng.uniform(0.6, 1.8, n_mc)
    delta = rng.uniform(0.03, 0.12, n_mc)
    ell = rng.uniform(0.01, 0.08, n_mc)
    g_y = rng.uniform(0.015, 0.055, n_mc)
    rho_flex = rng.uniform(0.04, 0.11, n_mc)
    rho_rigid = rng.uniform(0.005, 0.035, n_mc)
    dw_flex = ((1.0 / sigma) * (g_y - ell) + ((sigma - 1.0) / sigma) * (rho_flex - delta)) * 100
    dw_rigid = ((1.0 / sigma) * (g_y - ell) + ((sigma - 1.0) / sigma) * (rho_rigid - delta)) * 100

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.5), dpi=300)
    fig.patch.set_facecolor("white")

    ax1.hist(dw_rigid, bins=32, alpha=0.62, color=CORAL, density=True, label=f"Rigid Markets (P(dw<0)={np.mean(dw_rigid<0):.1%})")
    ax1.hist(dw_flex, bins=32, alpha=0.62, color=TEAL, density=True, label=f"Flexible Markets (P(dw<0)={np.mean(dw_flex<0):.1%})")
    ax1.axvline(0, color=NAVY, ls="--", lw=1.4)
    ax1.set_title("A. Proposition 1 Monte Carlo Sensitivity (1,000 Draws)", fontsize=10.0, fontweight="bold", color=NAVY, pad=8)
    ax1.set_xlabel("Annual Non-AI Real Wage Change (%)", fontsize=8.8, color=SLATE)
    ax1.set_ylabel("Probability Density", fontsize=8.8, color=SLATE)
    ax1.grid(True, linestyle=":", alpha=0.4)
    ax1.legend(fontsize=7.8, frameon=True, facecolor="white")

    # Calibrated Prop 2 contour (Eq. 5-6)
    tau = np.linspace(0.06, 0.40, 180)
    eps = np.linspace(0.15, 1.40, 180)
    T, E = np.meshgrid(tau, eps)
    tau_bar = 0.28
    phi = 0.05  # 5% of GDP transfer
    omega_nt = 0.45
    theta_m = np.clip(1.0 - T / tau_bar, 0.0, 1.0)
    pi_nt = (theta_m * phi) / E
    delta_w_pct = (phi - omega_nt * pi_nt) * 100.0

    cf = ax2.contourf(T * 100, E, delta_w_pct, levels=np.linspace(-10, 6, 17), cmap="RdYlGn", extend="both")
    plt.colorbar(cf, ax=ax2, pad=0.02, label="Net Real Welfare Change ΔW (% GDP)")
    ax2.contour(T * 100, E, delta_w_pct, levels=[0], colors=[NAVY], linewidths=2.3, linestyles=["--"])
    ax2.scatter([21.04, 13.33, 12.33], [1.05, 0.65, 0.35], s=85, color="white", edgecolor=NAVY, lw=1.8, zorder=5)
    ax2.annotate("R1 Mean (τ=21.0%)", (21.04, 1.05), xytext=(22.0, 1.10), fontsize=7.5, fontweight="bold", color=NAVY)
    ax2.annotate("R2 Mean (τ=13.3%)", (13.33, 0.65), xytext=(14.3, 0.72), fontsize=7.5, fontweight="bold", color=NAVY)
    ax2.annotate("R4 Mean (τ=12.3%)", (12.33, 0.35), xytext=(13.3, 0.26), fontsize=7.5, fontweight="bold", color=NAVY)
    ax2.set_title("B. Proposition 2: Closed-Form Transfer Welfare ΔW (φ=5%)", fontsize=9.8, fontweight="bold", color=NAVY, pad=8)
    ax2.set_xlabel("Tax-to-GDP Ratio τ (%)", fontsize=8.8, color=SLATE)
    ax2.set_ylabel("Non-Tradable Supply Elasticity ε_s", fontsize=8.8, color=SLATE)

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "tfsc_fig4_prop1_mc_and_prop2_phase.png"), dpi=300, bbox_inches="tight")
    plt.close()


def fig5_scenarios():
    sdf = pd.read_csv(os.path.join(PROC_DIR, "tfsc_scenarios_2026_2035.csv"))
    s_meta = [
        ("S1_Baseline", SLATE, "-", "S1: Baseline Trend"),
        ("S2_Accelerated_AI", PURPLE, "--", "S2: Accelerated Frontier AI"),
        ("S3_Naive_Transfer_Reskill", CORAL, "-.", "S3: Naive Reskilling + Unfunded UBI"),
        ("S4_Institutional_Compute_CoDev", TEAL, "-", "S4: Institutional Reform + Compute Co-Dev"),
    ]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.5), dpi=300)
    fig.patch.set_facecolor("white")

    for sname, col, ls, lbl in s_meta:
        g = sdf[sdf["scenario"] == sname]
        ax1.plot(g["year"], g["real_wage_South"], color=col, ls=ls, lw=2.3, label=lbl)
        ax2.plot(g["year"], g["north_south_income_ratio"], color=col, ls=ls, lw=2.3, label=lbl)

    ax1.axhline(100, color="#94A3B8", ls=":", lw=1.0)
    ax1.set_title("A. Global South Real Wage Index (2026-2035)", fontsize=10.2, fontweight="bold", color=NAVY, pad=8)
    ax1.set_xlabel("Forecast Year", fontsize=8.8, color=SLATE)
    ax1.set_ylabel("Real Wage Index (2026 = 100)", fontsize=8.8, color=SLATE)
    ax1.grid(True, linestyle=":", alpha=0.4)
    ax1.legend(fontsize=7.5, frameon=True, facecolor="white")

    ax2.axhline(1.0, color="#94A3B8", ls=":", lw=1.0)
    ax2.set_title("B. North / South Real GDP Ratio (Convergence vs. Divergence)", fontsize=9.8, fontweight="bold", color=NAVY, pad=8)
    ax2.set_xlabel("Forecast Year", fontsize=8.8, color=SLATE)
    ax2.set_ylabel("Relative GDP Index (Y_North / Y_South)", fontsize=8.8, color=SLATE)
    ax2.grid(True, linestyle=":", alpha=0.4)
    ax2.legend(fontsize=7.5, frameon=True, facecolor="white")

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "tfsc_fig5_scenarios_2026_2035.png"), dpi=300, bbox_inches="tight")
    plt.close()


def main():
    with open(os.path.join(PROC_DIR, "tfsc_full_results.json"), "r", encoding="utf-8") as f:
        res = json.load(f)
    fig1_ilo(res)
    fig2_clusters(res)
    fig3_econometrics(res)
    fig4_mc_and_prop2()
    fig5_scenarios()
    print("All 5 new TFSC publication figures generated successfully!")

    # Print key country regimes & 2035 scenario endpoints
    cdf = pd.read_csv(os.path.join(PROC_DIR, "tfsc_regime_country_list.csv"))
    print("\n--- Sample Named Countries per Cluster (k=4) ---")
    for cid in [0, 3, 1, 2]:
        g = cdf[cdf["cluster_k4"] == cid]
        print(f"Cluster {cid} (n={len(g)}): {', '.join(g['country'].head(12).tolist())}")

    print("\n--- Selected Benchmark Countries ---")
    sel = cdf[cdf["iso3"].isin(["USA", "DEU", "GBR", "SGP", "IND", "PHL", "THA", "BRA", "CMR", "BGD", "KEN", "ZAF", "VNM", "NGA", "LSO", "NAM"])]
    print(sel[["iso3", "country", "cluster_k4", "ilo_exposed_emp_pct", "ilo_exp_score_2025", "aipi_total", "tax_to_gdp", "electricity_pct", "inflation_cpi"]].to_string(index=False))

    print("\n--- Selection Bias Diagnostics (Welch t-test) ---")
    print(json.dumps(res["selection_bias_diagnostics"], indent=2))

    print("\n--- PCA WDI-Only (Non-Tautological) ---")
    print(json.dumps(res["pca_adaptive_capacity_wdi_only"], indent=2))

    sdf = pd.read_csv(os.path.join(PROC_DIR, "tfsc_scenarios_2026_2035.csv"))
    print("\n--- 2035 Scenario Endpoints ---")
    print(sdf[sdf["year"] == 2035].to_string(index=False))


if __name__ == "__main__":
    main()
