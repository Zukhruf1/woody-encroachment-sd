# Technical research guide

This guide is organised by research task, not by file. For each task it names the script and function to open,
says what the code does, and points to the output it writes. Paths are relative to the repository root. Line
numbers refer to the current files.

For the order in which the scripts run, see `docs/code_walkthrough.md`. For why each choice was made, see
`docs/decisions.md`.

## Where to start

| Research skill | Start here | What the code demonstrates | Output |
|---|---|---|---|
| Econometric modelling | `src/04_models/partC_ppml.py` (`ppml`, `_HC3`, `main`) | Poisson pseudo-maximum likelihood with an exposure offset, robust and small-sample standard errors, a permutation test, leave-out and alternative-estimator checks | `results/tables/partC_main_python.csv`, `partC_appendix.csv`, `partC_placebo.csv` |
| Fractional-response modelling | `src/04_models/partD_adoption.py` (`frac_logit`, `fit_curve`) | Fractional logit for a county share, average marginal effect and its delta-method standard error written out by hand | `results/tables/partD_models.csv`, `partD_ame.csv` |
| Economic modelling | `src/03_analysis/partB_budget.py` (`npv_path`, `parameters`, `main`) | Partial budget, discounting, break-even year, Monte Carlo over cited parameter ranges, one-at-a-time sensitivity | `results/tables/partB_npv_central.csv`, `partB_mc_npv.csv`, `partB_tornado.csv` |
| Raster and spatial analysis | `src/02_clean/clean_rap_nlcd_zonal.py` (`main`) | Reprojection of a 30 m tree-cover raster onto an equal-area land-cover grid, six land-cover masks, zonal histograms for 66 counties | `data/clean/rap_tree_hist.csv` |
| Spatial statistics | `src/03_analysis/partA_spatial.py` (`main`, `sensitivity`) | Global and local Moran's I with queen contiguity and permutation inference; nonparametric tests; bootstrap intervals | `results/tables/partA_tests.csv`, `partA_lisa.csv` |
| Data management | `src/02_clean/clean_nass.py`, `clean_nrcs_fa.py`, `build_panel.py` | Cleaning of USDA files with disclosure suppression, one-to-one merges with asserted row counts, a flag column for every missing value | `data/clean/county_panel.csv`, `data/clean/CODEBOOK.md` |
| Statistical validation | `src/03_analysis/partB_check.R`, `src/04_models/partC_ppml.R`, `src/cleanroom.py`, `src/verify.py` | Second implementations in R, rebuild-from-raw comparison, accounting identities, traceability of every reported number | `results/accuracy_scorecard.csv`, `results/logs/cleanroom_status.csv` |

## 1. Econometric and statistical analysis

### 1.1 Count model for EQIP obligations (hypotheses H-C1, H-C2)

File: `src/04_models/partC_ppml.py`. The file's opening docstring states the model.

- Unit and sample: one observation per county; a single cross-section of 50 counties with a published total.
  This is not a panel model.
- Outcome: number of EQIP practice 314 (brush management) and 338 (prescribed burning) obligations, fiscal years
  2014 to 2023.
- Regressor of interest: change in the tree-covered share of rangeland from 1990 to 2012, in percentage points.
- Controls: tree-covered share in 1990, log rangeland acres, cattle per rangeland acre (2017), a West River
  indicator, a Great Plains Grassland Initiative indicator.
- Exposure: rangeland acres, entered as an offset.

