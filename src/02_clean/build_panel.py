"""build_panel: data/clean/county_panel.csv — exactly 66 rows keyed on 5-digit FIPS.

Every merge is 1:1 on fips with an asserted row count. Every column that can be NA has a *_flag column whose
value explains the NA. Units are in column names; dollars are real 2025 USD unless named _nominal.
Reference years: Census of Agriculture = calendar year; EQIP = federal fiscal year (Oct–Sep) FY2014–FY2023;
RAP = growing-season annual product; NASS county pasture rent = survey year 2025.
Tree-cover measures use the main mask (decision log D-012/D-018): NLCD 2021 excluding water, developed, cultivated crops."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, log_cleaning  # noqa: E402

AC_PER_PX = 900 / 4046.8564224
YEARS = [1990, 2012, 2017, 2022, 2025]
RENT_YEAR = 2025


def merge1(a, b, name):
    """Left-merge b onto the 66-county frame a on fips; fails if the merge is not 1:1 or changes the row count."""
    n = len(a)
    m = a.merge(b, on="fips", how="left", validate="1:1", indicator=True)
    unmatched = m[m._merge != "both"].fips.tolist()
    if unmatched:
        print(f"  {name}: unmatched panel keys {unmatched}")
    assert len(m) == n, f"{name} changed row count"
    return m.drop(columns="_merge")


def tree_measures():
    """County tree-cover measures from the pixel histograms: rangeland acres (main-mask area, fixed across years),
    tree acres and tree-covered share (%) for each year, and the changes used as outcome (1990→2022) and as the
    pre-period regressor (1990→2012), in percentage points. Tree acres under three other masks are kept for comparison."""
    h = pd.read_csv(CLEAN / "rap_tree_hist.csv", dtype={"fips": str})
    h["tree_ac"] = h.tree_cover_pct / 100 * h.n_pixels * AC_PER_PX
    h["ac"] = h.n_pixels * AC_PER_PX
    g = h.groupby(["mask", "year", "fips"]).agg(tree_ac=("tree_ac", "sum"), ac=("ac", "sum")).reset_index()
    m = g[g["mask"] == "main"].pivot(index="fips", columns="year", values=["tree_ac", "ac"])
    out = pd.DataFrame(index=m.index)
    out["rangeland_ac"] = m[("ac", 2022)]
    for y in YEARS:
        out[f"tree_ac_{y}"] = m[("tree_ac", y)]
        out[f"tree_share_pct_{y}"] = 100 * m[("tree_ac", y)] / m[("ac", y)]
    out["tree_chg_pp_1990_2012"] = out.tree_share_pct_2012 - out.tree_share_pct_1990
    out["tree_chg_pp_1990_2022"] = out.tree_share_pct_2022 - out.tree_share_pct_1990
    out["tree_chg_ac_1990_2022"] = out.tree_ac_2022 - out.tree_ac_1990
    for mk in ("main_bps", "nlcd_52_71", "all_land"):
        s = g[(g["mask"] == mk)].pivot(index="fips", columns="year", values="tree_ac")
        out[f"tree_ac_2022_{mk}"] = s[2022]
        out[f"tree_ac_1990_{mk}"] = s[1990]
    return out.reset_index()


def census():
    """Census of Agriculture items for 2017 and 2022, reshaped wide (one column per item-year) with their flags."""
    c = pd.read_csv(CLEAN / "nass_census_county.csv", dtype={"fips": str})
    vars_ = ["rotgraze_ops", "cattle_ops", "cattle_head", "beef_cows_head", "beef_cow_ops", "woodland_pastured_ac",
             "perm_pasture_range_ac", "pastureland_all_ac", "land_in_farms_ac", "farm_ops", "avg_farm_size_ac",
             "producer_age_avg_yr"]
    parts = []
    for y in (2017, 2022):
        s = c[c.year == y].set_index("fips")
        d = pd.DataFrame(index=s.index)
        for v in vars_:
            d[f"{v}_{y}"] = s[v]
            d[f"{v}_{y}_flag"] = s[f"{v}_flag"]
        parts.append(d)
    return pd.concat(parts, axis=1).reset_index()


def rent(regions):
    """Pasture cash rent 2025 ($/acre): the NASS county value where published, otherwise the SDSU regional average,
    with a flag and a source column recording which one was used."""
    r = pd.read_csv(CLEAN / "nass_rent_county.csv", dtype={"fips": str})
    r = r[r.year == RENT_YEAR].set_index("fips")
    s = pd.read_csv(CLEAN / "sdsu_pasture_rent_region.csv")
    s = s[s.year == RENT_YEAR].set_index("sdsu_region").rent_pasture_sdsu_usd_per_ac_nominal
    out = regions[["fips", "sdsu_region"]].copy()
    county = out.fips.map(r.rent_pasture_usd_per_ac_nominal)
    out["rent_pasture_usd_per_ac_2025"] = county.fillna(out.sdsu_region.map(s))
    out["rent_pasture_usd_per_ac_2025_flag"] = np.where(county.notna(), "ok", "sdsu_region_fallback")
    out["rent_pasture_source"] = np.where(county.notna(), f"NASS county cash rent {RENT_YEAR}",
                                          f"SDSU P-00117-2026 regional average {RENT_YEAR}")
    return out.drop(columns="sdsu_region")


def main():
    base = pd.read_csv(CLEAN / "sd_counties.csv", dtype={"fips": str})
    assert len(base) == 66
    reg = pd.read_csv(CLEAN / "county_regions.csv", dtype={"fips": str}).drop(columns="county_name")
    p = merge1(base, reg, "regions")
    p = merge1(p, tree_measures(), "RAP×NLCD zonal")
    p = merge1(p, pd.read_csv(CLEAN / "wlfw_county.csv", dtype={"fips": str}), "WLFW")
    p = merge1(p, census(), "NASS census")
    p = merge1(p, rent(reg), "rent")
    fa = pd.read_csv(CLEAN / "nrcs_fa_county.csv", dtype={"fips": str})
    p = merge1(p, fa, "NRCS FA")
    # flags for EQIP numeric columns
    for pc in ("314", "338"):
        p[f"eqip{pc}_n_flag"] = np.where(p[f"eqip{pc}_n"].isna(), p[f"eqip{pc}_flag"], "ok")
        p[f"eqip{pc}_usd_2025_flag"] = np.where(p[f"eqip{pc}_usd_2025"].isna(), p[f"eqip{pc}_flag"], "ok")
        p[f"eqip{pc}_usd_nominal_flag"] = np.where(p[f"eqip{pc}_usd_nominal"].isna(), p[f"eqip{pc}_flag"], "ok")
    p["eqip_314_338_n_flag"] = np.where(p.eqip_314_338_n.isna(), p.eqip_314_338_flag, "ok")
    p["eqip_314_338_usd_2025_flag"] = np.where(p.eqip_314_338_usd_2025.isna(), p.eqip_314_338_flag, "ok")
    p["eqip_314_338_usd_2025_source"] = np.where(p.eqip_314_338_flag == "real_approx",
                                                 "published total; suppressed years deflated at mean factor (see _maxerr)",
                                                 np.where(p.eqip_314_338_flag == "ok", "all years published", p.eqip_314_338_flag))
    p = p.drop(columns=["eqip314_flag", "eqip338_flag", "eqip_314_338_flag"])
    # derived model variables
    p["cattle_per_rangeland_ac_2022"] = p.cattle_head_2022 / p.rangeland_ac
    p["cattle_per_rangeland_ac_2022_flag"] = p.cattle_head_2022_flag
    p["log_rangeland_ac"] = np.log(p.rangeland_ac)
    for y in (2017, 2022):
        p[f"rotgraze_share_cattle_ops_{y}"] = p[f"rotgraze_ops_{y}"] / p[f"cattle_ops_{y}"]
        p[f"rotgraze_share_cattle_ops_{y}_flag"] = np.where(p[f"rotgraze_share_cattle_ops_{y}"].isna(),
                                                            p[f"rotgraze_ops_{y}_flag"] + "|" + p[f"cattle_ops_{y}_flag"], "ok")
        p[f"rotgraze_share_all_farms_{y}"] = p[f"rotgraze_ops_{y}"] / p[f"farm_ops_{y}"]
        p[f"rotgraze_share_all_farms_{y}_flag"] = np.where(p[f"rotgraze_share_all_farms_{y}"].isna(), "component_na", "ok")
        p[f"pasture_share_lif_{y}"] = p[f"pastureland_all_ac_{y}"] / p[f"land_in_farms_ac_{y}"]
        p[f"pasture_share_lif_{y}_flag"] = np.where(p[f"pasture_share_lif_{y}"].isna(), "component_na", "ok")
    # assertions
    assert p.fips.is_unique and len(p) == 66
    assert (p.rangeland_ac <= p.total_ac_5070 * 1.0001).all(), "rangeland > county area"
    for y in YEARS:
        assert (p[f"tree_ac_{y}"] <= p.rangeland_ac).all() and (p[f"tree_ac_{y}"] >= 0).all()
    for y in (2017, 2022):
        s = p[f"rotgraze_share_cattle_ops_{y}"].dropna()
        assert s.between(0, 1).all(), f"rotational share outside [0,1] in {y}: {s[~s.between(0, 1)]}"
    # NA must be explained by a flag column
    for col in p.columns:
        if col.endswith("_flag") or not pd.api.types.is_numeric_dtype(p[col]):
            continue
        na = p[col].isna()
        if na.any():
            fl = col + "_flag"
            assert fl in p.columns and (p.loc[na, fl] != "ok").all(), f"unexplained NA in {col}"
    p = p.sort_values("fips")
    p.to_csv(CLEAN / "county_panel.csv", index=False)
    log_cleaning("T2_county_panel", rows_in=66, rows_out=len(p), recoded=int((p.rent_pasture_usd_per_ac_2025_flag != "ok").sum()),
                 flagged=int(sum(p[c].ne("ok").sum() for c in p.columns if c.endswith("_flag"))),
                 reason="1:1 merges on fips (asserted); rent fallback to SDSU region where NASS county rent missing; "
                        "all NA explained by *_flag")
    print(f"OK build_panel: {p.shape[0]} rows x {p.shape[1]} cols; EQIP 314+338 count NA in {p.eqip_314_338_n.isna().sum()} counties; "
          f"rent fallback {int((p.rent_pasture_usd_per_ac_2025_flag != 'ok').sum())}")


if __name__ == "__main__":
    main()
