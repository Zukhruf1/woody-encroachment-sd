# Methods and pipeline

This file describes what the code does, stage by stage. The hypotheses and the tests chosen for them are in
[`hypotheses.md`](hypotheses.md); every choice not fixed there is in the decision log, [`decisions.md`](decisions.md),
cited below as D-xxx. The report (`report/report.pdf`) gives the results.

`make all` runs the stages in this order. Every script reads only files written by earlier stages. `assemble_hypotheses.py` collects every hypothesis result into `results/tables/hypothesis_outcomes.csv` after the models and before the figures.

## 1. Raw data (`src/01_download/`)

Raw files are frozen in `data/raw/<source>/` and never edited. `MANIFEST.csv` records, for each file, the source,
exact URL, access date, sha256 and how it was obtained (script, API, browser capture or manual save).
`data/raw/DATA_DICTIONARY.md` describes every source, its units and its missing-value codes, and `data/raw/README.md` gives provenance and redistribution terms. Fixed Part B parameters, with page references, are in `data/raw/params/parameters.csv`.

- `check_sources.py` runs first in every build and stops it if any raw file is missing or its hash has changed.
- `download_*.py` re-fetch the sources (`make download`; not part of `make all`). NASS Quick Stats needs a free API key
  in `.env`. RAP is read as windowed extracts of the South Dakota bounding box rather than whole national rasters.
- `register_browser.py` and `register_manual.py` record files that had to be saved from a browser (the NRCS payment
  schedule pages block scripted clients) or by hand.
- `fetch_release.py` downloads the large files from the GitHub Release instead, checks each zip against
  `RELEASE_FILES.csv`, unzips it and runs `check_sources.py`. `make_release_zips.py` builds those zips.

## 2. Cleaning (`src/02_clean/`)

Each script turns one source into tidy tables in `data/clean/` and logs rows in, rows out, recoded and flagged values
to `results/logs/cleaning_log.csv`. Shared rules: identifiers are read as text, counties are keyed on 5-digit FIPS
(Shannon County 46113 is recoded to Oglala Lakota 46102), suppressed or withheld values become missing with a
`_flag` column explaining why and are never set to zero, and units are part of the column name.

- **Counties** (`clean_tiger.py`): the 66 South Dakota counties, reprojected to the equal-area CONUS Albers grid (EPSG:5070).
- **Tree cover** (`clean_rap_nlcd_zonal.py`): RAP v3 tree cover is resampled (nearest neighbour) onto the NLCD 2021
  30 m grid and summarised per county and mask as histograms of cover values. Tree acres are pixel area times cover.
  - Main mask: all NLCD 2021 land except open water, developed land and cultivated crops (D-012). This follows the
    WLFW approach.
  - Comparison masks: NLCD shrub and grassland only (the originally planned mask), and LANDFIRE "historically
    forested" land removed (`clean_landfire_bps.py`, D-018).
- **EQIP** (`clean_nrcs_fa.py`): practice 314 and 338 obligations and dollars by county and fiscal year, FY2014 to FY2023.
- **Payment schedule** (`clean_nrcs_payment.py`): practice costs and EQIP payment rates per scenario.
- **NASS** (`clean_nass.py`): Census of Agriculture 2017 and 2022 items, pasture rents and grazing fees.
- **Other sources**: WLFW benchmark tables (`clean_wlfw.py`), the BEA deflator to real 2025 dollars
  (`clean_deflator.py`, D-023), and SDSU regions, regional rents (transcribed from SDSU P-00117-2026), West River
  and GPGI eligibility (`clean_regions.py`).
  GPGI eligibility was digitized from the NRCS map (D-019).
- **County panel** (`build_panel.py`): merges everything into `data/clean/county_panel.csv`, one row per county.
  Every merge is 1:1 with an asserted row count. `write_codebook.py` then writes `data/clean/CODEBOOK.md` and
  fails if any column or flag value is undocumented.

## 3. Analysis (`src/03_analysis/`, `src/04_models/`)

- **Accounting identities** (`accounting_identities.py`): county sums must equal state totals where nothing is
  suppressed, and stay at or below them where something is.
- **Part A** (`partA_spatial.py`): county change in tree-covered share, 1990 to 2022.
  - Tests: Wilcoxon signed-rank with a bootstrap CI, global Moran's I with queen contiguity and 999 permutations,
    LISA clusters, and Mann–Whitney U for West vs East River.
  - Repeated without NLCD forest and without the three Black Hills counties (D-045).
  - Benchmarked against WLFW.