| Step | Where | What it does |
|---|---|---|
| Estimator | `ppml`, lines 50–55 | `statsmodels` Poisson GLM, log link, offset `log(rangeland acres)`, HC0 sandwich covariance |
| Coefficient table | `coef_table`, lines 87–94 | Coefficient, robust SE, z, p, 95% CI, and the incidence rate ratio `exp(b)` with exponentiated CI end-points |
| Small-sample covariance | class `_HC3`, lines 58–78 | HC3 sandwich built from the hat values `h_i = mu_i x_i' (X'WX)^-1 x_i`, because `statsmodels` returns HC0 for a GLM when HC3 is requested |
| Pre-registered identification rule | `main`, lines 115–129 | H-C2 is tested only if the correlation between the GPGI indicator and encroachment is at most 0.7 in absolute value |
| Alternative estimators | `main`, lines 143–154 | OLS on `log(1 + count)` with HC3; negative binomial (NB2) with the same offset |
| Influence | `main`, lines 155–175 | Cook's distance; refits without Gregory, without Charles Mix, without both, and without the three Black Hills counties |
| Suppressed data | `main`, lines 176–181 | Sensitivity refit on all 66 counties with each suppressed practice-year set to its lower bound of 1 |
| Residual spatial correlation | `main`, lines 184–194 | Moran's I on Pearson residuals with queen weights. A diagnostic only; no spatial regression is estimated |
| Permutation inference | `main`, lines 195–211 | 1,000 shuffles of the encroachment regressor, model refitted each time, two-sided p-value from the shuffled coefficients |

Second implementation: `src/04_models/partC_ppml.R` estimates the same model with `fixest::fepois` and writes the
regression table with `modelsummary`. `src/04_models/partC_compare.py` fails the build if any coefficient differs
by more than 1e-4 or any standard error by more than 1e-3. `src/04_models/partC_ppml.do` gives the Stata
equivalent; it has not been run, because Stata was not available.

Outputs: `results/tables/partC_main_python.csv`, `partC_main_R.csv`, `partC_dual_implementation.csv`,
`partC_appendix.csv`, `partC_cooks.csv`, `partC_sample_summary.csv`, `partC_placebo.csv`,
`partC_permutation_draws.csv`, `partC_resid_moran.csv`, `partC_dropped.csv`, `partC_models.{tex,md,docx}`.
Figures: `figC1_specifications`, `figC2_permutation`, `figC3_scatter` (`src/05_figures/figs_partC.R`).

Reading the result: the coefficient is an association. NRCS decides where obligations go, the sample is 50
counties, and two counties hold 56% of the obligations.

### 1.2 Fractional response model for grazing adoption (H-D1, H-D2)

File: `src/04_models/partD_adoption.py`.

| Step | Where | What it does |
|---|---|---|
| Fractional logit | `frac_logit`, lines 40–55 | GLM with binomial family and logit link on a share in [0, 1], HC0 covariance |
| Average marginal effect | `frac_logit`, lines 48–54 | `AME = mean(b_j p_i (1 − p_i))` and its standard error from the analytic gradient (delta method). The docstring gives the formulas |
| Fitted curve | `fit_curve`, lines 58–68 | Predicted share over the observed range of encroachment with other regressors at their means, CI formed on the logit scale and transformed |
| Change model | `main`, lines 122–135 | OLS of the 2017 to 2022 change in the share on encroachment and 2017 controls, HC3 |
| Robustness | `main`, lines 114–121 | All farms as the denominator; log cattle inventory in place of log beef cows, which restores the 26 counties lost to withheld beef-cow counts |
| Data checks | `main`, lines 85–97 | Shares lie in [0, 1]; county sums of operations equal the state totals |

Outputs: `results/tables/partD_models.csv`, `partD_ame.csv`, `partD_fit_curve.csv`, `partD_checks.csv`,
`partD_dropped.csv`. Figure: `figD1_adoption` (`src/05_figures/figs_partD.R`).

The data are county aggregates from the Census of Agriculture. They describe counties, not the decisions of
individual producers.

### 1.3 Nonparametric tests, bootstrap and spatial autocorrelation (H-A1 to H-A3)

File: `src/03_analysis/partA_spatial.py`.

| Method | Where | Detail |
|---|---|---|
| One-sided Wilcoxon signed-rank test | `main`, line 114 | County change in tree-covered share, 1990 to 2022, n = 66 |
| Bootstrap CI for the mean | `bootstrap_mean_ci`, lines 99–103 | Percentile interval, 10,000 resamples, fixed seed |
| Global Moran's I | `main`, lines 122–135 | `libpysal` queen contiguity, row-standardised, 999 permutations (`esda.Moran`) |
| Local Moran (LISA) | `main`, lines 136–141 | `esda.Moran_Local`; counties labelled only when the permutation p is below 0.05 |
| Mann–Whitney U | `main`, lines 142–153 | East against West River, with a bootstrap interval for the difference in medians |
| Spearman correlation | `main`, lines 168–174 | Tree acres against Census woodland pastured acres, 2017 and 2022 (exploratory) |
| Mask sensitivity | `sensitivity`, lines 67–96 | All three tests repeated with forest removed from the mask and without the Black Hills counties |

