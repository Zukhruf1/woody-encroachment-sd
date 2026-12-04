"""Text of report/report.md and report/extension_factsheet.md. Every number goes through the Auditor (see auditor.py)."""
TB = "results/tables/"
DER = TB + "report_derived.csv"
HO = TB + "hypothesis_outcomes.csv"


def report(A, hyp_table):
    V, C, L = A.v, A.cell, A.lit
    D = lambda item, fmt=",.0f", kind="num": V(DER, "item", item, "value", fmt, kind)  # noqa: E731
    DS = lambda item: C(DER, "item", item, "value")  # noqa: E731  (text item, e.g. county lists)
    val = TB + "partA_validation_state.csv"
    vc = TB + "partA_validation_county.csv"
    ta = TB + "partA_tests.csv"
    sa = TB + "partA_sensitivity.csv"
    m10 = TB + "partA_triangulation.csv"
    pg = TB + "partB_parameters_global.csv"
    npv = TB + "partB_npv_central.csv"
    mc = TB + "partB_mc_npv.csv"
    lh = TB + "partB_mc_lowvsheavy.csv"
    hc = TB + "partB_hand_check.csv"
    tor = TB + "partB_tornado.csv"
    cm = TB + "partC_main_python.csv"
    ca = TB + "partC_appendix.csv"
    cp = TB + "partC_placebo.csv"
    cr = TB + "partC_resid_moran.csv"
    cs_ = TB + "partC_sample_summary.csv"
    dd = TB + "partC_dual_implementation.csv"
    pd_ = TB + "partD_ame.csv"
    pdc = TB + "partD_checks.csv"
    y = lambda s: L(s, "calendar/fiscal year of the data or study design")  # noqa: E731
    fig = lambda n: L(f"Figure {n}", "figure number in report")  # noqa: E731
    W = L("40%", "figure width in rendered report")
    W2 = L("90%", "figure width in rendered report (charts)")
    pc = lambda s: L(s, "NRCS practice code")  # noqa: E731
    ci = lambda: L("95%", "confidence level")  # noqa: E731
    npvk = lambda cs, rg, lev, eq, h=20: f"{cs}|{rg}|{lev}|{eq}|{h}"  # noqa: E731
    NK = "cost_set+sdsu_region+infestation+eqip+horizon"
    AK = "model+term"
    enc = "tree_chg_pp_1990_2012"
    ap = lambda model, col="p", fmt=".2g": V(ca, AK, f"{model}|{enc}", col, fmt)  # noqa: E731
    md = f"""---
title: "Woody Plant Encroachment in South Dakota: County-Level Costs, the Economics of Control, and Where Conservation Dollars Go"
subtitle: "Working paper draft"
date: "{L('November 2026', 'date of this draft')}"
bibliography: ../refs.bib
link-citations: true
---

**Working paper draft.** Every number in it comes from the code in this repository, and `numbers_audit.csv` traces each one back to the script and table cell that produced it.

# Introduction

Trees, including eastern redcedar, are spreading into grasslands across the Great Plains, and tree canopy displaces herbaceous forage that would otherwise feed livestock [@morford2022; @fogarty2023losses]. Working Lands for Wildlife (WLFW) estimates that South Dakota rangelands lost {L('209,671', 'WLFW SD report headline (read from data/raw/wlfw/wlfw_sd_index.html)')} tons of herbaceous production to tree encroachment in {y('2022')} [@wlfw2023sd]. This study asks three questions at the county level. How much has tree cover on South Dakota's non-crop land changed since {y('1990')}, and is the change spatially clustered (Part A)? When does controlling trees pay for itself for a rancher, valued as grazing (Part B)? And is federal cost-share for control — Environmental Quality Incentives Program (EQIP) practices {pc('314')} Brush Management and {pc('338')} Prescribed Burning — associated with where encroachment occurred (Part C)? A fourth part relates county adoption of rotational or management-intensive grazing to encroachment using Census of Agriculture data (Part D).

Hypotheses were pre-registered before any estimation (`docs/hypotheses.md`; the commit record is in `docs/preregistration.md`), with data-forced deviations recorded in a dated addendum before estimation. Analyses not in the pre-registration are labelled exploratory.

# Data

**Tree cover.** Annual tree cover comes from the Rangeland Analysis Platform (RAP) vegetation cover version {L('3', 'RAP product version')} at about {L('30', 'RAP/NLCD pixel size in metres')} m [@allred2021rap; @rapdata]. Windowed extracts of the {y('1990')}, {y('2012')}, {y('2017')}, {y('2022')} and {y('2025')} rasters were resampled (nearest neighbour) onto the National Land Cover Database (NLCD) {y('2021')} grid in an equal-area projection [@nlcd2021], and summarized for the {D('n_counties')} TIGER/Line {y('2023')} counties [@tiger2023]. Tree acres are the sum of pixel area × tree-cover fraction.

**Analysis mask.** The registered plan named NLCD classes {L('52', 'NLCD class code')} and {L('71', 'NLCD class code')} (shrub/scrub, grassland) as the mask. That mask is endogenous to the outcome: where trees have encroached enough, NLCD {y('2021')} already calls the pixel forest, so the mask drops exactly the encroached land, and statewide tree acres even fall between {y('1990')} and {y('2022')} ({V(val, 'mask', 'nlcd_52_71', 'tree_chg_ac_1990_2022', ',.0f')} acres). The main mask instead follows WLFW: all NLCD land except open water, developed land and cultivated crops ({D('rangeland_ac_total')} acres). It is therefore not "rangeland" in a strict sense: it keeps NLCD forest, including the ponderosa pine forest of the Black Hills. The three Black Hills counties (Pennington, Lawrence, Custer) hold {D('bh_tree_share_2022_pct', '.0f', 'pct')} of {y('2022')} tree acres and {D('bh_gain_share_pct', '.0f', 'pct')} of the {y('1990')}–{y('2022')} gain, so every Part A test is repeated without forest and without those counties. Removing LANDFIRE "historically forested" biophysical settings, as WLFW also does, moved the measure away from the WLFW benchmark (county correlation {V(vc, 'mask', 'main_bps', 'pearson_level', '.3f')} instead of {V(vc, 'mask', 'main', 'pearson_level', '.3f')}), so it is a sensitivity check only (decision log, `docs/decisions.md`, {L('D-012', 'decision-log entry id')} and {L('D-018', 'decision-log entry id')}).

**Benchmark.** WLFW county and state tables (RAP v3 revision, {y('2023')}) give tree acres and production lost relative to {y('1990')} tree cover, following Morford et al. [@wlfw2023sd; @morford2022].

**Conservation programs.** EQIP practice obligations and dollars by county, practice and fiscal year (FY{y('2014')}–FY{y('2023')}) come from the NRCS Financial Assistance Program data [@nrcsfa]. The file counts practice obligations, not contracts, and has no acres by practice; suppressed cells are treated as missing, never zero ({D('eqip_n_suppressed_counties')} counties have a suppressed county total). Practice costs and EQIP payment rates come from the NRCS South Dakota EQIP payment schedule and practice scenarios [@nrcspayment]. Eligibility for the Great Plains Grassland Initiative (GPGI) was digitized from the NRCS South Dakota map of January {y('2024')} [@nrcsgpgi2024].

**Agricultural statistics.** County data from the {y('2017')} and {y('2022')} Censuses of Agriculture (operations reporting rotational or management-intensive grazing, cattle, pasture and farm characteristics), county pasture cash rents and South Dakota grazing fees per animal unit month (AUM) come from NASS Quick Stats [@nassquickstats]; NASS withholds some county values to protect respondents (for example, beef cows in {D('beef_2022_suppressed')} counties in {y('2022')}), and these are kept as missing. Regional rents come from the SDSU Extension land market survey [@le2026]. Dollars are in real {y('2025')} dollars using the BEA GDP implicit price deflator [@beanipa]. Accounting checks: {D('m3_equality')} county-sum equality identities hold exactly; {D('m3_inequality')} checks where some counties are suppressed hold as inequalities (published county sum ≤ state total); {D('m3_not_checkable')} cannot be checked because the state total itself is suppressed; there are {D('m3_fail')} failures.

# Methods

**Part A.** For each county, the change in tree-covered share of the mask area from {y('1990')} to {y('2022')} (percentage points, pp) is tested against zero with a one-sided Wilcoxon signed-rank test (H-A1), with a bootstrap {ci()} interval for the mean; spatial clustering is tested with global Moran's I on queen contiguity weights with {L('999', 'number of permutations (pre-registered)')} permutations, with local (LISA) clusters (H-A2); East and West River counties are compared with a two-sided Mann–Whitney U test (H-A3). α = {L('0.05', 'pre-registered significance level')} throughout.

**Part B.** A per-acre partial budget compares control with no control over {V(pg, 'param', 'horizon_yr', 'central', '.0f')} years ({V(pg, 'param', 'horizon_yr', 'lo', '.0f')}-year sensitivity) at a {V(pg, 'param', 'discount_rate', 'central', '.0%')} real discount rate, the midpoint of the {V(pg, 'param', 'discount_rate', 'lo', '.0%')} and {V(pg, 'param', 'discount_rate', 'hi', '.0%')} rates in OMB Circular A-4 [@omba4]. Added returns are the forage recovered on the treated acre: lost herbaceous production per acre of tree canopy (from the WLFW county yield gaps), times the canopy fraction the untreated acre would carry (growing at the regional {y('1990')}–{y('2022')} rate), times a harvest efficiency of {V(pg, 'param', 'harvest_efficiency', 'central', '.0%')} [@meehan2018], divided by {V(pg, 'param', 'lb_per_aum', 'central', '.0f')} lb per AUM [@smart2020], times the {y('2025')} NASS South Dakota grazing fee of {V(pg, 'param', 'aum_price_usd_2025', 'central', '.2f', 'money')} per AUM. Added costs are the NRCS scenario cost now and a maintenance treatment every {V(pg, 'param', 'retreatment_interval_yr', 'central', '.0f')} years. Low, medium and heavy infestation use the NRCS practice {pc('314')} scenarios "Manual Control, Hand Application" (described by NRCS as for the very early phases of invasion) and "Mechanical Control for Large Shrubs" at medium and heavy infestation. An exploratory prescribed-fire arm uses practice {pc('338')} ("Level Terrain, Volatile or Woody Fuel") at low and medium infestation only: fire is not applicable to heavy stands of mature redcedar, which prescribed fire does not reliably kill once trees exceed about {L('6', 'tree height in feet from Weir & Engle NREM-5053; Crockford et al. 2017')} feet [@weirnd; @crockford2017], so the fire strategy uses mechanical control at heavy infestation. This restriction was added after the first results (decision log, `docs/decisions.md`, {L('D-042', 'decision-log entry id')}). Canopy at each level is the mean of the lower, middle and upper thirds of encroached pixels (tree cover ≥ {V(pg, 'param', 'encroached_threshold_pct', 'central', '.0f', 'pct')}) in each of the eight SDSU land-market regions. The Monte Carlo ({L('10,000', 'number of Monte Carlo draws (pre-registered: at least 10,000)')} draws, fixed seed) varies only cited or data-derived inputs: county yield gaps and growth rates, harvest efficiency ({V(pg, 'param', 'harvest_efficiency', 'lo', '.0%')}–{V(pg, 'param', 'harvest_efficiency', 'hi', '.0%')}; the central value is the lower bound of this range, so Monte Carlo NPVs lie slightly above the central NPVs), the real grazing fee range over {y('2016')}–{y('2025')}, and the discount rate. Treatment costs and canopy levels are held fixed, so the Monte Carlo probabilities are conditional on the NRCS costs. Retreatment interval and recovery time have no cited values and are varied in the sensitivity (tornado) analysis only.

**Part C.** A Poisson pseudo-maximum-likelihood (PPML) model relates the number of EQIP {pc('314')}+{pc('338')} practice obligations in FY{y('2014')}–FY{y('2023')} to *pre-period* encroachment (change in tree-covered share, {y('1990')}–{y('2012')}), with rangeland acres as exposure and controls for {y('1990')} tree cover, log mask acres, cattle per acre ({y('2017')}), West River and GPGI eligibility, with robust (sandwich) standard errors. The pre-period regressor avoids the reverse effect of control on same-period tree cover. The estimate is an association, not a causal effect: NRCS targets funding, and the sample is {V(cs_, 'n', '50', 'n', '.0f')} counties with published totals, of which only {V(cs_, 'n', '50', 'n_nonzero', '.0f')} have any obligations. Inference is reported three ways: the pre-registered robust z-test, a small-sample HC3 sandwich, and a permutation test that shuffles the encroachment variable across counties {L('1,000', 'number of permutations (study design)')} times. The model was estimated independently in Python (statsmodels) and R (fixest) [@statsmodels; @fixest]; coefficients agree to within {V(dd, 'term', 'cattle_per_rangeland_ac_2017', 'abs_diff_coef', '.1e')} and standard errors to within {V(dd, 'term', 'cattle_per_rangeland_ac_2017', 'abs_diff_se', '.1e')}.

**Part D.** The outcome is the number of operations reporting rotational or management-intensive grazing divided by the number of operations with cattle, per county in {y('2022')}. The numerator counts all farms reporting the practice, so this is a ratio that approximates the share of cattle operations using it. It is modelled with a fractional logit (binomial GLM, logit link, robust SEs), reporting the average marginal effect of pre-period encroachment (H-D1); the change in the ratio from {y('2017')} to {y('2022')} is modelled by OLS with HC3 standard errors (H-D2). Controls are log beef cows, the pasture share of land in farms, average farm size, average producer age and West River. These are county aggregates and say nothing about individual farmers' choices (ecological fallacy).

# Results

## Overview

{fig(1)} lists the ten pre-registered hypotheses with the test, the estimate and its interval, and whether the null hypothesis was rejected. Tree cover rose and the rise is clustered; control does not pay on grazing value alone, although a lightly infested acre loses far less than a heavily infested one; EQIP obligations are associated with earlier encroachment, but mainly through two counties; and county rotational-grazing shares show no detectable link to encroachment.

![Pre-registered hypotheses: tests, estimates and decisions.](../results/figures/fig0_hypotheses_overview.png){{width={W2}}}

## Tree cover is spreading, and the spread is clustered (Part A)

On the main mask, statewide tree cover rose from {V(val, 'mask', 'main', 'tree_ac_1990', ',.0f')} acres in {y('1990')} to {V(val, 'mask', 'main', 'tree_ac_2022', ',.0f')} acres in {y('2022')}, or from {D('share_tree_1990_state_pct', '.2f', 'pct')} to {D('share_tree_2022_state_pct', '.2f', 'pct')} of the mask area. Against the WLFW benchmark, the {y('1990')}–{y('2022')} increase ({V(val, 'mask', 'main', 'tree_chg_ac_1990_2022', ',.0f')} acres) is {V(val, 'mask', 'main', 'change_pct_diff', '.1f', 'pct')} relative to WLFW's {V(val, 'mask', 'main', 'wlfw_chg_ac_1990_2022', ',.0f')} acres (within the {L('10%', 'pre-set validation tolerance')} tolerance), but the {y('2022')} level is {V(val, 'mask', 'main', 'level_pct_diff', '.1f', 'pct')} above WLFW's {V(val, 'mask', 'main', 'wlfw_tree_ac_2022', ',.0f')} acres. The gap is in the level, not the trend: WLFW's analysis area is smaller ({V(val, 'mask', 'main', 'wlfw_analysis_ac', ',.0f')} acres against our {V(val, 'mask', 'main', 'area_ac', ',.0f')}), because it also removes cropland identified by the NASS Cropland Data Layer and historically forested land. Across counties the Pearson correlation with WLFW is {V(vc, 'mask', 'main', 'pearson_level', '.3f')} for {y('2022')} tree acres and {V(vc, 'mask', 'main', 'pearson_change', '.3f')} for the change, but it is driven by the large Black Hills counties; the rank correlation is {V(vc, 'mask', 'main', 'spearman_level', '.3f')}, and the median county differs from WLFW by {V(vc, 'mask', 'main', 'median_abs_pct_err_level', '.0f', 'pct')} in level. {fig(2)} compares the statewide series and the county values.

![Tree acres, this study against the WLFW benchmark: (a) statewide, (b) by county, 2022.](../results/figures/figA1_validation.png){{width={W2}}}

Tree cover increased in {D('n_increase')} of {D('n_counties')} counties. The mean county change was {V(ta, 'hypothesis', 'H-A1', 'effect', '.2f')} pp (bootstrap {ci()} CI {V(ta, 'hypothesis', 'H-A1', 'ci_low', '.2f')} to {V(ta, 'hypothesis', 'H-A1', 'ci_high', '.2f')}), and the Wilcoxon test rejects a zero median (p = {V(ta, 'hypothesis', 'H-A1', 'p_value', '.2g')}). Change is spatially clustered (Moran's I = {V(ta, 'hypothesis', 'H-A2', 'statistic', '.3f')}, permutation p = {V(ta, 'hypothesis', 'H-A2', 'p_value', '.3f')}). LISA finds {D('lisa_hh')} high-high counties in the southeastern corner ({DS('lisa_hh_names')}), {D('lisa_ll')} low-low counties, mostly in the north-central and west-central parts of the state plus two eastern counties, Brookings and Lake ({DS('lisa_ll_names')}), and {D('lisa_lh')} low-high county ({DS('lisa_lh_names')}) ({fig(3)}, {fig(4)}). East and West River counties do not differ detectably (Mann–Whitney p = {V(ta, 'hypothesis', 'H-A3', 'p_value', '.3f')}; difference in medians {V(ta, 'hypothesis', 'H-A3', 'effect', '.2f')} pp, {ci()} CI {V(ta, 'hypothesis', 'H-A3', 'ci_low', '.2f')} to {V(ta, 'hypothesis', 'H-A3', 'ci_high', '.2f')}); this is not evidence that they are the same, since the interval is wide ({fig(5)}).

The increase and the clustering are not artefacts of the Black Hills forest. Without the three Black Hills counties, tree cover still rose in {V(sa, 'variant', 'main mask, Black Hills counties excluded', 'n_increase', '.0f')} of {V(sa, 'variant', 'main mask, Black Hills counties excluded', 'n', '.0f')} counties (mean {V(sa, 'variant', 'main mask, Black Hills counties excluded', 'mean_change_pp', '.2f')} pp, Wilcoxon p = {V(sa, 'variant', 'main mask, Black Hills counties excluded', 'wilcoxon_p', '.2g')}; Moran's I = {V(sa, 'variant', 'main mask, Black Hills counties excluded', 'moran_I', '.2f')}). With NLCD forest removed from the mask the mean change is smaller ({V(sa, 'variant', 'NLCD forest (41–43) removed from mask', 'mean_change_pp', '.2f')} pp, Wilcoxon p = {V(sa, 'variant', 'NLCD forest (41–43) removed from mask', 'wilcoxon_p', '.2g')}) — expected, because that mask again drops land that has become forest — and East and West River then differ (Mann–Whitney p = {V(sa, 'variant', 'NLCD forest (41–43) removed from mask', 'mannwhitney_p', '.3f')}), so H-A3 is sensitive to the mask.

WLFW's estimated production losses are highest in the Black Hills and along the Missouri River ({DS('wlfw_top4')}); the three Black Hills counties account for {D('bh_wlfw_loss_share_pct', '.0f', 'pct')} of the state's {y('2022')} loss ({fig(6)}). As an exploratory check, county RAP tree acres rank similarly to Census "woodland pastured" acres (Spearman ρ = {V(m10, 'year', '2017', 'spearman_rho', '.2f')} in {y('2017')}, n = {V(m10, 'year', '2017', 'n', '.0f')}; ρ = {V(m10, 'year', '2022', 'spearman_rho', '.2f')} in {y('2022')}, n = {V(m10, 'year', '2022', 'n', '.0f')}); the two measure different things — satellite canopy on all non-crop land versus farmer-reported woodland that is grazed — so a moderate correlation is expected.

![Change in tree-covered share of the analysis mask, {y('1990')}–{y('2022')}.](../results/figures/map_tree_change.png){{width={W}}}

![LISA clusters of tree-cover change.](../results/figures/map_lisa.png){{width={W}}}

![Tree-cover change by county, East vs West River (H-A3).](../results/figures/figA2_east_west.png){{width={W2}}}

![WLFW production lost to tree encroachment, {y('2022')}.](../results/figures/map_wlfw_loss.png){{width={W}}}

## Control rarely pays on grazing value alone (Part B)

At central values, mechanical control has a negative {V(pg, 'param', 'horizon_yr', 'central', '.0f')}-year NPV in every region and at every infestation level. A medium-infestation acre in the Southeast region has an NPV of {V(npv, NK, npvk('mechanical', 'Southeast', 'medium', 'False'), 'npv_usd_per_ac', ',.0f', 'money')} without EQIP and {V(npv, NK, npvk('mechanical', 'Southeast', 'medium', 'True'), 'npv_usd_per_ac', ',.0f', 'money')} with the EQIP payment. The reason is scale: removing canopy that covers about a quarter of the acre returns a fraction of an AUM per year, worth a few dollars at {V(pg, 'param', 'aum_price_usd_2025', 'central', '.2f', 'money')} per AUM, against a treatment cost of hundreds of dollars. The Monte Carlo agrees. For medium infestation every draw has NPV ≤ 0 in every region without EQIP, and the probability of a positive NPV is at most {V(mc, 'cost_set+sdsu_region+infestation+eqip', 'mechanical|Southwest|medium|True', 'p_npv_gt0', '.2f')} with EQIP (Southwest), so H-B1 is not rejected anywhere ({fig(7)}). The same holds at the other levels: at low infestation P(NPV > 0) is at most {D('hb1_mechanical_low_noeqip_pmax', '.2f')} without and {D('hb1_mechanical_low_eqip_pmax', '.2f')} with EQIP, and at heavy infestation at most {D('hb1_mechanical_heavy_noeqip_pmax', '.2f')} without and {D('hb1_mechanical_heavy_eqip_pmax', '.2f')} with EQIP.

H-B2 compares the per-acre NPV of treating a low-infestation acre with that of treating a heavy-infestation acre. It compares two different acres; it is not a model of treating an acre now versus waiting until it is heavily infested. Without EQIP, the low-infestation acre has the higher NPV in every draw and every region (for example, a mean difference of {V(lh, 'cost_set+sdsu_region+eqip', 'mechanical|Southeast|False', 'mean_diff_low_minus_heavy', ',.0f', 'money')} per acre in the Southeast), mostly because the NRCS cost of hand removal is a fraction of the cost of clearing a heavy stand. With EQIP, which pays a fixed share of cost, the difference is clear in only some regions ({fig(8)}).

The EQIP payment turns a negative mechanical NPV positive in only one scenario (H-B3), and it is a knife-edge: Southeast, heavy infestation, where NPV moves from {V(npv, NK, npvk('mechanical', 'Southeast', 'heavy', 'False'), 'npv_usd_per_ac', ',.2f', 'money')} to {V(npv, NK, npvk('mechanical', 'Southeast', 'heavy', 'True'), 'npv_usd_per_ac', ',.2f', 'money')} per acre, breaking even only in year {V(npv, NK, npvk('mechanical', 'Southeast', 'heavy', 'True'), 'break_even_year', '.0f')}, with a Monte Carlo flip probability of {D('mech_flip_prob_se_heavy', '.2f')}. Formally H0 is rejected, but the flip is within rounding and is not robust.

In the exploratory prescribed-fire arm (low and medium infestation; mechanical control at heavy), burning is far cheaper. Without EQIP, fire has a positive central NPV in {D('fire_pos_noeqip')} of {D('fire_scenarios_lowmed')} low- or medium-infestation scenarios. EQIP flips {D('fire_flips')} scenarios from negative to positive, but none robustly: the largest Monte Carlo flip probability is {D('fire_flip_prob_max', '.2f')}. The fire budget assumes a burn removes canopy as fully as machinery, which holds for small trees but not for redcedar taller than about {L('6', 'tree height in feet from Weir & Engle NREM-5053; Crockford et al. 2017')} feet [@weirnd]; for that reason fire is not applied to heavy stands.

The tornado chart ({fig(10)}) shows that the treatment cost, the retreatment interval and the lost production per canopy acre move NPV most ({V(tor, 'parameter', 'Retreatment interval 5 vs 15 yr', 'swing', ',.0f', 'money')} and {V(tor, 'parameter', 'Lost production per canopy acre (county P10–P90)', 'swing', ',.0f', 'money')} swings for the last two); the ±{L('25%', 'assumed treatment-cost range for the tornado chart (no cited range)')} treatment-cost range is an assumption, not a cited range. The grazing fee, harvest efficiency and discount rate move NPV little. An independent re-computation in R of one county's NPV (Gregory County, medium infestation) reproduces the Python result to within {V(hc, 'county', 'Gregory', 'abs_diff', '.0e')} dollars; {fig(9)} shows its year-by-year running total, which never reaches break-even.

![Monte Carlo NPV distributions by region, medium infestation: mechanical and fire, with and without EQIP.](../results/figures/figB1_npv_distributions.png){{width={W2}}}

![NPV of a low- and a heavy-infestation acre by region, mechanical control (H-B2).](../results/figures/figB3_low_vs_heavy.png){{width={W2}}}

![Cumulative discounted net benefit, Gregory County worked example.](../results/figures/figB2_gregory_breakeven.png){{width={W2}}}

![Tornado chart: NPV sensitivity, mechanical control, medium infestation.](../results/figures/tornado_npv.png){{width={W}}}

## EQIP brush management is associated with earlier encroachment (Part C)

Only {V(cs_, 'n', '50', 'n_nonzero', '.0f')} of the {V(cs_, 'n', '50', 'n', '.0f')} counties with published totals had any EQIP {pc('314')}+{pc('338')} obligations in FY{y('2014')}–FY{y('2023')}, and two counties ({C(cs_, 'n', '50', 'top2_counties')}) account for {V(cs_, 'n', '50', 'top2_share', '.0%')} of all obligations ({fig(13)}). In the PPML model, each additional percentage point of tree-cover gain in {y('1990')}–{y('2012')} is associated with {V(cm, 'term', enc, 'irr', '.2f')} times as many practice obligations per acre ({ci()} CI {V(cm, 'term', enc, 'irr_ci_low', '.2f')} to {V(cm, 'term', enc, 'irr_ci_high', '.2f')}). The pre-registered robust z-test gives p = {V(cm, 'term', enc, 'p', '.2g')}, so H-C1 is rejected; the permutation test gives p = {V(cp, 'n_perm', '1000', 'p_perm_two_sided', '.3f')} ({fig(12)}). With only {V(cs_, 'n', '50', 'n', '.0f')} counties, the permutation p is the more conservative inference, and with a small-sample HC3 sandwich the association is not significant at the {L('5%', 'pre-registered significance level')} level (p = {ap('PPML main, HC3 robust SE', fmt='.3f')}). The association depends on the two dominant counties: it holds when either is dropped (p = {ap('PPML drop Gregory', fmt='.3f')} without Gregory, {ap('PPML drop Charles Mix', fmt='.3f')} without Charles Mix) and when the Black Hills counties are dropped (p = {ap('PPML drop Black Hills (Pennington, Lawrence, Custer)')}), but not when both are dropped (incidence rate ratio {ap('PPML drop Gregory and Charles Mix', 'irr', '.2f')}, p = {ap('PPML drop Gregory and Charles Mix', fmt='.2f')}; {fig(11)}). Dropping all {D('cooks_dropped')} counties with Cook's distance above {L('4', "Cook's distance cut-off 4/n (study design)")}/n leaves only {D('cooks_remaining_nonzero')} counties with any obligations, and the fit is degenerate rather than informative. The negative binomial (p = {ap('Negative binomial (NB2), HC0')}) and a version that sets suppressed counties to their lower bound (n = {ap('PPML, suppressed counts at lower bound (imputation sensitivity)', 'n', '.0f')}; p = {ap('PPML, suppressed counts at lower bound (imputation sensitivity)')}) agree in sign and significance; OLS on log(1 + count) is weaker (p = {ap('OLS log(1+count), HC3', fmt='.2f')}). Residual spatial autocorrelation is modest (Moran's I = {V(cr, 'model', 'PPML main', 'moran_I', '.2f')}, p = {V(cr, 'model', 'PPML main', 'p_perm', '.2f')}).

GPGI counties have more obligations conditional on encroachment (incidence rate ratio {V(cm, 'term', 'gpgi', 'irr', '.2f')}, CI {V(cm, 'term', 'gpgi', 'irr_ci_low', '.2f')} to {V(cm, 'term', 'gpgi', 'irr_ci_high', '.2f')}), so H-C2 is formally rejected. The GPGI map is dated {y('2024')}, after the FY{y('2014')}–FY{y('2023')} outcome window. The coefficient therefore shows where the initiative was drawn — around counties where brush management and burning had already been funded — and is not an effect of GPGI. {fig(14)} maps the dollars obligated.

![Incidence rate ratio of pre-period encroachment across all Part C specifications.](../results/figures/figC1_specifications.png){{width={W2}}}

![Permutation distribution of the Part C coefficient, 1,000 shuffles.](../results/figures/figC2_permutation.png){{width={W2}}}

![Pre-period encroachment and EQIP 314+338 obligations per 1,000 acres.](../results/figures/figC3_scatter.png){{width={W2}}}

![EQIP 314+338 dollars obligated (real {y('2025')} $) per 1,000 acres, FY{y('2014')}–FY{y('2023')}.](../results/figures/map_eqip_per_1000ac.png){{width={W}}}

## Rotational grazing adoption is not detectably related to encroachment (Part D)

By county, the number of operations reporting rotational or management-intensive grazing ranges from {V(pdc, 'check', 'share of cattle ops in [0,1], 2022', 'min', '.0%')} to {V(pdc, 'check', 'share of cattle ops in [0,1], 2022', 'max', '.0%')} of the number of cattle operations in {y('2022')} ({fig(16)}). The average marginal effect of pre-period encroachment on that ratio is {V(pd_, 'model', 'H-D1 main', 'ame', '.4f')} per pp ({ci()} CI {V(pd_, 'model', 'H-D1 main', 'ci_low', '.3f')} to {V(pd_, 'model', 'H-D1 main', 'ci_high', '.3f')}; n = {V(pd_, 'model', 'H-D1 main', 'n', '.0f')}, because beef-cow counts are withheld in some counties; {fig(15)}), and the change from {y('2017')} to {y('2022')} is likewise unrelated (H-D2 not rejected; n = {C(HO, 'hypothesis+variant', 'H-D2|OLS on change 2017→2022', 'n')}). With all {D('n_counties')} counties and cattle inventory as the control, the estimate is also near zero ({V(pd_, 'model', 'appendix: log cattle inventory control', 'ame', '.4f')}, CI {V(pd_, 'model', 'appendix: log cattle inventory control', 'ci_low', '.3f')} to {V(pd_, 'model', 'appendix: log cattle inventory control', 'ci_high', '.3f')}). The intervals rule out large associations but not small ones, and county ratios say nothing about which operators adopt.

![Rotational-grazing share and pre-period encroachment, with the fitted fractional-logit curve.](../results/figures/figD1_adoption.png){{width={W2}}}

![Operations reporting rotational or management-intensive grazing per cattle operation, {y('2022')}.](../results/figures/map_rotgraze_share_2022.png){{width={W}}}

## Summary of hypothesis tests

Pre-registered hypotheses, tests and decisions (α = {L('0.05', 'pre-registered significance level')}); rows marked "exploratory" are not pre-registered. Part B rows summarize the eight SDSU regions; effects and {ci()} intervals for every row are in `results/tables/hypothesis_outcomes.csv`.

```{{=typst}}
#show figure.where(kind: table): set block(breakable: true)
```

{hyp_table(A)}

# Limitations

First, the partial budget values only forage, at the rental value of grazing (the NASS grazing fee). It leaves out reduced wildfire risk, wildlife habitat, land value and slowing spread to neighbouring land, so it understates the full benefit of control, and it does not model deferment of grazing after treatment or the timing of treatment. Second, forage loss per acre of canopy is taken from WLFW's modelled yield gaps, which are not field measurements, and the retreatment interval and recovery time are assumptions tested only in sensitivity analysis. Third, the Part C sample is not random: the {D('eqip_n_suppressed_counties')} counties with suppressed EQIP totals are likely low-activity counties (NRCS suppresses small cells), so dropping them removes mostly low or zero counts; the association also rests on two counties, and NRCS targeting means it cannot be read as an effect. Fourth, the analysis mask is based on NLCD {y('2021')} and keeps forest, so it includes the Black Hills; land that was rangeland in {y('1990')} but cropland by {y('2021')} is excluded; and our tree-cover level is {V(val, 'mask', 'main', 'level_pct_diff', '.1f', 'pct')} above WLFW's because the masks differ. Fifth, Part D uses county ratios with withheld values; it cannot speak to farmer-level decisions. Finally, the NRCS payment schedule used is the one published on the access date; the tool does not state its fiscal year.

# Implications for farm-level research

The results point to where farm-level data would add most. The partial budgets show that the private case for control depends on things county data cannot see: the actual canopy and tree size on a treated pasture, how fast grass recovers after treatment, how often retreatment is needed, and what grazing is worth to a particular operation. Post-treatment forage measurements would replace the modelled yield gap and the assumed recovery time with observed values, and partial budgets could then be run per ranch rather than per region, including the timing question this study does not model — whether treating an acre early is cheaper than treating it later. Part C shows that EQIP obligations are associated with counties where tree cover increased in {y('1990')}–{y('2012')}, and are concentrated in two of them; it does not show whether that funding came early or late in the encroachment process. A producer survey could ask why ranchers do or do not treat: whether they see young stands as a problem, how they weigh treatment cost against forage, and how cost-share rules affect their choice of method and timing. County Census ratios cannot answer these questions, because they average over operators and suppress small counties; a farm-level survey can link each respondent's practices, encroachment level, herd and attitudes, which is what an adoption model needs.

# References {{.unnumbered}}

::: {{#refs}}
:::
"""
    return md


