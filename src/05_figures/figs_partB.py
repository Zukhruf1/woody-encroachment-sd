"""Part B key-finding figures (built from results/tables only).

figB1_npv_distributions  Monte Carlo NPV distributions by region, medium infestation: mechanical vs fire, with vs
                         without EQIP (percentiles from partB_mc_quantiles.csv; zero line).
figB2_gregory_breakeven  cumulative discounted net benefit by year, Gregory County worked example (partB_check_R_years.csv).
figB3_low_vs_heavy       NPV of a low- vs a heavy-infestation acre by region, mechanical control (H-B2; Monte Carlo
                         mean and 5th–95th percentiles from partB_mc_npv.csv)."""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FIGS, TABLES  # noqa: E402
from style import OKABE_ITO, save  # noqa: E402

REGIONS = ["Northwest", "Southwest", "South Central", "Central", "North Central", "Northeast", "East Central", "Southeast"]


def fig_b1():
    q = pd.read_csv(TABLES / "partB_mc_quantiles.csv")
    q = q[q.infestation == "medium"]
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 4.2), sharey=True)
    for ax, (cs, title) in zip(axes, [("mechanical", "Mechanical (practice 314)"),
                                      ("fire", "Prescribed fire (338), exploratory")]):
        for i, rg in enumerate(REGIONS):
            for off, eq, col in ((-0.17, False, OKABE_ITO["vermillion"]), (0.17, True, OKABE_ITO["blue"])):
                d = q[(q.cost_set == cs) & (q.sdsu_region == rg) & (q.eqip == eq)].set_index("pct").npv_usd_per_ac
                y = i + off
                ax.plot([d[5], d[95]], [y, y], color=col, lw=1.0, solid_capstyle="butt")
                ax.plot([d[25], d[75]], [y, y], color=col, lw=4.0, solid_capstyle="butt")
                ax.plot([d[50]], [y], marker="|", color="white", ms=6, mew=1.5)
        ax.axvline(0, color="black", lw=0.8)
        ax.set_title(title, loc="left")
        ax.set_xlabel("20-year NPV per treated acre (real 2025 $)")
        ax.set_yticks(range(len(REGIONS)), REGIONS)
    axes[1].plot([], [], color=OKABE_ITO["vermillion"], lw=4, label="without EQIP")
    axes[1].plot([], [], color=OKABE_ITO["blue"], lw=4, label="with EQIP payment")
    axes[1].legend(frameon=False, loc="upper right", fontsize=7.5)
    fig.text(0.01, -0.04, "Medium infestation. Thick bar: 25th–75th percentile; thin line: 5th–95th; white tick: median "
             "of 10,000 Monte Carlo draws. Right of zero = control pays on grazing value alone. "
             "Source: results/tables/partB_mc_quantiles.csv.", fontsize=6.5, color="#333333")
    fig.tight_layout()
    save(fig, FIGS, "figB1_npv_distributions")


def fig_b2():
    t = pd.read_csv(TABLES / "partB_check_R_years.csv")
    fig, ax = plt.subplots(figsize=(5.6, 3.5))
    cols = [OKABE_ITO["blue"] if v >= 0 else OKABE_ITO["vermillion"] for v in t.present_value]
    ax.bar(t.t, t.present_value, color=cols, width=0.7, label="present value of the year's net benefit")
    ax.plot(t.t, t.running_total, color="black", marker="o", ms=3, lw=1.2, label="cumulative (running total)")
    ax.axhline(0, color="grey", lw=0.8, ls="--")
    ax.set_xlabel("Year after treatment")
    ax.set_ylabel("Real 2025 $ per acre")
    ax.set_title("Gregory County worked example: break-even never reached", loc="left")
    ax.text(t.t.iloc[-1], t.running_total.iloc[-1], f"  NPV ${t.running_total.iloc[-1]:,.0f}", va="center", fontsize=7.5)
    ax.legend(frameon=False, loc="center right", fontsize=7.5)
    fig.text(0.01, -0.04, "Mechanical control, medium infestation, no EQIP, central values; maintenance treatment in "
             "year 10. Computed by the independent R check. Source: results/tables/partB_check_R_years.csv.",
             fontsize=6.5, color="#333333")
    save(fig, FIGS, "figB2_gregory_breakeven")


def fig_b3():
    m = pd.read_csv(TABLES / "partB_mc_npv.csv")
    m = m[(m.cost_set == "mechanical") & m.infestation.isin(["low", "heavy"])]
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.9), sharey=True)
    for ax, eq, title in zip(axes, (False, True), ("Without EQIP", "With EQIP payment")):
        for i, rg in enumerate(REGIONS):
            lo = m[(m.sdsu_region == rg) & (m.eqip == eq) & (m.infestation == "low")].iloc[0]
            hv = m[(m.sdsu_region == rg) & (m.eqip == eq) & (m.infestation == "heavy")].iloc[0]
            ax.plot([hv.mean_npv, lo.mean_npv], [i, i], color="#BBBBBB", lw=1.2, zorder=1)
            for r_, col, off in ((lo, OKABE_ITO["green"], 0.12), (hv, OKABE_ITO["purple"], -0.12)):
                ax.plot([r_.p05, r_.p95], [i + off, i + off], color=col, lw=1.0)
                ax.scatter([r_.mean_npv], [i + off], color=col, s=22, zorder=3)
        ax.axvline(0, color="black", lw=0.8)
        ax.set_title(title, loc="left")
        ax.set_xlabel("20-year NPV per treated acre (real 2025 $)")
        ax.set_yticks(range(len(REGIONS)), REGIONS)
    axes[0].scatter([], [], color=OKABE_ITO["green"], s=22, label="low infestation (hand removal)")
    axes[0].scatter([], [], color=OKABE_ITO["purple"], s=22, label="heavy infestation (machinery)")
    fig.legend(*axes[0].get_legend_handles_labels(), frameon=False, loc="upper center", ncol=2, fontsize=7.5,
               bbox_to_anchor=(0.5, 1.06))
    fig.text(0.01, -0.04, "Mechanical control. Dot: Monte Carlo mean; line: 5th–95th percentile. These are two different "
             "acres, not one acre treated early or late (H-B2). Source: results/tables/partB_mc_npv.csv.",
             fontsize=6.5, color="#333333")
    fig.tight_layout()
    save(fig, FIGS, "figB3_low_vs_heavy")


if __name__ == "__main__":
    fig_b1()
    fig_b2()
    fig_b3()
    assert np.isfinite(pd.read_csv(TABLES / "partB_mc_quantiles.csv").npv_usd_per_ac).all()
