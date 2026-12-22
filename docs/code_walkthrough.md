# Code walkthrough: from raw data to the report

This page follows the pipeline in the order `make all` runs it. Each stage lists its scripts, what goes in, what
comes out, and the checks built into it. Paths are relative to the repository root.

`docs/technical_research_guide.md` covers the same code organised by research skill.

```
data/raw  ──check──►  data/clean  ──►  results/tables  ──►  results/figures  ──►  report/
 (frozen)   stage 1     stage 2          stages 3–5            stage 6            stage 7
                                              └───────── validation: stage 8 ─────────┘
```

Shared settings are in [`src/common.py`](../src/common.py): folder paths, the random seed (20261126) and
`log_cleaning`, which writes one row per cleaning step to `results/logs/cleaning_log.csv`.

## Stage 0. Acquiring the data (not part of `make all`)

Raw data are downloaded once and then frozen. `make download` repeats the downloads; a normal build never does.

| Script | Source | Notes |
|---|---|---|
| [`src/01_download/dl.py`](../src/01_download/dl.py) | shared helper | Saves a file, computes its sha256 and records URL, access date and terms in `MANIFEST.csv` |
| [`download_static.py`](../src/01_download/download_static.py) | TIGER counties, NRCS Financial Assistance zip, WLFW state table, BEA deflator, RAP documentation, Crossref records, OMB Circular A-4, the NRCS carrying-capacity guide, the GPGI map | Plain HTTP downloads |
| [`download_wlfw_counties.py`](../src/01_download/download_wlfw_counties.py) | WLFW county tables | 66 files |
| [`download_nass.py`](../src/01_download/download_nass.py) | NASS Quick Stats API | Census of Agriculture 2017 and 2022, cash rents, grazing fees. Needs a key in `.env`; the key is never stored |
| [`download_rap.py`](../src/01_download/download_rap.py) | Rangeland Analysis Platform v3 | Reads only the South Dakota window of the national rasters over HTTP |
| [`download_nlcd.py`](../src/01_download/download_nlcd.py), [`download_landfire_bps.py`](../src/01_download/download_landfire_bps.py) | NLCD 2021, LANDFIRE BpS | 16 tiles each from web coverage services |
| [`register_browser.py`](../src/01_download/register_browser.py), [`register_manual.py`](../src/01_download/register_manual.py) | NRCS pages that block scripted clients | Adds files saved from a browser to the manifest, with the steps taken |
| [`fetch_release.py`](../src/01_download/fetch_release.py), [`make_release_zips.py`](../src/01_download/make_release_zips.py) | large files kept outside git | Download and verify the release archives; build them |

## Stage 1. Integrity check

[`src/01_download/check_sources.py`](../src/01_download/check_sources.py) compares every raw file with the sha256
in `MANIFEST.csv` and checks that each source has the expected number of files. The build stops if anything is
missing or different.

## Stage 2. Cleaning (`src/02_clean/`)

Each script turns one source into tidy tables in `data/clean/`. The common rules: identifiers are read as text,
suppressed values become missing with a flag and never zero, units are written into column names, and row counts
and key uniqueness are asserted.

