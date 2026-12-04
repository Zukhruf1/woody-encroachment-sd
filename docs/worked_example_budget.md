# Worked example: the partial budget for Gregory County

This file walks through Part B for one county and checks the main (Python) result with a separate calculation written in R (`src/03_analysis/partB_check.R`). The R script reads only the cleaned data files and `data/raw/params/parameters.csv`; it does not reuse any Part B code. Every number below is printed by that R script.

## What a partial budget is
A partial budget lists only what *changes* when a rancher adopts a practice:
1. **Added returns**: more grazing after trees are removed.
2. **Reduced costs**: none here.
3. **Added costs**: the treatment now, plus a cheap follow-up treatment every 10 years so the trees do not come back.
4. **Reduced returns**: none modelled (the 314 scenarios do not require resting the pasture). This is a limitation.

Net benefit each year = added returns minus added costs. Money later is worth less than money now, so year *t* is divided by (1 + 0.05)^t (a 5% real rate, the midpoint of OMB Circular A-4's 3% and 7%). The sum over years 0 to 20 is the **net present value (NPV)**. The **break-even year** is the first year the running total turns positive.

## Inputs for Gregory County (mechanical control, medium infestation, no EQIP payment)
| Input | Value | Where it comes from |
|---|---|---|
| Lost grass production per acre of tree canopy (beta) | 2,680.90 lb | WLFW county table: 31,219.25 tons lost in 2022 x 2,000 / (29,763.45 - 6,473.28) acres of new tree cover since 1990 |
| Tree canopy on a medium-infestation acre (c0) | 0.2572 | RAP 2022, South Central region: middle third of pixels with at least 10% tree cover |
| Yearly tree-cover growth without control (g) | 0.0515 | RAP tree acres in Gregory, 7,080.29 (1990) to 35,266.48 (2022), compound yearly rate |
| Share of grass the cattle actually eat | 0.25 | NRCS North Dakota R1810 (season-long rangeland) |
| Pounds of forage in one AUM | 780 | SDSU Extension S-0013-51 (26 lb a day x 30 days) |
| Value of one AUM | $36.50 | NASS South Dakota grazing fee per animal unit per month, 2025 |
| Treatment cost in year 0 | $458.61 per acre | NRCS SD 314 "Mechanical Control for Large Shrubs, Medium Infestation" |
| Follow-up every 10 years | $77.30 per acre | NRCS SD 314 "Manual Control, Hand Application" |
| Years for grass to recover fully | 3 | assumption (tested from 1 to 5 years) |

## The calculation, year by year (printed by the R script)
Forage gained = beta x canopy without control x ramp. AUM = forage x 0.25 / 780. Added returns = AUM x $36.50.

| t | canopy without control | ramp | forage gained (lb) | AUM | added returns ($) | added costs ($) | net ($) | discount factor | present value ($) | running total ($) |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0.2572 | 0.00 | 0.00 | 0.0000 | 0.00 | 458.61 | -458.61 | 1.0000 | -458.61 | -458.61 |
| 1 | 0.2704 | 0.33 | 241.65 | 0.0775 | 2.83 | 0.00 | 2.83 | 0.9524 | 2.69 | -455.92 |
| 2 | 0.2843 | 0.67 | 508.17 | 0.1629 | 5.94 | 0.00 | 5.94 | 0.9070 | 5.39 | -450.53 |
| 3 | 0.2990 | 1.00 | 801.48 | 0.2569 | 9.38 | 0.00 | 9.38 | 0.8638 | 8.10 | -442.43 |
| 4 | 0.3143 | 1.00 | 842.72 | 0.2701 | 9.86 | 0.00 | 9.86 | 0.8227 | 8.11 | -434.31 |
| 5 | 0.3305 | 1.00 | 886.09 | 0.2840 | 10.37 | 0.00 | 10.37 | 0.7835 | 8.12 | -426.19 |
| 6 | 0.3475 | 1.00 | 931.68 | 0.2986 | 10.90 | 0.00 | 10.90 | 0.7462 | 8.13 | -418.06 |
| 7 | 0.3654 | 1.00 | 979.62 | 0.3140 | 11.46 | 0.00 | 11.46 | 0.7107 | 8.14 | -409.91 |
| 8 | 0.3842 | 1.00 | 1,030.03 | 0.3301 | 12.05 | 0.00 | 12.05 | 0.6768 | 8.16 | -401.76 |
| 9 | 0.4040 | 1.00 | 1,083.03 | 0.3471 | 12.67 | 0.00 | 12.67 | 0.6446 | 8.17 | -393.59 |
| 10 | 0.4248 | 1.00 | 1,138.76 | 0.3650 | 13.32 | 77.30 | -63.98 | 0.6139 | -39.28 | -432.87 |
| 11 | 0.4466 | 1.00 | 1,197.35 | 0.3838 | 14.01 | 0.00 | 14.01 | 0.5847 | 8.19 | -424.68 |
| 12 | 0.4696 | 1.00 | 1,258.96 | 0.4035 | 14.73 | 0.00 | 14.73 | 0.5568 | 8.20 | -416.48 |
| 13 | 0.4938 | 1.00 | 1,323.74 | 0.4243 | 15.49 | 0.00 | 15.49 | 0.5303 | 8.21 | -408.26 |
| 14 | 0.5192 | 1.00 | 1,391.86 | 0.4461 | 16.28 | 0.00 | 16.28 | 0.5051 | 8.22 | -400.04 |
| 15 | 0.5459 | 1.00 | 1,463.48 | 0.4691 | 17.12 | 0.00 | 17.12 | 0.4810 | 8.24 | -391.81 |
| 16 | 0.5740 | 1.00 | 1,538.78 | 0.4932 | 18.00 | 0.00 | 18.00 | 0.4581 | 8.25 | -383.56 |
| 17 | 0.6035 | 1.00 | 1,617.96 | 0.5186 | 18.93 | 0.00 | 18.93 | 0.4363 | 8.26 | -375.30 |
| 18 | 0.6346 | 1.00 | 1,701.21 | 0.5453 | 19.90 | 0.00 | 19.90 | 0.4155 | 8.27 | -367.03 |
| 19 | 0.6672 | 1.00 | 1,788.75 | 0.5733 | 20.93 | 0.00 | 20.93 | 0.3957 | 8.28 | -358.75 |
| 20 | 0.7016 | 1.00 | 1,880.79 | 0.6028 | 22.00 | 0.00 | 22.00 | 0.3769 | 8.29 | -350.46 |

**NPV from R: $-350.46 per acre. NPV from the Python Part B script: $-350.46 per acre. Difference: $1.14e-13.**

## What it means
A medium-infestation acre has about 26% tree canopy. Removing it brings back roughly 0.60 AUM a year once the grass has recovered, worth about $22.00 at the 2025 grazing fee. That is a few dollars a year against a $458.61 up-front cost, so over 20 years the NPV is negative.
Treating a lightly infested acre by hand ($77.30 per acre) loses much less money than treating a heavily infested acre with machinery. That comparison of two different acres is hypothesis H-B2; the model does not compare treating the same acre now with treating it later, so it is not a statement about timing.
This budget values grazing only, at its rental value. It leaves out wildfire risk, wildlife habitat, land value and slowing spread onto neighbouring land, so it understates the full benefit of control.
