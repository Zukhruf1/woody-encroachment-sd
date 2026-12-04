"""clean_deflator: BEA GDP implicit price deflator (NIPA series A191RD, annual, 2017 = 100) → data/clean/deflator.csv
with a factor converting nominal dollars of year t to real 2025 dollars: usd_2025 = usd_t × (P_2025 / P_t).
Base year 2025 = latest complete year in the BEA file and the year of the NASS grazing fee used in Part B."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, RAW, log_cleaning  # noqa: E402

BASE = 2025


def main():
    d = pd.read_csv(RAW / "bea" / "NipaDataA.txt", dtype=str)
    d.columns = [c.lstrip("%") for c in d.columns]
    assert list(d.columns) == ["SeriesCode", "Period", "Value"], d.columns
    s = d[d.SeriesCode == "A191RD"].copy()
    s["year"] = s.Period.astype(int)
    s["gdp_deflator_2017eq100"] = s.Value.str.replace(",", "").astype(float)
    assert not s.year.duplicated().any() and BASE in set(s.year)
    p = s.set_index("year").gdp_deflator_2017eq100
    out = pd.DataFrame({"year": p.index, "gdp_deflator_2017eq100": p.values,
                        "to_usd_2025": p[BASE] / p.values})
    out = out[out.year >= 1979]
    out.to_csv(CLEAN / "deflator.csv", index=False)
    log_cleaning("BEA_deflator", rows_in=len(d), rows_out=len(out), recoded=len(out), flagged=0,
                 reason="A191RD annual; commas stripped; factor to 2025 dollars")
    print(f"OK clean_deflator: {out.year.min()}–{out.year.max()}, base {BASE}")


if __name__ == "__main__":
    main()
