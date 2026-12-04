"""Download static (non-API, non-raster) sources into data/raw/<source>/.
Extension publications (SDSU, OSU, UNL) are not redistributed; their values are in data/raw/params/parameters.csv
and data/raw/sdsu/sdsu_pasture_rent_region_P-00117-2026.csv, with links in data/raw/README.md.
Idempotent: existing files are kept (raw data is frozen); check_sources.py verifies hashes."""
from dl import fetch

TERMS_USGOV = "US federal government work; public domain (17 USC 105)"

JOBS = [
    # D3 WLFW yield gap report, SD (RAP v3 revision) + its data table
    ("wlfw", "https://wlfw.org/yieldgap/SouthDakota/index.html", "wlfw_sd_index.html",
     "WLFW/USDA-NRCS public report page; cite Morford et al. 2022"),
    ("wlfw", "https://wlfw.org/yieldgap/SouthDakota/data.csv", "wlfw_sd_data.csv",
     "WLFW public data table ('Download the data table used to produce this report')"),
    # D1/D2 RAP documentation
    ("rap", "https://rangeland.ntsg.umt.edu/data/rap/rap-vegetation-cover/v3/README", "rap_cover_v3_README.txt",
     "RAP data: public, CC0/free use per RAP README"),
    ("rap", "https://rangeland.ntsg.umt.edu/data/rap/rap-vegetation-cover/v3/vegetation-cover-v3.md5", "rap_cover_v3.md5",
     "RAP checksum list"),
    ("rap", "https://rangeland.ntsg.umt.edu/data/rap/rap-vegetation-biomass/v3/README", "rap_biomass_v3_README.txt",
     "RAP data: public"),
    # D5 TIGER/Line 2023 counties
    ("tiger", "https://www2.census.gov/geo/tiger/TIGER2023/COUNTY/tl_2023_us_county.zip", "tl_2023_us_county.zip",
     TERMS_USGOV),
    # D9 NRCS financial assistance program data
    ("nrcs_fa", "https://www.farmers.gov/data/financial-assistance-download", "financial-assistance-download.html",
     TERMS_USGOV),
    ("nrcs_fa", "https://www.nrcs.usda.gov/sites/default/files/2023-08/financial-assistance-data.zip", "financial-assistance-data.zip",
     TERMS_USGOV),
    # DOI verification records (D4 Morford et al. 2022; Allred et al. 2021)
    ("doi", "https://api.crossref.org/works/10.1111/1365-2664.14288", "crossref_10.1111_1365-2664.14288.json",
     "Crossref metadata; public"),
    ("doi", "https://api.crossref.org/works/10.1111/2041-210x.13564", "crossref_10.1111_2041-210x.13564.json",
     "Crossref metadata; public (Allred et al. 2021, RAP v3)"),
    # Deflator: BEA NIPA annual bulk file (GDP implicit price deflator = series A191RD) + series register
    ("bea", "https://apps.bea.gov/national/Release/TXT/NipaDataA.txt", "NipaDataA.txt", TERMS_USGOV + " (BEA)"),
    ("bea", "https://apps.bea.gov/national/Release/TXT/SeriesRegister.txt", "SeriesRegister.txt", TERMS_USGOV + " (BEA)"),
    # D15 method document: NASS Grazing Fees release (AUM conversion; private non-irrigated land, January Cattle Survey)
    ("nass_docs", "https://www.nass.usda.gov/Charts_and_Maps/Grazing_Fees/", "NASS_grazing_fees_charts_page.html",
     TERMS_USGOV + " (USDA NASS)"),
    ("nass_docs", "https://www.nass.usda.gov/Charts_and_Maps/Grazing_Fees/gf_am.php", "NASS_grazing_fees_gf_am.html",
     TERMS_USGOV + " (USDA NASS)"),
    ("params", "https://obamawhitehouse.archives.gov/sites/default/files/omb/assets/omb/circulars/a004/a-4.pdf",
     "OMB_Circular_A-4_2003.pdf", TERMS_USGOV + " (OMB)"),
    # D11 GPGI eligible-area map (NRCS SD news release 2024-02-05; map image only)
    ("gpgi", "https://www.nrcs.usda.gov/sites/default/files/2024-02/SD_GPGI_Map.jpg", "SD_GPGI_Map.jpg", TERMS_USGOV),
    # Part B parameter sources that are US government works (the others are cited in data/raw/params/parameters.csv)
    ("params", "https://www.nrcs.usda.gov/sites/default/files/2022-10/Determining%20Carry%20Capacity%20and%20Stocking%20Rates%20_ND.pdf",
     "NRCS_ND_carrying_capacity.pdf", TERMS_USGOV),
]

if __name__ == "__main__":
    for src, url, fn, terms in JOBS:
        p = fetch(src, url, fn, terms, timeout=600)
        print(f"OK {src}/{fn} {p.stat().st_size:,} bytes")
