"""Part C (Python implementation): PPML of EQIP 314+338 practice obligations on pre-period encroachment.
Association, not a causal effect (n is small; NRCS targeting is endogenous). decision log D-022, D-037 … D-039.

Question (H-C1, H-C2): did EQIP brush-management (314) and prescribed-burning (338) obligations in FY2014–FY2023 go
to the counties where tree cover had risen earlier (1990–2012)?

Model, one observation per county i (cross-section, not a panel):
    E[y_i | x_i] = A_i · exp(b0 + b1·enc_i + b2·tree1990_i + b3·log A_i + b4·cattle_i + b5·west_i + b6·gpgi_i)
    y_i     = number of EQIP 314+338 practice obligations, FY2014–FY2023 (NRCS Financial Assistance data)
    A_i     = rangeland acres (analysis-mask area), entered as the exposure: offset log(A_i), coefficient fixed at 1
    enc_i   = change in the tree-covered share of rangeland, 1990→2012, in percentage points (the regressor of interest;
              the pre-period is used because control removes trees, so same-period change is partly an outcome)
    tree1990_i = tree-covered share in 1990 (%); cattle_i = cattle head per rangeland acre, Census 2017;
    west_i  = 1 west of the Missouri River; gpgi_i = 1 if the county holds Great Plains Grassland Initiative area.
Estimator: Poisson pseudo-maximum likelihood (a Poisson GLM with log link). It needs only the conditional mean to be
right, not Poisson-distributed counts, and it keeps the 36 counties with zero obligations.
Inference: heteroskedasticity-robust (HC0) sandwich standard errors; exp(b) is an incidence rate ratio (IRR).
Because n = 50, three further checks are reported: an HC3 sandwich implemented directly (class _HC3), a permutation test
(1,000 shuffles of enc_i), and leave-out refits without the two largest-obligation counties.
Sample: the 50 counties with a published 314+338 total; 16 counties with suppressed totals are listed, not set to 0.

Outputs: results/tables/partC_model_data.csv (estimation sample, also read by the R implementation),
partC_main_python.csv, partC_appendix.csv, partC_placebo.csv, partC_dropped.csv, hyp_partC.csv."""
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import statsmodels.api as sm
from esda.moran import Moran
from libpysal.weights import Queen
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, SEED, TABLES  # noqa: E402

X_MAIN = ["tree_chg_pp_1990_2012", "tree_share_pct_1990", "log_rangeland_ac", "cattle_per_rangeland_ac_2017", "west_river", "gpgi"]
ENC = "tree_chg_pp_1990_2012"


def load():
    """County panel plus the two variables built here: cattle per rangeland acre (2017) and the log exposure."""
    p = pd.read_csv(CLEAN / "county_panel.csv", dtype={"fips": str})
    p["cattle_per_rangeland_ac_2017"] = p.cattle_head_2017 / p.rangeland_ac
    p["log_offset"] = np.log(p.rangeland_ac)
    return p


def ppml(d, y, xs, offset=True):
    """Poisson pseudo-maximum likelihood of outcome y on regressors xs with exposure log(rangeland acres).
    Returns the statsmodels GLM fit with HC0 robust covariance: V = B (Σ x_i x_i' e_i²) B, B = (X'WX)⁻¹, W = diag(μ)."""
    X = sm.add_constant(d[xs])
    m = sm.GLM(d[y], X, family=sm.families.Poisson(), offset=d.log_offset if offset else None)
    return m.fit(cov_type="HC0")


class _HC3:
    """PPML with an explicitly computed HC3 sandwich: V = B (Σ x_i x_i' e_i² / (1 − h_i)²) B, B = (X'WX)⁻¹, W = diag(μ),
    h_i = μ_i x_i' B x_i (statsmodels' GLM returns the HC0 covariance when asked for HC3, so it is computed here)."""

    def __init__(self, d, y, xs):
        X = sm.add_constant(d[xs])
        fit = sm.GLM(d[y], X, family=sm.families.Poisson(), offset=d.log_offset).fit()
        Xv, mu, e = X.values, fit.mu, (d[y].values - fit.mu)
        B = np.linalg.inv(Xv.T @ (Xv * mu[:, None]))
        h = mu * np.einsum("ij,jk,ik->i", Xv, B, Xv)
        meat = (Xv * (e / (1 - h))[:, None]).T @ (Xv * (e / (1 - h))[:, None])
        V = B @ meat @ B
        se = np.sqrt(np.diag(V))
        self.params = fit.params
        self.bse = pd.Series(se, index=fit.params.index)
        self.tvalues = self.params / self.bse
        self.pvalues = pd.Series(2 * stats.norm.sf(np.abs(self.tvalues)), index=fit.params.index)
        self._ci = pd.DataFrame({0: self.params - 1.959964 * self.bse, 1: self.params + 1.959964 * self.bse})

    def conf_int(self):
        return self._ci


