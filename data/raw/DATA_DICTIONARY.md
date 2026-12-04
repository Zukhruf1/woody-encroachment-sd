# Data dictionary (raw sources)

Every file listed here is frozen in `data/raw/<source>/` (the large rasters and zips, and the NRCS payment-schedule capture, are distributed in the GitHub Release zips rather than in git; `make fetch_release` puts them in place), recorded in `MANIFEST.csv` (URL, access date, sha256, terms) and checked by `src/01_download/check_sources.py`. Cleaning happens only in `src/02_clean/` (one script per source). Reference years: Census of Agriculture = calendar year; EQIP = federal fiscal year (Oct–Sep); RAP = annual growing-season product; NASS rent/grazing-fee surveys = survey year.

## Missing-value and suppression codes → handling

| Code (source) | Meaning | Clean value | `_flag` value |
|---|---|---|---|
| `(D)` NASS | withheld to avoid disclosing individual operations | NA | `D_withheld` |
| `(Z)` NASS | less than half the unit shown | NA | `Z_less_than_half_unit` |
| `(NA)` NASS | not available | NA | `NA_not_available` |
| `(X)` NASS | not applicable | NA | `X_not_applicable` |
| `(S)`, `(L)`, `(H)` NASS | insufficient reports / below level / CV ≥ 99.95 | NA | `S_…`, `L_…`, `H_…` |
| `-` NASS | not documented as zero by Quick Stats | NA | `dash` |
| NASS item row absent for a county | item not published for that county | NA | `row_absent_in_source` |
| NRCS FA `suppressed == TRUE` (count/dollars blank or literal `NA`) | suppressed for privacy | NA | `suppressed` / `suppressed_year` |
| NRCS FA practice-year row absent | no obligation of that practice that year in the source | 0 | `absent_row_zero` |
| NRCS FA county FY total published while a year is suppressed | total known, year split unknown | count kept; real $ NA | `from_total_row(_nominal_only)` |
| RAP band value 255 | no data | excluded from zonal sums | counted in `rap_zonal_pixel_counts.csv` |
| NASS county pasture rent missing for 2025 | not published | SDSU regional 2025 average used | `sdsu_region_fallback` |

No suppression code is ever converted to 0.

## D1 RAP vegetation cover v3 (`rap/`)
- `rap_cover_v3_tree_{1990,2012,2017,2022,2025}_sd.tif`: windowed /vsicurl/ extracts of `vegetation-cover-v3-<year>.tif`, band 6 = tree cover (% of pixel, integer 0–100), uint8, nodata 255, EPSG:4326, ≈30 m (0.000269495°), bbox = TIGER SD bounds ± 0.02°. 2025 is descriptive only.
- `rap_cover_v3_README.txt` (band order, CC0 licence, citation Allred et al. 2021), `rap_cover_v3.md5` (publisher checksums of the full CONUS files), `rap_biomass_v3_README.txt` (D2; context only).

## D3 WLFW yield-gap reports (`wlfw/`)
- `wlfw_sd_index.html`: SD report page (updated 2023-11-10, RAP v3, through 2022). Headline values: 2022 production loss 209,671 tons (1.08%); tree cover 2022 736,354 ac; change since 1990 +191,925 ac; analysis-area definition (excludes CDL cultivated, NLCD developed, LANDFIRE historically forested).
- `wlfw_sd_data.csv` and `county/<County>_data.csv` (66): columns `ctyName, staName, year (1990–2022), totalArea (ac), analysisArea (ac), biomass (tons herbaceous production), yieldGap (tons lost vs 1990 tree cover), cumYieldGap (tons), treeCover (% of analysis area), treeArea (ac)`.

## D4 Morford et al. (2022) — `doi/crossref_10.1111_1365-2664.14288.json` (Crossref record; J. Appl. Ecol. 59(12): 2971–2982). Also the Crossref record for Allred et al. 2021.

## D5 TIGER/Line 2023 counties — `tiger/tl_2023_us_county.zip`
`STATEFP, COUNTYFP, GEOID (5-char FIPS, text), NAME, ALAND/AWATER (m²)`. SD = STATEFP 46, 66 counties. Shannon County (46113) was renamed Oglala Lakota (46102) in 2015; older records with 46113 are mapped to 46102.

## D6 NLCD 2021 land cover — `nlcd/nlcd2021_lc_sd_tile_ij.tif` (16 tiles)
MRLC WCS coverage `mrlc_download__NLCD_2021_Land_Cover_L48`, EPSG:5070, 30 m, uint8 class codes (11 water; 21–24 developed; 31 barren; 41–43 forest; 52 shrub/scrub; 71 grassland/herbaceous; 81 pasture/hay; 82 cultivated crops; 90, 95 wetlands).

## LANDFIRE LF2016 Remap BPS — `landfire/lf2016_bps_sd_tile_ij.tif` (16) + `LF16_BPS_200.csv`
int16 BPS VALUE codes, EPSG:5070, 30 m (grid offset 15 m from NLCD). Attribute table: `VALUE, BPS_CODE, BPS_NAME, GROUPVEG, …`. Used only for mask sensitivity (decision log D-018).

