#!/usr/bin/env bash
# run_all.sh: one-command pipeline for bash (macOS, Linux, Git Bash on Windows); equivalent to `make all` then
# `make verify`, without needing make.
# Usage:  bash run_all.sh [--fetch-release] [--download] [--cleanroom]
# Environment overrides: PY (Python in the project venv), RS (Rscript).
set -euo pipefail
cd "$(dirname "$0")"

if [ -z "${PY:-}" ]; then
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=.venv/Scripts/python.exe; fi
fi
RS=${RS:-Rscript}

step() { echo ">> $*"; "$@"; }

for arg in "$@"; do
  case "$arg" in
    --download)
      (cd src/01_download && for s in download_static.py download_wlfw_counties.py download_nass.py download_rap.py \
                                     download_nlcd.py download_landfire_bps.py; do step "../../$PY" "$s"; done) ;;
    --fetch-release) step "$PY" src/01_download/fetch_release.py ;;
    --cleanroom) step "$PY" src/cleanroom.py; exit 0 ;;
    *) echo "unknown option: $arg" >&2; exit 2 ;;
  esac
done

step "$PY" src/01_download/check_sources.py
for s in clean_tiger clean_nass clean_nrcs_payment clean_deflator clean_nrcs_fa clean_wlfw clean_regions \
         clean_landfire_bps clean_rap_nlcd_zonal build_panel write_codebook; do
  step "$PY" "src/02_clean/$s.py"
done
step "$PY" src/03_analysis/accounting_identities.py
step "$PY" src/03_analysis/partA_spatial.py
step "$PY" src/03_analysis/partB_budget.py
step "$RS" src/03_analysis/partB_check.R
step "$PY" src/04_models/partC_ppml.py
step "$RS" src/04_models/partC_ppml.R
step "$PY" src/04_models/partC_compare.py
step "$PY" src/04_models/partD_adoption.py
step "$PY" src/06_report/assemble_hypotheses.py
step "$PY" src/05_figures/maps.py
step "$PY" src/05_figures/fig0_overview.py
step "$PY" src/05_figures/figs_partA.py
step "$PY" src/05_figures/figs_partB.py
step "$RS" src/05_figures/figs_partC.R
step "$RS" src/05_figures/figs_partD.R
step "$PY" src/06_report/build_report.py
step "$PY" src/06_report/url_recheck.py
step "$PY" src/06_report/scorecard.py
"$PY" src/verify.py
