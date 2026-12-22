"""Print the main findings in plain words. Every value and verdict is computed from the result tables of the
current build."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import TABLES  # noqa: E402

ENC = "tree_chg_pp_1990_2012"
ALPHA = 0.05


def main():
    t = lambda name, key: pd.read_csv(TABLES / f"{name}.csv").set_index(key)  # noqa: E731
    a = t("partA_tests", "hypothesis")
    n_up = t("report_derived", "item").value["n_increase"]
    npv = t("partB_npv_central", ["cost_set", "infestation", "horizon"]).sort_index().loc[("mechanical", "medium", 20)]
    npv = npv.groupby("eqip").npv_usd_per_ac.agg(["min", "max"])
    c = t("partC_appendix", ["model", "term"]).xs(ENC, level="term")
    c_main, c_drop = c.loc["PPML main, HC3 robust SE"], c.loc["PPML drop Gregory and Charles Mix"]
    perm = t("partC_placebo", "n_perm").p_perm_two_sided.iloc[0]
    d = t("partD_ame", "model").loc["H-D1 main"]
    g, m = a.loc["H-A1"], a.loc["H-A2"]
    usd = lambda v: f"{'-' if v < 0 else ''}${abs(v):,.0f}"  # noqa: E731
    span = lambda eqip: f"{usd(npv.loc[eqip, 'min'])} to {usd(npv.loc[eqip, 'max'])}"  # noqa: E731
    rose = "Yes" if max(g.p_value, m.p_value) < ALPHA else "Not on both counts"
    pays = "No, in any region" if npv["max"].max() < 0 else "In some regions"
    linked = "Not detectably" if perm >= ALPHA else "Associated" + (
        ", but fragile" if max(c_main.p, c_drop.p) >= ALPHA else "")
    grazing = "Yes" if d.p < ALPHA else "Not detectably"
    print(f"""
MAIN FINDINGS (South Dakota, county level; associations, not causal effects)

A. Has tree cover increased, and is the increase clustered (1990 to 2022)?   {rose}.
   Mean county change {g.effect:+.2f} percentage points (95% CI {g.ci_low:.2f} to {g.ci_high:.2f}), up in {n_up} of {g.n} counties.
   Moran's I = {m.statistic:.3f}, p = {m.p_value:.3f}.

B. Does removing trees pay on grazing value alone?   {pays}.
   20-year NPV per acre, medium infestation, mechanical control:
   without EQIP {span(False)};  with EQIP {span(True)}.

C. Have EQIP brush and burning obligations gone where trees spread earlier?   {linked}.
   Incidence rate ratio {c_main.irr:.2f} per percentage point; permutation p = {perm:.3f}, small-sample (HC3) p = {c_main.p:.3f}.
   Without Gregory and Charles Mix counties: {c_drop.irr:.2f}, p = {c_drop.p:.2f}.

D. Is rotational grazing related to encroachment?   {grazing}.
   Average marginal effect {d.ame:.4f} (95% CI {d.ci_low:.3f} to {d.ci_high:.3f}), p = {d.p:.2f}.

All tests: results/tables/hypothesis_outcomes.csv    Report: report/report.pdf    Maps and figures: results/figures/""")


if __name__ == "__main__":
    main()
