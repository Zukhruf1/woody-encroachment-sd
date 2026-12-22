# Woody Plant Encroachment in South Dakota: Data, Methods, and Empirical Analysis

## Overview

Trees, including eastern redcedar, are spreading into the grasslands of the Great Plains and replacing forage that would
otherwise feed cattle. This repository studies the process across South Dakota's 66 counties. It measures how much tree
cover has changed since 1990 and whether the change is clustered (Part A). It estimates whether removing trees pays for
itself when the only benefit counted is grazing (Part B, a partial budget with Monte Carlo). It tests whether federal
EQIP cost-share for brush management and prescribed burning has gone to counties where trees spread earlier (Part C,
Poisson pseudo-maximum likelihood). And it tests whether county adoption of rotational grazing is related to
encroachment (Part D, fractional logit).

The ten hypotheses, each with a fixed test and decision rule, are in [`docs/hypotheses.md`](docs/hypotheses.md). The code downloads or fetches the data, cleans it, estimates
every model, draws every exhibit and builds the working-paper draft `report/report.pdf`. A full rebuild takes about
five minutes once the data are in place.

## Results at a glance

![Hypotheses: tests, estimates and decisions](results/figures/fig0_hypotheses_overview.png)

- **Tree cover rose and the rise is clustered.**
  - The mean county share of non-crop land under trees rose by 0.96 percentage points from 1990 to 2022
    (95% CI 0.57 to 1.38).
  - Moran's I is 0.44 (p = 0.001), with a hot spot in the southeast.
  - East and West River counties do not differ detectably (H-A3 not supported).
- **Removing trees does not pay on grazing value alone.**
  - At medium infestation, mechanical control has a negative 20-year NPV in every region, with or without EQIP
    (H-B1 not supported).
  - The one case where EQIP flips the sign is a knife-edge.
- **A lightly infested acre costs far less to treat.** Without EQIP the gap over a heavily infested acre is $376 to
  $506 per acre across regions (H-B2 supported). This compares two different acres, not one acre treated early or
  late.
- **EQIP brush and burning obligations are associated with earlier encroachment, but mainly through two counties.**
  - The incidence rate ratio is 2.79 per percentage point.
  - The permutation p is 0.013 and the small-sample HC3 p is 0.072.
  - Without both Gregory and Charles Mix the association disappears (p = 0.50).
  - It is an association, not an effect.
- **Rotational grazing shows no detectable link to encroachment** (H-D1 and H-D2 not supported; p = 0.84 and 0.96).

[`docs/results_summary.md`](docs/results_summary.md) explains each hypothesis in plain words.

## Technical Methods and Research Skills

Each line links to the code that does the work and the output it writes. A longer guide, organised by research
task with function names and line ranges, is in [`docs/technical_research_guide.md`](docs/technical_research_guide.md);
the pipeline from raw data to report is in [`docs/code_walkthrough.md`](docs/code_walkthrough.md).

**Econometric and statistical analysis**
- Poisson pseudo-maximum likelihood with an exposure offset and robust (HC0) and small-sample HC3 standard errors (the HC3 sandwich is implemented directly in code, because statsmodels returns HC0 for GLMs when asked for HC3);
  negative binomial and log-linear alternatives; leave-out refits; permutation test with 1,000 shuffles:
  [`src/04_models/partC_ppml.py`](src/04_models/partC_ppml.py) → `results/tables/partC_main_python.csv`, `partC_appendix.csv`, `partC_placebo.csv`.
  The same model in R with `fixest`: [`src/04_models/partC_ppml.R`](src/04_models/partC_ppml.R).
- Fractional logit with the average marginal effect and its delta-method standard error; OLS with HC3:
  [`src/04_models/partD_adoption.py`](src/04_models/partD_adoption.py) → `results/tables/partD_ame.csv`, `partD_models.csv`.
- Wilcoxon and Mann–Whitney tests, bootstrap intervals: [`src/03_analysis/partA_spatial.py`](src/03_analysis/partA_spatial.py) → `results/tables/partA_tests.csv`.

**Agricultural and environmental economics**
- Partial budget, net present value, break-even year, 10,000-draw Monte Carlo, EQIP cost-share scenarios,
  one-at-a-time sensitivity: [`src/03_analysis/partB_budget.py`](src/03_analysis/partB_budget.py) (`npv_path`) →
  `results/tables/partB_mc_npv.csv`, `partB_tornado.csv`. Independent recomputation in R:
  [`src/03_analysis/partB_check.R`](src/03_analysis/partB_check.R) → [`docs/worked_example_budget.md`](docs/worked_example_budget.md).