- **Part B** (`partB_budget.py`): a 20-year partial budget per treated acre, by SDSU region, infestation level and
  control method, at a 5% real discount rate.
  - Lost forage per acre of canopy comes from the WLFW yield gap (D-026).
  - Canopy grows at the region's observed rate without control (D-028).
  - Costs and EQIP payments come from the NRCS schedule (D-014, D-033).
  - Forage is valued at the NASS grazing fee per AUM (D-030).
  - Fixed values (AUM size, harvest efficiency, discount rates, horizon, threshold, draws) are read from
    `data/raw/params/parameters.csv`.
  - A Monte Carlo with 10,000 draws and a fixed seed varies only cited or data-derived inputs (D-032). Retreatment
    interval and recovery time have no cited values, so they appear only in the tornado chart.
  - `partB_check.R` recomputes one county (Gregory) independently and writes the
    [worked example](worked_example_budget.md).
- **Part C** (`partC_ppml.py`, `partC_ppml.R`): Poisson pseudo-maximum likelihood of EQIP 314+338 obligations on
  pre-period (1990 to 2012) encroachment, with rangeland acres as exposure and controls (D-037).
  - Estimated in Python (statsmodels) and in R (fixest); `partC_compare.py` checks they agree.
  - Inference: robust z-test, an explicit HC3 sandwich, and a 1,000-shuffle permutation test (D-039, D-043).
  - `partC_ppml.do` is a Stata version for reference and was not run.
- **Part D** (`partD_adoption.py`): fractional logit of the 2022 county share of cattle operations using rotational or
  management-intensive grazing, with average marginal effects by the delta method. H-D2 uses OLS on the 2017 to 2022
  change with HC3 errors (D-040).

## 4. Figures and report (`src/05_figures/`, `src/06_report/`)

- `maps.py` draws the county maps in EPSG:5070 with colour-blind-safe palettes. Suppressed values are hatched.
- The key-finding figures share one style (Okabe–Ito palette; `style.py` and `style.R`) and are saved as 300 dpi PNG
  and PDF. They are built only from files in `results/tables/` and `data/clean/`:
  - `fig0_overview.py`: all ten hypotheses on one panel.
  - `figs_partA.py`: validation against WLFW, and East vs West River.
  - `figs_partB.py`: Monte Carlo NPV distributions, the Gregory break-even path, and low vs heavy infestation.
  - `figs_partC.R` (ggplot2): IRR across all Part C specifications, the permutation distribution, and the county
    scatter.
  - `figs_partD.R` (ggplot2): rotational-grazing share with the fitted fractional-logit curve.
  - Three small tables exist only for these figures and come from the same model runs with the same seeds:
    `partB_mc_quantiles.csv`, `partC_permutation_draws.csv` and `partD_fit_curve.csv`.
- `build_report.py` writes the report and factsheet from `report_text.py`, converts them (and `README.md`) to PDF
  with pandoc and typst, and writes `numbers_audit.csv`.
  - Every number in the text is either read from a results-table cell or is a logged design literal (a year, a
    practice code, a fixed parameter); see `auditor.py`.
  - The build fails if any number is untraced.
- `url_recheck.py` checks every reference in `refs.bib`.
- `scorecard.py` writes the validation scorecard.

## 5. Validation

`make verify` (`src/verify.py`) runs these checks:
- raw-file hashes;
- county panel completeness;
- every hypothesis has a decision;
- every number in the report is traced and matches its table cell;
- no placeholder text in code or results;
- that the last clean-room rebuild passed with this version of the code;
- the scorecard;
- the acceptance tests and the paper's headline numbers (`tests/`);
- that no API key is tracked;
- the presence of every deliverable.

`make cleanroom` (`src/cleanroom.py`) deletes `data/clean` and `results`, rebuilds everything from the raw files, and
compares every CSV cell with the previous build (numbers to 6 significant digits, text exactly).

The scorecard (`results/accuracy_scorecard.csv`) has eight checks:

| Check | What it tests |
|---|---|
| V1 benchmark | Statewide tree acres and their change since 1990 within ±10% of WLFW, or the gap explained (D-018) |
| V2 accounting | County sums equal state totals, allowing for suppression |
| V3 dual implementation | Part C in Python and R agree (coefficients 1e-4, SEs 1e-3); Part B Gregory NPV matches an independent R calculation |
| V4 permutation | Permutation inference for Part C and Moran's I |
| V5 clean room | A rebuild from raw data reproduces every table |
| V6 traceability | Every number in the report maps to a table cell |
| V7 references | Every reference reachable or archived; DOIs verified against Crossref |
| V8 triangulation | RAP tree acres vs Census woodland pastured (exploratory, reported whatever the value) |
