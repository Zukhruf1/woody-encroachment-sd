---
title: "Woody Plant Encroachment in South Dakota: County-Level Costs, the Economics of Control, and Where Conservation Dollars Go"
subtitle: "Working paper draft"
date: "November 2026"
bibliography: ../refs.bib
link-citations: true
---

**Working paper draft.** Every number in it comes from the code in this repository, and `numbers_audit.csv` traces each one back to the script and table cell that produced it.

# Introduction

Trees, including eastern redcedar, are spreading into grasslands across the Great Plains, and tree canopy displaces herbaceous forage that would otherwise feed livestock [@morford2022; @fogarty2023losses]. Working Lands for Wildlife (WLFW) estimates that South Dakota rangelands lost 209,671 tons of herbaceous production to tree encroachment in 2022 [@wlfw2023sd]. This study asks three questions at the county level. How much has tree cover on South Dakota's non-crop land changed since 1990, and is the change spatially clustered (Part A)? When does controlling trees pay for itself for a rancher, valued as grazing (Part B)? And is federal cost-share for control — Environmental Quality Incentives Program (EQIP) practices 314 Brush Management and 338 Prescribed Burning — associated with where encroachment occurred (Part C)? A fourth part relates county adoption of rotational or management-intensive grazing to encroachment using Census of Agriculture data (Part D).

Hypotheses were pre-registered before any estimation (`docs/hypotheses.md`; the commit record is in `docs/preregistration.md`), with data-forced deviations recorded in a dated addendum before estimation. Analyses not in the pre-registration are labelled exploratory.

# Data

**Tree cover.** Annual tree cover comes from the Rangeland Analysis Platform (RAP) vegetation cover version 3 at about 30 m [@allred2021rap; @rapdata]. Windowed extracts of the 1990, 2012, 2017, 2022 and 2025 rasters were resampled (nearest neighbour) onto the National Land Cover Database (NLCD) 2021 grid in an equal-area projection [@nlcd2021], and summarized for the 66 TIGER/Line 2023 counties [@tiger2023]. Tree acres are the sum of pixel area × tree-cover fraction.

**Analysis mask.** The registered plan named NLCD classes 52 and 71 (shrub/scrub, grassland) as the mask. That mask is endogenous to the outcome: where trees have encroached enough, NLCD 2021 already calls the pixel forest, so the mask drops exactly the encroached land, and statewide tree acres even fall between 1990 and 2022 (−15,595 acres). The main mask instead follows WLFW: all NLCD land except open water, developed land and cultivated crops (31,054,250 acres). It is therefore not "rangeland" in a strict sense: it keeps NLCD forest, including the ponderosa pine forest of the Black Hills. The three Black Hills counties (Pennington, Lawrence, Custer) hold 56% of 2022 tree acres and 33% of the 1990–2022 gain, so every Part A test is repeated without forest and without those counties. Removing LANDFIRE "historically forested" biophysical settings, as WLFW also does, moved the measure away from the WLFW benchmark (county correlation 0.769 instead of 0.998), so it is a sensitivity check only (decision log, `docs/decisions.md`, D-012 and D-018).

**Benchmark.** WLFW county and state tables (RAP v3 revision, 2023) give tree acres and production lost relative to 1990 tree cover, following Morford et al. [@wlfw2023sd; @morford2022].

**Conservation programs.** EQIP practice obligations and dollars by county, practice and fiscal year (FY2014–FY2023) come from the NRCS Financial Assistance Program data [@nrcsfa]. The file counts practice obligations, not contracts, and has no acres by practice; suppressed cells are treated as missing, never zero (16 counties have a suppressed county total). Practice costs and EQIP payment rates come from the NRCS South Dakota EQIP payment schedule and practice scenarios [@nrcspayment]. Eligibility for the Great Plains Grassland Initiative (GPGI) was digitized from the NRCS South Dakota map of January 2024 [@nrcsgpgi2024].

