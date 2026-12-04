# Pre-registered hypotheses

Registered 2026-11-26, before any data download or estimation, and kept unchanged since. Two edits were made for this public release: a reference to an internal planning document was removed from one heading, and a short parenthetical phrase after "H-B2" that referred to an external project was redacted and marked as such. The timestamped development history that shows the registration preceding estimation is not part of this release and is available from the author on request.

Global rules: α = 0.05. Effect sizes are reported with 95% CIs. Failing to reject H0 is not evidence of no effect, and the report says so. Hypotheses are never changed after seeing results. Any additional analysis is labeled *exploratory*.

## Part A (spatial)

- **H-A1.** H0: the median county change in tree-covered share of rangeland, 1990→2022, = 0. H1: > 0. Test: one-sided Wilcoxon signed-rank (n = 66) plus the mean change with a bootstrap 95% CI.
- **H-A2.** H0: there is no spatial autocorrelation in county tree cover change (Moran's I = 0). H1: I > 0 (clustered spread, the "green glacier"). Test: global Moran's I, queen contiguity, 999 permutations, plus a LISA cluster map.
- **H-A3.** H0: East and West River counties have the same distribution of change. H1: they differ. Test: two-sided Mann–Whitney U.

## Part B (economic decision rule; Monte Carlo draws whose ranges come only from cited sources)

- **H-B1.** H0: the 20-year NPV per treated acre of control is ≤ 0. H1: > 0. Report P(NPV > 0) by region, with and without the EQIP payment.
- **H-B2** [phrase redacted for this release]. H0: NPV per acre is the same when control starts at low vs. high infestation. H1: it is higher at low infestation. Use the NRCS SD infestation-level cost scenarios for practice 314 (low / medium / heavy). Report the difference and P(difference > 0).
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

## Model specifications fixed in advance

- Part C main: PPML, outcome = EQIP 314+338 contract count FY2014→latest; exposure = rangeland acres; regressors = pre-period tree cover change (1990→2012, percentage points of rangeland), 1990 tree cover share, log rangeland acres, cattle per rangeland acre, West River dummy, GPGI dummy; robust (HC) SEs.
- Part D main: fractional logit; outcome = 2022 share of cattle operations practicing rotational/MIG grazing; regressor = pre-period change; controls = log beef cows, pasture share of land in farms, average farm size, average operator age, West River.
- Part B: 20-year horizon, 5% real discount rate, ≥10,000 Monte Carlo draws with fixed seed.

---

## Addendum — Data-forced deviations (decided before estimation)

Added 2026-11-27, after data inspection and before any Part A, B, C or D estimation. The registered text above is unchanged. Each deviation is forced by what the data sources contain; none was chosen after seeing a test result. Details and evidence are in docs/decisions.md.

**(a) H-C1 / H-C2 outcome = EQIP practice count, window FY2014–FY2023.** The NRCS Financial Assistance Program dataset (D9, `financial-assistance-data.zip`, posted 2023-08) reports county × practice × fiscal year *practice counts* and dollars obligated. It has no contract counts and no acres by practice (contracts and treated acres exist only without the practice dimension). The Part C outcome is therefore the number of EQIP practice 314 + 338 obligations per county, FY2014–FY2023 (the latest year in the file; FY2023 may be partial). Dollars obligated are the appendix outcome as registered. "Contracts" in H-C1/H-C2 is read as "practice obligations".

**(b) H-B2 "low infestation" = NRCS SD practice 314 scenario "Manual Control, Hand Application".** The SD EQIP payment schedule (D10) lists Medium and Heavy infestation scenarios but no scenario labelled Low. The Manual Control, Hand Application scenario is described by NRCS as for stands "in the early phases of invasions" and "the very early phases of woody … encroachment", so it represents low infestation. Medium = "Mechanical Control for Large Shrubs, Medium Infestation"; Heavy = "Mechanical Control for Large Shrubs, Heavy Infestations". The small-shrub medium/heavy pair is a sensitivity check.

**(c) Rangeland mask.** The registered data plan (D6) named NLCD 2021 classes 52/71 as the rangeland mask. That mask is endogenous to the outcome: pixels that trees encroach on enough are classed as NLCD forest (41–43) by 2021 and leave the mask, so it mechanically removes encroachment (it yields a negative 1990→2022 statewide tree-cover change). Main mask = WLFW-style: all NLCD 2021 land except open water (11), developed (21–24) and cultivated crops (82), minus LANDFIRE BpS "historically forested" land, as WLFW defines its analysis area. If LANDFIRE cannot be processed within the timebox, the main mask is the WLFW-style mask without the BpS step. NLCD 52/71 is kept as a documented comparison only.

**(c2) Added 2026-11-27, still before any Part A–D estimation: the BpS step is dropped from the main mask.** LANDFIRE LF2016 Remap BPS was processed. Removing its historically forested groups (Conifer, Hardwood, Hardwood-Conifer) moves the measure away from the WLFW benchmark instead of toward it: county correlation with WLFW 2022 tree acres falls from 0.998 (no BpS step) to 0.769, and statewide 2022 tree acres from +22.5% to −56.8% of WLFW. LF2016 BpS classes the bur-oak and floodplain woodland along the Missouri as historically forested; WLFW does not document which BpS version or classes it removes. Main mask = WLFW-style NLCD rule without BpS (the stated fallback). The BpS masks are reported as sensitivity checks. This uses only the benchmark comparison (a measurement-validation step), not any hypothesis test. Hypotheses H-A1–A3, H-C1, H-D1, H-D2 use tree-cover measures under the main mask.