- EQIP payment schedules and county obligations: [`src/02_clean/clean_nrcs_payment.py`](src/02_clean/clean_nrcs_payment.py),
  [`src/02_clean/clean_nrcs_fa.py`](src/02_clean/clean_nrcs_fa.py).

**Geospatial and remote-sensing analysis**
- Reprojection of 30 m tree-cover rasters onto an equal-area land-cover grid, six land-cover masks, county zonal
  statistics: [`src/02_clean/clean_rap_nlcd_zonal.py`](src/02_clean/clean_rap_nlcd_zonal.py) → `data/clean/rap_tree_hist.csv`.
- Global and local Moran's I with queen contiguity and permutation inference; benchmark comparison under each mask:
  [`src/03_analysis/partA_spatial.py`](src/03_analysis/partA_spatial.py) → `results/tables/partA_lisa.csv`, `partA_validation_state.csv`.
- County maps: [`src/05_figures/maps.py`](src/05_figures/maps.py).

**Data engineering and reproducibility**
- USDA NASS Quick Stats API and Census of Agriculture cleaning with disclosure-suppressed values kept as flagged
  missing values: [`src/01_download/download_nass.py`](src/01_download/download_nass.py), [`src/02_clean/clean_nass.py`](src/02_clean/clean_nass.py).
- County panel with asserted one-to-one merges and a generated codebook: [`src/02_clean/build_panel.py`](src/02_clean/build_panel.py),
  [`data/clean/CODEBOOK.md`](data/clean/CODEBOOK.md).
- Source manifest with sha256, rebuild-from-raw comparison, acceptance tests, number audit:
  [`MANIFEST.csv`](MANIFEST.csv), [`src/cleanroom.py`](src/cleanroom.py), [`tests/test_acceptance.py`](tests/test_acceptance.py),
  [`src/06_report/auditor.py`](src/06_report/auditor.py).

**Files to read first:** `src/04_models/partC_ppml.py`, `src/03_analysis/partB_budget.py`,
`src/02_clean/clean_rap_nlcd_zonal.py`, `src/04_models/partD_adoption.py`, `src/02_clean/clean_nrcs_fa.py`.

**Not in this repository:** farm-level or survey microdata, discrete-choice adoption models, panel or spatial
econometric models, or causal estimates.

## Data Availability and Provenance

All data are public. Every raw file is listed in `MANIFEST.csv` with its URL, access date and sha256, and `make check`
verifies them before every build. [`data/raw/README.md`](data/raw/README.md) gives the provenance and terms for each
source, [`data/raw/DATA_DICTIONARY.md`](data/raw/DATA_DICTIONARY.md) describes contents and missing-value codes, and
[`data/clean/CODEBOOK.md`](data/clean/CODEBOOK.md) documents every column of the county panel.

| Source | What it gives | Years | URL | Terms | Location |
|---|---|---|---|---|---|
| Rangeland Analysis Platform v3 (Allred et al. 2021) | Annual tree cover, 30 m | 1990, 2012, 2017, 2022, 2025 | https://rangeland.ntsg.umt.edu/data/rap/rap-vegetation-cover/v3/ | Public, free use with citation | Release |
| NLCD 2021 (MRLC) | Land cover for the analysis mask | 2021 | https://www.mrlc.gov/ | USGS, public domain | Release |
| LANDFIRE LF2016 Remap BpS | Historically forested land (sensitivity) | 2016 | https://landfire.gov/ | USGS/USFS, public domain | Release |
| TIGER/Line counties (Census) | County boundaries | 2023 | https://www2.census.gov/geo/tiger/TIGER2023/COUNTY/ | Public domain | Release |
| Working Lands for Wildlife yield gap, South Dakota | Benchmark tree acres; forage lost to trees | 1990–2022 | https://wlfw.org/yieldgap/SouthDakota/index.html | Public tables, cite Morford et al. (2022) | Repository |
| NASS Quick Stats | Census of Agriculture; cash rents; grazing fees | 2017, 2022; 2016–2025 | https://quickstats.nass.usda.gov/ | Public domain | Repository |
| NRCS Financial Assistance Program data | EQIP obligations by county, practice, fiscal year | FY2014–FY2023 | https://www.nrcs.usda.gov/ | Public domain | Release |
| NRCS SD EQIP-1 payment schedule and scenarios | Practice costs and payment rates (314, 338) | accessed 2026 | https://www.nrcs.usda.gov/getting-assistance/payment-schedules | Public domain | Repository and Release |
| NRCS Great Plains Grassland Initiative map | Eligible counties | January 2024 | https://www.nrcs.usda.gov/ | Public domain | Repository |
| BEA NIPA, series A191RD | GDP price deflator | to 2025 | https://apps.bea.gov/ | Public domain | Repository |
| SDSU Extension P-00117-2026 | Land-market regions; regional pasture rents | 2022–2026 | https://extension.sdstate.edu/ | Values transcribed with citation; PDF not redistributed | Repository (values) |
| Part B parameters (SDSU, NDSU, OMB, OSU) | AUM size, harvest efficiency, discount rates, fire limits | — | see `data/raw/params/parameters.csv` | Values with page references; extension PDFs not redistributed | Repository (values) |

