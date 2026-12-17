"""Part D: adoption of rotational / management-intensive grazing (Census of Agriculture 2017, 2022), county level.
County aggregates say nothing about individual farmers' decisions (ecological fallacy). decision log D-040.
H-D1: fractional logit (GLM binomial, logit link, HC0) of the 2022 share of cattle operations using rotational/MIG
grazing on pre-period encroachment + controls; AME by the delta method.
H-D2: OLS of the 2017→2022 change in that share on pre-period encroachment + 2017 controls, HC3.
Appendix: denominator = all farms; log cattle inventory instead of log beef cows.
Also checks: shares in [0,1]; county sums of rotational ops = state total (suppressed counties listed).

Model H-D1, one observation per county i (Papke–Wooldridge fractional response):
    E[s_i | x_i] = Λ(x_i'b),  Λ(z) = 1 / (1 + e^(−z))
    s_i = operations reporting rotational or management-intensive grazing ÷ operations with cattle, Census 2022
    x_i = pre-period encroachment (tree-cover change 1990→2012, pp), log beef cows, pastureland share of land in farms,
          average farm size (acres), average producer age (years), West River
Estimated by quasi-maximum likelihood with the Bernoulli log-likelihood (GLM, binomial family, logit link), which is
consistent for the conditional mean of a share in [0, 1]; standard errors are HC0 robust.
Reported effect: the average marginal effect of encroachment, AME = (1/n) Σ_i b_enc · Λ'(x_i'b), in share points per
percentage point, with a delta-method standard error. The logit coefficient itself is not a marginal effect.
Outputs: results/tables/partD_models.csv, partD_ame.csv, partD_fit_curve.csv, partD_checks.csv, partD_dropped.csv,
partD_shares.csv, hyp_partD.csv."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, TABLES  # noqa: E402

ENC = "tree_chg_pp_1990_2012"


def controls(y, cattle="beef"):
    """Control variables measured in Census year y; cattle="cattle" swaps log beef cows for log cattle inventory,
    which NASS withholds in no county (appendix check on the sample lost to withheld beef-cow counts)."""
    first = f"log_beef_cows_{y}" if cattle == "beef" else f"log_cattle_head_{y}"
    return [first, f"pasture_share_lif_{y}", f"avg_farm_size_ac_{y}", f"producer_age_avg_yr_{y}", "west_river"]


def frac_logit(d, y, xs):
    """Fractional logit of share y on encroachment + controls xs. Returns (fit, AME of encroachment, its SE).
    With p_i = Λ(x_i'b) and Λ' = p(1 − p):
        AME   = mean_i [ b_j · p_i (1 − p_i) ]
        ∂AME/∂b = mean_i [ p_i (1 − p_i) · ( e_j + b_j (1 − 2 p_i) x_i ) ]      (e_j = unit vector for encroachment)
        SE(AME) = sqrt( g' V g ),  g = ∂AME/∂b,  V = HC0 covariance of b        (delta method)"""
    X = sm.add_constant(d[[ENC] + xs])
    res = sm.GLM(d[y], X, family=sm.families.Binomial()).fit(cov_type="HC0")
    b, V = res.params.values, res.cov_params().values
    Xv = X.values
    pr = 1 / (1 + np.exp(-Xv @ b))
    j = list(X.columns).index(ENC)
    ame = float(np.mean(b[j] * pr * (1 - pr)))
    grad = np.mean((pr * (1 - pr))[:, None] * (np.eye(len(b))[j][None, :] + b[j] * (1 - 2 * pr)[:, None] * Xv), axis=0)
    se = float(np.sqrt(grad @ V @ grad))
    return res, ame, se


def fit_curve(res, d, xs, n=101):
    """Predicted share over the observed range of pre-period encroachment, other regressors at their sample means,
    with a delta-method 95% CI from the same HC0 covariance (for the Part D figure)."""
    grid = np.linspace(d[ENC].min(), d[ENC].max(), n)
    X = np.column_stack([np.ones(n), grid] + [np.full(n, d[x].mean()) for x in xs])
    b, V = res.params.values, res.cov_params().values
    eta = X @ b
    se = np.sqrt(np.einsum("ij,jk,ik->i", X, V, X))
    lo, hi = eta - 1.96 * se, eta + 1.96 * se
    inv = lambda z: 1 / (1 + np.exp(-z))  # noqa: E731
    return pd.DataFrame({ENC: grid, "fit": inv(eta), "ci_low": inv(lo), "ci_high": inv(hi)})


def tidy(res, model, extra=None):
    """Coefficient table (coefficients on the index scale: logit for H-D1, share points for the H-D2 OLS)."""
    ci = res.conf_int()
    t = pd.DataFrame({"model": model, "term": res.params.index, "coef": res.params.values, "se": res.bse.values,
                      "p": res.pvalues.values, "ci_low": ci[0].values, "ci_high": ci[1].values, "n": int(res.nobs)})
    return t


def main():
    p = pd.read_csv(CLEAN / "county_panel.csv", dtype={"fips": str})
    for y in (2017, 2022):
        p[f"log_beef_cows_{y}"] = np.log(p[f"beef_cows_head_{y}"])
        p[f"log_cattle_head_{y}"] = np.log(p[f"cattle_head_{y}"])
    p["rotgraze_share_change"] = p.rotgraze_share_cattle_ops_2022 - p.rotgraze_share_cattle_ops_2017
    chk = []
    for y in (2017, 2022):
        s = p[f"rotgraze_share_cattle_ops_{y}"].dropna()
        chk.append(dict(check=f"share of cattle ops in [0,1], {y}", n=len(s), min=s.min(), max=s.max(), status="PASS" if s.between(0, 1).all() else "FAIL"))
    st = pd.read_csv(CLEAN / "nass_census_state.csv")
    for y in (2017, 2022):
        cs = p[f"rotgraze_ops_{y}"].sum()
        tot = float(st[st.year == y].rotgraze_ops.iloc[0])
        supp = p.loc[p[f"rotgraze_ops_{y}_flag"] != "ok", "county_name"].tolist()
        chk.append(dict(check=f"county sum of rotational/MIG ops = state total minus suppressed, {y}", n=66, min=cs, max=tot,
                        status="PASS" if (abs(cs - tot) < 0.5 if not supp else cs <= tot) else "FAIL",
                        suppressed=";".join(supp) if supp else "none"))
    pd.DataFrame(chk).to_csv(TABLES / "partD_checks.csv", index=False)
    rows, tabs, hyp = [], [], []
    # H-D1 main
    xs = controls(2022)
    d1 = p.dropna(subset=["rotgraze_share_cattle_ops_2022", ENC] + xs)
    res, ame, se = frac_logit(d1, "rotgraze_share_cattle_ops_2022", xs)
    fit_curve(res, d1, xs).to_csv(TABLES / "partD_fit_curve.csv", index=False)
    tabs.append(tidy(res, "H-D1 fractional logit, share of cattle ops 2022 (HC0)"))
    z = ame / se
    from scipy import stats
    pv = 2 * stats.norm.sf(abs(z))
    rows.append(dict(model="H-D1 main", n=len(d1), ame=ame, se=se, z=z, p=pv, ci_low=ame - 1.96 * se, ci_high=ame + 1.96 * se))
    hyp.append(dict(hypothesis="H-D1", variant="main (share of cattle operations, 2022)", test="fractional logit, HC0; z-test on AME (delta method)",
                    n=len(d1), statistic=f"z = {z:.3f}", p_value=pv, effect=f"AME = {ame:.5f} per pp of pre-period change",
                    ci_95=f"[{ame - 1.96 * se:.5f}, {ame + 1.96 * se:.5f}]",
                    decision="Reject H0" if pv < 0.05 else "Fail to reject H0 (not evidence of no association)",
                    reason="county aggregates: no inference about individual farmers (ecological fallacy)"))
    # appendix robustness
    for name, ycol, cs in (("all farms denominator", "rotgraze_share_all_farms_2022", controls(2022)),
                           ("log cattle inventory control", "rotgraze_share_cattle_ops_2022", controls(2022, "cattle"))):
        d = p.dropna(subset=[ycol, ENC] + cs)
        r_, a_, s_ = frac_logit(d, ycol, cs)
        tabs.append(tidy(r_, f"Appendix: {name}"))
        rows.append(dict(model=f"appendix: {name}", n=len(d), ame=a_, se=s_, z=a_ / s_, p=2 * stats.norm.sf(abs(a_ / s_)),
                         ci_low=a_ - 1.96 * s_, ci_high=a_ + 1.96 * s_))
    # H-D2: OLS of the 2017→2022 change in the share on pre-period encroachment and 2017 controls, HC3 standard
    # errors. Two Census cross-sections differenced once; it is not a panel estimator.
    xs17 = controls(2017)
    d2 = p.dropna(subset=["rotgraze_share_change", ENC] + xs17)
    ols = sm.OLS(d2.rotgraze_share_change, sm.add_constant(d2[[ENC] + xs17])).fit(cov_type="HC3")
    tabs.append(tidy(ols, "H-D2 OLS, change in share 2017→2022 (HC3)"))
    b, s_, pv2 = ols.params[ENC], ols.bse[ENC], ols.pvalues[ENC]
    ci = ols.conf_int().loc[ENC]
    # with a robust covariance statsmodels reports normal-reference z statistics and p-values (use_t=False)
    hyp.append(dict(hypothesis="H-D2", variant="OLS on change 2017→2022", test="two-sided z-test, HC3", n=len(d2),
                    statistic=f"z = {ols.tvalues[ENC]:.3f}", p_value=pv2, effect=f"coef = {b:.5f} share points per pp",
                    ci_95=f"[{ci[0]:.5f}, {ci[1]:.5f}]",
                    decision="Reject H0" if pv2 < 0.05 else "Fail to reject H0 (not evidence of no association)",
                    reason="county aggregates: no inference about individual farmers (ecological fallacy)"))
    pd.concat(tabs, ignore_index=True).to_csv(TABLES / "partD_models.csv", index=False)
    pd.DataFrame(rows).to_csv(TABLES / "partD_ame.csv", index=False)
    pd.DataFrame(hyp).to_csv(TABLES / "hyp_partD.csv", index=False)
    dropped = p[~p.fips.isin(d1.fips)][["fips", "county_name", "beef_cows_head_2022_flag"]]
    dropped.to_csv(TABLES / "partD_dropped.csv", index=False)
    p[["fips", "county_name", "rotgraze_share_cattle_ops_2017", "rotgraze_share_cattle_ops_2022", "rotgraze_share_change",
       "rotgraze_share_all_farms_2022"]].to_csv(TABLES / "partD_shares.csv", index=False)
    print(pd.DataFrame(chk).to_string(index=False))
    print(pd.DataFrame(rows).round(5).to_string(index=False))
    print(pd.DataFrame(hyp)[["hypothesis", "n", "statistic", "p_value", "effect", "decision"]].to_string(index=False))
    print(f"H-D1 dropped {len(dropped)} counties (beef cows withheld)")
    print("OK partD_adoption")


if __name__ == "__main__":
    main()
