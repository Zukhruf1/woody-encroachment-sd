# Hypotheses

The study tests ten hypotheses, each with a fixed test and decision rule. α = 0.05 throughout. Effect sizes are
reported with 95% intervals. Failing to reject H0 is not evidence of no effect, and the report says so. Analyses
beyond these ten (for example the prescribed-fire cost set) are labelled *exploratory*.

Results for every hypothesis are in `results/tables/hypothesis_outcomes.csv`; a plain-words summary is in
`docs/results_summary.md`.

## Part A (spatial)

- **H-A1.** H0: the median county change in tree-covered share of rangeland, 1990→2022, = 0. H1: > 0. Test: one-sided Wilcoxon signed-rank (n = 66) plus the mean change with a bootstrap 95% CI.
- **H-A2.** H0: there is no spatial autocorrelation in county tree cover change (Moran's I = 0). H1: I > 0 (clustered spread, the "green glacier"). Test: global Moran's I, queen contiguity, 999 permutations, plus a LISA cluster map.
- **H-A3.** H0: East and West River counties have the same distribution of change. H1: they differ. Test: two-sided Mann–Whitney U.

## Part B (economic decision rule; Monte Carlo draws whose ranges come only from cited sources)

- **H-B1.** H0: the 20-year NPV per treated acre of control is ≤ 0. H1: > 0. Report P(NPV > 0) by region, with and without the EQIP payment.
- **H-B2.** H0: NPV per acre is the same when control starts at low vs. high infestation. H1: it is higher at low infestation. Use the NRCS SD infestation-level cost scenarios for practice 314 (low / medium / heavy). Report the difference and P(difference > 0).
- **H-B3.** H0: the EQIP payment never changes the sign of NPV in any region × infestation scenario. H1: it turns NPV from negative to positive in at least one. List the scenarios that flip.

## Part C (econometrics; association, not causal effect)

- **H-C1.** H0: β_enc = 0, meaning EQIP 314+338 contracts (FY2014→latest) are not associated with **pre-period** encroachment (tree cover change 1990→2012), conditional on controls. H1: β_enc ≠ 0, with an expected sign of > 0. Test: z-test on the PPML coefficient with robust SEs, reporting the IRR and its 95% CI.
- **H-C2.** H0: GPGI-eligible counties get the same contracts as other counties, conditional on encroachment and controls. H1: they get more. If |corr(GPGI, encroachment)| > 0.7, report H-C2 as not separately identifiable and do not test it.

## Part D (adoption, county aggregates)

- **H-D1.** H0: the county share of cattle operations practicing rotational/management-intensive grazing (Census 2022) is not associated with pre-period encroachment (1990→2012 tree cover change), conditional on controls. H1: it is associated (two-sided; there is no strong prior on the sign). Test: fractional logit (GLM binomial family, logit link, robust SEs), reporting the average marginal effect and its 95% CI.
- **H-D2.** H0: the change in that share from 2017 to 2022 is not associated with pre-period encroachment. H1: it is associated (two-sided). Test: OLS on the change, with HC3 robust SEs.
- Interpretation rule: these are county aggregates, so they say nothing about individual farmers' decisions (ecological fallacy). This is stated in the report.

## Why the pre-period regressor

Control removes trees, so same-period tree cover change is partly an *outcome* of the contracts. That reverse causality would bias β toward zero. Parts C and D therefore use 1990→2012 change as the encroachment regressor.

## Model specifications

- Part C main: PPML, outcome = EQIP 314+338 contract count FY2014→latest; exposure = rangeland acres; regressors = pre-period tree cover change (1990→2012, percentage points of rangeland), 1990 tree cover share, log rangeland acres, cattle per rangeland acre, West River dummy, GPGI dummy; robust (HC) SEs.
- Part D main: fractional logit; outcome = 2022 share of cattle operations practicing rotational/MIG grazing; regressor = pre-period change; controls = log beef cows, pasture share of land in farms, average farm size, average operator age, West River.
- Part B: 20-year horizon, 5% real discount rate, ≥10,000 Monte Carlo draws with fixed seed.

## Definitions set by the data

The data sources fixed three definitions that the hypotheses above leave open. Details and evidence are in
`docs/decisions.md`.

**(a) Part C outcome = EQIP practice obligations, FY2014–FY2023.** The NRCS Financial Assistance Program dataset
(`financial-assistance-data.zip`, posted 2023-08) reports county × practice × fiscal year *practice counts* and dollars
obligated. It has no contract counts and no acres by practice. The Part C outcome is therefore the number of EQIP
practice 314 + 338 obligations per county, FY2014–FY2023 (the latest year in the file; FY2023 may be partial).
Dollars obligated are an appendix outcome. "Contracts" in H-C1 and H-C2 is read as "practice obligations".

**(b) H-B2 "low infestation" = NRCS South Dakota practice 314 scenario "Manual Control, Hand Application".** The
payment schedule lists Medium and Heavy infestation scenarios but none labelled Low. NRCS describes the hand
application scenario as for stands "in the early phases of invasions", so it represents low infestation. Medium =
"Mechanical Control for Large Shrubs, Medium Infestation"; Heavy = "Mechanical Control for Large Shrubs, Heavy
Infestations". The small-shrub pair is a sensitivity check.

**(c) Analysis mask.** NLCD 2021 classes 52 and 71 (shrub/scrub and grassland) cannot serve as the mask: pixels that
trees have encroached on enough are classed as NLCD forest (41–43) by 2021 and leave the mask, so it removes
encroachment by construction (it yields a negative 1990→2022 statewide tree-cover change). The main mask follows
Working Lands for Wildlife (WLFW): all NLCD 2021 land except open water (11), developed land (21–24) and cultivated
crops (82). WLFW also removes LANDFIRE "historically forested" biophysical settings. That step was processed and
tested: it moves the measure away from the WLFW benchmark (county correlation with WLFW 2022 tree acres falls from
0.998 to 0.769; statewide 2022 tree acres go from +22.5% to −56.8% of WLFW), because LANDFIRE classes the bur-oak and
floodplain woodland along the Missouri as historically forested. It is therefore reported as a sensitivity check, as
is the NLCD 52/71 mask. The choice rests on the benchmark comparison only, not on any hypothesis test. Hypotheses
H-A1–A3, H-C1, H-D1 and H-D2 use tree-cover measures under the main mask.
