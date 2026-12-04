"""clean_nass: D7, D14, D15, D16 (NASS Quick Stats raw pulls) → tidy county/state tables in data/clean/.

Protocol: explicit schema (all IDs as text), FIPS = '46' + county_ansi (3 chars), Shannon County 46113 → 46102,
suppression codes → NA with a _flag column (never 0), commas stripped, units in column names, duplicates asserted.
Outputs
  nass_census_county.csv  fips × census year (2017, 2022), wide
  nass_census_state.csv   state totals for the same items (for the accounting identities, scorecard check V2)
  nass_rent_county.csv    county pasture cash rent $/ac by year (nominal) + flag
  nass_rent_district.csv  Agricultural Statistics District pasture rent $/ac by year
  nass_grazing_fee_state.csv  SD $/AUM (per animal unit per month), cow-calf and per-head rates by year
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, RAW, log_cleaning  # noqa: E402

SRC = RAW / "nass"
SCHEMA = ["source_desc", "commodity_desc", "short_desc", "domain_desc", "domaincat_desc", "agg_level_desc",
          "state_fips_code", "asd_code", "asd_desc", "county_ansi", "county_name", "year", "reference_period_desc", "Value"]
# NASS publication codes → flag (value becomes NA). '-' is not documented as zero by NASS Quick Stats, so it is NA too.
CODES = {"(D)": "D_withheld", "(Z)": "Z_less_than_half_unit", "(NA)": "NA_not_available", "(X)": "X_not_applicable",
         "(S)": "S_insufficient_reports", "(L)": "L_less_than_level", "(H)": "H_cv_ge_99.95", "-": "dash"}
CENSUS_ITEMS = {
    "PRACTICES, ROTATIONAL OR MGMT INTENSIVE GRAZING - NUMBER OF OPERATIONS": "rotgraze_ops",
    "CATTLE, INCL CALVES - OPERATIONS WITH INVENTORY": "cattle_ops",
    "CATTLE, INCL CALVES - INVENTORY": "cattle_head",
    "CATTLE, COWS, BEEF - INVENTORY": "beef_cows_head",
    "CATTLE, COWS, BEEF - OPERATIONS WITH INVENTORY": "beef_cow_ops",
    "AG LAND, WOODLAND, PASTURED - ACRES": "woodland_pastured_ac",
    "AG LAND, PASTURELAND, (EXCL CROPLAND & WOODLAND) - ACRES": "perm_pasture_range_ac",
    "AG LAND, PASTURELAND - ACRES": "pastureland_all_ac",
    "FARM OPERATIONS - ACRES OPERATED": "land_in_farms_ac",
    "FARM OPERATIONS - NUMBER OF OPERATIONS": "farm_ops",
    "FARM OPERATIONS - AREA OPERATED, MEASURED IN ACRES / OPERATION": "avg_farm_size_ac",
    "PRODUCERS - AGE, AVG, MEASURED IN YEARS": "producer_age_avg_yr",
}
STATS = dict(recoded=0, flagged=0)


MALFORMED = {}


def load(fname):
    """Read with the csv module. A few 2017 state-level demographic rows in the source contain an unquoted comma
    in the domain ('PRODUCERS, PRINCIPAL'), giving 40 fields instead of 39. They are dropped after asserting that
    none of them belongs to the TOTAL domain used here; the count is logged."""
    import csv
    with open(SRC / fname, newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    header, body = rows[0], rows[1:]
    good = [r for r in body if len(r) == len(header)]
    bad = [r for r in body if len(r) != len(header)]
    di = header.index("domain_desc")
    assert all(r[di] != "TOTAL" for r in bad), f"{fname}: malformed TOTAL-domain row"
    if bad:
        MALFORMED[fname] = len(bad)
    d = pd.DataFrame(good, columns=header)
    missing = set(SCHEMA) - set(d.columns)
    assert not missing, f"{fname}: missing columns {missing}"
    return d[SCHEMA].copy()


def parse_value(s: pd.Series):
    """Split a NASS 'Value' column into (number, flag). Publication codes such as (D) withheld to avoid disclosure
    become NA with a named flag; they are never read as zero. Thousands separators are removed; anything that is
    neither a number nor a known code stops the run."""
    raw = s.str.strip()
    flag = raw.map(CODES).fillna("")
    num = pd.to_numeric(raw.str.replace(",", "", regex=False).where(flag == ""), errors="coerce")
    bad = (flag == "") & num.isna()
    assert not bad.any(), f"unparsed values: {raw[bad].unique()[:10]}"
    STATS["flagged"] += int((flag != "").sum())
    STATS["recoded"] += int(raw.str.contains(",").sum())
    return num, flag.replace("", "ok")


def fips_of(d):
    """5-digit county FIPS from the 3-digit ANSI code; the pre-2015 Shannon County code 46113 is mapped to
    Oglala Lakota County 46102 so that every source uses the 2023 county list."""
    f = "46" + d["county_ansi"].str.zfill(3)
    n_shannon = int((f == "46113").sum())
    f = f.where(f != "46113", "46102")
    if n_shannon:
        print(f"  mapped {n_shannon} Shannon County (46113) records to 46102")
    return f, n_shannon


def census():
    out_c, out_s, rows_in, shannon = [], [], 0, 0
    for yr in ("2017", "2022"):
        for com in ("practices", "cattle", "ag_land", "farm_operations", "producers"):
            for lvl, store in (("county", out_c), ("state", out_s)):
                d = load(f"census_{yr}_{com}_{lvl}.csv")
                rows_in += len(d)
                d = d[(d.domain_desc == "TOTAL") & d.short_desc.isin(CENSUS_ITEMS)].copy()
                if lvl == "county":
                    d = d[d.county_ansi.str.strip() != ""]
                    d["fips"], n = fips_of(d)
                    shannon += n
                else:
                    d["fips"] = "46"
                d["var"] = d.short_desc.map(CENSUS_ITEMS)
                d["value"], d["flag"] = parse_value(d.Value)
                assert not d.duplicated(["fips", "year", "var"]).any(), f"duplicates in {yr} {com} {lvl}"
                store.append(d[["fips", "year", "var", "value", "flag"]])
    wide = {}
    for name, parts in (("county", out_c), ("state", out_s)):
        long = pd.concat(parts)
        v = long.pivot(index=["fips", "year"], columns="var", values="value")
        f = long.pivot(index=["fips", "year"], columns="var", values="flag").add_suffix("_flag")
        w = v.join(f).reset_index()
        w["year"] = w["year"].astype(int)
        wide[name] = w
    c = wide["county"]
    assert c.groupby("year").fips.nunique().eq(66).all(), c.groupby("year").fips.nunique()
    for var in CENSUS_ITEMS.values():
        if f"{var}_flag" in c:
            c[f"{var}_flag"] = c[f"{var}_flag"].fillna("row_absent_in_source")
    c.to_csv(CLEAN / "nass_census_county.csv", index=False)
    wide["state"].to_csv(CLEAN / "nass_census_state.csv", index=False)
    return rows_in, len(c), shannon


def rent():
    d = load("survey_rent_county.csv")
    n_in = len(d)
    d = d[d.short_desc == "RENT, CASH, PASTURELAND - EXPENSE, MEASURED IN $ / ACRE"].copy()
    other = d[d.county_ansi.str.strip() == ""]
    d = d[d.county_ansi.str.strip() != ""].copy()
    d["fips"], n_sh = fips_of(d)
    d["rent_pasture_usd_per_ac_nominal"], d["rent_flag"] = parse_value(d.Value)
    d["year"] = d.year.astype(int)
    assert not d.duplicated(["fips", "year"]).any()
    d[["fips", "year", "asd_code", "asd_desc", "rent_pasture_usd_per_ac_nominal", "rent_flag"]].sort_values(
        ["fips", "year"]).to_csv(CLEAN / "nass_rent_county.csv", index=False)
    a = load("survey_rent_agricultural_district.csv")
    a = a[a.short_desc == "RENT, CASH, PASTURELAND - EXPENSE, MEASURED IN $ / ACRE"].copy()
    a["rent_pasture_usd_per_ac_nominal"], a["rent_flag"] = parse_value(a.Value)
    a["year"] = a.year.astype(int)
    a[["asd_code", "asd_desc", "year", "rent_pasture_usd_per_ac_nominal", "rent_flag"]].to_csv(
        CLEAN / "nass_rent_district.csv", index=False)
    log_cleaning("D7_nass_rent", rows_in=n_in, rows_out=len(d), recoded=0, flagged=int((d.rent_flag != "ok").sum()),
                 reason=f"pasture rent county rows; {len(other)} 'other (combined) counties' rows excluded "
                        f"(no county key); Shannon→46102 mapped {n_sh}")


def grazing_fee():
    d = load("survey_rent_state.csv")
    m = {"RENT, PER ANIMAL UNIT - PRICE PAID, MEASURED IN $ / MONTH": "graze_usd_per_aum_nominal",
         "RENT, PER COW-CALF - PRICE PAID, MEASURED IN $ / MONTH": "graze_usd_per_cowcalf_month_nominal",
         "RENT, PER HEAD - PRICE PAID, MEASURED IN $ / MONTH": "graze_usd_per_head_month_nominal",
         "RENT, CASH, PASTURELAND - EXPENSE, MEASURED IN $ / ACRE": "rent_pasture_state_usd_per_ac_nominal"}
    d = d[d.short_desc.isin(m)].copy()
    d["var"] = d.short_desc.map(m)
    d["value"], d["flag"] = parse_value(d.Value)
    d["year"] = d.year.astype(int)
    assert not d.duplicated(["year", "var"]).any()
    w = d.pivot(index="year", columns="var", values="value").reset_index()
    w.to_csv(CLEAN / "nass_grazing_fee_state.csv", index=False)
    log_cleaning("D15_nass_grazing_fee", rows_in=len(d), rows_out=len(w), recoded=0, flagged=int((d.flag != "ok").sum()),
                 reason="SD state per-AUM / cow-calf / per-head monthly rates and state pasture rent, wide by year")


def main():
    n_in, n_out, sh = census()
    log_cleaning("D14_D16_nass_census", rows_in=n_in, rows_out=n_out, recoded=STATS["recoded"], flagged=STATS["flagged"],
                 reason=f"domain TOTAL; selected {len(CENSUS_ITEMS)} items; suppression codes→NA+flag; "
                        f"commas stripped; Shannon→46102 mapped {sh}; malformed non-TOTAL source rows dropped: {MALFORMED}")
    rent()
    grazing_fee()
    print("OK clean_nass")


if __name__ == "__main__":
    main()
