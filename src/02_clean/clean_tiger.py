"""clean_tiger: D5 TIGER/Line 2023 counties → data/clean/sd_counties.gpkg (EPSG:5070) and sd_counties.csv.
Asserts exactly 66 South Dakota counties (STATEFP 46), 5-character FIPS 46001–46137, and that the
pre-2015 Shannon County code 46113 is absent (renamed Oglala Lakota, 46102)."""
import sys
from pathlib import Path

import geopandas as gpd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, RAW, log_cleaning  # noqa: E402

M2_PER_ACRE = 4046.8564224


def main():
    us = gpd.read_file(f"zip://{RAW / 'tiger' / 'tl_2023_us_county.zip'}")
    expected = {"STATEFP", "COUNTYFP", "GEOID", "NAME", "NAMELSAD", "ALAND", "AWATER", "geometry"}
    missing = expected - set(us.columns)
    assert not missing, f"TIGER columns missing: {missing}"
    sd = us[us["STATEFP"] == "46"].copy()
    assert len(sd) == 66, f"expected 66 SD counties, got {len(sd)}"
    sd["fips"] = sd["GEOID"].astype(str)
    assert sd["fips"].str.fullmatch(r"46\d{3}").all() and sd["fips"].is_unique
    assert "46113" not in set(sd["fips"]) and "46102" in set(sd["fips"]), "Shannon/Oglala Lakota code check"
    sd = sd.to_crs(5070)
    sd["county_name"] = sd["NAME"]
    sd["land_ac_tiger"] = sd["ALAND"].astype(float) / M2_PER_ACRE
    sd["total_ac_5070"] = sd.geometry.area / M2_PER_ACRE
    out = sd[["fips", "county_name", "land_ac_tiger", "total_ac_5070", "geometry"]].sort_values("fips")
    out.to_file(CLEAN / "sd_counties.gpkg", driver="GPKG")
    out.drop(columns="geometry").to_csv(CLEAN / "sd_counties.csv", index=False)
    log_cleaning("D5_tiger", rows_in=len(us), rows_out=len(out), recoded=0, flagged=0,
                 reason="filtered STATEFP 46; reprojected to EPSG:5070; ALAND m2 → acres")
    print(f"OK clean_tiger: {len(out)} counties")


if __name__ == "__main__":
    main()