Outputs: `results/tables/partA_tests.csv`, `partA_lisa.csv`, `partA_sensitivity.csv`,
`partA_triangulation.csv`. Figures: `figA2_east_west`, `map_tree_change.png`, `map_lisa.png`.

## 2. Agricultural and environmental economics

File: `src/03_analysis/partB_budget.py`. The opening docstring gives the partial budget and the NPV formula.

| Task | Where | What it does |
|---|---|---|
| Partial budget and NPV | `npv_path`, lines 72–100 | Per treated acre and year: forage recovered (lb) → grazed share → animal unit months → dollars, minus treatment and retreatment cost; discounted sum over the horizon. Vectorised over Monte Carlo draws |
| Break-even year | `break_even_year`, lines 103–107 | First year with non-negative cumulative discounted net benefit |
| Parameters from data | `parameters`, lines 111–156 | Lost production per canopy acre from WLFW yield-gap tables; counterfactual growth rate from RAP tree acres; canopy fraction of low, medium and heavy acres from the pixel distribution; AUM value from NASS grazing fees in real 2025 dollars; costs and EQIP payments from NRCS practice scenarios |
| Management scenarios | `COST_SETS`, lines 57–66 | Mechanical control (practice 314), prescribed fire (338) for low and medium infestation only, steep-terrain fire, small-shrub mechanical |
| Central NPVs by region | `main`, lines 177–191 | 8 regions × 3 infestation levels × with and without the EQIP payment × 20- and 10-year horizons |
| Monte Carlo | `main`, lines 193–235 | 10,000 draws per region, fixed seed; decision rules for H-B1, H-B2 and H-B3 |
| Threshold sensitivity | `main`, lines 237–246 | Encroachment threshold of 5, 10 and 20% tree cover |
| Tornado chart | `main`, lines 259–304 | One-at-a-time sensitivity of the acre-weighted statewide NPV |

Fixed parameters and their sources (with page references) are read from `data/raw/params/parameters.csv`; none is
typed into the code.

Independent check: `src/03_analysis/partB_check.R` recomputes one county's NPV in R from the cleaned inputs,
sharing no code with the Python script, and writes the year-by-year table in `docs/worked_example_budget.md`.
The two agree to 1e-13.

Outputs: `results/tables/partB_parameters_region.csv`, `partB_parameters_global.csv`, `partB_npv_central.csv`,
`partB_mc_npv.csv`, `partB_mc_lowvsheavy.csv`, `partB_mc_flip.csv`, `partB_mc_quantiles.csv`,
`partB_sensitivity.csv`, `partB_tornado.csv`, `partB_hand_check.csv`. Figures: `figB1_npv_distributions`,
`figB2_gregory_breakeven`, `figB3_low_vs_heavy`, `tornado_npv.png`.

EQIP data enter twice: as payment rates in the budget (`src/02_clean/clean_nrcs_payment.py`) and as county
obligations in the count model (`src/02_clean/clean_nrcs_fa.py`).

## 3. Geospatial and remote-sensing analysis

