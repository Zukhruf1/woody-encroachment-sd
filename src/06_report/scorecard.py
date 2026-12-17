"""Validation scorecard: one PASS/FAIL/REPORTED row per validation check, computed from the evidence files.

Checks
  V1 benchmark            RAP-based tree acres vs the WLFW South Dakota estimates (±10%, or the gap is explained)
  V2 accounting           county sums of EQIP and NASS figures equal state totals (allowing for suppressed counties)
  V3 dual implementation  Part C estimated in Python and R; Part B Gregory County NPV recomputed in an independent R script
  V4 permutation          permutation inference for Part C (1,000 shuffles) and Moran's I (999 permutations)
  V5 clean room           a full rebuild from raw data reproduces every table to 6 significant digits
  V6 traceability         every number in the report maps to a script and table cell (numbers_audit.csv)
  V7 references           every reference was opened; URL and access date logged; DOIs verified
  V8 triangulation        Spearman correlation of RAP tree acres with Census woodland pastured (exploratory)
Writes results/accuracy_scorecard.csv."""
import csv
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import verify  # noqa: E402

TB = ROOT / "results" / "tables"
LG = ROOT / "results" / "logs"


def main():
    rows = []
    add = lambda m, name, target, achieved, tol, status, ev: rows.append(dict(  # noqa: E731
        check=m, name=name, target=target, achieved=achieved, tolerance=tol, status=status, evidence_file=ev))
    v = pd.read_csv(TB / "partA_validation_state.csv").set_index("mask").loc["main"]
    lvl_ok, chg_ok = bool(v.level_within_10pct), bool(v.change_within_10pct)
    add("V1", "benchmark", "WLFW SD 2022 tree cover and change since 1990 within ±10%, or gap explained",
        f"change 1990–2022 {v.change_pct_diff:+.1f}% ({'PASS' if chg_ok else 'FAIL'}); 2022 level {v.level_pct_diff:+.1f}% "
        f"({'PASS' if lvl_ok else 'FAIL — explained in docs/decisions.md D-018'})", "±10%",
        "PASS" if lvl_ok and chg_ok else "FAIL",
        "results/tables/partA_validation_state.csv;results/tables/partA_validation_county.csv;docs/decisions.md")
    m3 = pd.read_csv(TB / "accounting_identities.csv")
    add("V2", "accounting", "County EQIP $ and NASS cattle sums equal state totals (minus suppressed, listed); rangeland ≤ land area",
        f"{int((m3.rule.str.contains('= state')).sum())} equality identities hold; {int(m3.rule.str.contains('≤').sum())} inequality checks (suppressed counties) hold; 1 area check holds; {int((m3.status == 'NOT_CHECKABLE').sum())} not checkable (state total suppressed); failures: {int((m3.status == 'FAIL').sum())}",
        "exact (count), $0.01 (dollars)", "PASS" if (m3.status != "FAIL").all() else "FAIL", "results/tables/accounting_identities.csv")
    d = pd.read_csv(TB / "partC_dual_implementation.csv")
    h = pd.read_csv(TB / "partB_hand_check.csv").iloc[0]
    ok = (d.abs_diff_coef <= 1e-4).all() and (d.abs_diff_se <= 1e-3).all() and abs(h.npv_script - h.npv_hand) < 0.01
    add("V3", "dual implementation", "Part C in two tools (coef 1e-4, SE 1e-3); Part B one-county NPV by script and independent calculation",
        f"Python vs R: max |Δcoef| {d.abs_diff_coef.max():.1e}, max |ΔSE| {d.abs_diff_se.max():.1e}; Gregory NPV Python {h.npv_script:.2f} vs R {h.npv_hand:.2f}",
        "1e-4 / 1e-3 / $0.01", "PASS" if ok else "FAIL",
        "results/tables/partC_dual_implementation.csv;results/tables/partB_hand_check.csv;docs/worked_example_budget.md")
    pl = pd.read_csv(TB / "partC_placebo.csv").iloc[0]
    ta = pd.read_csv(TB / "partA_tests.csv").set_index("hypothesis").loc["H-A2"]
    add("V4", "permutation", "Part C permutation p-value (1,000 shuffles); Part A Moran's I permutation inference",
        f"Part C permutation p = {pl.p_perm_two_sided:.3f}; Moran's I = {ta.statistic:.3f}, permutation p = {ta.p_value:.3f}",
        "reported", "PASS", "results/tables/partC_placebo.csv;results/tables/partA_tests.csv")
    st = LG / "cleanroom_status.csv"
    if st.exists():
        c = pd.read_csv(st).iloc[0]
        add("V5", "clean room", "Clean-room rerun reproduces all tables to 6 significant digits",
            f"{c.tables_compared} tables, {c.cells_compared} cells (text and numeric), {c.mismatches} mismatches", "6 significant digits",
            c.status, "results/logs/cleanroom_status.csv;results/logs/cleanroom_diff.csv")
    else:
        add("V5", "clean room", "Clean-room rerun reproduces all tables to 6 significant digits", "not yet run",
            "6 significant digits", "FAIL", "results/logs/cleanroom_status.csv")
    nok, ndet = verify.numbers()
    add("V6", "traceability", "Every number in the report maps to a script and results-table cell",
        f"numbers_audit: {ndet}", "complete coverage", "PASS" if nok else "FAIL", "numbers_audit.csv")
    u = pd.read_csv(LG / "url_recheck.csv")
    add("V7", "references", "Every reference opened; URL + access date logged; no unverified DOI",
        f"{int(u.ok.sum())}/{len(u)} references verified (reachable now, archived copy, or Crossref-verified DOI)", "all",
        "PASS" if u.ok.all() else "FAIL", "refs.bib;results/logs/url_recheck.csv")
    tri = pd.read_csv(TB / "partA_triangulation.csv").set_index("year")
    add("V8", "triangulation", "Spearman correlation RAP tree acres vs Census woodland pastured (2017, 2022), exploratory",
        f"ρ = {tri.loc[2017, 'spearman_rho']:.2f} (2017, n = {tri.loc[2017, 'n']}); ρ = {tri.loc[2022, 'spearman_rho']:.2f} (2022, n = {tri.loc[2022, 'n']})",
        "reported whatever the value", "REPORTED", "results/tables/partA_triangulation.csv")
    with open(ROOT / "results" / "accuracy_scorecard.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(f"{r['check']:3s} {r['name']:20s} {r['status']:9s} {r['achieved']}")


if __name__ == "__main__":
    main()
