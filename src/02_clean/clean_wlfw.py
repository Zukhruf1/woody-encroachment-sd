"""clean_wlfw: D3 WLFW county + state data tables → data/clean/wlfw_county.csv (66 rows) and wlfw_state.csv.
Units (WLFW data dictionary on the report page): areas in acres, biomass and yield gap in tons (herbaceous production),
treeCover in percent of analysis area. County keys: WLFW directory names matched to TIGER names with spaces and
punctuation removed (e.g. 'OglalaLakota' ↔ 'Oglala Lakota')."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, RAW, log_cleaning  # noqa: E402

COLS = ["ctyName", "staName", "year", "totalArea", "analysisArea", "biomass", "yieldGap", "cumYieldGap", "treeCover", "treeArea"]
YEARS = [1990, 2012, 2017, 2022]


def main():
    c = pd.read_csv(CLEAN / "sd_counties.csv", dtype={"fips": str})
    c["key"] = c.county_name.str.replace(r"[^A-Za-z]", "", regex=True)
    rows, n_in = [], 0
    for f in sorted((RAW / "wlfw" / "county").glob("*_data.csv")):
        d = pd.read_csv(f)
        assert list(d.columns) == COLS, (f.name, list(d.columns))
        assert d.year.is_unique and d.year.min() == 1990 and d.year.max() == 2022
        n_in += len(d)
        key = f.name.replace("_data.csv", "")
        r = {"key": key}
        for y in YEARS:
            r[f"wlfw_tree_ac_{y}"] = float(d.loc[d.year == y, "treeArea"].iloc[0])
        last = d[d.year == 2022].iloc[0]
        r.update(wlfw_analysis_ac=last.analysisArea, wlfw_total_ac=last.totalArea,
                 wlfw_biomass_tons_2022=last.biomass, wlfw_loss_tons_2022=last.yieldGap,
                 wlfw_cumloss_tons_1990_2022=last.cumYieldGap,
                 wlfw_loss_pct_2022=100 * last.yieldGap / (last.biomass + last.yieldGap))
        rows.append(r)
    w = pd.DataFrame(rows).merge(c[["fips", "key"]], on="key", how="outer", validate="1:1", indicator=True)
    assert (w._merge == "both").all() and len(w) == 66, w[w._merge != "both"]
    w = w.drop(columns=["_merge", "key"]).sort_values("fips")
    w.to_csv(CLEAN / "wlfw_county.csv", index=False)
    s = pd.read_csv(RAW / "wlfw" / "wlfw_sd_data.csv")
    s.to_csv(CLEAN / "wlfw_state.csv", index=False)
    log_cleaning("D3_wlfw", rows_in=n_in, rows_out=len(w), recoded=0, flagged=0,
                 reason="county tables reshaped to one row per county; loss % = yieldGap/(biomass+yieldGap) as on report map")
    print(f"OK clean_wlfw: {len(w)} counties")


if __name__ == "__main__":
    main()