**Repository versus Release.** Files larger than git allows are in the GitHub Release: the RAP, NLCD and LANDFIRE
rasters, the TIGER and NRCS zips, the payment-schedule capture and one derived raster. There is one zip per source plus
`data_all_raw.zip`, and `RELEASE_FILES.csv` lists each zip's size, sha256 and contents. Release: [v1.0-data](https://github.com/Zukhruf1/woody-encroachment-sd/releases/tag/v1.0-data).

**Rights.** All data come from public sources and are used under their stated terms. Extension publications whose
terms do not allow redistribution are cited and linked, and only the numbers the code needs are included.

## Computational Requirements

| Component | Version used | Notes |
|---|---|---|
| Python | 3.12.13 | Packages in `requirements.txt` (full tested set) and `requirements.in` (direct: esda 2.10.0, geopandas 1.2.0, libpysal 4.15.1, matplotlib 3.11.2, numpy 2.5.5, pandas 3.1.1, rasterio 1.5.2, scipy 1.18.1, statsmodels 0.15.0, and others) |
| R | 4.5.3 | fixest 0.14.2, modelsummary 2.6.0, ggplot2 4.0.2; exact versions in `renv.lock` |
| GNU make | 4.4.1 | Optional shortcuts; not needed |
| pandoc | 3.14 | Report and README conversion |
| typst | 0.15.1 | PDF engine |

- **Run time.** About 5 minutes for the rebuild on a 2026 Windows 11 laptop. Downloading the Release zips (about 450 MB) depends on your connection.
- **Disk.** About 1.4 GB for the unzipped raw data, plus the zips while they are being extracted.
- **Randomness.** All random steps use the fixed seed 20261126. They are the Monte Carlo draws, the permutation tests
  and the bootstrap.
- **Operating system.** Built and tested on Windows 11. The code uses relative paths and runs on macOS or Linux with
  `PY=.venv/bin/python`.

## Description of Programs

| Folder | What it does |
|---|---|
| `src/01_download/` | Fetches each source into `data/raw/`; `fetch_release.py` downloads and verifies the Release zips; `check_sources.py` checks every raw file's hash |
| `src/02_clean/` | One script per source → tidy tables in `data/clean/`; `build_panel.py` merges them into `county_panel.csv` (66 rows); `write_codebook.py` documents every column |
| `src/03_analysis/` | Accounting identities; Part A (`partA_spatial.py`); Part B (`partB_budget.py`, plus the independent R check `partB_check.R`) |
| `src/04_models/` | Part C in Python and R (`partC_ppml.py`, `partC_ppml.R`, compared by `partC_compare.py`; a Stata version for reference, not executed); Part D (`partD_adoption.py`) |
| `src/05_figures/` | County maps (`maps.py`); key-finding figures: `fig0_overview.py`, `figs_partA.py`, `figs_partB.py` (Python), `figs_partC.R`, `figs_partD.R` (R, ggplot2) |
| `src/06_report/` | Assembles the hypothesis table, builds the report with a number auditor, checks references, writes the scorecard |
| `src/run_all.py` | The ordered list of pipeline steps; `run_all.ps1`, `run_all.sh` and the Makefile call it |
| `src/verify.py`, `src/cleanroom.py` | Validation suite and rebuild-from-raw check |
| `tests/` | Acceptance tests on the real data and results; the paper's headline numbers; an independent recalculation |
| `docs/` | Hypotheses, decision log, methods, plain-words results, worked example |

[`docs/methods.md`](docs/methods.md) describes each stage in more detail.

