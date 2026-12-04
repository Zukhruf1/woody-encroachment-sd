# One-command pipeline: `make all`, then `make verify`. `make cleanroom` = delete data/clean + results,
# rerun `make all`, compare every table to 6 significant digits. `make download` re-fetches raw data (not part of `all`;
# raw data are frozen and checked by `make check`).
# Windows: GNU make 4.4.1 (winget ezwinports.make); Python = project venv; R = R 4.5.3 (override with RS=...).
# First run: `make fetch_release` downloads the large data files from the GitHub Release and checks them.
PY  ?= .venv/Scripts/python.exe
RS  ?= "C:/Program Files/R/R-4.5.3/bin/Rscript.exe"
DL  := src/01_download
CL  := src/02_clean
AN  := src/03_analysis
MO  := src/04_models
FG  := src/05_figures
RP  := src/06_report

.PHONY: all fetch_release download check clean_data analysis models summary figures report audit verify cleanroom test

all: check clean_data analysis models summary figures report audit

fetch_release:
	$(PY) $(DL)/fetch_release.py

download:
	cd $(DL) && ../../$(PY) download_static.py
	cd $(DL) && ../../$(PY) download_wlfw_counties.py
	cd $(DL) && ../../$(PY) download_nass.py
	cd $(DL) && ../../$(PY) download_rap.py
	cd $(DL) && ../../$(PY) download_nlcd.py
	cd $(DL) && ../../$(PY) download_landfire_bps.py

check:
	$(PY) $(DL)/check_sources.py

clean_data:
	$(PY) $(CL)/clean_tiger.py
	$(PY) $(CL)/clean_nass.py
	$(PY) $(CL)/clean_nrcs_payment.py
	$(PY) $(CL)/clean_deflator.py
	$(PY) $(CL)/clean_nrcs_fa.py
	$(PY) $(CL)/clean_wlfw.py
	$(PY) $(CL)/clean_regions.py
	$(PY) $(CL)/clean_landfire_bps.py
	$(PY) $(CL)/clean_rap_nlcd_zonal.py
	$(PY) $(CL)/build_panel.py
	$(PY) $(CL)/write_codebook.py

analysis:
	$(PY) $(AN)/accounting_identities.py
	$(PY) $(AN)/partA_spatial.py
	$(PY) $(AN)/partB_budget.py
	$(RS) $(AN)/partB_check.R

models:
	$(PY) $(MO)/partC_ppml.py
	$(RS) $(MO)/partC_ppml.R
	$(PY) $(MO)/partC_compare.py
	$(PY) $(MO)/partD_adoption.py

summary:
	$(PY) $(RP)/assemble_hypotheses.py

figures:
	$(PY) $(FG)/maps.py
	$(PY) $(FG)/fig0_overview.py
	$(PY) $(FG)/figs_partA.py
	$(PY) $(FG)/figs_partB.py
	$(RS) $(FG)/figs_partC.R
	$(RS) $(FG)/figs_partD.R

report:
	$(PY) $(RP)/build_report.py

audit:
	$(PY) $(RP)/url_recheck.py
	$(PY) $(RP)/scorecard.py

test:
	$(PY) -m pytest -q tests

verify:
	$(PY) src/verify.py

cleanroom:
	$(PY) src/cleanroom.py
