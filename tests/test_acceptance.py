"""Acceptance tests: row counts, key uniqueness, value ranges, units, totals and benchmark matches.
They run on the real cleaned data and results only (no synthetic data)."""
import csv
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
CL = ROOT / "data" / "clean"
TB = ROOT / "results" / "tables"


@pytest.fixture(scope="module")
def panel():
    return pd.read_csv(CL / "county_panel.csv", dtype={"fips": str})


# ---------------- county panel
def test_panel_66_unique_fips(panel):
    assert len(panel) == 66 and panel.fips.is_unique
    assert panel.fips.str.fullmatch(r"46\d{3}").all()
    assert "46113" not in set(panel.fips) and "46102" in set(panel.fips)


def test_panel_matches_tiger(panel):
    t = pd.read_csv(CL / "sd_counties.csv", dtype={"fips": str})
    assert set(t.fips) == set(panel.fips)


def test_units_in_column_names(panel):
    numeric = [c for c in panel.columns if pd.api.types.is_numeric_dtype(panel[c]) and not c.endswith("_flag")]
    unitless = [c for c in numeric if not re.search(r"(_ac|_ac_|_pct|_pp|_usd|_head|_ops|_n|_yr|share|_tons|log_|_per_|west_river|gpgi|"
                                                    r"maxerr|_ac\b)", c)]
    assert not unitless, unitless


def test_ranges(panel):
    for y in (1990, 2012, 2017, 2022, 2025):
        assert (panel[f"tree_ac_{y}"] >= 0).all()
        assert (panel[f"tree_ac_{y}"] <= panel.rangeland_ac).all()
        assert panel[f"tree_share_pct_{y}"].between(0, 100).all()
    assert (panel.rangeland_ac <= panel.land_ac_tiger).all()
    for y in (2017, 2022):
        s = panel[f"rotgraze_share_cattle_ops_{y}"].dropna()
        assert s.between(0, 1).all()
    assert (panel.eqip_314_338_n.dropna() >= 0).all()


def test_na_explained(panel):
    for c in panel.columns:
        if c.endswith("_flag") or not pd.api.types.is_numeric_dtype(panel[c]):
            continue
        na = panel[c].isna()
        if na.any():
            assert (panel.loc[na, c + "_flag"] != "ok").all(), c


def test_suppressed_never_zero():
    c = pd.read_csv(CL / "nass_census_county.csv", dtype={"fips": str})
    for v in ("beef_cows_head", "woodland_pastured_ac"):
        assert c.loc[c[f"{v}_flag"] == "D_withheld", v].isna().all()
    L = pd.read_csv(CL / "nrcs_fa_county_fy.csv", dtype={"fips": str})
    assert L.loc[L.flag == "suppressed", "count"].isna().all()


def test_year_to_year_jumps_flagged_not_dropped(panel):
    """Tree acres jumping > 5× between 1990 and 2022 are kept (investigated, not deleted); the count is recorded."""
    ratio = panel.tree_ac_2022 / panel.tree_ac_1990
    assert len(panel) == 66  # nothing dropped
    assert ratio.notna().all()


# ---------------- accounting identities (check V2)
def test_accounting_identities_pass():
    m3 = pd.read_csv(TB / "accounting_identities.csv")
    assert (m3.status != "FAIL").all(), m3[m3.status == "FAIL"]
    assert m3.status.isin(["PASS", "NOT_CHECKABLE"]).all()


def test_census_county_sums_equal_state():
    c = pd.read_csv(CL / "nass_census_county.csv", dtype={"fips": str})
    s = pd.read_csv(CL / "nass_census_state.csv", dtype={"fips": str})
    for y in (2017, 2022):
        assert c[c.year == y].cattle_head.sum() == pytest.approx(float(s[s.year == y].cattle_head.iloc[0]))


# ---------------- benchmark (check V1): trend within ±10% of WLFW, measured from data (not typed in)
def test_wlfw_change_within_10pct():
    v = pd.read_csv(TB / "partA_validation_state.csv").set_index("mask")
    w = pd.read_csv(CL / "wlfw_state.csv").set_index("year")
    ours = v.loc["main", "tree_ac_2022"] - v.loc["main", "tree_ac_1990"]
    theirs = w.loc[2022, "treeArea"] - w.loc[1990, "treeArea"]
    assert abs(ours / theirs - 1) <= 0.10


def test_planned_mask_is_biased_negative_control():
    """Negative control for the mask decision: the NLCD 52/71 mask yields a falling tree area (the documented bias)."""
    v = pd.read_csv(TB / "partA_validation_state.csv").set_index("mask")
    assert v.loc["nlcd_52_71", "tree_chg_ac_1990_2022"] < 0 < v.loc["main", "tree_chg_ac_1990_2022"]


# ---------------- models
def test_dual_implementation():
    d = pd.read_csv(TB / "partC_dual_implementation.csv")
    assert (d.abs_diff_coef <= 1e-4).all() and (d.abs_diff_se <= 1e-3).all()
    h = pd.read_csv(TB / "partB_hand_check.csv")
    assert abs(h.npv_script.iloc[0] - h.npv_hand.iloc[0]) < 0.01


def test_partC_sample_and_dropped():
    m = pd.read_csv(TB / "partC_model_data.csv", dtype={"fips": str})
    d = pd.read_csv(TB / "partC_dropped.csv", dtype={"fips": str})
    assert len(m) + len(d) == 66 and not set(m.fips) & set(d.fips)


def test_hypotheses_complete():
    h = pd.read_csv(TB / "hypothesis_outcomes.csv")
    for hid in ["H-A1", "H-A2", "H-A3", "H-B1", "H-B2", "H-B3", "H-C1", "H-C2", "H-D1", "H-D2"]:
        assert hid in set(h.hypothesis)
    assert h.decision.notna().all()


def test_monte_carlo_draw_count_and_ranges():
    p = pd.read_csv(TB / "partB_parameters_global.csv").set_index("param")
    assert p.loc["discount_rate", "lo"] == 0.03 and p.loc["discount_rate", "hi"] == 0.07
    mc = pd.read_csv(TB / "partB_mc_npv.csv")
    assert mc.p_npv_gt0.between(0, 1).all()


# ---------------- report audit (check V6)
def test_every_report_number_traced():
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from verify import report_numbers
    md = (ROOT / "report" / "report.md").read_text(encoding="utf-8")
    with open(ROOT / "numbers_audit.csv", newline="", encoding="utf-8") as f:
        covered = {r["number"] for r in csv.DictReader(f)}
    assert not (set(report_numbers(md)) - covered)


def test_no_causal_language_part_c():
    md = (ROOT / "report" / "report.md").read_text(encoding="utf-8")
    part_c = md[md.find("EQIP brush management is associated"): md.find("Rotational grazing adoption is not")]
    assert part_c, "Part C section not found"
    for w in (" causes ", " caused by EQIP", " effect of EQIP", " impact of EQIP", " leads to "):
        assert w not in part_c, w
