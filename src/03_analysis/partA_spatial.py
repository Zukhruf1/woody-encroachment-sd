"""Part A: tree-cover change on SD rangeland by county; validation against WLFW; H-A1, H-A2, H-A3; Census triangulation (scorecard check V8).

Main measure (docs/hypotheses.md, definition (c)): change in tree-covered share of rangeland (percentage points of the
main-mask area), 1990→2022, per county (n = 66). α = 0.05.
Outputs (results/tables/): partA_validation_state.csv, partA_validation_county.csv, partA_county_change.csv,
partA_tests.csv, partA_lisa.csv, partA_triangulation.csv, and hypothesis rows in hyp_partA.csv."""
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from esda.moran import Moran, Moran_Local
from libpysal.weights import Queen
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, SEED, TABLES  # noqa: E402

AC_PER_PX = 900 / 4046.8564224
WLFW_2022, WLFW_CHG = None, None  # read from the WLFW state table, never typed in


def validation(panel):
    """Compare tree acres from this study with the Working Lands for Wildlife (WLFW) benchmark, for every mask.
    State table: 2022 level and 1990→2022 change, each as a % difference from WLFW and flagged against ±10%.
    County table: Pearson and Spearman correlations with WLFW (level and change) and the median absolute % error.
    Tree acres = Σ over cover values v of (v/100) × pixels × 900 m² ÷ 4,046.86 m² per acre. The WLFW figures are
    read from its tables; none is typed in."""
    h = pd.read_csv(CLEAN / "rap_tree_hist.csv", dtype={"fips": str})
    h["tree_ac"] = h.tree_cover_pct / 100 * h.n_pixels * AC_PER_PX
    h["ac"] = h.n_pixels * AC_PER_PX
    s = h.groupby(["mask", "year"]).agg(tree_ac=("tree_ac", "sum"), area_ac=("ac", "sum")).reset_index()
    w = pd.read_csv(CLEAN / "wlfw_state.csv").set_index("year")
    t22, t90 = w.loc[2022, "treeArea"], w.loc[1990, "treeArea"]
    rows = []
    for mk, g in s.groupby("mask"):
        g = g.set_index("year")
        lvl, chg = g.loc[2022, "tree_ac"], g.loc[2022, "tree_ac"] - g.loc[1990, "tree_ac"]
        rows.append(dict(mask=mk, area_ac=g.loc[2022, "area_ac"], tree_ac_1990=g.loc[1990, "tree_ac"], tree_ac_2022=lvl,
                         tree_chg_ac_1990_2022=chg, wlfw_tree_ac_2022=t22, wlfw_chg_ac_1990_2022=t22 - t90,
                         wlfw_analysis_ac=w.loc[2022, "analysisArea"],
                         level_pct_diff=100 * (lvl / t22 - 1), change_pct_diff=100 * (chg / (t22 - t90) - 1),
                         level_within_10pct=abs(lvl / t22 - 1) <= 0.10, change_within_10pct=abs(chg / (t22 - t90) - 1) <= 0.10,
                         tree_ac_2025=g.loc[2025, "tree_ac"] if 2025 in g.index else np.nan))
    v = pd.DataFrame(rows)
    # county agreement
    cty = h.groupby(["mask", "year", "fips"]).tree_ac.sum().unstack("year")
    crow = []
    for mk in v["mask"]:
        o = cty.loc[mk].reindex(panel.fips.values)
        lv, ch = o[2022].values, (o[2022] - o[1990]).values
        wl = panel.wlfw_tree_ac_2022.values
        wc = (panel.wlfw_tree_ac_2022 - panel.wlfw_tree_ac_1990).values
        crow.append(dict(mask=mk, n=len(lv), pearson_level=stats.pearsonr(lv, wl)[0], spearman_level=stats.spearmanr(lv, wl)[0],
                         pearson_change=stats.pearsonr(ch, wc)[0], spearman_change=stats.spearmanr(ch, wc)[0],
                         median_abs_pct_err_level=float(np.median(np.abs(lv / wl - 1)) * 100)))
    c = pd.DataFrame(crow)
    v.to_csv(TABLES / "partA_validation_state.csv", index=False)
    c.to_csv(TABLES / "partA_validation_county.csv", index=False)
    return v, c


BLACK_HILLS = {"46103": "Pennington", "46081": "Lawrence", "46033": "Custer"}