| Order | Script | Input | Output | Checks inside the script |
|---|---|---|---|---|
| 1 | [`clean_tiger.py`](../src/02_clean/clean_tiger.py) | TIGER county polygons | `sd_counties.gpkg` (EPSG:5070), `sd_counties.csv` | Exactly 66 counties; old Shannon County code absent |
| 2 | [`clean_nass.py`](../src/02_clean/clean_nass.py) | 23 Quick Stats files | `nass_census_county.csv`, `nass_census_state.csv`, `nass_rent_county.csv`, `nass_rent_district.csv`, `nass_grazing_fee_state.csv` | Every value is a number or a known disclosure code; no duplicate county-year-item; 66 counties per Census year |
| 3 | [`clean_nrcs_payment.py`](../src/02_clean/clean_nrcs_payment.py) | NRCS payment schedule and practice scenarios | `nrcs_scenarios_314_338.csv` | No duplicate scenarios; costs non-negative; unmatched names reported |
| 4 | [`clean_deflator.py`](../src/02_clean/clean_deflator.py) | BEA NIPA bulk file | `deflator.csv` | Series present for the base year 2025; no duplicate years |
| 5 | [`clean_nrcs_fa.py`](../src/02_clean/clean_nrcs_fa.py) | NRCS Financial Assistance data | `nrcs_fa_county_fy.csv`, `nrcs_fa_county.csv`, `nrcs_fa_state.csv` | Suppressed cells are missing, not zero; county codes all valid; no duplicate county-year-practice |
| 6 | [`clean_wlfw.py`](../src/02_clean/clean_wlfw.py) | WLFW state and county tables | `wlfw_county.csv`, `wlfw_state.csv` | Column names as expected; all 66 counties matched by name |
| 7 | [`clean_regions.py`](../src/02_clean/clean_regions.py) | Transcribed regional rents; region and GPGI lists in `manual_inputs/` | `county_regions.csv`, `sdsu_pasture_rent_region.csv` | 66 regions assigned; 22 West River counties; 45 rent rows with two spot checks against the source text; mismatches with NASS districts counted and logged (0) |
| 8 | [`clean_landfire_bps.py`](../src/02_clean/clean_landfire_bps.py) | LANDFIRE BpS tiles and attribute table | `bps_class_nlcdgrid.tif` | 16 tiles; output on the NLCD grid |
| 9 | [`clean_rap_nlcd_zonal.py`](../src/02_clean/clean_rap_nlcd_zonal.py) | RAP tree cover (5 years), NLCD 2021, BpS classes, county polygons | `rap_tree_hist.csv`, `rap_zonal_pixel_counts.csv` | NLCD in EPSG:5070 at 30 m; BpS raster aligned to it; only known land-cover classes present |
| 10 | [`build_panel.py`](../src/02_clean/build_panel.py) | All tables above | `county_panel.csv` (66 rows, 124 columns) | Every merge one-to-one with unchanged row count; tree acres within rangeland acres; shares in [0, 1]; every missing value explained by a flag |
| 11 | [`write_codebook.py`](../src/02_clean/write_codebook.py) | `county_panel.csv` | `CODEBOOK.md` | Every column labelled; every flag value defined |

Step 9 is the most computation in the project. It warps each year's tree-cover raster onto the land-cover grid,
builds six alternative definitions of the analysis area, and counts pixels by county and cover value. The
analysis area used for the main results is all land except open water, developed land and cultivated crops.

## Stage 3. Accounting identities and Part A (`src/03_analysis/`)