**Agricultural statistics.** County data from the 2017 and 2022 Censuses of Agriculture (operations reporting rotational or management-intensive grazing, cattle, pasture and farm characteristics), county pasture cash rents and South Dakota grazing fees per animal unit month (AUM) come from NASS Quick Stats [@nassquickstats]; NASS withholds some county values to protect respondents (for example, beef cows in 26 counties in 2022), and these are kept as missing. Regional rents come from the SDSU Extension land market survey [@le2026]. Dollars are in real 2025 dollars using the BEA GDP implicit price deflator [@beanipa]. Accounting checks: 9 county-sum equality identities hold exactly; 16 checks where some counties are suppressed hold as inequalities (published county sum ≤ state total); 3 cannot be checked because the state total itself is suppressed; there are 0 failures.

# Methods

**Part A.** For each county, the change in tree-covered share of the mask area from 1990 to 2022 (percentage points, pp) is tested against zero with a one-sided Wilcoxon signed-rank test (H-A1), with a bootstrap 95% interval for the mean; spatial clustering is tested with global Moran's I on queen contiguity weights with 999 permutations, with local (LISA) clusters (H-A2); East and West River counties are compared with a two-sided Mann–Whitney U test (H-A3). α = 0.05 throughout.

**Part B.** A per-acre partial budget compares control with no control over 20 years (10-year sensitivity) at a 5% real discount rate, the midpoint of the 3% and 7% rates in OMB Circular A-4 [@omba4]. Added returns are the forage recovered on the treated acre: lost herbaceous production per acre of tree canopy (from the WLFW county yield gaps), times the canopy fraction the untreated acre would carry (growing at the regional 1990–2022 rate), times a harvest efficiency of 25% [@meehan2018], divided by 780 lb per AUM [@smart2020], times the 2025 NASS South Dakota grazing fee of $36.50 per AUM. Added costs are the NRCS scenario cost now and a maintenance treatment every 10 years. Low, medium and heavy infestation use the NRCS practice 314 scenarios "Manual Control, Hand Application" (described by NRCS as for the very early phases of invasion) and "Mechanical Control for Large Shrubs" at medium and heavy infestation. An exploratory prescribed-fire arm uses practice 338 ("Level Terrain, Volatile or Woody Fuel") at low and medium infestation only: fire is not applicable to heavy stands of mature redcedar, which prescribed fire does not reliably kill once trees exceed about 6 feet [@weirnd; @crockford2017], so the fire strategy uses mechanical control at heavy infestation. This restriction was added after the first results (decision log, `docs/decisions.md`, D-042). Canopy at each level is the mean of the lower, middle and upper thirds of encroached pixels (tree cover ≥ 10%) in each of the eight SDSU land-market regions. The Monte Carlo (10,000 draws, fixed seed) varies only cited or data-derived inputs: county yield gaps and growth rates, harvest efficiency (25%–30%; the central value is the lower bound of this range, so Monte Carlo NPVs lie slightly above the central NPVs), the real grazing fee range over 2016–2025, and the discount rate. Treatment costs and canopy levels are held fixed, so the Monte Carlo probabilities are conditional on the NRCS costs. Retreatment interval and recovery time have no cited values and are varied in the sensitivity (tornado) analysis only.

**Part C.** A Poisson pseudo-maximum-likelihood (PPML) model relates the number of EQIP 314+338 practice obligations in FY2014–FY2023 to *pre-period* encroachment (change in tree-covered share, 1990–2012), with rangeland acres as exposure and controls for 1990 tree cover, log mask acres, cattle per acre (2017), West River and GPGI eligibility, with robust (sandwich) standard errors. The pre-period regressor avoids the reverse effect of control on same-period tree cover. The estimate is an association, not a causal effect: NRCS targets funding, and the sample is 50 counties with published totals, of which only 14 have any obligations. Inference is reported three ways: the pre-registered robust z-test, a small-sample HC3 sandwich, and a permutation test that shuffles the encroachment variable across counties 1,000 times. The model was estimated independently in Python (statsmodels) and R (fixest) [@statsmodels; @fixest]; coefficients agree to within 2.9e−10 and standard errors to within 1.1e−05.

**Part D.** The outcome is the number of operations reporting rotational or management-intensive grazing divided by the number of operations with cattle, per county in 2022. The numerator counts all farms reporting the practice, so this is a ratio that approximates the share of cattle operations using it. It is modelled with a fractional logit (binomial GLM, logit link, robust SEs), reporting the average marginal effect of pre-period encroachment (H-D1); the change in the ratio from 2017 to 2022 is modelled by OLS with HC3 standard errors (H-D2). Controls are log beef cows, the pasture share of land in farms, average farm size, average producer age and West River. These are county aggregates and say nothing about individual farmers' choices (ecological fallacy).

