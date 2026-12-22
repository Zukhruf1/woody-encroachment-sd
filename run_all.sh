#!/usr/bin/env bash
# Replicate the study on macOS or Linux (the same as run_all.ps1 on Windows):  bash run_all.sh [stage ...]
set -euo pipefail
cd "$(dirname "$0")"
PY=.venv/bin/python
if [ ! -x "$PY" ]; then
  uv venv --python 3.12 .venv
  uv pip install --python "$PY" -r requirements.txt
  "$PY" src/run_all.py setup_r
fi
"$PY" src/run_all.py "$@"