| Task | Where | What it does |
|---|---|---|
| Remote reads of large rasters | `src/01_download/download_rap.py`, `grab`, lines 36–56 | Reads only the South Dakota window of the national RAP tree-cover rasters over HTTP (GDAL `/vsicurl/`), in row blocks |
| Tiled downloads from a coverage service | `src/01_download/download_nlcd.py`, `download_landfire_bps.py` | NLCD 2021 and LANDFIRE BpS fetched as 16 tiles each from OGC web coverage services |
| Vector data and coordinate systems | `src/02_clean/clean_tiger.py`, lines 16–31 | Census county polygons filtered to South Dakota and reprojected to EPSG:5070 (Albers equal area); area in acres |
| Land-cover reclassification | `src/02_clean/clean_landfire_bps.py`, lines 22–46 | Biophysical-setting codes mapped to three classes through the attribute table, mosaicked, resampled onto the NLCD grid |
| Reprojection and masking | `src/02_clean/clean_rap_nlcd_zonal.py`, lines 71–81 | RAP (EPSG:4326) warped to the NLCD grid by nearest neighbour so cover values are not interpolated; six masks built from NLCD and BpS classes |
| Zonal statistics | same file, lines 65–89 | County polygons burned to a raster of county ids; pixel counts by county and cover value for every year and mask, in strips, so the 284-million-pixel grid fits in memory |
| County aggregation | `src/02_clean/build_panel.py`, `tree_measures`, lines 33–54 | Tree acres and tree-covered share by county and year from the histograms |
| Spatial weights and clustering | `src/03_analysis/partA_spatial.py`, lines 122–141 | Queen contiguity from polygons; global and local Moran's I |
| Mask sensitivity | `partA_spatial.py`, `validation` (lines 24–61) and `sensitivity` (lines 67–96) | Statewide and county results under all six masks, compared with an external benchmark |
| Maps | `src/05_figures/maps.py`, `choropleth`, lines 33–51 | Five choropleths in EPSG:5070 with scale bar, north arrow and hatching for suppressed counties |

Two limits should be stated plainly. Polygons are assigned to pixels by rasterising them; the project contains no
vector-to-vector spatial join. And the maps are presentation: the spatial analysis is the raster processing and
the Moran statistics.

## 4. Data engineering and reproducibility

| Task | Where | What it does |
|---|---|---|
| Provenance | `src/01_download/dl.py`, `record`, lines 36–50 | Every downloaded file is written to `MANIFEST.csv` with its URL, access date and sha256 |
| Integrity gate | `src/01_download/check_sources.py` | First step of every build; stops if a raw file is missing or its hash differs |
| API access | `src/01_download/download_nass.py` | NASS Quick Stats pulls; row counts checked before each request; the key is read from an ignored `.env` file and never written to the manifest |
| Suppressed values | `src/02_clean/clean_nass.py`, `parse_value`, lines 67–78; `clean_nrcs_fa.py`, lines 36–55 | Disclosure codes become missing values with a named flag; they are never read as zero |
| Malformed source rows | `clean_nass.py`, `load`, lines 47–64 | Rows with an unquoted comma are dropped only after asserting that none belongs to the data used |
| Changed county codes | `clean_nass.py`, `fips_of`, lines 81–89; `clean_nrcs_fa.py`, line 42 | Shannon County (46113) mapped to Oglala Lakota County (46102) in every source |
| Partly suppressed dollar series | `clean_nrcs_fa.py`, lines 77–97 | Real-dollar totals when some years are suppressed, with a worst-case error column |
| Panel construction | `src/02_clean/build_panel.py`, `merge1` (lines 22–30) and `main` (lines 90–147) | One-to-one merges on county FIPS with asserted row counts; assertion that every missing value has a flag explaining it |
| Codebook | `src/02_clean/write_codebook.py` | Fails if a column of the panel has no label or a flag value has no definition |
| Accounting identities | `src/03_analysis/accounting_identities.py` | County sums against published state totals for EQIP and Census items |
| Rebuild from raw | `src/cleanroom.py` | Deletes all derived data and results, rebuilds, compares every table cell to 6 significant digits |
| Number traceability | `src/06_report/auditor.py`, `report_text.py` | Each number in the report is drawn from a named table cell at build time and logged in `numbers_audit.csv` |
| Validation suite | `src/verify.py`; `tests/test_acceptance.py` | 13 checks and 17 tests on the real data and results |

## 5. What this repository does not contain

- No analysis of individual farms or of survey microdata. Part D uses published county totals.
- No panel estimator. Parts C and D are cross-sections; H-D2 differences two Census years once.
- No spatial econometric model (spatial lag or spatial error). Spatial dependence is measured, and tested in the
  Part C residuals, but not modelled.
- No causal identification. Part C is an association.
- No Stata or MATLAB output. The Stata file is a written equivalent that was not executed.
- No literature review. The report carries a marked gap where it will go.
