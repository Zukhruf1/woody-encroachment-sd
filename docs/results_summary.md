# Results in plain words

These are the ten hypotheses registered before estimation (`docs/hypotheses.md`): what each tested, what came out,
and what it means. Full statistics are in `results/tables/hypothesis_outcomes.csv`, and Figure 1 of the report
(`results/figures/fig0_hypotheses_overview.png`) shows them on one page. "Not rejected" means the data could not rule
out the null hypothesis. It does not show the null is true.

## Part A: how much tree cover has spread

**H-A1. Did tree cover rise between 1990 and 2022?** Yes. Tree cover rose in 49 of the 66 counties, and the mean county
share of non-crop land under trees went up by 0.96 percentage points (95% CI 0.57 to 1.38; Wilcoxon p < 0.001). This
holds without the Black Hills counties and without NLCD forest.

**H-A2. Is the spread clustered?** Yes. Neighbouring counties change together (Moran's I = 0.44, permutation
p = 0.001). The main hot spot is six counties in the southeastern corner.

**H-A3. Do East and West River counties differ?** Not detectably (Mann–Whitney p = 0.43). The interval is wide, and
the two sides do differ once forest is removed from the mask, so this result depends on the mask.

## Part B: does control pay, counting grazing only?

**H-B1. Is the 20-year return on removing trees positive?**
- For machinery at medium infestation, no. Every Monte Carlo draw is negative in every region without EQIP, and
  the chance of a positive return is at most 0.19 even with the EQIP payment.
- Prescribed fire (exploratory) comes closer to break-even.
- A few dollars a year of extra grazing cannot repay a treatment that costs hundreds of dollars an acre.

**H-B2. Does a lightly infested acre pay better than a heavily infested one?** Yes. Without EQIP the gap is $376 to
$506 per acre across the eight regions, because hand removal of young trees costs a fraction of clearing a heavy
stand. With EQIP the gap is clear in only 3 of 8 regions. This compares two different acres; it is not a test of
treating the same acre early or late.

**H-B3. Does the EQIP payment ever turn a loss into a gain?**
- For machinery, formally yes, in 1 of 24 region-by-infestation scenarios (Southeast, heavy). But the gain is
  about 40 cents an acre and occurs in under half the Monte Carlo draws, so it is a knife-edge, not a robust
  result.
- For fire, EQIP flips 4 scenarios, none robustly.

## Part C: where does EQIP brush-management money go?

**H-C1. Do EQIP brush-management and burning obligations follow earlier encroachment (1990–2012)?**
- Yes as an association. Each extra percentage point of earlier tree-cover gain goes with 2.79 times as many
  obligations per acre (95% CI 1.65 to 4.71).
- With only 50 counties, the more conservative tests are weaker: the permutation p is 0.012, and the
  small-sample HC3 test gives p = 0.072.
- The result rests on two counties, Charles Mix and Gregory, which hold 56% of all obligations. It survives
  dropping either one but not both (IRR 1.28, p = 0.50).
- This is where NRCS has spent, not an effect of spending.

**H-C2. Do counties eligible for the Great Plains Grassland Initiative get more?** Formally yes (IRR 6.18). But the
eligibility map dates from 2024, after the 2014–2023 spending window. So the coefficient shows that the initiative
was drawn around counties already receiving this money, not that it caused more.

## Part D: is rotational grazing linked to encroachment?

**H-D1. Is the county share of cattle operations using rotational or management-intensive grazing (2022) related to
earlier encroachment?** Not detectably. The average marginal effect is −0.002 per percentage point (95% CI −0.023 to
0.018; n = 40).

**H-D2. Is the change in that share from 2017 to 2022 related to it?** Not detectably (coefficient 0.0008, 95% CI
−0.033 to 0.034; n = 49).

These are county averages. They cannot say which ranchers adopt or why.

## Taken together

Trees are spreading, unevenly, and fastest in the southeast. On grazing value alone, removing established trees does
not pay, while catching them early costs far less. Federal cost-share for control has gone mostly to two counties
where trees spread early. County data show no link between rotational grazing and encroachment.
