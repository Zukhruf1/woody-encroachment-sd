"""Shared paths and logging helpers for all pipeline scripts."""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
RESULTS = ROOT / "results"
TABLES = RESULTS / "tables"
FIGS = RESULTS / "figures"
LOGS = RESULTS / "logs"
for _d in (CLEAN, TABLES, FIGS, LOGS):
    _d.mkdir(parents=True, exist_ok=True)

SD_FIPS = "46"
SEED = 20261126
M2_PER_ACRE = 4046.8564224
AC_PER_PX = 30 * 30 / M2_PER_ACRE  # one 30 m pixel in acres

CLEAN_LOG = LOGS / "cleaning_log.csv"
CLEAN_FIELDS = ["source", "step", "rows_in", "rows_out", "values_recoded", "values_flagged", "reason"]


def code_sha256() -> str:
    """One sha256 over all pipeline code (line endings ignored), so a clean-room report names the code it tested."""
    h = hashlib.sha256()
    for p in sorted((p for p in (ROOT / "src").rglob("*") if p.suffix in (".py", ".R", ".csv")), key=lambda p: p.as_posix()):
        h.update(p.relative_to(ROOT).as_posix().encode() + p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def log_cleaning(source: str, rows_in: int, rows_out: int, recoded: int, flagged: int, reason: str,
                 step: str = "all") -> None:
    """Append (or replace) one row per source×step in results/logs/cleaning_log.csv."""
    rows = []
    if CLEAN_LOG.exists():
        with open(CLEAN_LOG, newline="", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if not (r["source"] == source and r["step"] == step)]
    rows.append(dict(source=source, step=step, rows_in=rows_in, rows_out=rows_out,
                     values_recoded=recoded, values_flagged=flagged, reason=reason))
    rows.sort(key=lambda r: (r["source"], r["step"]))
    with open(CLEAN_LOG, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CLEAN_FIELDS)
        w.writeheader()
        w.writerows(rows)