## D7/D14/D15/D16 NASS Quick Stats (`nass/`)
Raw API CSV pulls (key redacted from the manifest URL). Columns include `source_desc, commodity_desc, short_desc, domain_desc, agg_level_desc, state_fips_code, asd_code, asd_desc, county_ansi, county_name, year, Value, CV (%)`. `Value` is text with thousands commas and codes above.
- `census_{2017,2022}_{practices,cattle,ag_land,farm_operations,producers}_{county,state}.csv`. Items used (domain TOTAL): `PRACTICES, ROTATIONAL OR MGMT INTENSIVE GRAZING - NUMBER OF OPERATIONS`; `CATTLE, INCL CALVES - OPERATIONS WITH INVENTORY`, `- INVENTORY` (head); `CATTLE, COWS, BEEF - INVENTORY`, `- OPERATIONS WITH INVENTORY`; `AG LAND, WOODLAND, PASTURED - ACRES`; `AG LAND, PASTURELAND, (EXCL CROPLAND & WOODLAND) - ACRES` (permanent pasture and rangeland); `AG LAND, PASTURELAND - ACRES`; `FARM OPERATIONS - ACRES OPERATED` (land in farms), `- NUMBER OF OPERATIONS`, `- AREA OPERATED, MEASURED IN ACRES / OPERATION`; `PRODUCERS - AGE, AVG, MEASURED IN YEARS`. Six 2017 state-level demographic rows have an unquoted comma in the domain field (40 fields); none is a TOTAL-domain row; they are dropped and counted in the cleaning log.
- `survey_rent_{county,agricultural_district,state}.csv`: `RENT, CASH, PASTURELAND - EXPENSE, MEASURED IN $ / ACRE` (county 2008–2026; county rows named "OTHER (COMBINED) COUNTIES" have no county key and are excluded); state `RENT, PER ANIMAL UNIT - PRICE PAID, MEASURED IN $ / MONTH` (= $/AUM, private non-irrigated grazing land, January Cattle Survey, 1979–2025), `PER COW-CALF`, `PER HEAD`.

## D8 SDSU Extension P-00117-2026 — `sdsu/sdsu_pasture_rent_region_P-00117-2026.csv`
Eight regions (Fig. 1, App. Table 2 clusters; county assignment in `src/02_clean/manual_inputs/sdsu_regions.csv`). Appendix Table 1 pasture/rangeland cash rent $/ac 2022–2026 by region, transcribed (45 values: 8 regions + state × 5 years; nominal $ per acre). The PDF is not redistributed (see `data/raw/README.md`). Per-pair monthly rates 2026: Central $65, Western $53 (Table 3).

## D9 NRCS Financial Assistance Program data — `nrcs_fa/financial-assistance-data.zip` (posted 2023-08)
`Practice_Political_Download.csv`: `geography_level (National/State/County), state, county_name, fips_code, program (EQIP, CSP, RCPP-EQIP, …), practice_code, practice_name, obligation_fy (2014–2023, Total), certification_fy, practice_count, dollars_obligated, suppressed`. County rows have blank `certification_fy`. No contract counts or acres by practice (contract files have no practice field). `financial-assistance-download.html`: landing page.

## D10 NRCS SD payment schedule — `nrcs_payment/` (browser capture 2026-11-26; no fiscal year shown by the tool)
`sd_eqip1_payment_schedule_results.html` (JSON-encoded HTML table: State, Cost List, Practice Code, Practice Name, Component, Unit, Unit Cost = payment rate; prefixes `HU-` historically underserved, `PR-` high priority). `sd_practice_scenarios_{314,338}.txt`: scenario name, description, before/after situation, typical size, cost breakdown, total cost per unit.

## D11 GPGI — `gpgi/SD_GPGI_Map.jpg` (NRCS SD, Jan 2024). Digitized county list in `src/02_clean/manual_inputs/gpgi_counties_digitized.csv` (decision log D-019).

## Deflator — `bea/NipaDataA.txt`, `bea/SeriesRegister.txt`: series A191RD GDP implicit price deflator (2017 = 100), annual.

## Part B parameter sources — `params/`
`parameters.csv`: every fixed Part B parameter with central, low and high values, unit, source title, page or table, URL and access date (read by `partB_budget.py` and `partB_check.R`). `NRCS_ND_carrying_capacity.pdf` (NRCS ND guide R1810: 25% harvest efficiency on season-long rangeland, 30% on managed tame pasture, p. 3) and `OMB_Circular_A-4_2003.pdf` (3% and 7% real discount rates, pp. 33–34) are US government works and are included. The SDSU, OSU and UNL extension publications are cited in `parameters.csv` and linked in `data/raw/README.md` but not redistributed. `nass_docs/`: NASS grazing-fee chart pages.