## Instructions to Replicators

**Windows, in PowerShell.** Install the tools once, then open a new PowerShell window:

```
winget install --id Git.Git -e
winget install --id astral-sh.uv -e
winget install --id RProject.R -e
winget install --id JohnMacFarlane.Pandoc -e
winget install --id Typst.Typst -e
```

Then three commands reproduce the study:

```
git clone https://github.com/Zukhruf1/woody-encroachment-sd
cd woody-encroachment-sd
powershell -ExecutionPolicy Bypass -File run_all.ps1
```

**macOS or Linux.** Install git, uv, R, pandoc and typst, clone in the same way, and run `bash run_all.sh`.

The script sets up Python and R, downloads the data (about 450 MB, every sha256 checked; an interrupted download
resumes), deletes the published tables, rebuilds them from the raw data and compares every cell. A successful run ends
with these two lines, among others:

```
CLEANROOM: PASS — 63 tables, 904666 cells, 0 mismatches
VERIFY ALL: PASS
```

- **Check the paper's numbers only:** `.venv/Scripts/python.exe -m pytest -q tests` compares the headline numbers printed in
  the paper with the result tables.
- **Check without this project's code:** `.venv/Scripts/python.exe tests/independent_check.py` recalculates the main
  findings from the raw files by a different method.
- **Run one stage:** `run_all.ps1 models`, for example. The stages are listed in [`src/run_all.py`](src/run_all.py).
  With GNU make, `make models` does the same.

`install_r.R` installs current R packages; `renv::restore()` gives the exact versions in `renv.lock`. If R or typst is
not found, set `RS` (path to Rscript) or `TYPST_EXE`.

`make download` re-fetches every source from its provider instead of the Release. It needs a free NASS Quick Stats API
key in a `.env` file (`NASS_API_KEY=...`), which git ignores. Some NRCS pages block scripted clients and were saved
from a browser; `MANIFEST.csv` records the steps.

## List of Exhibits

All exhibits are written to `results/figures/` as 300 dpi PNG and PDF (maps as PNG). Figure numbers refer to the report.

| Exhibit | Program | Output file | Report section |
|---|---|---|---|
| Figure 1. Hypotheses overview | `src/05_figures/fig0_overview.py` | `fig0_hypotheses_overview` | Results: Overview |
| Figure 2. Validation against WLFW | `src/05_figures/figs_partA.py` | `figA1_validation` | Part A |
| Figure 3. Map of tree-cover change | `src/05_figures/maps.py` | `map_tree_change.png` | Part A |
| Figure 4. LISA cluster map | `src/05_figures/maps.py` | `map_lisa.png` | Part A |
| Figure 5. East vs West River | `src/05_figures/figs_partA.py` | `figA2_east_west` | Part A |
| Figure 6. Map of WLFW production loss | `src/05_figures/maps.py` | `map_wlfw_loss.png` | Part A |
| Figure 7. Monte Carlo NPV distributions | `src/05_figures/figs_partB.py` | `figB1_npv_distributions` | Part B |
| Figure 8. NPV, low vs heavy infestation | `src/05_figures/figs_partB.py` | `figB3_low_vs_heavy` | Part B |
| Figure 9. Gregory County break-even | `src/05_figures/figs_partB.py` | `figB2_gregory_breakeven` | Part B |
| Figure 10. Tornado chart | `src/03_analysis/partB_budget.py` | `tornado_npv.png` | Part B |
| Figure 11. Part C specifications | `src/05_figures/figs_partC.R` | `figC1_specifications` | Part C |
| Figure 12. Permutation distribution | `src/05_figures/figs_partC.R` | `figC2_permutation` | Part C |
| Figure 13. Encroachment vs EQIP obligations | `src/05_figures/figs_partC.R` | `figC3_scatter` | Part C |
| Figure 14. Map of EQIP dollars | `src/05_figures/maps.py` | `map_eqip_per_1000ac.png` | Part C |
| Figure 15. Rotational grazing vs encroachment | `src/05_figures/figs_partD.R` | `figD1_adoption` | Part D |
| Figure 16. Map of rotational grazing | `src/05_figures/maps.py` | `map_rotgraze_share_2022.png` | Part D |
| Table: hypothesis tests | `src/06_report/assemble_hypotheses.py` | `results/tables/hypothesis_outcomes.csv` | Summary of hypothesis tests |
| Table: Part C regressions | `src/04_models/partC_ppml.R` | `results/tables/partC_models.{tex,docx,md}` | Appendix |

