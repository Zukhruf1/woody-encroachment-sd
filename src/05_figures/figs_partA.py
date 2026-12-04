"""Part A key-finding figures (built from data/clean and results/tables only).

figA1_validation  (a) statewide tree acres, this study (main mask) vs WLFW, 1990–2022; (b) county 2022 tree acres,
                  this study vs WLFW, with the 45-degree line and the Pearson r from partA_validation_county.csv.
figA2_east_west   distribution of county tree-cover change 1990–2022, East vs West River (box plus points; H-A3)."""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CLEAN, FIGS, TABLES  # noqa: E402
from style import OKABE_ITO, save  # noqa: E402

AC_PER_PX = 900 / 4046.8564224


def statewide_series():
    h = pd.read_csv(CLEAN / "rap_tree_hist.csv", dtype={"fips": str})
    h = h[h["mask"] == "main"]
    s = (h.tree_cover_pct / 100 * h.n_pixels * AC_PER_PX).groupby(h.year).sum()
    v = pd.read_csv(TABLES / "partA_validation_state.csv").set_index("mask").loc["main"]
    # the series must reproduce the validation table exactly at its two years
    assert np.isclose(s[1990], v.tree_ac_1990, rtol=1e-9) and np.isclose(s[2022], v.tree_ac_2022, rtol=1e-9), (s, v)
    return s[s.index <= 2022]


def fig_a1():
    s = statewide_series()
    w = pd.read_csv(CLEAN / "wlfw_state.csv")
    w = w[w.year.between(1990, 2022)]
    p = pd.read_csv(CLEAN / "county_panel.csv", dtype={"fips": str})
    r = pd.read_csv(TABLES / "partA_validation_county.csv").set_index("mask").loc["main", "pearson_level"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3.3))
    a.plot(w.year, w.treeArea / 1e3, color=OKABE_ITO["orange"], lw=1.6, label="WLFW (annual)")
    a.plot(s.index, s.values / 1e3, color=OKABE_ITO["blue"], lw=1.6, marker="o", ms=4,
           label="This study, main mask (RAP years used)")
    a.set_xlabel("Year")
    a.set_ylabel("Tree-covered acres, South Dakota (thousands)")
    a.set_title("(a) Statewide tree acres", loc="left")
    a.legend(frameon=False, loc="lower right")
    a.set_ylim(0, None)
    x, y = p.wlfw_tree_ac_2022, p.tree_ac_2022
    b.scatter(x, y, s=14, color=OKABE_ITO["blue"], alpha=0.8, edgecolor="none")
    lim = [min(x.min(), y.min()) * 0.8, max(x.max(), y.max()) * 1.25]
    b.plot(lim, lim, color="grey", lw=0.8, ls="--", label="45-degree line")
    b.set_xscale("log")
    b.set_yscale("log")
    b.set_xlim(lim)
    b.set_ylim(lim)
    offsets = {"Pennington": (-58, 2), "Lawrence": (6, -3), "Custer": (6, -9)}
    for _, row in p.iterrows():
        if row.county_name in offsets:
            b.annotate(row.county_name, (row.wlfw_tree_ac_2022, row.tree_ac_2022), fontsize=6.5,
                       xytext=offsets[row.county_name], textcoords="offset points")
    b.text(0.04, 0.93, f"Pearson r = {r:.3f} (66 counties)", transform=b.transAxes, fontsize=8)
    b.set_xlabel("WLFW tree acres, 2022 (log scale)")
    b.set_ylabel("This study, tree acres 2022 (log scale)")
    b.set_title("(b) County tree acres, 2022", loc="left")
    b.legend(frameon=False, loc="lower right")
    fig.text(0.01, -0.03, "Sources: RAP v3 tree cover on the main mask (data/clean/rap_tree_hist.csv); WLFW state and "
             "county tables. The level gap is the analysis-area difference explained in decision log D-018.",
             fontsize=6.5, color="#333333")
    fig.tight_layout()
    save(fig, FIGS, "figA1_validation")


def fig_a2():
    c = pd.read_csv(TABLES / "partA_county_change.csv")
    t = pd.read_csv(TABLES / "partA_tests.csv").set_index("hypothesis").loc["H-A3"]
    groups = [("East River", c[c.west_river == 0].tree_chg_pp_1990_2022, OKABE_ITO["blue"]),
              ("West River", c[c.west_river == 1].tree_chg_pp_1990_2022, OKABE_ITO["vermillion"])]
    fig, ax = plt.subplots(figsize=(4.6, 3.6))
    ax.boxplot([g[1] for g in groups], widths=0.45, showfliers=False, medianprops=dict(color="black"),
               boxprops=dict(color="#555555"), whiskerprops=dict(color="#555555"), capprops=dict(color="#555555"))
    rng = np.random.default_rng(1)  # jitter only (display)
    for i, (lab, v, col) in enumerate(groups, start=1):
        ax.scatter(i + rng.uniform(-0.12, 0.12, len(v)), v, s=14, color=col, alpha=0.75, edgecolor="none", zorder=3)
    ax.axhline(0, color="grey", lw=0.7, ls="--")
    ax.set_xticks([1, 2], [f"{g[0]}\n(n = {len(g[1])})" for g in groups])
    ax.set_ylabel("Change in tree-covered share, 1990–2022 (pp)")
    ax.set_title("Tree-cover change by side of the Missouri River (H-A3)", loc="left")
    ax.text(0.02, 0.97, f"Mann–Whitney p = {t.p_value:.2f}: no detectable difference", transform=ax.transAxes,
            fontsize=7.5, va="top")
    save(fig, FIGS, "figA2_east_west")


if __name__ == "__main__":
    fig_a1()
    fig_a2()
