"""fig0_hypotheses_overview: all ten pre-registered hypotheses on one panel — the test, the estimate with its 95% CI
(Monte Carlo 5th–95th percentile range for Part B), the p-value where there is one, and whether H0 was rejected.
Built only from results/tables/hypothesis_outcomes.csv (first row per hypothesis = the pre-registered variant)."""
import sys
import textwrap
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FIGS, TABLES  # noqa: E402
from style import NOT_REJECT, REJECT, save  # noqa: E402

PLAIN = {
    "H-A1": ("Tree cover rose, 1990–2022", "Wilcoxon signed-rank, one-sided"),
    "H-A2": ("The change is spatially clustered", "Global Moran's I, 999 permutations"),
    "H-A3": ("East and West River counties differ", "Mann–Whitney U, two-sided"),
    "H-B1": ("Control pays on grazing alone (NPV > 0)", "Monte Carlo, medium infestation"),
    "H-B2": ("A low-infestation acre pays more than a heavy one", "Monte Carlo, low minus heavy"),
    "H-B3": ("EQIP turns a negative NPV positive somewhere", "Central values and Monte Carlo"),
    "H-C1": ("EQIP obligations track earlier encroachment", "PPML, robust z; permutation test"),
    "H-C2": ("GPGI counties get more obligations", "PPML, one-sided z"),
    "H-D1": ("Rotational-grazing share linked to encroachment", "Fractional logit, AME"),
    "H-D2": ("Change in that share linked to encroachment", "OLS on the change, HC3"),
}
NOTE = [
    "Filled marker: H0 rejected at α = 0.05. Open marker: not rejected, which is not evidence of no effect.",
    "Part B rows: mechanical control without EQIP; ranges across the 8 SDSU regions, with Monte Carlo 5th–95th "
    "percentiles in place of a CI.",
    "H-C1 rests mostly on two counties (see the specification chart, figC1). "
    "Source: results/tables/hypothesis_outcomes.csv.",
]


def result_label(decision):
    if not decision.startswith("Reject"):
        return "Not rejected", False
    if "knife-edge" in decision:
        return "Rejected at central values;\nknife-edge, not robust", True
    extra = decision.replace("Reject H0", "").strip()
    return ("H0 rejected" + (f"\n({extra.replace('in ', '')})" if extra else "")), True


def estimate_text(r):
    est = str(r.effect)
    ci = "" if pd.isna(r.ci_95) else str(r.ci_95)
    out = f"{est}; {ci}" if ci else est
    if not pd.isna(r.p_value):
        p = float(r.p_value)
        out += f"; p = {p:.2g}" if p >= 0.001 else "; p < 0.001"
    if r.hypothesis == "H-C1":
        out += f"; {str(r.statistic).split('; ')[1].split(' (')[0]}"
    return out.replace("$", r"\$")  # literal dollar signs, not matplotlib math


def main():
    h = pd.read_csv(TABLES / "hypothesis_outcomes.csv")
    first = h.groupby("hypothesis", sort=False).head(1).set_index("hypothesis")
    rows = []
    for k in PLAIN:
        r = first.loc[k].copy()
        r["hypothesis"] = k
        rows.append(r)
    n = len(rows)
    fig, ax = plt.subplots(figsize=(8.8, 5.6))
    ax.set_xlim(0, 1)
    ax.set_ylim(n + 0.2, -1.0)
    ax.axis("off")
    for x, lab in [(0.0, "Hypothesis"), (0.27, "Test"), (0.45, "Estimate [95% CI or 5th–95th pct]"), (0.785, "Result")]:
        ax.text(x, -0.55, lab, fontsize=8.5, fontweight="bold", va="center")
    ax.plot([0, 1], [-0.2, -0.2], color="black", lw=0.6)
    for i, r in enumerate(rows):
        y = i + 0.35
        if i % 2 == 0:
            ax.add_patch(plt.Rectangle((0, y - 0.5), 1, 1, color="#F2F2F2", zorder=0, lw=0))
        desc, test = PLAIN[r.hypothesis]
        lab, rejected = result_label(str(r.decision))
        ax.text(0.0, y, f"{r.hypothesis}  " + "\n".join(textwrap.wrap(desc, 30)), fontsize=7.5, va="center")
        ax.text(0.27, y, "\n".join(textwrap.wrap(test, 24)), fontsize=7, va="center", color="#333333")
        ax.text(0.45, y, "\n".join(textwrap.wrap(estimate_text(r), 52)), fontsize=6.8, va="center")
        ax.scatter([0.79], [y], s=46, marker="o", facecolor=REJECT if rejected else "white",
                   edgecolor=REJECT if rejected else NOT_REJECT, linewidth=1.4, zorder=3, clip_on=False)
        ax.text(0.805, y, lab, fontsize=7, va="center", color=REJECT if rejected else "#8a5a00")
    ax.plot([0, 1], [n - 0.15, n - 0.15], color="black", lw=0.6)
    fig.text(0.01, 0.005, "\n".join(NOTE), fontsize=6.5, color="#333333")
    ax.set_title("Pre-registered hypotheses: what was supported and what was not", loc="left", fontsize=10)
    save(fig, FIGS, "fig0_hypotheses_overview")


if __name__ == "__main__":
    main()
