"""The headline numbers of the working paper ("The Economics of Woody Encroachment in South Dakota"), as printed there,
checked against the result tables. Each value must equal the table value after rounding to the printed digits."""
from pathlib import Path

import pandas as pd
import pytest

TB = Path(__file__).resolve().parents[1] / "results" / "tables"
ENC = "tree_chg_pp_1990_2012"


def t(name, index=None):
    d = pd.read_csv(TB / f"{name}.csv")
    return d.set_index(index) if index else d


def partC(model):
    d = t("partC_appendix")
    return d[(d.model == model) & (d.term == ENC)].iloc[0]


def medium(eqip):
    d = t("partB_npv_central")
    return d[(d.cost_set == "mechanical") & (d.infestation == "medium") & (d.horizon == 20) & (d.eqip == eqip)].npv_usd_per_ac


def mc(name, eqip):
    d = t(name)
    d = d[(d.cost_set == "mechanical") & (d.eqip == eqip)]
    return d[d.infestation == "medium"] if "infestation" in d else d


CLAIMS = {
    # Part A: tree cover rose and the rise is clustered
    "tree acres 1990": (722452, lambda: t("partA_validation_state", "mask").tree_ac_1990["main"]),
    "tree acres 2022": (901996, lambda: t("partA_validation_state", "mask").tree_ac_2022["main"]),
    "change vs WLFW, %": (-6.5, lambda: t("partA_validation_state", "mask").change_pct_diff["main"]),
    "level vs WLFW, %": (22.5, lambda: t("partA_validation_state", "mask").level_pct_diff["main"]),
    "counties with an increase": (49, lambda: (t("partA_county_change").tree_chg_pp_1990_2022 > 0).sum()),
    "mean change, pp": (0.96, lambda: t("partA_tests", "hypothesis").effect["H-A1"]),
    "mean change, CI low": (0.57, lambda: t("partA_tests", "hypothesis").ci_low["H-A1"]),
    "mean change, CI high": (1.38, lambda: t("partA_tests", "hypothesis").ci_high["H-A1"]),
    "Moran's I": (0.436, lambda: t("partA_tests", "hypothesis").statistic["H-A2"]),
    "East vs West p": (0.426, lambda: t("partA_tests", "hypothesis").p_value["H-A3"]),
    "East vs West p, no forest": (0.013, lambda: t("partA_sensitivity").mannwhitney_p[0]),
    # Part B: control does not pay on grazing value alone (medium infestation, mechanical)
    "NPV lowest region": (-502, lambda: medium(False).min()),
    "NPV highest region": (-401, lambda: medium(False).max()),
    "NPV with EQIP, lowest region": (-158, lambda: medium(True).min()),
    "NPV with EQIP, highest region": (-57, lambda: medium(True).max()),
    "largest P(NPV > 0)": (0.0, lambda: mc("partB_mc_npv", False).p_npv_gt0.max()),
    "largest P(NPV > 0) with EQIP": (0.19, lambda: mc("partB_mc_npv", True).p_npv_gt0.max()),
    "low minus heavy, smallest": (376, lambda: mc("partB_mc_lowvsheavy", False).mean_diff_low_minus_heavy.min()),
    "low minus heavy, largest": (506, lambda: mc("partB_mc_lowvsheavy", False).mean_diff_low_minus_heavy.max()),
    "statewide base NPV": (-409.91, lambda: t("partB_tornado").base[0]),
    "Gregory NPV": (-350.46, lambda: t("partB_hand_check").npv_hand[0]),
    # Part C: the EQIP association and its fragility
    "IRR": (2.79, lambda: partC("PPML main, HC3 robust SE").irr),
    "HC3 p": (0.072, lambda: partC("PPML main, HC3 robust SE").p),
    "permutation p": (0.013, lambda: t("partC_placebo").p_perm_two_sided[0]),
    "IRR without Gregory": (1.93, lambda: partC("PPML drop Gregory").irr),
    "IRR without Charles Mix": (2.16, lambda: partC("PPML drop Charles Mix").irr),
    "p without both": (0.50, lambda: partC("PPML drop Gregory and Charles Mix").p),
    "counties with any obligation": (14, lambda: t("partC_sample_summary").n_nonzero[0]),
    "top-two share": (0.56, lambda: t("partC_sample_summary").top2_share[0]),
    # Part D: no detectable link with rotational grazing
    "AME": (-0.0022, lambda: t("partD_ame").ame[0]),
    "AME p": (0.835, lambda: t("partD_ame").p[0]),
}


@pytest.mark.parametrize("claim", CLAIMS)
def test_paper_number(claim):
    printed, value = CLAIMS[claim]
    digits = len(str(printed).split(".")[1]) if isinstance(printed, float) else 0
    assert round(float(value()), digits) == printed
