"""Clean-room rerun (scorecard check V5): snapshot every generated table, delete data/clean and results,
run every pipeline stage from the frozen raw data, and compare every CSV cell: numbers to 6 significant digits, text exactly.
Writes results/logs/cleanroom_diff.csv and results/logs/cleanroom_status.csv, then re-runs the scorecard."""
import csv
import datetime as dt
import math
import shutil
import subprocess
import sys
from pathlib import Path

from common import code_sha256

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / ".cleanroom"
PY = sys.executable
GLOBS = ["results/tables/*.csv", "data/clean/*.csv", "numbers_audit.csv"]
EXCLUDE = set()  # every generated table is compared


def files():
    out = []
    for g in GLOBS:
        out += sorted(p.relative_to(ROOT).as_posix() for p in ROOT.glob(g))
    return [f for f in out if f not in EXCLUDE]


def sig6(x):
    if x == 0 or not math.isfinite(x):
        return x
    return round(x, 5 - int(math.floor(math.log10(abs(x)))))


def same(a, b):
    if a == b:
        return True
    try:
        fa, fb = float(a), float(b)
    except ValueError:
        return False
    if math.isnan(fa) and math.isnan(fb):
        return True
    return sig6(fa) == sig6(fb)


def read(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.reader(f))


def main():
    code = code_sha256()
    before = files()
    if SNAP.exists():
        shutil.rmtree(SNAP)
    for f in before:
        dst = SNAP / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / f, dst)
    print(f"snapshot: {len(before)} tables")
    for d in ("data/clean", "results"):
        shutil.rmtree(ROOT / d)
    numbers = ROOT / "numbers_audit.csv"
    numbers.unlink()
    t0 = dt.datetime.now()
    print("rebuilding from raw data (about 5 minutes) ...", flush=True)
    r = subprocess.run([PY, str(ROOT / "src" / "run_all.py"), "all"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    (ROOT / "results" / "logs").mkdir(parents=True, exist_ok=True)
    log = r.stdout + "\n" + r.stderr
    for home in {str(Path.home()), Path.home().as_posix()}:  # keep local user names out of the committed log
        log = log.replace(home, "~")
    (ROOT / "results" / "logs" / "cleanroom_make.log").write_text(log, encoding="utf-8")
    if r.returncode != 0:
        print(r.stdout[-3000:], r.stderr[-3000:])
        for f in before:  # a crashed rebuild must not cost the previous results
            (ROOT / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SNAP / f, ROOT / f)
        shutil.rmtree(SNAP)
        raise SystemExit("CLEANROOM: FAIL - the rebuild stopped (log above); the previous tables were restored. "
                         "`git checkout -- results data/clean` also restores the figures.")
    after = set(files())
    rows, cells, mism = [], 0, 0
    for f in before:
        if f not in after:
            rows.append(dict(file=f, rows=0, cells=0, mismatches=-1, note="missing after rerun"))
            mism += 1
            continue
        a, b = read(SNAP / f), read(ROOT / f)
        n = m = 0
        note = ""
        if len(a) != len(b):
            note = f"row count {len(a)} → {len(b)}"
            m += 1
        for ra, rb in zip(a, b):
            if len(ra) != len(rb):
                m += 1
                continue
            for x, y in zip(ra, rb):
                n += 1
                if not same(x, y):
                    m += 1
                    if not note:
                        note = f"first diff: {x!r} vs {y!r}"
        cells += n
        mism += m
        rows.append(dict(file=f, rows=len(a), cells=n, mismatches=m, note=note))
    new = sorted(after - set(before))
    for f in new:
        rows.append(dict(file=f, rows="", cells="", mismatches=0, note="new table (not in snapshot)"))
    status = "PASS" if (r.returncode == 0 and mism == 0) else "FAIL"
    with open(ROOT / "results" / "logs" / "cleanroom_diff.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["file", "rows", "cells", "mismatches", "note"])
        w.writeheader()
        w.writerows(rows)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    with open(ROOT / "results" / "logs" / "cleanroom_status.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["status", "tables_compared", "cells_compared", "mismatches", "make_exit", "commit",
                                           "started", "minutes", "code_sha256"])
        w.writeheader()
        w.writerow(dict(status=status, tables_compared=len(before), cells_compared=cells, mismatches=mism, make_exit=r.returncode,
                        commit=commit, started=t0.isoformat(timespec="seconds"),
                        minutes=round((dt.datetime.now() - t0).total_seconds() / 60, 1), code_sha256=code))
    subprocess.run([PY, str(ROOT / "src" / "06_report" / "scorecard.py")], cwd=ROOT)
    shutil.rmtree(SNAP)
    print(f"CLEANROOM: {status} — {len(before)} tables, {cells} cells, {mism} mismatches")
    sys.exit(0 if status == "PASS" else 1)


if __name__ == "__main__":
    main()
