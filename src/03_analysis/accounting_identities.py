"""Accounting identities (scorecard check V2).
 (a) NRCS FA: for every FY × practice (314, 338) with no suppressed SD county cell, the county sums of practice counts
     and dollars equal the state row of the same file; where cells are suppressed, the published county sum ≤ state
     total and the suppressed counties are listed.
 (b) NASS Census: county sums of cattle inventory (2017, 2022) and of rotational/MIG grazing operations equal the
     published state totals, minus suppressed counties (listed).
 (c) rangeland acres ≤ county land area (TIGER ALAND) for all 66 counties.
Output results/tables/accounting_identities.csv (one row per identity) — status PASS only if every identity holds."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, TABLES  # noqa: E402


def main():
    rows = []
    L = pd.read_csv(CLEAN / "nrcs_fa_county_fy.csv", dtype={"fips": str, "obligation_fy": str, "practice_code": str})
    st = pd.read_csv(CLEAN / "nrcs_fa_state.csv", dtype={"obligation_fy": str, "practice_code": str})
    for (fy, pc), g in L.groupby(["obligation_fy", "practice_code"]):
        s = st[(st.obligation_fy == fy) & (st.practice_code == pc)]
        st_n = float(s["count"].iloc[0]) if len(s) and not pd.isna(s["count"].iloc[0]) else (0.0 if not len(s) else np.nan)
        st_usd = float(s["usd"].iloc[0]) if len(s) and not pd.isna(s["usd"].iloc[0]) else (0.0 if not len(s) else np.nan)
        supp = g[g.flag == "suppressed"].fips.tolist()
        cn, cu = g["count"].sum(skipna=True), g.usd.sum(skipna=True)
        if np.isnan(st_n):
            status, rule = "NOT_CHECKABLE", "state total suppressed in source; identity cannot be checked"
        elif supp:
            status = "PASS" if (cn <= st_n + 1e-9) and (cu <= st_usd + 0.01) else "FAIL"
            rule = "county sum (published) ≤ state; suppressed counties listed"
        else:
            status = "PASS" if abs(cn - st_n) < 1e-9 and abs(cu - st_usd) < 0.01 else "FAIL"
            rule = "county sum = state"
        rows.append(dict(identity=f"EQIP {pc} FY{fy}", rule=rule, county_sum=f"{cn:.0f} practices; ${cu:,.2f}",
                         state_total=f"{st_n:.0f} practices; ${st_usd:,.2f}", suppressed=";".join(supp), status=status))
    c = pd.read_csv(CLEAN / "nass_census_county.csv", dtype={"fips": str})
    s = pd.read_csv(CLEAN / "nass_census_state.csv", dtype={"fips": str})
    for var in ("cattle_head", "rotgraze_ops", "cattle_ops", "beef_cows_head"):
        for y in (2017, 2022):
            g = c[c.year == y]
            supp = g[g[f"{var}_flag"] != "ok"].fips.tolist()
            tot = float(s[s.year == y][var].iloc[0])
            cs = g[var].sum(skipna=True)
            ok = (abs(cs - tot) < 0.5) if not supp else (cs <= tot)
            rows.append(dict(identity=f"Census {y} {var}", rule="county sum = state total" if not supp else "county sum (published) ≤ state; suppressed listed",
                             county_sum=f"{cs:,.0f}", state_total=f"{tot:,.0f}", suppressed=";".join(supp), status="PASS" if ok else "FAIL"))
    p = pd.read_csv(CLEAN / "county_panel.csv", dtype={"fips": str})
    ratio = p.rangeland_ac / p.land_ac_tiger
    ok = bool((ratio <= 1.0).all())
    rows.append(dict(identity="rangeland acres ≤ county land area (TIGER ALAND)", rule="all 66 counties",
                     county_sum=f"max ratio {ratio.max():.4f} ({p.loc[ratio.idxmax(), 'county_name']})", state_total="",
                     suppressed="", status="PASS" if ok else "FAIL"))
    d = pd.DataFrame(rows)
    d.to_csv(TABLES / "accounting_identities.csv", index=False)
    print(d.status.value_counts().to_dict())
    print(d[d.status == "FAIL"].to_string(index=False))
    print("OK accounting_identities")


if __name__ == "__main__":
    main()
