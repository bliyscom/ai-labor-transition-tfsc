"""
Empirical analysis & publication-grade figure generation for the manuscript:
"Adaptive Capacity, Fiscal Limits, and Asymmetric Spillovers in the AI Labor Transition"

Uses real World Bank WDI data (data/processed/country_panel_wdi.csv) downloaded
by fetch_data.py, plus calibrated analytical illustrations of Propositions 1-3.
"""

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC_CSV = os.path.join(BASE_DIR, "data", "processed", "country_panel_wdi.csv")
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
EMERALD = "#059669"

INCOME_COLORS = {
    "High income": TEAL,
    "Upper middle income": BLUE,
    "Lower middle income": AMBER,
    "Low income": CORAL,
}


def fig1_empirical_fiscal_inflation(df: pd.DataFrame):
    """Empirical scatter: Tax-to-GDP vs. CPI Inflation across income levels."""
    sub = df.dropna(subset=["tax_to_gdp", "inflation_cpi", "income_level"]).copy()
    sub = sub[(sub["inflation_cpi"] > -5) & (sub["inflation_cpi"] < 60)]
    sub = sub[(sub["tax_to_gdp"] > 0) & (sub["tax_to_gdp"] < 55)]

    fig, ax = plt.subplots(figsize=(9.2, 5.2), dpi=300)
    fig.patch.set_facecolor("white")

    for lvl, col in INCOME_COLORS.items():
        g = sub[sub["income_level"] == lvl]
        if len(g) > 0:
            ax.scatter(g["tax_to_gdp"], g["inflation_cpi"], s=52, alpha=0.82,
                       color=col, edgecolor="white", linewidth=0.6, label=f"{lvl} (n={len(g)})")

    ax.axvline(15.0, color=CORAL, ls="--", lw=1.3, alpha=0.8)
    ax.text(15.4, 52, "Low Fiscal-Capacity Zone\n(Tax/GDP < 15%)", fontsize=8, color=CORAL, fontweight="bold")

    ax.set_title("Empirical Baseline: Fiscal Capacity (Tax-to-GDP) vs. CPI Inflation (WDI)",
                 fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    ax.set_xlabel("Tax Revenue (% of GDP)", fontsize=9.5, color=SLATE)
    ax.set_ylabel("Annual CPI Inflation (%, capped at 60% for visibility)", fontsize=9.5, color=SLATE)
    ax.grid(True, linestyle=":", alpha=0.4)
    ax.legend(frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.4)
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig1_empirical_fiscal_vs_inflation.png"), dpi=300, bbox_inches="tight")
    plt.close()


def fig2_empirical_ict_vs_rd(df: pd.DataFrame):
    """Empirical scatter: ICT Service Exports (%) vs. Internet Penetration / Readiness."""
    sub = df.dropna(subset=["ict_service_exports_pct", "internet_users_pct", "income_level"]).copy()
    sub = sub[sub["ict_service_exports_pct"] <= 95]

    fig, ax = plt.subplots(figsize=(9.2, 5.2), dpi=300)
    fig.patch.set_facecolor("white")

    for lvl, col in INCOME_COLORS.items():
        g = sub[sub["income_level"] == lvl]
        if len(g) > 0:
            ax.scatter(g["internet_users_pct"], g["ict_service_exports_pct"], s=52, alpha=0.82,
                       color=col, edgecolor="white", linewidth=0.6, label=f"{lvl} (n={len(g)})")

    # Annotate notable BPO/ICT-export-sensitive economies if present
    highlights = ["IND", "PHL", "KEN", "THA", "DEU", "USA", "CMR", "BGD", "IRL"]
    for iso in highlights:
        row = sub[sub["iso3"] == iso]
        if len(row) == 1:
            r = row.iloc[0]
            ax.annotate(iso, (r["internet_users_pct"], r["ict_service_exports_pct"]),
                        xytext=(5, 4), textcoords="offset points", fontsize=7.6, fontweight="bold", color=NAVY)

    ax.set_title("External Digital-Service Exposure: ICT Service Exports vs. Internet Penetration (WDI)",
                 fontsize=11.0, fontweight="bold", color=NAVY, pad=10)
    ax.set_xlabel("Individuals Using the Internet (% of Population)", fontsize=9.5, color=SLATE)
    ax.set_ylabel("ICT Service Exports (% of Service Exports, BoP)", fontsize=9.5, color=SLATE)
    ax.grid(True, linestyle=":", alpha=0.4)
    ax.legend(frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.4)
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig2_empirical_ict_exports_vs_internet.png"), dpi=300, bbox_inches="tight")
    plt.close()


def fig3_income_group_summary(df: pd.DataFrame):
    """Bar chart summarizing median WDI indicators by World Bank income group."""
    order = ["High income", "Upper middle income", "Lower middle income", "Low income"]
    cols = [
        ("tax_to_gdp", "Median Tax/GDP (%)"),
        ("internet_users_pct", "Median Internet Users (%)"),
        ("rd_pct_gdp", "Median R&D (% of GDP)"),
        ("inflation_cpi", "Median CPI Inflation (%)"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(10.0, 6.2), dpi=300)
    fig.patch.set_facecolor("white")

    for ax, (col, title) in zip(axes.flat, cols):
        meds = [df[df["income_level"] == lvl][col].median() for lvl in order]
        bar_cols = [INCOME_COLORS[lvl] for lvl in order]
        labels = ["High\nIncome", "Upper\nMiddle", "Lower\nMiddle", "Low\nIncome"]
        bars = ax.bar(labels, meds, color=bar_cols, alpha=0.9, edgecolor="white")
        for b, val in zip(bars, meds):
            if np.isfinite(val):
                ax.text(b.get_x() + b.get_width() / 2, val, f"{val:.1f}",
                        ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=NAVY)
        ax.set_title(title, fontsize=10, fontweight="bold", color=NAVY, pad=6)
        ax.grid(True, axis="y", linestyle=":", alpha=0.4)

    fig.suptitle("Cross-Country Adaptive Capacity & Fiscal Space by Income Group (World Bank WDI)",
                 fontsize=12, fontweight="bold", color=NAVY, y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(os.path.join(FIG_DIR, "fig3_wdi_income_group_summary.png"), dpi=300, bbox_inches="tight")
    plt.close()


def fig4_theory_crowding_race():
    """Analytical illustration of revised Proposition 1: crowding vs demand expansion."""
    fig, ax = plt.subplots(figsize=(8.8, 4.6), dpi=300)
    fig.patch.set_facecolor("white")

    t = np.linspace(0, 10, 200)
    # Ratio of displacement speed (delta) to task-reinstatement/demand-expansion speed (rho)
    w_fast_reinst = 100 * (1 - 0.14 * np.exp(-0.55 * t) * t * 0.5 + 0.03 * t)
    w_slow_reinst = 100 * (1 - 0.28 * (1 - np.exp(-0.7 * t)) + 0.008 * t)
    w_crowding_trap = 100 * (1 - 0.42 * (1 - np.exp(-0.55 * t)))

    ax.plot(t, w_fast_reinst, color=TEAL, lw=2.5, label="Flexible Markets: Reinstatement + Demand > Crowding")
    ax.plot(t, w_slow_reinst, color=AMBER, lw=2.2, ls="--", label="Partial Friction: Short-Run Dip, Slow Recovery")
    ax.plot(t, w_crowding_trap, color=CORAL, lw=2.4, ls="-.", label="Rigid Markets: Sustained Short-Run Wage Compression")
    ax.axhline(100, color="#94A3B8", ls=":", lw=1.1)

    ax.set_title("Revised Proposition 1: Dynamic Race Between Crowding & Task-Reinstatement",
                 fontsize=10.8, fontweight="bold", color=NAVY, pad=8)
    ax.set_xlabel("Years Post-AI Adoption Shock", fontsize=9.2, color=SLATE)
    ax.set_ylabel("Non-AI Sector Real Wage Index (t=0 = 100)", fontsize=9.2, color=SLATE)
    ax.grid(True, linestyle=":", alpha=0.4)
    ax.legend(fontsize=8.2, frameon=True, facecolor="white", edgecolor="#CBD5E1")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig4_dynamic_crowding_vs_reinstatement.png"), dpi=300, bbox_inches="tight")
    plt.close()


def print_summary_table(df: pd.DataFrame):
    order = ["High income", "Upper middle income", "Lower middle income", "Low income"]
    summary = []
    for lvl in order:
        g = df[df["income_level"] == lvl]
        summary.append({
            "income_level": lvl,
            "n_countries": len(g),
            "median_tax_gdp": round(g["tax_to_gdp"].median(), 2),
            "median_gdp_pc_ppp": round(g["gdp_pc_ppp"].median(), 0),
            "median_inflation": round(g["inflation_cpi"].median(), 2),
            "median_internet_pct": round(g["internet_users_pct"].median(), 1),
            "median_rd_gdp": round(g["rd_pct_gdp"].median(), 2),
            "median_ict_exports_pct": round(g["ict_service_exports_pct"].median(), 1),
        })
    sdf = pd.DataFrame(summary)
    out_summary = os.path.join(BASE_DIR, "data", "processed", "summary_by_income_group.csv")
    sdf.to_csv(out_summary, index=False)
    print("\n--- Summary by Income Group (WDI) ---")
    print(sdf.to_string(index=False))


def main():
    df = pd.read_csv(PROC_CSV)
    print(f"Loaded {len(df)} sovereign economies from {PROC_CSV}")
    print_summary_table(df)
    fig1_empirical_fiscal_inflation(df)
    fig2_empirical_ict_vs_rd(df)
    fig3_income_group_summary(df)
    fig4_theory_crowding_race()
    print(f"All 4 figures saved to: {FIG_DIR}")


if __name__ == "__main__":
    main()
