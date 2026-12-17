"""Validation suite (`make verify`). Prints 'VERIFY <item>: PASS|FAIL — detail' per item and 'VERIFY ALL: PASS' only
when every item passes. Exit 0 only on full pass (or a passing --only item).

Items:
 manifest     all MANIFEST files exist and sha256 matches
 panel        county_panel.csv: 66 unique FIPS, matches TIGER, no unexplained NA (NA allowed only where a *_flag explains it)
 validation   Part A benchmark within ±10% or explained in docs/decisions.md (scorecard check V1)
 hypotheses   every hypothesis has a row with statistic + decision, or 'not identifiable' + reason
 report_refs  every figure/table referenced in report.md exists; report.pdf and report.docx exist
 numbers      numbers_audit.csv covers every number in report.md; 'result' rows match their table cell
 placeholders no TODO/TBD/lorem/placeholder in code or results (lit-review placeholder in report allowed)
 cleanroom    latest clean-room rerun report says all tables reproduced to 6 significant digits, and is newer than code
 scorecard    accuracy_scorecard.csv has checks V1–V8 with existing evidence files
 tests        pytest tests/ passes
 secrets      .env (NASS API key) is git-ignored and untracked; if present, its key is in no tracked file or commit
 inventory    every documented deliverable exists and is non-empty
 dual         Part C coefficients Python vs R agree (1e-4 coef, 1e-3 SE); Part B hand NPV equals script NPV
"""
import csv
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
RESULTS = ROOT / "results"
TABLES = RESULTS / "tables"
HYP_IDS = ["H-A1", "H-A2", "H-A3", "H-B1", "H-B2", "H-B3", "H-C1", "H-C2", "H-D1", "H-D2"]
CHECKS = [f"V{i}" for i in range(1, 9)]
INVENTORY = [
    "README.md", "LICENSE", "CITATION.cff", "docs/hypotheses.md", "docs/decisions.md", "docs/methods.md",
    "docs/worked_example_budget.md", "MANIFEST.csv", "RELEASE_FILES.csv", "Makefile", "run_all.ps1", "requirements.txt",
    "renv.lock", "refs.bib", "data/raw/DATA_DICTIONARY.md", "data/clean/county_panel.csv",
    "results/logs/cleaning_log.csv", "results/tables/hypothesis_outcomes.csv",
    "results/accuracy_scorecard.csv", "numbers_audit.csv", "src/04_models/partC_ppml.do",
    "report/report.md", "report/report.pdf", "report/report.docx", "report/extension_factsheet.md",
    "results/figures/map_tree_change.png", "results/figures/map_wlfw_loss.png", "results/figures/map_eqip_per_1000ac.png",
    "results/figures/map_lisa.png", "results/figures/tornado_npv.png", "results/figures/map_rotgraze_share_2022.png",
    "report/extension_factsheet.pdf", "results/tables/partB_hand_check.csv", "results/tables/partC_models.tex",
    "results/tables/partC_models.docx", "results/tables/partC_dual_implementation.csv", "results/tables/accounting_identities.csv",
    "README.pdf", "run_all.sh", "docs/results_summary.md", "data/clean/CODEBOOK.md",
    "data/raw/README.md", "data/raw/params/parameters.csv",
] + [f"results/figures/{f}.{ext}" for f in (
    "fig0_hypotheses_overview", "figA1_validation", "figA2_east_west", "figB1_npv_distributions", "figB2_gregory_breakeven",
    "figB3_low_vs_heavy", "figC1_specifications", "figC2_permutation", "figC3_scatter", "figD1_adoption") for ext in ("png", "pdf")]
