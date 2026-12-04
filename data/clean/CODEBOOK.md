# Codebook: `data/clean/county_panel.csv`

One row per South Dakota county (66 rows), keyed on `fips`. Built by `src/02_clean/build_panel.py`. Missing values are never set to zero: wherever a value can be missing, a `<column>_flag` column says why. Source labels (D1, D3, ...) refer to `data/raw/DATA_DICTIONARY.md`; decision-log entries (D-0xx) to `docs/decisions.md`.

## Flag values

| Flag | Meaning |
|---|---|
| `ok` | value published and used as is |
| `D_withheld` | NASS withheld the value to avoid disclosing individual operations; kept as missing, never zero |
| `row_absent_in_source` | no row for this county in the NASS file; kept as missing |
| `sdsu_region_fallback` | no 2025 NASS county rent; SDSU 2025 regional average used |
| `suppressed_year` | NRCS suppressed one or more fiscal-year cells; the count or dollar total is missing or a lower bound as described in decision log D-022 |
| `from_total_row_real_approx` | NRCS published the county total but suppressed some years; real dollars approximated (decision log D-041; error bound in _maxerr) |

Combined EQIP flags (`eqip_314_338_*_flag`) join the practice 314 flag and the practice 338 flag with `|`.

## Columns

| Column | Label | Unit | Source | Reference year | Flag column |
|---|---|---|---|---|---|
| `fips` | 5-digit county FIPS code (key) | text | TIGER/Line 2023 counties (D5) | 2023 |  |
| `county_name` | County name | text | TIGER/Line 2023 counties (D5) | 2023 |  |
| `land_ac_tiger` | Land area (TIGER ALAND) | acres | TIGER/Line 2023 counties (D5) | 2023 |  |
| `total_ac_5070` | Total county area in EPSG:5070 | acres | TIGER/Line 2023 counties (D5) | 2023 |  |
| `sdsu_region` | SDSU land-market region (8 regions) | text | SDSU Extension P-00117-2026, Fig. 1 and App. Table 2 (D8) | 2026 |  |
| `west_river` | West of the Missouri River (SDSU Northwest, Southwest, South Central) | 0/1 | derived from sdsu_region |  |  |
| `gpgi` | Eligible for the Great Plains Grassland Initiative | 0/1 | NRCS SD GPGI map, digitized (D11; decision log D-019) | January 2024 |  |
| `gpgi_borderline` | GPGI eligibility judged from a small map lobe | 0/1 | NRCS SD GPGI map, digitized (D11) | January 2024 |  |
| `rangeland_ac` | Area of the main analysis mask with valid RAP pixels (NLCD 2021 minus water, developed, cultivated) | acres | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 2021 mask |  |
| `tree_ac_1990` | Tree-covered acres on the main mask | acres | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 1990 |  |
| `tree_share_pct_1990` | Tree-covered share of the main mask | percent | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 1990 |  |
| `tree_ac_2012` | Tree-covered acres on the main mask | acres | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 2012 |  |
| `tree_share_pct_2012` | Tree-covered share of the main mask | percent | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 2012 |  |
| `tree_ac_2017` | Tree-covered acres on the main mask | acres | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 2017 |  |
| `tree_share_pct_2017` | Tree-covered share of the main mask | percent | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 2017 |  |
| `tree_ac_2022` | Tree-covered acres on the main mask | acres | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 2022 |  |
| `tree_share_pct_2022` | Tree-covered share of the main mask | percent | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 2022 |  |
| `tree_ac_2025` | Tree-covered acres on the main mask | acres | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 2025 |  |
| `tree_share_pct_2025` | Tree-covered share of the main mask | percent | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 2025 |  |
| `tree_chg_pp_1990_2012` | Change in tree-covered share of the mask, 1990 to 2012 (pre-period encroachment regressor) | percentage points | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 1990-2012 |  |
| `tree_chg_pp_1990_2022` | Change in tree-covered share of the mask, 1990 to 2022 (Part A outcome) | percentage points | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 1990-2022 |  |
| `tree_chg_ac_1990_2022` | Change in tree-covered acres, 1990 to 2022 | acres | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 1990-2022 |  |
| `tree_ac_2022_main_bps` | Tree-covered acres, main mask minus LANDFIRE historically forested land (sensitivity) | acres | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6); LANDFIRE LF2016 BpS | 2022 |  |
| `tree_ac_1990_main_bps` | Tree-covered acres, main mask minus LANDFIRE historically forested land (sensitivity) | acres | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6); LANDFIRE LF2016 BpS | 1990 |  |
| `tree_ac_2022_nlcd_52_71` | Tree-covered acres on NLCD shrub/scrub + grassland only (originally planned mask, comparison) | acres | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 2022 |  |
| `tree_ac_1990_nlcd_52_71` | Tree-covered acres on NLCD shrub/scrub + grassland only (originally planned mask, comparison) | acres | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 1990 |  |
| `tree_ac_2022_all_land` | Tree-covered acres on all county land | acres | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 2022 |  |
| `tree_ac_1990_all_land` | Tree-covered acres on all county land | acres | RAP v3 tree cover (D1) on the NLCD 2021 grid (D6) | 1990 |  |
| `wlfw_tree_ac_1990` | WLFW tree-covered acres | acres | WLFW county tables (D3) | 1990 |  |
| `wlfw_tree_ac_2012` | WLFW tree-covered acres | acres | WLFW county tables (D3) | 2012 |  |
| `wlfw_tree_ac_2017` | WLFW tree-covered acres | acres | WLFW county tables (D3) | 2017 |  |
| `wlfw_tree_ac_2022` | WLFW tree-covered acres | acres | WLFW county tables (D3) | 2022 |  |
| `wlfw_analysis_ac` | WLFW analysis area | acres | WLFW county tables (D3) | 2022 |  |
| `wlfw_total_ac` | WLFW total county area | acres | WLFW county tables (D3) | 2022 |  |
| `wlfw_biomass_tons_2022` | WLFW herbaceous biomass | tons | WLFW county tables (D3) | 2022 |  |
| `wlfw_loss_tons_2022` | WLFW herbaceous production lost to trees (yield gap) | tons | WLFW county tables (D3) | 2022 |  |
| `wlfw_cumloss_tons_1990_2022` | WLFW cumulative production lost since 1990 | tons | WLFW county tables (D3) | 1990-2022 |  |
| `wlfw_loss_pct_2022` | WLFW production lost as a share of potential production | percent | WLFW county tables (D3) | 2022 |  |
| `rotgraze_ops_2017` | Operations reporting rotational or management-intensive grazing | operations | NASS Census of Agriculture via Quick Stats (D7) | 2017 | `rotgraze_ops_2017_flag` |
| `cattle_ops_2017` | Operations with cattle | operations | NASS Census of Agriculture via Quick Stats (D7) | 2017 | `cattle_ops_2017_flag` |
| `cattle_head_2017` | Cattle and calves inventory | head | NASS Census of Agriculture via Quick Stats (D7) | 2017 | `cattle_head_2017_flag` |
| `beef_cows_head_2017` | Beef cow inventory | head | NASS Census of Agriculture via Quick Stats (D7) | 2017 | `beef_cows_head_2017_flag` |
| `beef_cow_ops_2017` | Operations with beef cows | operations | NASS Census of Agriculture via Quick Stats (D7) | 2017 | `beef_cow_ops_2017_flag` |
| `woodland_pastured_ac_2017` | Woodland pastured | acres | NASS Census of Agriculture via Quick Stats (D7) | 2017 | `woodland_pastured_ac_2017_flag` |
| `perm_pasture_range_ac_2017` | Permanent pasture and rangeland (other than cropland and woodland) | acres | NASS Census of Agriculture via Quick Stats (D7) | 2017 | `perm_pasture_range_ac_2017_flag` |
| `pastureland_all_ac_2017` | Pastureland, all types | acres | NASS Census of Agriculture via Quick Stats (D7) | 2017 | `pastureland_all_ac_2017_flag` |
| `land_in_farms_ac_2017` | Land in farms | acres | NASS Census of Agriculture via Quick Stats (D7) | 2017 | `land_in_farms_ac_2017_flag` |
| `farm_ops_2017` | Farm operations | operations | NASS Census of Agriculture via Quick Stats (D7) | 2017 | `farm_ops_2017_flag` |
| `avg_farm_size_ac_2017` | Average farm size | acres | NASS Census of Agriculture via Quick Stats (D7) | 2017 | `avg_farm_size_ac_2017_flag` |
| `producer_age_avg_yr_2017` | Average producer age | years | NASS Census of Agriculture via Quick Stats (D7) | 2017 | `producer_age_avg_yr_2017_flag` |
| `rotgraze_ops_2022` | Operations reporting rotational or management-intensive grazing | operations | NASS Census of Agriculture via Quick Stats (D7) | 2022 | `rotgraze_ops_2022_flag` |
| `cattle_ops_2022` | Operations with cattle | operations | NASS Census of Agriculture via Quick Stats (D7) | 2022 | `cattle_ops_2022_flag` |
| `cattle_head_2022` | Cattle and calves inventory | head | NASS Census of Agriculture via Quick Stats (D7) | 2022 | `cattle_head_2022_flag` |
| `beef_cows_head_2022` | Beef cow inventory | head | NASS Census of Agriculture via Quick Stats (D7) | 2022 | `beef_cows_head_2022_flag` |
| `beef_cow_ops_2022` | Operations with beef cows | operations | NASS Census of Agriculture via Quick Stats (D7) | 2022 | `beef_cow_ops_2022_flag` |
| `woodland_pastured_ac_2022` | Woodland pastured | acres | NASS Census of Agriculture via Quick Stats (D7) | 2022 | `woodland_pastured_ac_2022_flag` |
| `perm_pasture_range_ac_2022` | Permanent pasture and rangeland (other than cropland and woodland) | acres | NASS Census of Agriculture via Quick Stats (D7) | 2022 | `perm_pasture_range_ac_2022_flag` |
| `pastureland_all_ac_2022` | Pastureland, all types | acres | NASS Census of Agriculture via Quick Stats (D7) | 2022 | `pastureland_all_ac_2022_flag` |
| `land_in_farms_ac_2022` | Land in farms | acres | NASS Census of Agriculture via Quick Stats (D7) | 2022 | `land_in_farms_ac_2022_flag` |
| `farm_ops_2022` | Farm operations | operations | NASS Census of Agriculture via Quick Stats (D7) | 2022 | `farm_ops_2022_flag` |
| `avg_farm_size_ac_2022` | Average farm size | acres | NASS Census of Agriculture via Quick Stats (D7) | 2022 | `avg_farm_size_ac_2022_flag` |
| `producer_age_avg_yr_2022` | Average producer age | years | NASS Census of Agriculture via Quick Stats (D7) | 2022 | `producer_age_avg_yr_2022_flag` |
| `rent_pasture_usd_per_ac_2025` | Pasture cash rent | nominal 2025 $ per acre (= real 2025 $) | NASS county cash rent (D14); SDSU regional average where missing | 2025 | `rent_pasture_usd_per_ac_2025_flag` |
| `rent_pasture_source` | Source of rent_pasture_usd_per_ac_2025 | text |  |  |  |
| `eqip314_n` | EQIP practice 314 (Brush Management) obligations | count | NRCS Financial Assistance Program data (D9) | FY2014-FY2023 | `eqip314_n_flag` |
| `eqip314_usd_nominal` | EQIP 314 dollars obligated | nominal $ | NRCS Financial Assistance Program data (D9) | FY2014-FY2023 | `eqip314_usd_nominal_flag` |
| `eqip338_n` | EQIP practice 338 (Prescribed Burning) obligations | count | NRCS Financial Assistance Program data (D9) | FY2014-FY2023 | `eqip338_n_flag` |
| `eqip338_usd_nominal` | EQIP 338 dollars obligated | nominal $ | NRCS Financial Assistance Program data (D9) | FY2014-FY2023 | `eqip338_usd_nominal_flag` |
| `eqip314_usd_2025` | EQIP 314 dollars obligated | real 2025 $ (BEA GDP deflator) | NRCS Financial Assistance Program data (D9) | FY2014-FY2023 | `eqip314_usd_2025_flag` |
| `eqip314_usd_2025_maxerr` | Worst-case deflation error when some fiscal years are suppressed (D-041) | real 2025 $ | derived |  |  |
| `eqip338_usd_2025` | EQIP 338 dollars obligated | real 2025 $ (BEA GDP deflator) | NRCS Financial Assistance Program data (D9) | FY2014-FY2023 | `eqip338_usd_2025_flag` |
| `eqip338_usd_2025_maxerr` | Worst-case deflation error when some fiscal years are suppressed (D-041) | real 2025 $ | derived |  |  |
| `eqip_314_338_n` | EQIP 314 + 338 obligations (Part C outcome) | count | NRCS Financial Assistance Program data (D9) | FY2014-FY2023 | `eqip_314_338_n_flag` |
| `eqip_314_338_usd_2025` | EQIP 314 + 338 dollars obligated | real 2025 $ | NRCS Financial Assistance Program data (D9) | FY2014-FY2023 | `eqip_314_338_usd_2025_flag` |
| `eqip_314_338_usd_2025_maxerr` | Worst-case deflation error, 314 + 338 (D-041) | real 2025 $ | derived |  |  |
| `eqip_314_338_usd_2025_source` | How eqip_314_338_usd_2025 was built | text |  |  |  |
| `cattle_per_rangeland_ac_2022` | Cattle head per acre of the analysis mask | head per acre | derived: Census cattle / rangeland_ac | 2022 | `cattle_per_rangeland_ac_2022_flag` |
| `log_rangeland_ac` | Natural log of rangeland_ac | log acres | derived |  |  |
| `rotgraze_share_cattle_ops_2017` | Rotational/MIG grazing operations per cattle operation (Part D outcome; a ratio, see report) | share | derived: rotgraze_ops / cattle_ops | 2017 | `rotgraze_share_cattle_ops_2017_flag` |
| `rotgraze_share_all_farms_2017` | Rotational/MIG grazing operations per farm operation (appendix) | share | derived: rotgraze_ops / farm_ops | 2017 | `rotgraze_share_all_farms_2017_flag` |
| `pasture_share_lif_2017` | Pastureland share of land in farms | share | derived: pastureland_all_ac / land_in_farms_ac | 2017 | `pasture_share_lif_2017_flag` |
| `rotgraze_share_cattle_ops_2022` | Rotational/MIG grazing operations per cattle operation (Part D outcome; a ratio, see report) | share | derived: rotgraze_ops / cattle_ops | 2022 | `rotgraze_share_cattle_ops_2022_flag` |
| `rotgraze_share_all_farms_2022` | Rotational/MIG grazing operations per farm operation (appendix) | share | derived: rotgraze_ops / farm_ops | 2022 | `rotgraze_share_all_farms_2022_flag` |
| `pasture_share_lif_2022` | Pastureland share of land in farms | share | derived: pastureland_all_ac / land_in_farms_ac | 2022 | `pasture_share_lif_2022_flag` |

84 data columns and 40 flag columns; every flag column belongs to the data column with the same name minus `_flag`.
