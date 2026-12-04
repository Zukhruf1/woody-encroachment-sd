# Raw data: provenance and terms

Every file under `data/raw/` is a frozen copy of a public source, saved unmodified. `MANIFEST.csv` (project root) gives
each file's exact URL, access date, sha256 and how it was obtained. `DATA_DICTIONARY.md` describes contents, units and
missing-value codes.

`make check` stops the build if any file is missing or its hash has changed. The large files are distributed in the
GitHub Release (`make fetch_release`), not in git.

## Sources in this package

| Folder | Source | Files | Accessed | How obtained | Terms | Redistributed here |
|---|---|---|---|---|---|---|
| `rap/` | Rangeland Analysis Platform vegetation cover v3 (Allred et al. 2021) | 8 | 2026-11-26 | Windowed reads of the South Dakota bounding box; READMEs and checksum list | Public data, free to use with citation (RAP README) | Yes; rasters in the Release |
| `nlcd/` | NLCD 2021 Land Cover, MRLC WCS | 16 | 2026-11-26 | Script, 16 tiles | USGS, public domain | Yes, in the Release |
| `landfire/` | LANDFIRE LF2016 Remap Biophysical Settings | 17 | 2026-11-27 | Script, WCS tiles and attribute table | USGS/USFS, public domain | Yes, in the Release |
| `tiger/` | Census TIGER/Line 2023 counties | 1 | 2026-11-26 | Script | US government work, public domain | Yes, in the Release |
| `wlfw/`, `wlfw/county/` | Working Lands for Wildlife yield-gap report and data tables, South Dakota | 68 | 2026-11-26 | Script; the tables are offered for download on the report pages | Public report and data tables; no separate licence stated; cite Morford et al. (2022) | Yes, as exact copies with citation |
| `nass/` | USDA NASS Quick Stats: Census of Agriculture 2017 and 2022, cash rents, grazing fees | 23 | 2026-11-26 | Quick Stats API (key not stored) | US government data, public domain | Yes |
| `nass_docs/` | NASS grazing-fee method pages | 2 | 2026-11-27 | Script | US government work, public domain | Yes |
| `nrcs_fa/` | NRCS Financial Assistance Program data | 2 | 2026-11-26 | Script | US government work, public domain | Yes; the zip is in the Release |
| `nrcs_payment/` | NRCS South Dakota EQIP-1 payment schedule and practice scenarios (314, 338) | 3 | 2026-11-28 | Browser capture, because the site blocks scripted clients; steps in MANIFEST | US government work, public domain | Yes; the HTML capture is in the Release |
| `gpgi/` | NRCS SD Great Plains Grassland Initiative news release and eligibility map | 2 | 2026-11-26 to 28 | Browser capture | US government work, public domain | Yes |
| `bea/` | BEA NIPA annual bulk file and series register (GDP deflator, A191RD) | 2 | 2026-11-27 | Script | US government work, public domain | Yes |
| `doi/` | Crossref metadata records for Morford et al. (2022) and Allred et al. (2021) | 2 | 2026-11-26 | Crossref API | Crossref metadata, openly available | Yes |
| `params/` | NRCS North Dakota carrying-capacity guide (R1810); OMB Circular A-4 (2003); `parameters.csv` | 3 | 2026-11-26 to 12-03 | Browser fetch or script; `parameters.csv` compiled by the author | US government works, public domain; `parameters.csv` under this repository's licence | Yes |
| `sdsu/` | Regional pasture rents transcribed from SDSU Extension P-00117-2026, Appendix Table 1 | 1 | 2026-11-26 | Transcribed values (identical to those parsed from the PDF) | Factual values with citation; the PDF itself is not redistributed | Values only |

## Sources cited but not redistributed

These extension publications are copyrighted by their universities, and no licence allowing redistribution was found.
The values the code uses are recorded with page references in `params/parameters.csv` and
`sdsu/sdsu_pasture_rent_region_P-00117-2026.csv`. Download the documents from the publishers:

| Document | What it supplies | Link |
|---|---|---|
| Smart, Walker and Gates (2020), SDSU Extension S-0013-51 | 780 lb of forage per AUM (p. 2) | https://extension.sdstate.edu/sites/default/files/2021-05/S-0013-51.pdf |
| SDSU Extension P-00117-2026, South Dakota agricultural land market | Regions and regional pasture rents (Fig. 1; App. Tables 1–2, p. 13) | https://extension.sdstate.edu/sites/default/files/2026-06/P-00117-2026-v2.pdf |
| Weir and Engle, OSU Extension NREM-5053 | Fire does not control redcedar over 6 ft (p. 1) | https://pods.okstate.edu/fact-sheets/NREM-5053.pdf |
| Crockford et al. (2017), OSU Extension NREM-2902 | Same point (p. 1) | https://pods.okstate.edu/fact-sheets/NREM-2902.pdf |
| Fogarty et al. (2023), GPGEP-UNL-01, production losses | Background on forage losses | https://www.nrcs.usda.gov/sites/default/files/2023-07/GPGEP_UNL_01_Production%20Losses.pdf |
| Fogarty et al. (2023), GPGEP-UNL-02, brush management | Background on control methods | https://www.nrcs.usda.gov/sites/default/files/2023-07/GPGEP_UNL_02_Brush%20Management.pdf |

The SDSU county-region assignment is in `src/02_clean/manual_inputs/sdsu_regions.csv`, transcribed from the same
report. The GPGI eligibility list is in `src/02_clean/manual_inputs/gpgi_counties_digitized.csv`, digitized from the
NRCS map.
