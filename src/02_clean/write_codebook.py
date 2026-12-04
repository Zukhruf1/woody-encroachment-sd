"""Write data/clean/CODEBOOK.md for data/clean/county_panel.csv: label, unit, source, reference year and flag column for\nevery column, plus the meaning of every flag value. Fails if any column or flag value is undocumented."""
import re
from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parents[2]
p = pd.read_csv(D / "data/clean/county_panel.csv", dtype=str, keep_default_na=False)

TIGER = "TIGER/Line 2023 counties (D5)"
RAP = "RAP v3 tree cover (D1) on the NLCD 2021 grid (D6)"
WLFW = "WLFW county tables (D3)"
CENSUS = "NASS Census of Agriculture via Quick Stats (D7)"
NRCS = "NRCS Financial Assistance Program data (D9)"
FIXED = {
    "fips": ("5-digit county FIPS code (key)", "text", TIGER, "2023"),
    "county_name": ("County name", "text", TIGER, "2023"),
    "land_ac_tiger": ("Land area (TIGER ALAND)", "acres", TIGER, "2023"),
    "total_ac_5070": ("Total county area in EPSG:5070", "acres", TIGER, "2023"),
    "sdsu_region": ("SDSU land-market region (8 regions)", "text", "SDSU Extension P-00117-2026, Fig. 1 and App. Table 2 (D8)", "2026"),
    "west_river": ("West of the Missouri River (SDSU Northwest, Southwest, South Central)", "0/1", "derived from sdsu_region", ""),
    "gpgi": ("Eligible for the Great Plains Grassland Initiative", "0/1", "NRCS SD GPGI map, digitized (D11; decision log D-019)", "January 2024"),
    "gpgi_borderline": ("GPGI eligibility judged from a small map lobe", "0/1", "NRCS SD GPGI map, digitized (D11)", "January 2024"),
    "rangeland_ac": ("Area of the main analysis mask with valid RAP pixels (NLCD 2021 minus water, developed, cultivated)", "acres", RAP, "2021 mask"),
    "tree_chg_pp_1990_2012": ("Change in tree-covered share of the mask, 1990 to 2012 (pre-period encroachment regressor)", "percentage points", RAP, "1990-2012"),
    "tree_chg_pp_1990_2022": ("Change in tree-covered share of the mask, 1990 to 2022 (Part A outcome)", "percentage points", RAP, "1990-2022"),
    "tree_chg_ac_1990_2022": ("Change in tree-covered acres, 1990 to 2022", "acres", RAP, "1990-2022"),
    "wlfw_analysis_ac": ("WLFW analysis area", "acres", WLFW, "2022"),
    "wlfw_total_ac": ("WLFW total county area", "acres", WLFW, "2022"),
    "wlfw_biomass_tons_2022": ("WLFW herbaceous biomass", "tons", WLFW, "2022"),
    "wlfw_loss_tons_2022": ("WLFW herbaceous production lost to trees (yield gap)", "tons", WLFW, "2022"),
    "wlfw_cumloss_tons_1990_2022": ("WLFW cumulative production lost since 1990", "tons", WLFW, "1990-2022"),
    "wlfw_loss_pct_2022": ("WLFW production lost as a share of potential production", "percent", WLFW, "2022"),
    "rent_pasture_usd_per_ac_2025": ("Pasture cash rent", "nominal 2025 $ per acre (= real 2025 $)", "NASS county cash rent (D14); SDSU regional average where missing", "2025"),
    "rent_pasture_source": ("Source of rent_pasture_usd_per_ac_2025", "text", "", ""),
    "eqip314_n": ("EQIP practice 314 (Brush Management) obligations", "count", NRCS, "FY2014-FY2023"),
    "eqip314_usd_nominal": ("EQIP 314 dollars obligated", "nominal $", NRCS, "FY2014-FY2023"),
    "eqip338_n": ("EQIP practice 338 (Prescribed Burning) obligations", "count", NRCS, "FY2014-FY2023"),
    "eqip338_usd_nominal": ("EQIP 338 dollars obligated", "nominal $", NRCS, "FY2014-FY2023"),
    "eqip314_usd_2025": ("EQIP 314 dollars obligated", "real 2025 $ (BEA GDP deflator)", NRCS, "FY2014-FY2023"),
    "eqip338_usd_2025": ("EQIP 338 dollars obligated", "real 2025 $ (BEA GDP deflator)", NRCS, "FY2014-FY2023"),
    "eqip314_usd_2025_maxerr": ("Worst-case deflation error when some fiscal years are suppressed (D-041)", "real 2025 $", "derived", ""),
    "eqip338_usd_2025_maxerr": ("Worst-case deflation error when some fiscal years are suppressed (D-041)", "real 2025 $", "derived", ""),
    "eqip_314_338_n": ("EQIP 314 + 338 obligations (Part C outcome)", "count", NRCS, "FY2014-FY2023"),
    "eqip_314_338_usd_2025": ("EQIP 314 + 338 dollars obligated", "real 2025 $", NRCS, "FY2014-FY2023"),
    "eqip_314_338_usd_2025_maxerr": ("Worst-case deflation error, 314 + 338 (D-041)", "real 2025 $", "derived", ""),
    "eqip_314_338_usd_2025_source": ("How eqip_314_338_usd_2025 was built", "text", "", ""),
    "cattle_per_rangeland_ac_2022": ("Cattle head per acre of the analysis mask", "head per acre", "derived: Census cattle / rangeland_ac", "2022"),
    "log_rangeland_ac": ("Natural log of rangeland_ac", "log acres", "derived", ""),
}
PATTERNS = [  # (regex, label template, unit, source)
    (r"tree_ac_(\d{4})$", "Tree-covered acres on the main mask", "acres", RAP),
    (r"tree_share_pct_(\d{4})$", "Tree-covered share of the main mask", "percent", RAP),
    (r"tree_ac_(\d{4})_main_bps$", "Tree-covered acres, main mask minus LANDFIRE historically forested land (sensitivity)", "acres", RAP + "; LANDFIRE LF2016 BpS"),
    (r"tree_ac_(\d{4})_nlcd_52_71$", "Tree-covered acres on NLCD shrub/scrub + grassland only (originally planned mask, comparison)", "acres", RAP),
    (r"tree_ac_(\d{4})_all_land$", "Tree-covered acres on all county land", "acres", RAP),
    (r"wlfw_tree_ac_(\d{4})$", "WLFW tree-covered acres", "acres", WLFW),
    (r"rotgraze_ops_(\d{4})$", "Operations reporting rotational or management-intensive grazing", "operations", CENSUS),
    (r"cattle_ops_(\d{4})$", "Operations with cattle", "operations", CENSUS),
    (r"cattle_head_(\d{4})$", "Cattle and calves inventory", "head", CENSUS),
    (r"beef_cows_head_(\d{4})$", "Beef cow inventory", "head", CENSUS),
    (r"beef_cow_ops_(\d{4})$", "Operations with beef cows", "operations", CENSUS),
    (r"woodland_pastured_ac_(\d{4})$", "Woodland pastured", "acres", CENSUS),
    (r"perm_pasture_range_ac_(\d{4})$", "Permanent pasture and rangeland (other than cropland and woodland)", "acres", CENSUS),
    (r"pastureland_all_ac_(\d{4})$", "Pastureland, all types", "acres", CENSUS),
    (r"land_in_farms_ac_(\d{4})$", "Land in farms", "acres", CENSUS),
    (r"farm_ops_(\d{4})$", "Farm operations", "operations", CENSUS),
    (r"avg_farm_size_ac_(\d{4})$", "Average farm size", "acres", CENSUS),
    (r"producer_age_avg_yr_(\d{4})$", "Average producer age", "years", CENSUS),
    (r"rotgraze_share_cattle_ops_(\d{4})$", "Rotational/MIG grazing operations per cattle operation (Part D outcome; a ratio, see report)", "share", "derived: rotgraze_ops / cattle_ops"),
    (r"rotgraze_share_all_farms_(\d{4})$", "Rotational/MIG grazing operations per farm operation (appendix)", "share", "derived: rotgraze_ops / farm_ops"),
    (r"pasture_share_lif_(\d{4})$", "Pastureland share of land in farms", "share", "derived: pastureland_all_ac / land_in_farms_ac"),
]
FLAGS = {
    "ok": "value published and used as is",
    "D_withheld": "NASS withheld the value to avoid disclosing individual operations; kept as missing, never zero",
    "row_absent_in_source": "no row for this county in the NASS file; kept as missing",
    "sdsu_region_fallback": "no 2025 NASS county rent; SDSU 2025 regional average used",
    "suppressed_year": "NRCS suppressed one or more fiscal-year cells; the count or dollar total is missing or a lower bound as described in decision log D-022",
    "from_total_row_real_approx": "NRCS published the county total but suppressed some years; real dollars approximated (decision log D-041; error bound in _maxerr)",
}