| Script | What it does | Output |
|---|---|---|
| [`accounting_identities.py`](../src/03_analysis/accounting_identities.py) | Compares county sums with published state totals for EQIP counts and dollars and for Census items; lists suppressed counties | `results/tables/accounting_identities.csv` |
| [`partA_spatial.py`](../src/03_analysis/partA_spatial.py) | Compares tree acres with the WLFW benchmark under every mask; tests H-A1 (Wilcoxon), H-A2 (Moran's I and LISA) and H-A3 (Mann–Whitney); repeats them without forest and without the Black Hills | `partA_validation_state.csv`, `partA_validation_county.csv`, `partA_tests.csv`, `partA_lisa.csv`, `partA_sensitivity.csv`, `partA_triangulation.csv`, `hyp_partA.csv` |

## Stage 4. Part B: the partial budget (`src/03_analysis/`)

| Script | What it does | Output |
|---|---|---|
| [`partB_budget.py`](../src/03_analysis/partB_budget.py) | Builds regional parameters from the data, computes the net present value of control per treated acre for every region, infestation level, control method and EQIP case, runs the Monte Carlo, the threshold sensitivity and the tornado chart, and writes the decisions for H-B1 to H-B3 | `partB_parameters_region.csv`, `partB_parameters_global.csv`, `partB_npv_central.csv`, `partB_mc_npv.csv`, `partB_mc_lowvsheavy.csv`, `partB_mc_flip.csv`, `partB_mc_quantiles.csv`, `partB_sensitivity.csv`, `partB_tornado.csv`, `partB_gregory_script.csv`, `hyp_partB.csv`, `results/figures/tornado_npv.png` |
| [`partB_check.R`](../src/03_analysis/partB_check.R) | Recomputes one county's NPV in R from the cleaned inputs and writes the year-by-year worked example | `partB_hand_check.csv`, `partB_check_R_years.csv`, `docs/worked_example_budget.md` |

Fixed parameters come from [`data/raw/params/parameters.csv`](../data/raw/params/parameters.csv), which gives
each value, its range, its source and the page.

## Stage 5. Parts C and D: the regression models (`src/04_models/`)

| Script | What it does | Output |
|---|---|---|
| [`partC_ppml.py`](../src/04_models/partC_ppml.py) | Estimates the Poisson pseudo-maximum likelihood model of EQIP obligations on earlier encroachment; all robustness checks; permutation test; decisions for H-C1 and H-C2 | `partC_model_data.csv`, `partC_main_python.csv`, `partC_appendix.csv`, `partC_cooks.csv`, `partC_sample_summary.csv`, `partC_placebo.csv`, `partC_permutation_draws.csv`, `partC_resid_moran.csv`, `partC_dropped.csv`, `hyp_partC.csv` |
| [`partC_ppml.R`](../src/04_models/partC_ppml.R) | Estimates the same model with `fixest` and writes the regression table | `partC_main_R.csv`, `partC_models.{tex,csv,md,docx}` |
| [`partC_compare.py`](../src/04_models/partC_compare.py) | Fails the build if the two implementations disagree | `partC_dual_implementation.csv` |
| [`partC_ppml.do`](../src/04_models/partC_ppml.do) | Stata equivalent, for reference; not run by the pipeline | none |
| [`partD_adoption.py`](../src/04_models/partD_adoption.py) | Fractional logit of the rotational-grazing share (H-D1) with average marginal effect; OLS on the 2017 to 2022 change (H-D2); robustness checks | `partD_models.csv`, `partD_ame.csv`, `partD_fit_curve.csv`, `partD_checks.csv`, `partD_dropped.csv`, `partD_shares.csv`, `hyp_partD.csv` |

[`src/06_report/assemble_hypotheses.py`](../src/06_report/assemble_hypotheses.py) then stacks the four
`hyp_part*.csv` files into `results/tables/hypothesis_outcomes.csv` and fails if any of the ten hypotheses is
missing.

## Stage 6. Figures (`src/05_figures/`)

Figures are drawn only from `results/tables/` and `data/clean/`. No figure script estimates anything.

| Script | Figures |
|---|---|
| [`maps.py`](../src/05_figures/maps.py) | Five county maps |
| [`fig0_overview.py`](../src/05_figures/fig0_overview.py) | `fig0_hypotheses_overview` |
| [`figs_partA.py`](../src/05_figures/figs_partA.py) | `figA1_validation`, `figA2_east_west` |
| [`figs_partB.py`](../src/05_figures/figs_partB.py) | `figB1_npv_distributions`, `figB2_gregory_breakeven`, `figB3_low_vs_heavy` |
| [`figs_partC.R`](../src/05_figures/figs_partC.R) | `figC1_specifications`, `figC2_permutation`, `figC3_scatter` |
| [`figs_partD.R`](../src/05_figures/figs_partD.R) | `figD1_adoption` |
| [`style.py`](../src/05_figures/style.py), [`style.R`](../src/05_figures/style.R) | Shared colour-blind-safe palette and export at 300 dpi PNG plus PDF |

## Stage 7. Report (`src/06_report/`)

| Script | What it does |
|---|---|
| [`report_text.py`](../src/06_report/report_text.py) | The text of the report. Every number is a call that names the table, row and column it comes from |
| [`auditor.py`](../src/06_report/auditor.py) | Resolves those calls, formats the numbers and records each one in `numbers_audit.csv` |
| [`build_report.py`](../src/06_report/build_report.py) | Writes `report/report.md` and converts it and the README to PDF and Word with pandoc and typst |
| [`url_recheck.py`](../src/06_report/url_recheck.py) | Checks every reference link and logs the result |
| [`print_findings.py`](../src/06_report/print_findings.py) | Prints the main results from the current tables |
| [`scorecard.py`](../src/06_report/scorecard.py) | Writes `results/accuracy_scorecard.csv` from the validation outputs |

## Stage 8. Validation

| Command | Script | What it checks |
|---|---|---|
| `make verify` | [`src/verify.py`](../src/verify.py) | Raw-file hashes; panel keys and missing values; the benchmark result; one row per hypothesis; every file the report refers to; every number in the report; the clean-room result; the scorecard; the tests; that no API key is tracked; the list of deliverables; agreement of the two implementations |
| `make test` | [`tests/test_acceptance.py`](../tests/test_acceptance.py) | 17 tests on the real data and results: keys, ranges, units in column names, suppressed values, accounting identities, the benchmark, sample sizes, the audit trail, and the absence of causal wording in Part C |
| `make cleanroom` | [`src/cleanroom.py`](../src/cleanroom.py) | Deletes `data/clean` and `results`, rebuilds from raw data, and compares every table cell to 6 significant digits |

One check fails and is reported as failing. Tree acres in 2022 are 22.5% above the WLFW benchmark, although the
change since 1990 is within 6.5%. The reason and the alternatives tried are in decision D-018 of
`docs/decisions.md`.

## Scripts outside the pipeline

`make_release_zips.py`, `register_browser.py`, `register_manual.py`, `src/00_setup/install_r.R` and
`src/00_setup/renv_lock.R` are maintenance scripts, run by hand. `partC_ppml.do` is not executed. No script in the
repository is obsolete.
