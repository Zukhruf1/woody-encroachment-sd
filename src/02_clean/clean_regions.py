"""clean_regions: county attributes that come from documents rather than data files.
 - SDSU land-market region (D8 P-00117-2026, Figure 1 + Appendix Table 2 county clusters; manual_inputs/sdsu_regions.csv)
 - SDSU regional pasture/rangeland cash rent 2022–2026 ($/ac, nominal), transcribed from P-00117-2026 Appendix Table 1
   (data/raw/sdsu/sdsu_pasture_rent_region_P-00117-2026.csv; the PDF itself is not redistributed)
 - West River dummy = SDSU Northwest, Southwest and South Central regions = the 22 counties west of the Missouri River
 - GPGI dummy (D11), digitized from the NRCS SD map (manual_inputs/gpgi_counties_digitized.csv, decision log D-019)
Outputs data/clean/county_regions.csv and data/clean/sdsu_pasture_rent_region.csv."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, RAW, log_cleaning  # noqa: E402

HERE = Path(__file__).resolve().parent
WEST = {"Northwest", "Southwest", "South Central"}


def sdsu_rents():
    d = pd.read_csv(RAW / "sdsu" / "sdsu_pasture_rent_region_P-00117-2026.csv")
    d = d[["sdsu_region", "year", "rent_pasture_sdsu_usd_per_ac_nominal"]]
    assert len(d) == 45 and d.groupby("year").size().eq(9).all(), len(d)
    # spot checks against the text of Table 2 / section 2.2 (statewide 2026 = $44, 2025 = $42)
    s = d[d.sdsu_region == "State"].set_index("year").rent_pasture_sdsu_usd_per_ac_nominal
    assert s[2026] == 44 and s[2025] == 42, s
    d.to_csv(CLEAN / "sdsu_pasture_rent_region.csv", index=False)
    return d


def main():
    c = pd.read_csv(CLEAN / "sd_counties.csv", dtype={"fips": str})
    reg = pd.read_csv(HERE / "manual_inputs" / "sdsu_regions.csv")
    assert len(reg) == 66 and reg.county_name.is_unique
    g = pd.read_csv(HERE / "manual_inputs" / "gpgi_counties_digitized.csv")
    m = c[["fips", "county_name"]].merge(reg, on="county_name", how="left", validate="1:1")
    assert m.sdsu_region.notna().all(), m[m.sdsu_region.isna()]
    m["west_river"] = m.sdsu_region.isin(WEST).astype(int)
    assert m.west_river.sum() == 22, m.west_river.sum()
    gp = g[g.gpgi == 1].county_name
    assert set(gp) <= set(m.county_name), set(gp) - set(m.county_name)
    m["gpgi"] = m.county_name.isin(gp).astype(int)
    m["gpgi_borderline"] = m.county_name.isin(g[g.borderline == 1].county_name).astype(int)
    # cross-check: eastern SDSU regions align with NASS Agricultural Statistics Districts (SDSU text p.3)
    nass = pd.read_csv(CLEAN / "nass_rent_county.csv", dtype={"fips": str})[["fips", "asd_desc"]].drop_duplicates("fips")
    x = m.merge(nass, on="fips", how="left")
    east = x[x.sdsu_region.isin(["Southeast", "East Central", "Northeast", "North Central", "Central", "South Central"])]
    mism = east[east.asd_desc.notna() & (east.asd_desc.str.title() != east.sdsu_region)]
    print("SDSU-region vs NASS ASD mismatches (east + South Central):", len(mism), mism[["county_name", "sdsu_region", "asd_desc"]].values.tolist())
    m.to_csv(CLEAN / "county_regions.csv", index=False)
    rents = sdsu_rents()
    log_cleaning("D8_D11_regions", rows_in=66, rows_out=len(m), recoded=0, flagged=int(m.gpgi_borderline.sum()),
                 reason=f"SDSU regions (manual from Fig.1/App.Table 2), West River = NW+SW+SC (22), GPGI digitized "
                        f"({int(m.gpgi.sum())} counties, borderline flagged); SDSU pasture rents parsed {len(rents)} rows; "
                        f"ASD mismatches {len(mism)}")
    print(f"OK clean_regions: west_river={m.west_river.sum()} gpgi={m.gpgi.sum()}")


if __name__ == "__main__":
    main()