def factsheet(A):
    V, L = A.v, A.lit
    pg = TB + "partB_parameters_global.csv"
    npv = TB + "partB_npv_central.csv"
    val = TB + "partA_validation_state.csv"
    k = lambda cs, rg, lev, eq: f"{cs}|{rg}|{lev}|{eq}|20"  # noqa: E731
    NK = "cost_set+sdsu_region+infestation+eqip+horizon"
    return f"""# Trees on South Dakota grazing land: what does control pay?

*Extension-style factsheet, working draft. Numbers come from the study's code; see `numbers_audit.csv`.*

**The problem.** Trees are moving into South Dakota grassland. On the non-crop land we studied, tree cover grew from {V(val, 'mask', 'main', 'tree_ac_1990', ',.0f')} acres in {L('1990', 'year')} to {V(val, 'mask', 'main', 'tree_ac_2022', ',.0f')} acres in {L('2022', 'year')}. Every acre of tree canopy on grassland is grass your cattle cannot eat. The spread is clustered in the southeast, and losses are also large in the Black Hills.

**What control pays back in grass.** On a medium-infested acre, removing the trees gives back a fraction of an animal unit month (AUM) of grazing each year. At the {L('2025', 'year')} South Dakota grazing rate of {V(pg, 'param', 'aum_price_usd_2025', 'central', '.2f', 'money')} per AUM, that is worth a few dollars an acre a year.

**What it costs.** NRCS cost estimates for South Dakota: hand removal of young trees {V(pg, 'param', 'mechanical_cost_low_usd_per_ac', 'central', '.2f', 'money')} an acre; machinery for a medium stand {V(pg, 'param', 'mechanical_cost_medium_usd_per_ac', 'central', '.2f', 'money')} an acre; a prescribed burn on level ground {V(pg, 'param', 'fire_cost_low_usd_per_ac', 'central', '.2f', 'money')} an acre. EQIP pays about three quarters of these costs for eligible producers.

**Value over {V(pg, 'param', 'horizon_yr', 'central', '.0f')} years, Southeast region, medium infestation (grazing value only):**

| Approach | Without EQIP | With EQIP |
|---|---|---|
| Machinery | {V(npv, NK, k('mechanical', 'Southeast', 'medium', 'False'), 'npv_usd_per_ac', ',.0f', 'money')} | {V(npv, NK, k('mechanical', 'Southeast', 'medium', 'True'), 'npv_usd_per_ac', ',.0f', 'money')} |
| Prescribed burn | {V(npv, NK, k('fire', 'Southeast', 'medium', 'False'), 'npv_usd_per_ac', ',.0f', 'money')} | {V(npv, NK, k('fire', 'Southeast', 'medium', 'True'), 'npv_usd_per_ac', ',.0f', 'money')} |

(Dollars per acre, today's value. A negative number means the grass you get back is worth less than the treatment.)

**What this means for you.**
- **Young trees are cheap to remove.** Hand removal of young trees costs a fraction of clearing a heavy stand with machinery. Without cost-share, treating a lightly infested acre loses far less money than treating a heavily infested one; with EQIP the gap is smaller and differs by region.
- **Fire is the cheapest tool for small trees**, and with cost-share it is close to breaking even on grass alone in some areas. Prescribed fire does not reliably kill redcedar taller than about {L('6', 'tree height in feet, OSU Extension NREM-5053 / NREM-2902')} feet, so heavy stands of big trees need machinery.
- **Grass is not the only benefit.** These numbers leave out lower wildfire risk, wildlife, land value and stopping trees from spreading to the rest of your pasture.
- Talk to your local NRCS office about EQIP and the Great Plains Grassland Initiative.
"""