def describe(c):
    if c in FIXED:
        return FIXED[c]
    for rx, lab, unit, src in PATTERNS:
        m = re.match(rx, c)
        if m:
            return lab, unit, src, m.group(1)
    return None


lines = ["# Codebook: `data/clean/county_panel.csv`", "",
         "One row per South Dakota county (66 rows), keyed on `fips`. Built by `src/02_clean/build_panel.py`. Missing values "
         "are never set to zero: wherever a value can be missing, a `<column>_flag` column says why. Source labels (D1, D3, "
         "...) refer to `data/raw/DATA_DICTIONARY.md`; decision-log entries (D-0xx) to `docs/decisions.md`.", "",
         "## Flag values", "", "| Flag | Meaning |", "|---|---|"]
lines += [f"| `{k}` | {v} |" for k, v in FLAGS.items()]
lines += ["", "Combined EQIP flags (`eqip_314_338_*_flag`) join the practice 314 flag and the practice 338 flag with `|`.", "",
          "## Columns", "", "| Column | Label | Unit | Source | Reference year | Flag column |", "|---|---|---|---|---|---|"]
missing = []
for c in p.columns:
    if c.endswith("_flag"):
        continue
    d = describe(c)
    if d is None:
        missing.append(c)
        continue
    lab, unit, src, yr = d
    fl = f"`{c}_flag`" if f"{c}_flag" in p.columns else ""
    lines.append(f"| `{c}` | {lab} | {unit} | {src} | {yr} | {fl} |")
assert not missing, missing
flagcols = [c for c in p.columns if c.endswith("_flag")]
assert all(c[:-5] in p.columns for c in flagcols), [c for c in flagcols if c[:-5] not in p.columns]
used = {v for c in flagcols for x in set(p[c]) for v in x.split("|")}
assert used <= set(FLAGS), used - set(FLAGS)
lines += ["", f"{len(p.columns) - len(flagcols)} data columns and {len(flagcols)} flag columns; every flag column belongs to the "
          "data column with the same name minus `_flag`.", ""]
(D / "data/clean/CODEBOOK.md").write_text("\n".join(lines), encoding="utf-8")
print("ok CODEBOOK", len(p.columns), "columns")
