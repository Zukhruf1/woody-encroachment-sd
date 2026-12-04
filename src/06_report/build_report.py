"""Build report/report.md (→ PDF via pandoc+typst, → DOCX via pandoc) and report/extension_factsheet.md.
Every number comes from a results table (Auditor.v / .cell) or is a logged design literal (Auditor.lit); the build fails
if any number in a document is untraced. Writes numbers_audit.csv and results/tables/report_derived.csv."""
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from auditor import Auditor, write_audit  # noqa: E402
from common import CLEAN, ROOT, TABLES  # noqa: E402
import report_text  # noqa: E402

TB = "results/tables/"
DER = TB + "report_derived.csv"
HO = TB + "hypothesis_outcomes.csv"
import os  # noqa: E402
import shutil as _sh  # noqa: E402
# Typst (PDF engine): TYPST_EXE, else on PATH, else the default winget location
TYPST = Path(os.environ.get("TYPST_EXE") or _sh.which("typst") or os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Microsoft\WinGet\Packages\Typst.Typst_Microsoft.Winget.Source_8wekyb3d8bbwe\typst-x86_64-pc-windows-msvc\typst.exe"))


def derived():
    p = pd.read_csv(CLEAN / "county_panel.csv", dtype={"fips": str})
    lisa = pd.read_csv(TABLES / "partA_lisa.csv")
    st = pd.read_csv(CLEAN / "nrcs_fa_state.csv", dtype={"obligation_fy": str})
    m3 = pd.read_csv(TABLES / "accounting_identities.csv")
    par = pd.read_csv(TABLES / "partB_parameters_region.csv")
    hb = pd.read_csv(TABLES / "hyp_partB.csv")
    cooks = pd.read_csv(TABLES / "partC_cooks.csv")
    fl = pd.read_csv(TABLES / "partB_mc_flip.csv")
    tot_state = st[st.obligation_fy == "Total"]["count"].sum()
    items = {
        "n_counties": 66,
        "n_increase": int((p.tree_chg_pp_1990_2022 > 0).sum()),
        "lisa_hh": int((lisa.lisa_cluster == "High-High").sum()),
        "lisa_ll": int((lisa.lisa_cluster == "Low-Low").sum()),
        "lisa_lh": int((lisa.lisa_cluster == "Low-High").sum()),
        "rangeland_ac_total": p.rangeland_ac.sum(),
        "eqip_n_published_counties": p.eqip_314_338_n.sum(),
        "eqip_n_state_total": tot_state,
        "eqip_usd_published_counties": p.eqip_314_338_usd_2025.sum(),
        "eqip_n_suppressed_counties": int(p.eqip_314_338_n.isna().sum()),
        "eqip_n_zero_counties": int((p.eqip_314_338_n == 0).sum()),
        "rent_fallback": int((p.rent_pasture_usd_per_ac_2025_flag != "ok").sum()),
        "beef_2022_suppressed": int((p.beef_cows_head_2022_flag != "ok").sum()),
        "m3_pass": int((m3.status == "PASS").sum()),
        "m3_total": len(m3),
        "encroached_ac_T10_total": par.encroached_ac_T10.sum(),
        "cooks_dropped": int(cooks.dropped.sum()),
        "mech_flips": int(hb[(hb.hypothesis == "H-B3") & (hb.variant.str.startswith("mechanical"))].statistic.str.extract(r"^(\d+)")[0].astype(int).iloc[0]),
        "fire_flips": int(hb[(hb.hypothesis == "H-B3") & (hb.variant.str.startswith("exploratory"))].statistic.str.extract(r"^(\d+)")[0].astype(int).iloc[0]),
        "mech_flip_prob_se_heavy": float(fl[(fl.cost_set == "mechanical") & (fl.sdsu_region == "Southeast") & (fl.infestation == "heavy")].p_flip.iloc[0]),
        "fire_flip_prob_max": float(fl[(fl.cost_set == "fire") & fl.infestation.isin(["low", "medium"])].p_flip.max()),
        "share_tree_2022_state_pct": 100 * p.tree_ac_2022.sum() / p.rangeland_ac.sum(),
        "share_tree_1990_state_pct": 100 * p.tree_ac_1990.sum() / p.rangeland_ac.sum(),
    }
    bh = p.fips.isin(["46103", "46081", "46033"])
    items["bh_tree_share_2022_pct"] = 100 * p.loc[bh, "tree_ac_2022"].sum() / p.tree_ac_2022.sum()
    items["bh_gain_share_pct"] = 100 * p.loc[bh, "tree_chg_ac_1990_2022"].sum() / p.tree_chg_ac_1990_2022.sum()
    items["bh_wlfw_loss_share_pct"] = 100 * p.loc[bh, "wlfw_loss_tons_2022"].sum() / p.wlfw_loss_tons_2022.sum()
    top = p.nlargest(4, "wlfw_loss_tons_2022")
    items["wlfw_top4"] = "; ".join(f"{r.county_name} ({r.wlfw_loss_tons_2022:,.0f} t)" for r in top.itertuples())
    for lab, key in (("High-High", "lisa_hh_names"), ("Low-Low", "lisa_ll_names"), ("Low-High", "lisa_lh_names")):
        items[key] = ", ".join(sorted(lisa.loc[lisa.lisa_cluster == lab, "county_name"]))
    items["m3_equality"] = int(m3.rule.str.contains("= state").sum())
    items["m3_inequality"] = int(m3.rule.str.contains("≤").sum())
    items["m3_not_checkable"] = int((m3.status == "NOT_CHECKABLE").sum())
    items["m3_fail"] = int((m3.status == "FAIL").sum())
    cc = pd.read_csv(TABLES / "partC_model_data.csv", dtype={"fips": str})
    keep = cooks[~cooks.dropped].fips.astype(str).str.zfill(5)
    items["cooks_remaining_nonzero"] = int((cc[cc.fips.isin(keep)].eqip_314_338_n > 0).sum())
    mc = pd.read_csv(TABLES / "partB_mc_npv.csv")
    for cs in ("mechanical", "fire"):
        for lev in ("low", "heavy"):
            for eq in (False, True):
                m = mc[(mc.cost_set == cs) & (mc.infestation == lev) & (mc.eqip == eq)]
                items[f"hb1_{cs}_{lev}_{'eqip' if eq else 'noeqip'}_pmax"] = float(m.p_npv_gt0.max())
                items[f"hb1_{cs}_{lev}_{'eqip' if eq else 'noeqip'}_nreject"] = int(m.reject_HB1.sum())
    npv = pd.read_csv(TABLES / "partB_npv_central.csv")
    f20 = npv[(npv.cost_set == "fire") & (npv.horizon == 20) & (~npv.eqip) & npv.infestation.isin(["low", "medium"])]
    items["fire_pos_noeqip"] = int((f20.npv_usd_per_ac > 0).sum())
    items["fire_scenarios_lowmed"] = len(f20)
    pd.DataFrame({"item": list(items), "value": list(items.values())}).to_csv(ROOT / DER, index=False)


SHORT_TEST = {"H-A1": "Wilcoxon signed-rank, one-sided", "H-A2": "Global Moran's I, permutation", "H-A3": "Mann–Whitney U",
              "H-B1": "Monte Carlo: P(NPV ≤ 0) < α", "H-B2": "Monte Carlo: P(low − heavy ≤ 0) < α",
              "H-B3": "Sign flip at central values", "H-C1": "PPML, robust z-test", "H-C2": "PPML, one-sided z-test",
              "H-D1": "Fractional logit, AME z-test", "H-D2": "OLS (HC3), t-test"}


def hyp_table(A):
    """Compact outcome table (full detail incl. effects and CIs: results/tables/hypothesis_outcomes.csv)."""
    h = pd.read_csv(ROOT / HO)
    lines = ["| H | Variant | Test | Statistic | p | Decision |", "|---|---|---|---|---|---|"]
    for _, r in h.iterrows():
        key = f"{r.hypothesis}|{r.variant}"
        kc = "hypothesis+variant"
        p = A.v(HO, kc, key, "p_value", ".3g") if pd.notna(r.p_value) else "—"
        stat = A.cell(HO, kc, key, "statistic")
        dec = A.cell(HO, kc, key, "decision")
        var = A.cell(HO, kc, key, "variant")
        lines.append(f"| {r.hypothesis} | {var} | {SHORT_TEST[r.hypothesis]} | {stat} | {p} | {dec} |")
    return "\n".join(lines)


def main():
    derived()
    A = Auditor("report/report.md", "src/06_report/build_report.py")
    md = report_text.report(A, hyp_table)
    n = A.check(md)
    (ROOT / "report").mkdir(exist_ok=True)
    (ROOT / "report" / "report.md").write_text(md, encoding="utf-8")
    F = Auditor("report/extension_factsheet.md", "src/06_report/build_report.py")
    fs = report_text.factsheet(F)
    F.check(fs)
    (ROOT / "report" / "extension_factsheet.md").write_text(fs, encoding="utf-8")
    rows = write_audit([A, F], ROOT / "numbers_audit.csv")
    rep = ROOT / "report"
    common = ["--citeproc", "--number-sections", "--resource-path", str(rep)]
    subprocess.run(["pandoc", "report.md", "-o", "report.docx", *common], cwd=rep, check=True, timeout=300)
    # PDF: pandoc → Typst source (keeps relative image paths), then Typst with the project folder as root
    for name, extra in (("report", common), ("extension_factsheet", [])):
        subprocess.run(["pandoc", f"{name}.md", "-s", "-t", "typst", "-o", f"{name}.typ", "-V", "papersize=us-letter",
                        "-V", "margin.x=2.0cm", "-V", "margin.y=1.9cm", "-V", "fontsize=10pt", *extra],
                       cwd=rep, check=True, timeout=300)
        r = subprocess.run([str(TYPST), "compile", "--root", str(ROOT), f"{name}.typ", f"{name}.pdf"], cwd=rep,
                           capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            raise SystemExit(f"FAIL pdf {name}: " + r.stderr[-2000:])
        (rep / f"{name}.typ").unlink()
    # README.pdf: the replication-package README rendered the same way (landscape tables need the wider page)
    subprocess.run(["pandoc", "README.md", "-s", "-t", "typst", "-o", "README.typ", "-V", "papersize=us-letter",
                    "-V", "margin.x=1.6cm", "-V", "margin.y=1.8cm", "-V", "fontsize=9pt",
                    "--include-in-header", str(Path(__file__).resolve().parent / "readme_style.typ")],
                   cwd=ROOT, check=True, timeout=300)
    r = subprocess.run([str(TYPST), "compile", "--root", str(ROOT), "README.typ", "README.pdf"], cwd=ROOT,
                       capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        raise SystemExit("FAIL pdf README: " + r.stderr[-2000:])
    (ROOT / "README.typ").unlink()
    print(f"OK build_report: {n} number tokens in report.md, all traced; audit rows {rows}")


if __name__ == "__main__":
    main()