SKIP_DIRS = {".venv", ".git", "__pycache__", ".cleanroom"}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def read_csv(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout


# ---------------------------------------------------------------- items
def manifest():
    rows = read_csv(ROOT / "MANIFEST.csv")
    if not rows:
        return False, "MANIFEST.csv empty"
    bad = []
    for r in rows:
        p = ROOT / r["file_name"]
        if not p.exists():
            bad.append(f"missing {r['file_name']}")
        elif sha256(p) != r["sha256"]:
            bad.append(f"hash mismatch {r['file_name']}")
    return not bad, f"{len(rows)} files checked; " + ("; ".join(bad[:5]) if bad else "all present, hashes match")


def panel():
    p = ROOT / "data" / "clean" / "county_panel.csv"
    if not p.exists():
        return False, "county_panel.csv missing"
    rows = read_csv(p)
    fips = [r["fips"] for r in rows]
    tiger = {r["fips"] for r in read_csv(ROOT / "data" / "clean" / "sd_counties.csv")}
    if len(rows) != 66 or len(set(fips)) != 66 or set(fips) != tiger:
        return False, f"rows={len(rows)} unique={len(set(fips))} tiger_match={set(fips) == tiger}"
    cols = rows[0].keys()
    unexplained = []
    for c in cols:
        if c.endswith("_flag") or c.endswith("_source"):
            continue
        fl = c + "_flag" if c + "_flag" in cols else None
        for r in rows:
            if r[c] in ("", "NA", "nan"):
                if not fl or r[fl] in ("", "ok"):
                    unexplained.append(f"{r['fips']}:{c}")
    return not unexplained, f"66 unique FIPS = TIGER; unexplained NA: {len(unexplained)} {unexplained[:5]}"


def scorecard_rows():
    p = RESULTS / "accuracy_scorecard.csv"
    return {r["check"]: r for r in read_csv(p)} if p.exists() else {}


def validation():
    sc = scorecard_rows()
    r = sc.get("V1")
    if not r:
        return False, "V1 (benchmark) row missing in accuracy_scorecard.csv"
    if r["status"] == "PASS":
        return True, f"V1 PASS: {r['achieved']}"
    dec = (ROOT / "docs" / "decisions.md").read_text(encoding="utf-8")
    explained = "D-018" in dec and "benchmark" in dec.lower()
    return explained, f"V1 {r['status']}: {r['achieved']}; explained in docs/decisions.md: {explained}"


def hypotheses():
    p = TABLES / "hypothesis_outcomes.csv"
    if not p.exists():
        return False, "hypothesis_outcomes.csv missing"
    rows = {r["hypothesis"]: r for r in read_csv(p)}
    bad = []
    for h in HYP_IDS:
        r = rows.get(h)
        if not r:
            bad.append(f"{h} missing")
        elif r["decision"].lower().startswith("not identifiable"):
            if not r.get("reason"):
                bad.append(f"{h} no reason")
        elif not r.get("statistic") or not r.get("decision"):
            bad.append(f"{h} incomplete")
    return not bad, "; ".join(bad) if bad else f"all {len(HYP_IDS)} hypotheses have statistic and decision"


def report_refs():
    md = ROOT / "report" / "report.md"
    if not md.exists():
        return False, "report.md missing"
    t = md.read_text(encoding="utf-8")
    refs = set(re.findall(r"\]\(([^)]+\.(?:png|csv|tex|md|docx))\)", t))
    missing = [r for r in refs if not (md.parent / r).resolve().exists()]
    for f in ("report.pdf", "report.docx"):
        if not (md.parent / f).exists():
            missing.append(f)
    return not missing, f"{len(refs)} referenced files; missing: {missing[:5]}"


NUM_RE = re.compile(r"(?<![\w.])[-−]?\$?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?")


def report_numbers(t):
    return [m.group(0).replace("−", "-") for m in NUM_RE.finditer(t)]


def numbers():
    md = ROOT / "report" / "report.md"
    au = ROOT / "numbers_audit.csv"
    if not md.exists() or not au.exists():
        return False, "report.md or numbers_audit.csv missing"
    found = report_numbers(md.read_text(encoding="utf-8"))
    rows = read_csv(au)
    covered = {r["number"] for r in rows}
    missing = sorted({n for n in found if n not in covered})
    bad = []
    for r in rows:
        if r["type"] != "result":
            continue
        tf = ROOT / r["table_file"]
        if not tf.exists():
            bad.append(f"{r['number']}: {r['table_file']} missing")
            continue
        cell = None
        cols = r["row_key_col"].split("+")
        for row in read_csv(tf):
            if "|".join(str(row.get(c)) for c in cols) == r["row_key"]:
                cell = row.get(r["column"])
        if cell is None:
            bad.append(f"{r['number']}: cell not found")
            continue
        if r["rendered_from_cell"] != fmt_check(cell, r["format"]):
            bad.append(f"{r['number']}: cell {cell} renders {fmt_check(cell, r['format'])} != {r['rendered_from_cell']}")
    ok = not missing and not bad
    return ok, (f"{len(found)} number tokens in report.md ({len(rows)} audit rows; a repeated number in the same context "
                f"shares a row); uncovered {len(missing)} {missing[:6]}; cell mismatches {len(bad)} {bad[:3]}")


def fmt_check(cell, fmt):
    if fmt == "s":
        return str(cell)
    try:
        return format(float(cell), fmt)
    except (ValueError, TypeError):
        return str(cell)


def placeholders():
    pat = re.compile(r"\b(TODO|TBD|lorem|placeholder)\b", re.I)
    hits = []
    for base in (ROOT / "src", RESULTS, ROOT / "tests"):
        for p in base.rglob("*"):
            if p.is_dir() or any(s in p.parts for s in SKIP_DIRS) or p.suffix.lower() in (".png", ".pdf", ".docx", ".tif", ".pyc"):
                continue
            if p.name == "verify.py":
                continue  # this file must name the forbidden words to check for them
            try:
                for i, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                    if pat.search(line):
                        hits.append(f"{p.relative_to(ROOT)}:{i}")
            except OSError:
                pass
    return not hits, f"hits: {len(hits)} {hits[:5]}"


def cleanroom():
    st = RESULTS / "logs" / "cleanroom_status.csv"
    if not st.exists():
        return False, "no clean-room report (run `make cleanroom`)"
    r = read_csv(st)[0]
    newest_code = max(p.stat().st_mtime for p in (ROOT / "src").rglob("*.py"))
    fresh = st.stat().st_mtime >= newest_code
    ok = r["status"] == "PASS" and fresh
    return ok, f"{r['tables_compared']} tables, {r['cells_compared']} cells, mismatches {r['mismatches']}; status {r['status']}; newer than code: {fresh}"


def scorecard():
    sc = scorecard_rows()
    bad = []
    for m in CHECKS:
        r = sc.get(m)
        if not r:
            bad.append(f"{m} missing")
            continue
        for ev in r["evidence_file"].split(";"):
            if ev.strip() and not (ROOT / ev.strip()).exists():
                bad.append(f"{m} evidence missing {ev.strip()}")
        if r["status"] not in ("PASS", "FAIL", "REPORTED"):
            bad.append(f"{m} status {r['status']}")
    return not bad, "; ".join(bad) if bad else "V1–V8 present with existing evidence files"


def tests():
    r = subprocess.run([PY, "-m", "pytest", "-q", str(ROOT / "tests")], cwd=ROOT, capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or ["no output"])[-1]
    return r.returncode == 0, last


def secrets():
    env = ROOT / ".env"
    ignored = subprocess.run(["git", "check-ignore", "-q", "--no-index", ".env"], cwd=ROOT).returncode == 0
    tracked = ".env" in git("ls-files").split()
    if not env.exists() or "NASS_API_KEY=" not in env.read_text():
        # no local key (only needed for `make download`): nothing can leak
        return ignored and not tracked, f"no local .env key; .env ignored={ignored} tracked={tracked}"
    key = env.read_text().split("NASS_API_KEY=")[1].split()[0].strip()
    leaks = [f for f in git("ls-files").split() if (ROOT / f).is_file() and (ROOT / f).stat().st_size < 50_000_000
             and key.encode() in (ROOT / f).read_bytes()]
    hist = git("log", "-p", "--all", "-S", key, "--format=%H")
    ok = ignored and not tracked and not leaks and not hist.strip()
    return ok, f".env ignored={ignored} tracked={tracked} key in tracked files={len(leaks)} key in history={bool(hist.strip())}"


def inventory():
    missing = [f for f in INVENTORY if not (ROOT / f).exists() or (ROOT / f).stat().st_size == 0]
    return not missing, f"{len(INVENTORY) - len(missing)}/{len(INVENTORY)} present; missing: {missing}"


def dual():
    p = TABLES / "partC_dual_implementation.csv"
    b = TABLES / "partB_hand_check.csv"
    if not p.exists() or not b.exists():
        return False, "partC_dual_implementation.csv or partB_hand_check.csv missing"
    rows = read_csv(p)
    worst_b = max(abs(float(r["coef_python"]) - float(r["coef_r"])) for r in rows)
    worst_se = max(abs(float(r["se_python"]) - float(r["se_r"])) for r in rows)
    hb = read_csv(b)[0]
    hand_ok = abs(float(hb["npv_script"]) - float(hb["npv_hand"])) < 0.01
    ok = worst_b <= 1e-4 and worst_se <= 1e-3 and hand_ok
    return ok, f"max |Δcoef|={worst_b:.2e}, max |ΔSE|={worst_se:.2e}; Part B hand NPV {hb['npv_hand']} vs script {hb['npv_script']}"


ITEMS = dict(manifest=manifest, panel=panel, validation=validation, hypotheses=hypotheses,
             report_refs=report_refs, numbers=numbers, placeholders=placeholders, cleanroom=cleanroom,
             scorecard=scorecard, tests=tests, secrets=secrets, inventory=inventory, dual=dual)


def main():
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    names = [only] if only else list(ITEMS)
    all_ok = True
    for n in names:
        try:
            ok, detail = ITEMS[n]()
        except Exception as e:  # a crashing check is a failing check
            ok, detail = False, f"error: {type(e).__name__}: {e}"
        all_ok &= ok
        print(f"VERIFY {n}: {'PASS' if ok else 'FAIL'} — {detail}", flush=True)
    if not only:
        print(f"VERIFY ALL: {'PASS' if all_ok else 'FAIL'}")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
