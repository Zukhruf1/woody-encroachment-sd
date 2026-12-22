"""The pipeline: one ordered list of steps, used by run_all.ps1, run_all.sh, the Makefile and cleanroom.py.

Usage:  python src/run_all.py [stage ...]
  no stage     fetch, cleanroom, verify, findings: get the data, rebuild everything, compare it with the published
               tables, run the checks, print the main results
  all          rebuild everything from data/raw (check, clean_data, analysis, models, summary, figures, report, audit)
  setup_r      install the R packages
  fetch        download the large data files from the GitHub Release (skipped when they are already in place)
  cleanroom    delete data/clean and results, rebuild, compare every table cell with the previous version
  verify       validation suite
  findings     print the main results from the current tables
  download     re-fetch every source from its provider (needs a NASS API key; not part of `all`)
Rscript is taken from the RS environment variable, then PATH, then the newest R in Program Files."""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGES = {
    "check": ["01_download/check_sources.py"],
    "clean_data": [f"02_clean/{s}.py" for s in (
        "clean_tiger", "clean_nass", "clean_nrcs_payment", "clean_deflator", "clean_nrcs_fa", "clean_wlfw", "clean_regions",
        "clean_landfire_bps", "clean_rap_nlcd_zonal", "build_panel", "write_codebook")],
    "analysis": ["03_analysis/accounting_identities.py", "03_analysis/partA_spatial.py", "03_analysis/partB_budget.py",
                 "03_analysis/partB_check.R"],
    "models": ["04_models/partC_ppml.py", "04_models/partC_ppml.R", "04_models/partC_compare.py", "04_models/partD_adoption.py"],
    "summary": ["06_report/assemble_hypotheses.py"],
    "figures": ["05_figures/maps.py", "05_figures/fig0_overview.py", "05_figures/figs_partA.py", "05_figures/figs_partB.py",
                "05_figures/figs_partC.R", "05_figures/figs_partD.R"],
    "report": ["06_report/build_report.py"],
    "audit": ["06_report/url_recheck.py", "06_report/scorecard.py"],
}
EXTRA = {
    "setup_r": ["00_setup/install_r.R"],
    "fetch": ["01_download/fetch_release.py"],
    "cleanroom": ["cleanroom.py"],
    "verify": ["verify.py"],
    "findings": ["06_report/print_findings.py"],
    "download": [f"01_download/download_{s}.py" for s in ("static", "wlfw_counties", "nass", "rap", "nlcd", "landfire_bps")],
}


def rscript():
    found = os.environ.get("RS", "").strip('"') or shutil.which("Rscript")
    if found:
        return found
    version = lambda p: [int(n) for n in re.findall(r"\d+", p.parents[1].name)]  # noqa: E731
    installed = sorted(Path(os.environ.get("ProgramFiles", ".")).glob("R/R-*/bin/Rscript.exe"), key=version)
    return str(installed[-1]) if installed else None


def check_tools(r):
    from importlib.util import find_spec
    missing = [n for n, ok in (("R", r), ("pandoc", shutil.which("pandoc")), ("typst", os.environ.get("TYPST_EXE") or shutil.which("typst")),
                               ("the packages in requirements.txt", find_spec("rasterio"))) if not ok]
    if missing:
        raise SystemExit(f"Missing: {', '.join(missing)}. See 'Instructions to Replicators' in README.md, then open a new terminal.")


def main():
    stages = sys.argv[1:] or ["fetch", "cleanroom", "verify", "findings"]
    stages = [s for a in stages for s in (STAGES if a == "all" else [a])]
    unknown = [s for s in stages if s not in STAGES and s not in EXTRA]
    if unknown:
        raise SystemExit(f"Unknown stage: {', '.join(unknown)}\n{__doc__}")
    r = rscript()
    if set(stages) & (set(STAGES) | {"cleanroom"}):
        check_tools(r)
    env = dict(os.environ, PYTHONUTF8="1", RS=r or "")  # UTF-8 output even when Windows redirects it to a file
    if "setup_r" in stages and not r:
        raise SystemExit("R is not installed: see README.md")
    for stage in stages:
        for s in STAGES.get(stage) or EXTRA[stage]:
            print(f">> {s}", flush=True)
            cmd = [r if s.endswith(".R") else sys.executable, str(ROOT / "src" / s)]
            code = subprocess.run(cmd, cwd=ROOT, env=env).returncode
            if code:
                raise SystemExit(f"Step failed (exit {code}): {s}")


if __name__ == "__main__":
    main()