## Validation

The last step of `run_all.ps1` runs every check below and fails if any slips. The one check that fails by design, the WLFW level
(below), passes only because its cause is documented in decision log D-018. The scorecard is in
`results/accuracy_scorecard.csv`.

- **Raw data.** Every raw file matches its recorded sha256.
- **Accounting.** County sums of EQIP and cattle figures equal the state totals, allowing for counties the agencies
  withhold.
- **Two implementations.** The Part C main model was estimated in Python (statsmodels) and in R (fixest); the
  coefficients agree to within 2.9e-10 and the robust standard errors to within 1.1e-5. One county's budget was
  recomputed in a separate R script and matches to within 1e-13 dollars.
- **Small samples.** Permutation tests are used for Part C and for Moran's I.
- **Clean room.** Every cleaned file and result is deleted, the pipeline is rebuilt from raw data, and every table
  matches to 6 significant digits.
- **Traceability.** Every number in the report is traced to the table cell that produced it (`numbers_audit.csv`).
- **References.** Every reference was opened and its link logged.

**The WLFW benchmark check fails, and it is reported as a failure.** The statewide change in tree acres since 1990 is
within 6.5% of WLFW's, but the 2022 level is 22.5% higher. The reason is the analysis area:
- WLFW also removes cultivated land from a crop map and some historically forested land, so its area is 25.4 million
  acres against 31.1 million here.
- The area here keeps the Black Hills forest.
- Copying WLFW's forest removal with LANDFIRE moved the numbers further from WLFW's, not closer (decision log D-018).

## Limitations

- **The increase is a 1990-to-2022 comparison, not evidence of a steady rise.** In the WLFW annual series, South Dakota tree
  area grew through the 1990s, peaked in the mid-2000s at about 793,000 acres and was 736,000 acres in 2022. In
  the years used here it kept rising after 2012 (857,000 to 902,000 acres), so the two series disagree about the last decade.
- The confidence interval for the mean change (0.57 to 1.38) treats counties as independent. Allowing for correlation
  between counties within 200 km widens it to about 0.27 to 1.64, still above zero (`tests/independent_check.py`).
- H-B2 mostly reflects the NRCS cost schedule: hand removal is listed at $77.30 per acre and clearing a heavy stand at
  $587.87. Both acres have a negative NPV without EQIP; the lightly infested acre loses less.
- The budget values grazing only. Wildlife, water, wildfire risk and land value are left out, so it understates the
  case for control wherever those matter.
- The Part C association rests mainly on two counties, and 16 counties with suppressed EQIP totals are excluded. Those
  are most likely low-activity counties, which cannot be checked.
- Everything is at the county level, so nothing here describes individual ranchers' decisions.
- Results depend on which land counts as rangeland. An NLCD grassland-and-shrub mask drops exactly the land trees
  have taken over, so a WLFW-style mask is used instead. Part A is repeated without forest and
  without the Black Hills.
- Forage lost per acre of canopy comes from WLFW's modelled yield gaps, not field measurements. The retreatment
  interval and recovery time are assumptions, tested only in sensitivity analysis.

## References

- Allred, B. W., et al. (2021). Improving Landsat predictions of rangeland fractional cover with multitask learning and
  uncertainty. *Methods in Ecology and Evolution* 12: 841–849.
- Morford, S. L., et al. (2022). Herbaceous production lost to tree encroachment in United States rangelands.
  *Journal of Applied Ecology* 59(12): 2971–2982.
- Working Lands for Wildlife (2023). Rangeland production lost to tree encroachment: South Dakota.
- Meehan, M., Sedivec, K. K., Printz, J., and Brummer, F. (2018). Determining carrying capacity and stocking rates for
  range and pasture in North Dakota. NDSU Extension R1810.
- Smart, A., Walker, J., and Gates, R. N. (2020). Chapter 51: Setting the stocking rate. SDSU Extension Beef
  publication S-0013-51.
- Office of Management and Budget (2003). Circular A-4, Regulatory Analysis.
- statsmodels developers. statsmodels: statistical models in Python (version in `requirements.txt`).
- Bergé, L. fixest: fast fixed-effects estimations, R package (version in `renv.lock`).

The full list with URLs and access dates is in `refs.bib`.

## License and citation

Code: MIT ([`LICENSE`](LICENSE)). Raw data keep their original terms. Cite via [`CITATION.cff`](CITATION.cff).