def ppml_cov(d, y, xs, cov):
    """Main PPML with the small-sample HC3 covariance (the only alternative covariance implemented)."""
    assert cov == "HC3"
    return _HC3(d, y, xs)


def coef_table(res, model, n):
    """One row per term: coefficient b (log points), robust SE, z, p, 95% CI, and the IRR = exp(b) with its CI
    (the CI end-points are exponentiated, so the IRR interval is not symmetric)."""
    ci = res.conf_int()
    return pd.DataFrame({"model": model, "term": res.params.index, "coef": res.params.values, "se": res.bse.values,
                         "z": res.tvalues.values, "p": res.pvalues.values, "ci_low": ci[0].values, "ci_high": ci[1].values,
                         "irr": np.exp(res.params.values), "irr_ci_low": np.exp(ci[0].values), "irr_ci_high": np.exp(ci[1].values),
                         "n": n})


def main():
    p = load()
    # complete cases: counties whose 314+338 total is suppressed by NRCS have NA (never 0) and are listed in
    # partC_dropped.csv; the lower-bound imputation further down is a sensitivity check only
    cc = p.dropna(subset=["eqip_314_338_n"] + X_MAIN).copy()
    dropped = p[~p.fips.isin(cc.fips)][["fips", "county_name", "eqip_314_338_n_flag"]]
    dropped.to_csv(TABLES / "partC_dropped.csv", index=False)
    cc[["fips", "county_name", "eqip_314_338_n", "eqip_314_338_usd_2025", "log_offset"] + X_MAIN].to_csv(TABLES / "partC_model_data.csv", index=False)
    n = len(cc)
    main_res = ppml(cc, "eqip_314_338_n", X_MAIN)
    T = coef_table(main_res, "PPML main (count, HC0)", n)
    T.to_csv(TABLES / "partC_main_python.csv", index=False)
    rows = []
    b = T.set_index("term").loc[ENC]
    rows.append(dict(hypothesis="H-C1", variant="main model (with GPGI)", test="two-sided z-test, PPML robust (HC0) SE", n=n,
                     statistic=f"z = {b.z:.3f}", p_value=b.p, effect=f"IRR = {b.irr:.4f} per pp of pre-period change",
                     ci_95=f"IRR [{b.irr_ci_low:.4f}, {b.irr_ci_high:.4f}]",
                     decision="Reject H0" if b.p < 0.05 else "Fail to reject H0 (not evidence of no association)", reason=""))
    # H-C2: one-sided test on the GPGI dummy, run only if GPGI and encroachment are not close to collinear
    # (rule stated with the hypothesis: |corr| ≤ 0.7). The GPGI map is from 2024, after the outcome window, so the coefficient
    # describes where the initiative was drawn, not an effect of the initiative (decision log D-044).
    r_gp = float(np.corrcoef(cc.gpgi, cc[ENC])[0, 1])
    g = T.set_index("term").loc["gpgi"]
    p1 = stats.norm.sf(g.z)
    if abs(r_gp) > 0.7:
        rows.append(dict(hypothesis="H-C2", variant="", test="one-sided z-test (H1: more)", n=n, statistic="", p_value=np.nan,
                         effect="", ci_95="", decision="Not identifiable",
                         reason=f"|corr(GPGI, pre-period encroachment)| = {abs(r_gp):.3f} > 0.7"))
    else:
        rows.append(dict(hypothesis="H-C2", variant=f"corr(GPGI, encroachment) = {r_gp:.3f}", test="one-sided z-test on GPGI coefficient (H1: more)",
                         n=n, statistic=f"z = {g.z:.3f}", p_value=p1, effect=f"IRR = {g.irr:.4f}",
                         ci_95=f"IRR [{g.irr_ci_low:.4f}, {g.irr_ci_high:.4f}] (two-sided)",
                         decision="Reject H0" if p1 < 0.05 else "Fail to reject H0 (not evidence of no difference)", reason=""))
    # ---------------- appendix: alternative specifications of the same association. Each changes one thing:
    # the regressor set (no GPGI), the outcome (real dollars), the estimator (OLS on log(1+y); negative binomial),
    # the covariance (HC3), or the sample (Cook's distance; leave-out counties; suppressed counts at their lower bound)
    app = []
    xs_nog = [x for x in X_MAIN if x != "gpgi"]
    r = ppml(cc, "eqip_314_338_n", xs_nog)
    app.append(coef_table(r, "PPML without GPGI (count)", n))
    b2 = app[-1].set_index("term").loc[ENC]
    rows.append(dict(hypothesis="H-C1", variant="robustness: model without GPGI", test="two-sided z-test, PPML HC0", n=n,
                     statistic=f"z = {b2.z:.3f}", p_value=b2.p, effect=f"IRR = {b2.irr:.4f}", ci_95=f"[{b2.irr_ci_low:.4f}, {b2.irr_ci_high:.4f}]",
                     decision="Reject H0" if b2.p < 0.05 else "Fail to reject H0 (not evidence of no association)", reason="appendix"))
    cu = cc.dropna(subset=["eqip_314_338_usd_2025"])
    app.append(coef_table(ppml(cu, "eqip_314_338_usd_2025", X_MAIN), "PPML obligations (real 2025 $)", len(cu)))
    ols = sm.OLS(np.log1p(cc.eqip_314_338_n), sm.add_constant(cc[X_MAIN])).fit(cov_type="HC3")
    ci = ols.conf_int()
    app.append(pd.DataFrame({"model": "OLS log(1+count), HC3", "term": ols.params.index, "coef": ols.params.values, "se": ols.bse.values,
                             "z": ols.tvalues.values, "p": ols.pvalues.values, "ci_low": ci[0].values, "ci_high": ci[1].values,
                             "irr": np.nan, "irr_ci_low": np.nan, "irr_ci_high": np.nan, "n": n}))
    nb = sm.NegativeBinomial(cc.eqip_314_338_n, sm.add_constant(cc[X_MAIN]), offset=cc.log_offset).fit(disp=0, maxiter=500, cov_type="HC0")
    nbp = nb.params.drop("alpha")
    ci = nb.conf_int().drop("alpha")
    app.append(pd.DataFrame({"model": "Negative binomial (NB2), HC0", "term": nbp.index, "coef": nbp.values, "se": nb.bse.drop("alpha").values,
                             "z": nb.tvalues.drop("alpha").values, "p": nb.pvalues.drop("alpha").values, "ci_low": ci[0].values,
                             "ci_high": ci[1].values, "irr": np.exp(nbp.values), "irr_ci_low": np.exp(ci[0].values),
                             "irr_ci_high": np.exp(ci[1].values), "n": n}))
    # influence: Cook's distance from the GLM; dropping every county above 4/n removes 20 of 50 counties and most
    # of the non-zero outcomes, so that refit is reported as degenerate rather than as a robustness result (D-043)
    infl = main_res.get_influence()
    cooks = infl.cooks_distance[0]
    keep = cooks <= 4 / n
    r = ppml(cc[keep], "eqip_314_338_n", X_MAIN)
    app.append(coef_table(r, f"PPML dropping Cook's D > 4/n ({int((~keep).sum())} counties)", int(keep.sum())))
    pd.DataFrame({"fips": cc.fips, "county_name": cc.county_name, "cooks_d": cooks, "dropped": ~keep}).to_csv(
        TABLES / "partC_cooks.csv", index=False)
    # small-sample robust SEs (HC3) for the main PPML (review finding 8)
    app.append(coef_table(ppml_cov(cc, "eqip_314_338_n", X_MAIN, "HC3"), "PPML main, HC3 robust SE", n))
    # leave-out influence checks (review finding 3): the two largest-obligation counties and the Black Hills counties
    for label, drop in (("drop Gregory", {"46053"}), ("drop Charles Mix", {"46023"}), ("drop Gregory and Charles Mix", {"46053", "46023"}),
                        ("drop Black Hills (Pennington, Lawrence, Custer)", {"46103", "46081", "46033"})):
        d = cc[~cc.fips.isin(drop)]
        app.append(coef_table(ppml(d, "eqip_314_338_n", X_MAIN), f"PPML {label}", len(d)))
    y = cc.eqip_314_338_n
    top2 = y.nlargest(2)
    pd.DataFrame([dict(n=n, n_nonzero=int((y > 0).sum()), n_zero=int((y == 0).sum()), total_obligations=float(y.sum()),
                       top2_counties=" and ".join(sorted(cc.loc[top2.index, "county_name"])), top2_obligations=float(top2.sum()),
                       top2_share=float(top2.sum() / y.sum()))]).to_csv(TABLES / "partC_sample_summary.csv", index=False)
    # lower-bound imputation sensitivity for suppressed counties (appendix only)
    L = pd.read_csv(CLEAN / "nrcs_fa_county_fy.csv", dtype={"fips": str})
    lb = L.assign(n_lb=np.where(L.flag == "suppressed", 1.0, L["count"])).groupby("fips").n_lb.sum()
    pl = p.dropna(subset=X_MAIN).copy()
    pl["eqip_n_lowerbound"] = np.where(pl.eqip_314_338_n.isna(), pl.fips.map(lb), pl.eqip_314_338_n)
    app.append(coef_table(ppml(pl, "eqip_n_lowerbound", X_MAIN), "PPML, suppressed counts at lower bound (imputation sensitivity)", len(pl)))
    A = pd.concat(app, ignore_index=True)
    A.to_csv(TABLES / "partC_appendix.csv", index=False)
    # residual Moran's I (main model, complete-case counties): a diagnostic for spatial correlation left in the
    # Pearson residuals, with queen-contiguity weights rebuilt on the 50-county sample. It is a test on residuals,
    # not a spatial regression.
    gdf = gpd.read_file(CLEAN / "sd_counties.gpkg")
    gdf = gdf[gdf.fips.isin(cc.fips)].set_index("fips").loc[cc.fips].reset_index()
    wq = Queen.from_dataframe(gdf, use_index=False)
    wq.transform = "r"
    np.random.seed(SEED)
    mres = Moran(main_res.resid_pearson.values, wq, permutations=999)
    pd.DataFrame([dict(model="PPML main", residual="Pearson", moran_I=mres.I, p_perm=mres.p_sim, n=n, islands=len(wq.islands))]).to_csv(
        TABLES / "partC_resid_moran.csv", index=False)
    # ---------------- placebo / permutation inference (check V4)
    # Shuffle the encroachment regressor across counties (other columns stay in place), refit the PPML, and keep b1.
    # Under H0 the 1,000 shuffled coefficients form the reference distribution. The two-sided p-value is
    # (b + 1) / (B + 1), where b is the number of shuffles with |b1_shuffled| ≥ |b1_observed| and B = 1,000: the
    # observed assignment counts as one of the permutations, so the p-value can never be 0 (Phipson & Smyth, 2010),
    # the same convention esda uses for Moran's I. It does not rely on the large-sample normal approximation.
    rng = np.random.default_rng(SEED)
    breal = main_res.params[ENC]
    perm = []
    for _ in range(1000):
        d = cc.copy()
        d[ENC] = rng.permutation(d[ENC].values)
        perm.append(ppml(d, "eqip_314_338_n", X_MAIN).params[ENC])
    perm = np.array(perm)
    pd.DataFrame({"shuffle": np.arange(1, len(perm) + 1), "beta_perm": perm}).to_csv(
        TABLES / "partC_permutation_draws.csv", index=False)
    p_perm = float(((np.abs(perm) >= abs(breal)).sum() + 1) / (len(perm) + 1))
    pd.DataFrame([dict(beta_real=breal, n_perm=1000, p_perm_two_sided=p_perm, perm_mean=perm.mean(), perm_sd=perm.std(ddof=1))]).to_csv(
        TABLES / "partC_placebo.csv", index=False)
    rows[0]["statistic"] = f"z = {rows[0]['statistic'].split('= ')[1]}; permutation p = {p_perm:.3f} (more conservative, n = {n})"
    rows[0]["reason"] = f"permutation p (1,000 shuffles) = {p_perm:.3f}; association only (targeting endogeneity, n = {n})"
    H = pd.DataFrame(rows)
    H.to_csv(TABLES / "hyp_partC.csv", index=False)
    print(T[["term", "coef", "se", "p", "irr"]].round(4).to_string(index=False))
    print(H[["hypothesis", "variant", "statistic", "p_value", "decision"]].to_string(index=False))
    print(f"N={n}; dropped {len(dropped)}; corr(GPGI,enc)={r_gp:.3f}; resid Moran I={mres.I:.3f} p={mres.p_sim:.3f}; placebo p={p_perm:.3f}")
    print("OK partC_ppml.py")


if __name__ == "__main__":
    main()