# Results

## Overview

Figure 1 lists the ten pre-registered hypotheses with the test, the estimate and its interval, and whether the null hypothesis was rejected. Tree cover rose and the rise is clustered; control does not pay on grazing value alone, although a lightly infested acre loses far less than a heavily infested one; EQIP obligations are associated with earlier encroachment, but mainly through two counties; and county rotational-grazing shares show no detectable link to encroachment.

![Pre-registered hypotheses: tests, estimates and decisions.](../results/figures/fig0_hypotheses_overview.png){width=90%}

## Tree cover is spreading, and the spread is clustered (Part A)

On the main mask, statewide tree cover rose from 722,452 acres in 1990 to 901,996 acres in 2022, or from 2.33% to 2.90% of the mask area. Against the WLFW benchmark, the 1990–2022 increase (179,544 acres) is −6.5% relative to WLFW's 191,925 acres (within the 10% tolerance), but the 2022 level is 22.5% above WLFW's 736,354 acres. The gap is in the level, not the trend: WLFW's analysis area is smaller (25,414,831 acres against our 31,054,250), because it also removes cropland identified by the NASS Cropland Data Layer and historically forested land. Across counties the Pearson correlation with WLFW is 0.998 for 2022 tree acres and 0.957 for the change, but it is driven by the large Black Hills counties; the rank correlation is 0.968, and the median county differs from WLFW by 39% in level. Figure 2 compares the statewide series and the county values.

![Tree acres, this study against the WLFW benchmark: (a) statewide, (b) by county, 2022.](../results/figures/figA1_validation.png){width=90%}

