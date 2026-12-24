"""
Generates publication-grade figure from merged World Bank WDI + IMF AIPI panel:
  - Panel A: IMF AIPI Total Score vs. Tax-to-GDP (%) colored by K=4 Clusters
  - Panel B: IMF AIPI 4-Pillar Median Comparison across AE, EM, and LIC
"""

import os
import pandas as pd
import numpy as np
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

CLUSTER_META = {
    1: (TEAL, "Cluster 1: High AIPI, High Fiscal Buffer (AE)"),
    2: (AMBER, "Cluster 2: Mid AIPI, Inflation-Exposed (EM)"),
    3: (BLUE, "Cluster 3: Low AIPI, Higher Tax Ratio"),
    0: (CORAL, "Cluster 0: Low AIPI, Low Fiscal Space (LIC)"),
}


def main():
    p_df = pd.read_csv(os.path.join(PROC_DIR, "master_pca_clusters.csv"))
    imf_sum = pd.read_csv(os.path.join(PROC_DIR, "summary_by_imf_group.csv"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.8), dpi=300, gridspec_kw={"width_ratios": [1.3, 1.0]})
    fig.patch.set_facecolor("white")

    # Panel A: Real K=4 Clusters (AIPI vs Tax-to-GDP)
    for cid in [1, 2, 3, 0]:
        col, lbl = CLUSTER_META[cid]
        g = p_df[p_df["cluster_k4"] == cid]
        ax1.scatter(g["tax_to_gdp"], g["aipi_total"], s=48, alpha=0.84,
                    color=col, edgecolor="white", linewidth=0.6, label=f"{lbl} (n={len(g)})")

    for iso in ["USA", "DEU", "SGP", "IND", "PHL", "THA", "CMR", "BGD", "KEN", "BRA"]:
        row = p_df[p_df["iso3"] == iso]
        if len(row) == 1:
            r = row.iloc[0]
            ax1.annotate(iso, (r["tax_to_gdp"], r["aipi_total"]),
                         xytext=(4, 3), textcoords="offset points", fontsize=7.4, fontweight="bold", color=NAVY)

    ax1.axvline(15.0, color=CORAL, ls="--", lw=1.1, alpha=0.7)
    ax1.set_title("A. Empirical K=4 Clustering: IMF AIPI vs. Tax-to-GDP (n=121)",
                  fontsize=10.2, fontweight="bold", color=NAVY, pad=8)
    ax1.set_xlabel("Tax Revenue (% of GDP, World Bank WDI)", fontsize=9, color=SLATE)
    ax1.set_ylabel("IMF AI Preparedness Index (0-1)", fontsize=9, color=SLATE)
    ax1.grid(True, linestyle=":", alpha=0.4)
    ax1.legend(fontsize=7.3, frameon=True, facecolor="white", edgecolor="#CBD5E1", loc="lower right")

    # Panel B: Median IMF AIPI 4 Pillars by AE / EM / LIC
    pillars = ["aipi_digital_infra", "aipi_innovation", "aipi_human_capital", "aipi_regulation"]
    p_labels = ["Digital\nInfra", "Innovation &\nEcon. Integ.", "Human Capital\n& Labor", "Regulation\n& Ethics"]
    x = np.arange(len(pillars))
    w = 0.26

    group_cfg = [("AE", TEAL, "Advanced Economies (AE)"), ("EM", AMBER, "Emerging Markets (EM)"), ("LIC", CORAL, "Low-Income Countries (LIC)")]
    for idx, (grp, col, lbl) in enumerate(group_cfg):
        row = imf_sum[imf_sum["imf_group"] == grp]
        if len(row) == 1:
            vals = [row.iloc[0][c] for c in pillars]
            ax2.bar(x + (idx - 1) * w, vals, width=w, color=col, alpha=0.9, label=lbl, edgecolor="white")

    ax2.set_title("B. Median IMF AIPI Sub-Pillars by Group (n=165)",
                  fontsize=10.2, fontweight="bold", color=NAVY, pad=8)
    ax2.set_xticks(x)
    ax2.set_xticklabels(p_labels, fontsize=8.0, color=SLATE)
    ax2.set_ylabel("Median Sub-Pillar Score", fontsize=9, color=SLATE)
    ax2.set_ylim(0, 0.24)
    ax2.grid(True, axis="y", linestyle=":", alpha=0.4)
    ax2.legend(fontsize=7.5, frameon=True, facecolor="white", edgecolor="#CBD5E1")

    plt.tight_layout()
    out_path = os.path.join(FIG_DIR, "fig5_imf_aipi_pca_clusters.png")
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()
    print("Saved:", out_path)


if __name__ == "__main__":
    main()