def sensitivity(gdf):
    """Review finding 1: the main mask keeps NLCD forest (Black Hills pine). Re-test H-A1–A3 (a) with NLCD 41–43 removed
    and (b) on the main mask without the three Black Hills counties. Written to partA_sensitivity.csv."""
    h = pd.read_csv(CLEAN / "rap_tree_hist.csv", dtype={"fips": str})
    h = h[h["mask"] == "main_noforest"]
    h["tree_ac"] = h.tree_cover_pct / 100 * h.n_pixels * AC_PER_PX
    h["ac"] = h.n_pixels * AC_PER_PX
    g = h.groupby(["year", "fips"]).agg(t=("tree_ac", "sum"), a=("ac", "sum")).reset_index()
    sh = g.pivot(index="fips", columns="year", values="t") / g.pivot(index="fips", columns="year", values="a") * 100
    nf = (sh[2022] - sh[1990]).reindex(gdf.fips).values
    tot = g.groupby("year").t.sum()
    variants = [("NLCD forest (41–43) removed from mask", gdf, nf, tot[1990], tot[2022]),
                ("main mask, Black Hills counties excluded", gdf[~gdf.fips.isin(BLACK_HILLS)].reset_index(drop=True),
                 gdf.loc[~gdf.fips.isin(BLACK_HILLS), "tree_chg_pp_1990_2022"].values,
                 gdf.loc[~gdf.fips.isin(BLACK_HILLS), "tree_ac_1990"].sum(), gdf.loc[~gdf.fips.isin(BLACK_HILLS), "tree_ac_2022"].sum())]
    rows = []
    for name, d, x, t90, t22 in variants:
        w = stats.wilcoxon(x, alternative="greater")
        lo, hi = bootstrap_mean_ci(x)
        wq = Queen.from_dataframe(d, use_index=False)
        wq.transform = "r"
        np.random.seed(SEED)
        mi = Moran(x, wq, permutations=999)
        wr = d.west_river.values == 1
        mw = stats.mannwhitneyu(x[wr], x[~wr], alternative="two-sided")
        rows.append(dict(variant=name, n=len(x), tree_ac_1990=t90, tree_ac_2022=t22, n_increase=int((x > 0).sum()),
                         mean_change_pp=float(np.mean(x)), ci_low=lo, ci_high=hi, wilcoxon_p=w.pvalue,
                         moran_I=mi.I, moran_p=mi.p_sim, mannwhitney_p=mw.pvalue))
    pd.DataFrame(rows).to_csv(TABLES / "partA_sensitivity.csv", index=False)
    return pd.DataFrame(rows)


def bootstrap_mean_ci(x, n=10000, seed=SEED):
    """Percentile bootstrap 95% CI for the mean of x: counties resampled with replacement n times."""
    rng = np.random.default_rng(seed)
    means = rng.choice(x, size=(n, len(x)), replace=True).mean(axis=1)
    return np.percentile(means, [2.5, 97.5])