Tree cover increased in 49 of 66 counties. The mean county change was 0.96 pp (bootstrap 95% CI 0.57 to 1.38), and the Wilcoxon test rejects a zero median (p = 1.7e−06). Change is spatially clustered (Moran's I = 0.436, permutation p = 0.001). LISA finds 6 high-high counties in the southeastern corner (Bon Homme, Charles Mix, Clay, Hutchinson, Lincoln, Union), 12 low-low counties, mostly in the north-central and west-central parts of the state plus two eastern counties, Brookings and Lake (Brookings, Campbell, Corson, Dewey, Haakon, Lake, Perkins, Potter, Stanley, Sully, Walworth, Ziebach), and 1 low-high county (Turner) (Figure 3, Figure 4). East and West River counties do not differ detectably (Mann–Whitney p = 0.426; difference in medians −0.11 pp, 95% CI −0.72 to 0.39); this is not evidence that they are the same, since the interval is wide (Figure 5).

The increase and the clustering are not artefacts of the Black Hills forest. Without the three Black Hills counties, tree cover still rose in 46 of 63 counties (mean 0.88 pp, Wilcoxon p = 6.5e−06; Moran's I = 0.50). With NLCD forest removed from the mask the mean change is smaller (0.36 pp, Wilcoxon p = 0.00037) — expected, because that mask again drops land that has become forest — and East and West River then differ (Mann–Whitney p = 0.013), so H-A3 is sensitive to the mask.

WLFW's estimated production losses are highest in the Black Hills and along the Missouri River (Lawrence (37,295 t); Gregory (31,219 t); Custer (29,765 t); Pennington (25,898 t)); the three Black Hills counties account for 44% of the state's 2022 loss (Figure 6). As an exploratory check, county RAP tree acres rank similarly to Census "woodland pastured" acres (Spearman ρ = 0.53 in 2017, n = 54; ρ = 0.61 in 2022, n = 43); the two measure different things — satellite canopy on all non-crop land versus farmer-reported woodland that is grazed — so a moderate correlation is expected.

![Change in tree-covered share of the analysis mask, 1990–2022.](../results/figures/map_tree_change.png){width=40%}

![LISA clusters of tree-cover change.](../results/figures/map_lisa.png){width=40%}

![Tree-cover change by county, East vs West River (H-A3).](../results/figures/figA2_east_west.png){width=90%}

![WLFW production lost to tree encroachment, 2022.](../results/figures/map_wlfw_loss.png){width=40%}

## Control rarely pays on grazing value alone (Part B)

At central values, mechanical control has a negative 20-year NPV in every region and at every infestation level. A medium-infestation acre in the Southeast region has an NPV of −$420 without EQIP and −$76 with the EQIP payment. The reason is scale: removing canopy that covers about a quarter of the acre returns a fraction of an AUM per year, worth a few dollars at $36.50 per AUM, against a treatment cost of hundreds of dollars. The Monte Carlo agrees. For medium infestation every draw has NPV ≤ 0 in every region without EQIP, and the probability of a positive NPV is at most 0.19 with EQIP (Southwest), so H-B1 is not rejected anywhere (Figure 7). The same holds at the other levels: at low infestation P(NPV > 0) is at most 0.06 without and 0.23 with EQIP, and at heavy infestation at most 0.00 without and 0.46 with EQIP.

H-B2 compares the per-acre NPV of treating a low-infestation acre with that of treating a heavy-infestation acre. It compares two different acres; it is not a model of treating an acre now versus waiting until it is heavily infested. Without EQIP, the low-infestation acre has the higher NPV in every draw and every region (for example, a mean difference of $376 per acre in the Southeast), mostly because the NRCS cost of hand removal is a fraction of the cost of clearing a heavy stand. With EQIP, which pays a fixed share of cost, the difference is clear in only some regions (Figure 8).

The EQIP payment turns a negative mechanical NPV positive in only one scenario (H-B3), and it is a knife-edge: Southeast, heavy infestation, where NPV moves from −$442.73 to $0.40 per acre, breaking even only in year 20, with a Monte Carlo flip probability of 0.46. Formally H0 is rejected, but the flip is within rounding and is not robust.

In the exploratory prescribed-fire arm (low and medium infestation; mechanical control at heavy), burning is far cheaper. Without EQIP, fire has a positive central NPV in 2 of 16 low- or medium-infestation scenarios. EQIP flips 4 scenarios from negative to positive, but none robustly: the largest Monte Carlo flip probability is 0.51. The fire budget assumes a burn removes canopy as fully as machinery, which holds for small trees but not for redcedar taller than about 6 feet [@weirnd]; for that reason fire is not applied to heavy stands.

The tornado chart (Figure 10) shows that the treatment cost, the retreatment interval and the lost production per canopy acre move NPV most ($108 and $106 swings for the last two); the ±25% treatment-cost range is an assumption, not a cited range. The grazing fee, harvest efficiency and discount rate move NPV little. An independent re-computation in R of one county's NPV (Gregory County, medium infestation) reproduces the Python result to within 1e−13 dollars; Figure 9 shows its year-by-year running total, which never reaches break-even.

![Monte Carlo NPV distributions by region, medium infestation: mechanical and fire, with and without EQIP.](../results/figures/figB1_npv_distributions.png){width=90%}

![NPV of a low- and a heavy-infestation acre by region, mechanical control (H-B2).](../results/figures/figB3_low_vs_heavy.png){width=90%}

![Cumulative discounted net benefit, Gregory County worked example.](../results/figures/figB2_gregory_breakeven.png){width=90%}

![Tornado chart: NPV sensitivity, mechanical control, medium infestation.](../results/figures/tornado_npv.png){width=40%}

## EQIP brush management is associated with earlier encroachment (Part C)

Only 14 of the 50 counties with published totals had any EQIP 314+338 obligations in FY2014–FY2023, and two counties (Charles Mix and Gregory) account for 56% of all obligations (Figure 13). In the PPML model, each additional percentage point of tree-cover gain in 1990–2012 is associated with 2.79 times as many practice obligations per acre (95% CI 1.65 to 4.71). The pre-registered robust z-test gives p = 0.00013, so H-C1 is rejected; the permutation test gives p = 0.012 (Figure 12). With only 50 counties, the permutation p is the more conservative inference, and with a small-sample HC3 sandwich the association is not significant at the 5% level (p = 0.072). The association depends on the two dominant counties: it holds when either is dropped (p = 0.033 without Gregory, 0.004 without Charles Mix) and when the Black Hills counties are dropped (p = 7e−05), but not when both are dropped (incidence rate ratio 1.28, p = 0.50; Figure 11). Dropping all 20 counties with Cook's distance above 4/n leaves only 4 counties with any obligations, and the fit is degenerate rather than informative. The negative binomial (p = 0.0041) and a version that sets suppressed counties to their lower bound (n = 66; p = 6.3e−06) agree in sign and significance; OLS on log(1 + count) is weaker (p = 0.07). Residual spatial autocorrelation is modest (Moran's I = 0.12, p = 0.08).

GPGI counties have more obligations conditional on encroachment (incidence rate ratio 6.18, CI 2.11 to 18.07), so H-C2 is formally rejected. The GPGI map is dated 2024, after the FY2014–FY2023 outcome window. The coefficient therefore shows where the initiative was drawn — around counties where brush management and burning had already been funded — and is not an effect of GPGI. Figure 14 maps the dollars obligated.

![Incidence rate ratio of pre-period encroachment across all Part C specifications.](../results/figures/figC1_specifications.png){width=90%}

![Permutation distribution of the Part C coefficient, 1,000 shuffles.](../results/figures/figC2_permutation.png){width=90%}

![Pre-period encroachment and EQIP 314+338 obligations per 1,000 acres.](../results/figures/figC3_scatter.png){width=90%}

![EQIP 314+338 dollars obligated (real 2025 $) per 1,000 acres, FY2014–FY2023.](../results/figures/map_eqip_per_1000ac.png){width=40%}

## Rotational grazing adoption is not detectably related to encroachment (Part D)

By county, the number of operations reporting rotational or management-intensive grazing ranges from 14% to 54% of the number of cattle operations in 2022 (Figure 16). The average marginal effect of pre-period encroachment on that ratio is −0.0022 per pp (95% CI −0.023 to 0.018; n = 40, because beef-cow counts are withheld in some counties; Figure 15), and the change from 2017 to 2022 is likewise unrelated (H-D2 not rejected; n = 49). With all 66 counties and cattle inventory as the control, the estimate is also near zero (0.0016, CI −0.015 to 0.019). The intervals rule out large associations but not small ones, and county ratios say nothing about which operators adopt.

![Rotational-grazing share and pre-period encroachment, with the fitted fractional-logit curve.](../results/figures/figD1_adoption.png){width=90%}

![Operations reporting rotational or management-intensive grazing per cattle operation, 2022.](../results/figures/map_rotgraze_share_2022.png){width=40%}

## Summary of hypothesis tests

Pre-registered hypotheses, tests and decisions (α = 0.05); rows marked "exploratory" are not pre-registered. Part B rows summarize the eight SDSU regions; effects and 95% intervals for every row are in `results/tables/hypothesis_outcomes.csv`.

```{=typst}
#show figure.where(kind: table): set block(breakable: true)
```

| H | Variant | Test | Statistic | p | Decision |
|---|---|---|---|---|---|
| H-A1 | main | Wilcoxon signed-rank, one-sided | W+ = 1832.0000 | 1.73e−06 | Reject H0 |
| H-A2 | main | Global Moran's I, permutation | Moran's I = 0.4364 | 0.001 | Reject H0 |
| H-A3 | main | Mann–Whitney U | U (West) = 425.0000 | 0.426 | Fail to reject H0 (not evidence of no effect) |
| H-B1 | mechanical (314), medium infestation, without EQIP | Monte Carlo: P(NPV ≤ 0) < α | P(NPV>0) 0.000–0.000 across 8 regions | — | Fail to reject H0 in every region (all draws NPV ≤ 0) |
| H-B1 | mechanical (314), medium infestation, with EQIP | Monte Carlo: P(NPV ≤ 0) < α | P(NPV>0) 0.000–0.190 across 8 regions | — | Fail to reject H0 in every region (not evidence of no effect) |
| H-B1 | exploratory: prescribed fire (338; heavy uses 314), medium infestation, without EQIP | Monte Carlo: P(NPV ≤ 0) < α | P(NPV>0) 0.000–0.400 across 8 regions | — | Fail to reject H0 in every region (not evidence of no effect) |
| H-B1 | exploratory: prescribed fire (338; heavy uses 314), medium infestation, with EQIP | Monte Carlo: P(NPV ≤ 0) < α | P(NPV>0) 0.000–0.831 across 8 regions | — | Fail to reject H0 in every region (not evidence of no effect) |
| H-B2 | mechanical (314), without EQIP | Monte Carlo: P(low − heavy ≤ 0) < α | P(diff>0) 1.000–1.000 | — | Reject H0 in 8 of 8 regions |
| H-B2 | mechanical (314), with EQIP | Monte Carlo: P(low − heavy ≤ 0) < α | P(diff>0) 0.414–1.000 | — | Reject H0 in 3 of 8 regions |
| H-B2 | exploratory: prescribed fire (338; heavy uses 314), without EQIP | Monte Carlo: P(low − heavy ≤ 0) < α | P(diff>0) 1.000–1.000 | — | Reject H0 in 8 of 8 regions |
| H-B2 | exploratory: prescribed fire (338; heavy uses 314), with EQIP | Monte Carlo: P(low − heavy ≤ 0) < α | P(diff>0) 0.505–1.000 | — | Reject H0 in 3 of 8 regions |
| H-B3 | mechanical (314) | Sign flip at central values | 1 of 24 region × infestation scenarios flip | — | Reject H0 at central values — knife-edge (flip within rounding); not robust (Monte Carlo flip probability ≤ 0.46) |
| H-B3 | exploratory: prescribed fire (338; heavy uses 314) | Sign flip at central values | 4 of 24 region × infestation scenarios flip | — | Reject H0 at central values; not robust (Monte Carlo flip probability ≤ 0.51) |
| H-C1 | main model (with GPGI) | PPML, robust z-test | z = 3.825; permutation p = 0.012 (more conservative, n = 50) | 0.000131 | Reject H0 |
| H-C1 | robustness: model without GPGI | PPML, robust z-test | z = 3.342 | 0.000832 | Reject H0 |
| H-C2 | corr(GPGI, encroachment) = 0.093 | PPML, one-sided z-test | z = 3.324 | 0.000443 | Reject H0 |
| H-D1 | main (share of cattle operations, 2022) | Fractional logit, AME z-test | z = -0.208 | 0.835 | Fail to reject H0 (not evidence of no association) |
| H-D2 | OLS on change 2017→2022 | OLS (HC3), t-test | t = 0.045 | 0.964 | Fail to reject H0 (not evidence of no association) |

# Limitations

First, the partial budget values only forage, at the rental value of grazing (the NASS grazing fee). It leaves out reduced wildfire risk, wildlife habitat, land value and slowing spread to neighbouring land, so it understates the full benefit of control, and it does not model deferment of grazing after treatment or the timing of treatment. Second, forage loss per acre of canopy is taken from WLFW's modelled yield gaps, which are not field measurements, and the retreatment interval and recovery time are assumptions tested only in sensitivity analysis. Third, the Part C sample is not random: the 16 counties with suppressed EQIP totals are likely low-activity counties (NRCS suppresses small cells), so dropping them removes mostly low or zero counts; the association also rests on two counties, and NRCS targeting means it cannot be read as an effect. Fourth, the analysis mask is based on NLCD 2021 and keeps forest, so it includes the Black Hills; land that was rangeland in 1990 but cropland by 2021 is excluded; and our tree-cover level is 22.5% above WLFW's because the masks differ. Fifth, Part D uses county ratios with withheld values; it cannot speak to farmer-level decisions. Finally, the NRCS payment schedule used is the one published on the access date; the tool does not state its fiscal year.

# Implications for farm-level research

The results point to where farm-level data would add most. The partial budgets show that the private case for control depends on things county data cannot see: the actual canopy and tree size on a treated pasture, how fast grass recovers after treatment, how often retreatment is needed, and what grazing is worth to a particular operation. Post-treatment forage measurements would replace the modelled yield gap and the assumed recovery time with observed values, and partial budgets could then be run per ranch rather than per region, including the timing question this study does not model — whether treating an acre early is cheaper than treating it later. Part C shows that EQIP obligations are associated with counties where tree cover increased in 1990–2012, and are concentrated in two of them; it does not show whether that funding came early or late in the encroachment process. A producer survey could ask why ranchers do or do not treat: whether they see young stands as a problem, how they weigh treatment cost against forage, and how cost-share rules affect their choice of method and timing. County Census ratios cannot answer these questions, because they average over operators and suppress small counties; a farm-level survey can link each respondent's practices, encroachment level, herd and attitudes, which is what an adoption model needs.

# References {.unnumbered}

::: {#refs}
:::
