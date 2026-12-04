"""clean_nrcs_fa: D9 NRCS Financial Assistance Program data (Practice_Political_Download.csv inside
financial-assistance-data.zip) → EQIP practice 314 (Brush Management) + 338 (Prescribed Burning) by SD county.

Unit = practice obligations (practice_count) and dollars obligated, by obligation fiscal year (Oct–Sep), FY2014–FY2023
(docs/hypotheses.md, definition (a)). Suppressed cells (suppressed == TRUE) → NA with flag, never 0. A county with no row for a
practice-year had no obligation of that practice in that year in this source, which is recorded as 0 with flag
'absent_row_zero' (the file lists only practice-years with obligations; documented in DATA_DICTIONARY.md).
Outputs: nrcs_fa_county_fy.csv (long), nrcs_fa_county.csv (66 rows, FY2014–2023 totals), nrcs_fa_state.csv."""
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, RAW, log_cleaning  # noqa: E402

COLS = ["Unnamed: 0", "geography_level", "state", "county_name", "fips_code", "program", "practice_code", "practice_name",
        "obligation_fy", "certification_fy", "practice_count", "dollars_obligated", "suppressed"]
FYS = [str(y) for y in range(2014, 2024)]


def main():
    z = zipfile.ZipFile(RAW / "nrcs_fa" / "financial-assistance-data.zip")
    with z.open("financial-assistance-data/Practice_Political_Download.csv") as f:
        d = pd.read_csv(f, dtype=str, keep_default_na=False)
    assert list(d.columns) == COLS, list(d.columns)
    n_in = len(d)
    print("geography levels:", d.geography_level.unique().tolist())
    # county rows carry a blank certification_fy; national/state rows carry 'Total' for the all-certification aggregate
    sd = d[(d.state == "South Dakota") & (d.program == "EQIP") & d.practice_code.isin(["314", "338"])
           & (((d.geography_level == "County") & (d.certification_fy == ""))
              | ((d.geography_level == "State") & (d.certification_fy == "Total")))].copy()
    # suppressed cells are blank or the literal string 'NA' in the source
    sd["count"] = pd.to_numeric(sd.practice_count.replace({"": np.nan, "NA": np.nan}))
    sd["usd"] = pd.to_numeric(sd.dollars_obligated.replace({"": np.nan, "NA": np.nan}))
    sd["supp"] = sd.suppressed.str.upper() == "TRUE"
    assert (sd.loc[sd.supp, "count"].isna()).all()
    cty = sd[sd.geography_level == "County"].copy()
    cty["fips"] = cty.fips_code.str.zfill(5)
    cty.loc[cty.fips == "46113", "fips"] = "46102"
    assert cty.fips.str.match(r"46\d{3}").all()
    state = sd[sd.geography_level == "State"].copy()
    counties = pd.read_csv(CLEAN / "sd_counties.csv", dtype={"fips": str}).fips
    bad = set(cty.fips) - set(counties)
    assert not bad, f"unknown county FIPS in FA data: {bad}"
    # long county × FY × practice with explicit flags
    grid = pd.MultiIndex.from_product([counties, FYS, ["314", "338"]], names=["fips", "obligation_fy", "practice_code"]).to_frame(index=False)
    f = cty[cty.obligation_fy.isin(FYS)][["fips", "obligation_fy", "practice_code", "count", "usd", "supp"]]
    assert not f.duplicated(["fips", "obligation_fy", "practice_code"]).any()
    L = grid.merge(f, how="left", on=["fips", "obligation_fy", "practice_code"], validate="1:1")
    L["flag"] = np.where(L.supp.isna(), "absent_row_zero", np.where(L.supp == True, "suppressed", "ok"))  # noqa: E712
    L.loc[L.flag == "absent_row_zero", ["count", "usd"]] = 0.0
    L = L.drop(columns="supp")
    L.to_csv(CLEAN / "nrcs_fa_county_fy.csv", index=False)
    # county totals over FY2014–2023: sum when no suppressed year; NA (flag) if any year is suppressed, unless the
    # county 'Total' FY row is published unsuppressed, in which case that published total is used (flag 'from_total_row')
    tot_rows = cty[cty.obligation_fy == "Total"].groupby(["fips", "practice_code"]).agg(count=("count", "first"),
                                                                                         usd=("usd", "first"), supp=("supp", "first"))
    out = []
    for fips in counties:
        r = {"fips": fips}
        for pc in ("314", "338"):
            sub = L[(L.fips == fips) & (L.practice_code == pc)]
            if (sub.flag == "suppressed").any():
                t = tot_rows.loc[(fips, pc)] if (fips, pc) in tot_rows.index else None
                if t is not None and not t.supp:
                    r[f"eqip{pc}_n"], r[f"eqip{pc}_usd_nominal"], r[f"eqip{pc}_flag"] = t["count"], t["usd"], "from_total_row"
                else:
                    r[f"eqip{pc}_n"], r[f"eqip{pc}_usd_nominal"], r[f"eqip{pc}_flag"] = np.nan, np.nan, "suppressed_year"
            else:
                r[f"eqip{pc}_n"], r[f"eqip{pc}_usd_nominal"] = sub["count"].sum(), sub.usd.sum()
                r[f"eqip{pc}_flag"] = "ok"
        out.append(r)
    o = pd.DataFrame(out)
    # real 2025 dollars: deflate each FY's obligations by its year (FY ≈ calendar year of its end)
    defl = pd.read_csv(CLEAN / "deflator.csv").set_index("year").to_usd_2025
    L["usd_2025"] = L.usd * L.obligation_fy.astype(int).map(defl)
    real = L.groupby(["fips", "practice_code"]).apply(lambda g: np.nan if (g.flag == "suppressed").any() else g.usd_2025.sum(),
                                                       include_groups=False).unstack()
    for pc in ("314", "338"):
        o[f"eqip{pc}_usd_2025"] = o.fips.map(real[pc])
        o[f"eqip{pc}_usd_2025_maxerr"] = 0.0
        fr = o[f"eqip{pc}_flag"] == "from_total_row"
        # County total published, some years suppressed: published years deflated exactly; the suppressed remainder
        # (published total − published years) deflated at the mean factor of the suppressed years. Worst-case error =
        # remainder × (max − min factor over the suppressed years) / 2, stored in _maxerr (decision log D-041).
        for i in o.index[fr]:
            sub = L[(L.fips == o.at[i, "fips"]) & (L.practice_code == pc)]
            known = sub[sub.flag != "suppressed"]
            sup_years = sub[sub.flag == "suppressed"].obligation_fy.astype(int)
            remainder = o.at[i, f"eqip{pc}_usd_nominal"] - known.usd.sum()
            f = sup_years.map(defl)
            o.at[i, f"eqip{pc}_usd_2025"] = known.usd_2025.sum() + remainder * f.mean()
            o.at[i, f"eqip{pc}_usd_2025_maxerr"] = remainder * (f.max() - f.min()) / 2
        o.loc[fr, f"eqip{pc}_flag"] = "from_total_row_real_approx"
    o["eqip_314_338_n"] = o.eqip314_n + o.eqip338_n
    o["eqip_314_338_usd_2025"] = o.eqip314_usd_2025 + o.eqip338_usd_2025
    o["eqip_314_338_usd_2025_maxerr"] = o.eqip314_usd_2025_maxerr + o.eqip338_usd_2025_maxerr
    approx_ok = {"ok", "from_total_row_real_approx"}
    o["eqip_314_338_flag"] = np.where(o.eqip314_flag.isin(approx_ok) & o.eqip338_flag.isin(approx_ok),
                                      np.where((o.eqip314_flag == "ok") & (o.eqip338_flag == "ok"), "ok", "real_approx"),
                                      o.eqip314_flag + "|" + o.eqip338_flag)
    o.to_csv(CLEAN / "nrcs_fa_county.csv", index=False)
    st = state[state.obligation_fy.isin(FYS + ["Total"])][["obligation_fy", "practice_code", "count", "usd", "supp"]]
    st.to_csv(CLEAN / "nrcs_fa_state.csv", index=False)
    log_cleaning("D9_nrcs_fa", rows_in=n_in, rows_out=len(o), recoded=int((L.flag == "absent_row_zero").sum()),
                 flagged=int((L.flag == "suppressed").sum()),
                 reason="SD EQIP 314/338, certification_fy Total, FY2014–2023; absent practice-year rows → 0 (flag); "
                        "suppressed → NA (flag); Shannon 46113→46102")
    print(o[["eqip314_flag", "eqip338_flag"]].apply(pd.Series.value_counts))
    print(f"OK clean_nrcs_fa: {len(o)} counties; total 314+338 practices = {o.eqip_314_338_n.sum():.0f}")


if __name__ == "__main__":
    main()