def main():
    panel = pd.read_csv(CLEAN / "county_panel.csv", dtype={"fips": str})
    gdf = gpd.read_file(CLEAN / "sd_counties.gpkg").merge(panel, on=["fips", "county_name"], validate="1:1")
    assert len(gdf) == 66
    v, c = validation(panel)
    x = gdf.tree_chg_pp_1990_2022.values
    tests = []
    # H-A1: one-sided Wilcoxon signed-rank, H1 median > 0
    w = stats.wilcoxon(x, alternative="greater")
    lo, hi = bootstrap_mean_ci(x)
    n_pos = int((x > 0).sum())
    r_rb = (stats.rankdata(np.abs(x))[x > 0].sum() - stats.rankdata(np.abs(x))[x < 0].sum()) / stats.rankdata(np.abs(x)).sum()
    tests.append(dict(hypothesis="H-A1", test="one-sided Wilcoxon signed-rank (H1: median > 0)", n=len(x), statistic=w.statistic,
                      statistic_name="W+", p_value=w.pvalue, effect=np.mean(x), effect_name="mean change (pp)", ci_low=lo, ci_high=hi,
                      ci_method="bootstrap percentile, 10,000 resamples, seed 20261126", median=np.median(x),
                      extra=f"counties with increase {n_pos}/66; matched-pairs rank-biserial {r_rb:.3f}"))
    # H-A2: global Moran's I, queen contiguity, 999 permutations; LISA
    # Weights: counties sharing a border or a corner are neighbours; rows standardised to sum to 1.
    # I = (n / Σ_ij w_ij) · Σ_ij w_ij z_i z_j / Σ_i z_i², z = deviation from the mean. The p-value is the share of 999
    # random reassignments of the values to counties with I at least as large (pseudo p, one-sided).
    # Local Moran (LISA) gives each county its own I_i; a county is labelled High-High, Low-Low, High-Low or Low-High
    # only if its permutation p < 0.05. These are exploratory spatial statistics, not a spatial regression.
    wq = Queen.from_dataframe(gdf, use_index=False)
    wq.transform = "r"
    np.random.seed(SEED)
    mi = Moran(x, wq, permutations=999)
    tests.append(dict(hypothesis="H-A2", test="global Moran's I, queen contiguity (row-standardized), 999 permutations (one-sided, I > 0)",
                      n=len(x), statistic=mi.I, statistic_name="Moran's I", p_value=mi.p_sim, effect=mi.I, effect_name="Moran's I",
                      ci_low=np.nan, ci_high=np.nan, ci_method="permutation reference distribution",
                      median=np.nan, extra=f"E[I] = {mi.EI:.4f}; z_sim = {mi.z_sim:.3f}; islands = {len(wq.islands)}"))
    np.random.seed(SEED)
    lisa = Moran_Local(x, wq, permutations=999, seed=SEED)
    quad = {1: "High-High", 2: "Low-High", 3: "Low-Low", 4: "High-Low"}
    lab = np.where(lisa.p_sim < 0.05, [quad[q] for q in lisa.q], "Not significant")
    pd.DataFrame({"fips": gdf.fips, "county_name": gdf.county_name, "tree_chg_pp_1990_2022": x, "local_I": lisa.Is,
                  "p_sim": lisa.p_sim, "quadrant": [quad[q] for q in lisa.q], "lisa_cluster": lab}).to_csv(TABLES / "partA_lisa.csv", index=False)
    # H-A3: two-sided Mann–Whitney U, East vs West River
    west, east = x[gdf.west_river.values == 1], x[gdf.west_river.values == 0]
    mw = stats.mannwhitneyu(west, east, alternative="two-sided")
    rb = 1 - 2 * mw.statistic / (len(west) * len(east))
    rng = np.random.default_rng(SEED)
    diffs = [np.median(rng.choice(west, len(west))) - np.median(rng.choice(east, len(east))) for _ in range(10000)]
    tests.append(dict(hypothesis="H-A3", test="two-sided Mann–Whitney U (West vs East River)", n=len(x), statistic=mw.statistic,
                      statistic_name="U (West)", p_value=mw.pvalue, effect=np.median(west) - np.median(east),
                      effect_name="difference in medians, West − East (pp)", ci_low=np.percentile(diffs, 2.5),
                      ci_high=np.percentile(diffs, 97.5), ci_method="bootstrap percentile, 10,000 resamples",
                      median=np.nan, extra=f"n West {len(west)}, n East {len(east)}; median West {np.median(west):.4f}, East {np.median(east):.4f}; "
                                          f"rank-biserial {rb:.3f}"))
    T = pd.DataFrame(tests)
    T.to_csv(TABLES / "partA_tests.csv", index=False)
    hyp = []
    for r in tests:
        reject = r["p_value"] < 0.05
        hyp.append(dict(hypothesis=r["hypothesis"], test=r["test"], n=r["n"], statistic=f"{r['statistic_name']} = {r['statistic']:.4f}",
                        p_value=r["p_value"], effect=f"{r['effect_name']} = {r['effect']:.4f}",
                        ci_95=("" if np.isnan(r["ci_low"]) else f"[{r['ci_low']:.4f}, {r['ci_high']:.4f}]"),
                        decision="Reject H0" if reject else "Fail to reject H0 (not evidence of no effect)", reason=""))
    pd.DataFrame(hyp).to_csv(TABLES / "hyp_partA.csv", index=False)
    # county change table for maps and report
    gdf[["fips", "county_name", "west_river", "rangeland_ac", "tree_ac_1990", "tree_ac_2012", "tree_ac_2022", "tree_ac_2025",
         "tree_share_pct_1990", "tree_share_pct_2022", "tree_chg_pp_1990_2012", "tree_chg_pp_1990_2022", "tree_chg_ac_1990_2022",
         "wlfw_loss_pct_2022", "wlfw_loss_tons_2022"]].to_csv(TABLES / "partA_county_change.csv", index=False)
    # Census triangulation (exploratory, check V8): Spearman RAP tree acres vs Census woodland pastured acres
    m10 = []
    for y in (2017, 2022):
        d = gdf[[f"tree_ac_{y}", f"woodland_pastured_ac_{y}"]].dropna()
        rho = stats.spearmanr(d.iloc[:, 0], d.iloc[:, 1])
        m10.append(dict(year=y, n=len(d), n_suppressed_or_absent=66 - len(d), spearman_rho=rho.statistic, p_value=rho.pvalue))
    pd.DataFrame(m10).to_csv(TABLES / "partA_triangulation.csv", index=False)
    S = sensitivity(gdf)
    print(S.round(4).to_string(index=False))
    print(v[["mask", "tree_ac_2022", "level_pct_diff", "change_pct_diff"]].to_string(index=False))
    print(T[["hypothesis", "statistic", "p_value", "effect", "ci_low", "ci_high"]].to_string(index=False))
    print(pd.DataFrame(m10).to_string(index=False))
    print("OK partA_spatial")


if __name__ == "__main__":
    main()
