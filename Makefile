# Optional shortcuts for src/run_all.py, which holds the pipeline: `make replicate`, `make all`, `make verify`, ...
PY ?= $(if $(wildcard .venv/Scripts/python.exe),.venv/Scripts/python.exe,.venv/bin/python)
STAGES := all check clean_data analysis models summary figures report audit cleanroom verify findings download

.PHONY: replicate fetch_release test $(STAGES)

replicate:
	$(PY) src/run_all.py

$(STAGES):
	$(PY) src/run_all.py $@

fetch_release:
	$(PY) src/run_all.py fetch

test:
	$(PY) -m pytest -q tests
