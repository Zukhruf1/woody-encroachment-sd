# Scorecard check V3 (Part B): independent recomputation in R of the 20-year
# NPV per treated acre for Gregory County (FIPS 46053; South Central region;
# mechanical control; medium infestation; no EQIP; central values), directly
# from data/clean inputs and data/raw/params/parameters.csv. Shares no code
# with partB_budget.py. Writes results/tables/partB_hand_check.csv (npv_script
# from Python's partB_gregory_script.csv, npv_hand from this script),
# results/tables/partB_check_R_years.csv and docs/worked_example_budget.md.
args <- commandArgs(trailingOnly = FALSE)
script <- sub("--file=", "", args[grep("--file=", args)])
root <- normalizePath(file.path(dirname(script), "..", ".."))
cl <- function(f) file.path(root, "data", "clean", f)

# ---- documented central values (decision log D-026 ... D-031)
params <- read.csv(file.path(root, "data", "raw", "params", "parameters.csv"))
param <- function(name) {
  v <- params$central[params$parameter == name]
  stopifnot(length(v) == 1)
  v
}
he <- param("harvest_efficiency")
lb_aum <- param("lb_per_aum")
rate <- param("discount_rate")
k_retreat <- param("retreatment_interval_yr")
ramp_yr <- param("recovery_ramp_yr")
horizon <- param("horizon_yr")
thresh <- param("encroached_threshold_pct")

panel <- read.csv(cl("county_panel.csv"), colClasses = c(fips = "character"))
g <- panel[panel$fips == "46053", ]
stopifnot(nrow(g) == 1, g$county_name == "Gregory")
beta <- g$wlfw_loss_tons_2022 * 2000 /
  (g$wlfw_tree_ac_2022 - g$wlfw_tree_ac_1990)
growth <- (g$tree_ac_2022 / g$tree_ac_1990)^(1 / 32) - 1

# canopy of a medium-infestation acre: middle third (by pixel count) of
# encroached pixels (cover >= threshold), RAP 2022, main mask, all counties of
# Gregory's SDSU region
h <- read.csv(cl("rap_tree_hist.csv"), colClasses = c(fips = "character"))
reg_fips <- panel$fips[panel$sdsu_region == g$sdsu_region]
keep <- h$mask == "main" & h$year == 2022 & h$fips %in% reg_fips &
  h$tree_cover_pct >= thresh
e <- aggregate(n_pixels ~ tree_cover_pct, data = h[keep, ], FUN = sum)
e <- e[order(e$tree_cover_pct), ]
cum <- cumsum(e$n_pixels) / sum(e$n_pixels)
q1 <- which(cum >= 1 / 3)[1]
q2 <- which(cum >= 2 / 3)[1]
mid <- e[(q1 + 1):q2, ]
c0 <- sum(mid$tree_cover_pct * mid$n_pixels) / sum(mid$n_pixels) / 100

fee <- read.csv(cl("nass_grazing_fee_state.csv"))
defl <- read.csv(cl("deflator.csv"))
price <- fee$graze_usd_per_aum_nominal[fee$year == 2025] *
  defl$to_usd_2025[defl$year == 2025]
sc <- read.csv(cl("nrcs_scenarios_314_338.csv"))
scenario_cost <- function(name) {
  sc$cost_usd_per_unit[sc$practice == 314 & sc$scenario_name == name]
}
cost <- scenario_cost("Mechanical Control for Large Shrubs, Medium Infestation")
maint <- scenario_cost("Manual Control, Hand Application")
stopifnot(length(cost) == 1, length(maint) == 1, length(price) == 1)

# ---- year-by-year calculation
yrs <- 0:horizon
canopy <- pmin(1, c0 * (1 + growth)^yrs)
ramp <- ifelse(yrs == 0, 0, pmin(1, yrs / ramp_yr))
forage <- beta * canopy * ramp
aum <- forage * he / lb_aum
ret <- aum * price
costs <- ifelse(yrs == 0, cost, 0) +
  ifelse(yrs > 0 & yrs %% k_retreat == 0 & yrs < horizon, maint, 0)
net <- ret - costs
dfac <- 1 / (1 + rate)^yrs
pv <- net * dfac
npv_hand <- sum(pv)
tab <- data.frame(
  t = yrs, canopy = canopy, ramp = ramp, forage_lb = forage, aum = aum,
  added_returns = ret, added_costs = costs, net = net,
  discount_factor = dfac, present_value = pv, running_total = cumsum(pv)
)
tables <- file.path(root, "results", "tables")
write.csv(tab, file.path(tables, "partB_check_R_years.csv"), row.names = FALSE)

py <- read.csv(file.path(tables, "partB_gregory_script.csv"))
out <- data.frame(
  county = "Gregory", fips = "46053", cost_set = "mechanical",
  infestation = "medium", eqip = FALSE, npv_script = py$npv_script,
  npv_hand = npv_hand, abs_diff = abs(py$npv_script - npv_hand),
  implementation_script = "Python src/03_analysis/partB_budget.py",
  implementation_hand = "R src/03_analysis/partB_check.R"
)
write.csv(out, file.path(tables, "partB_hand_check.csv"), row.names = FALSE)

# ---- worked example (docs/worked_example_budget.md)
f2 <- function(x) formatC(x, format = "f", digits = 2, big.mark = ",")
rows <- sprintf(
  "| %d | %.4f | %.2f | %s | %.4f | %s | %s | %s | %.4f | %s | %s |",
  tab$t, tab$canopy, tab$ramp, f2(tab$forage_lb), tab$aum,
  f2(tab$added_returns), f2(tab$added_costs), f2(tab$net),
  tab$discount_factor, f2(tab$present_value), f2(tab$running_total)
)
md <- c(
  "# Worked example: the partial budget for Gregory County",
  "",
  paste0(
    "This file walks through Part B for one county and checks the main ",
    "(Python) result with a separate calculation written in R ",
    "(`src/03_analysis/partB_check.R`). The R script reads only the cleaned ",
    "data files and `data/raw/params/parameters.csv`; it does not reuse any ",
    "Part B code. Every number below is printed by that R script."
  ),
  "",
  "## What a partial budget is",
  "A partial budget lists only what *changes* when a rancher adopts a practice:",
  "1. **Added returns**: more grazing after trees are removed.",
  "2. **Reduced costs**: none here.",
  sprintf(paste0(
    "3. **Added costs**: the treatment now, plus a cheap follow-up treatment ",
    "every %d years so the trees do not come back."
  ), k_retreat),
  paste0(
    "4. **Reduced returns**: none modelled (the 314 scenarios do not require ",
    "resting the pasture). This is a limitation."
  ),
  "",
  sprintf(paste0(
    "Net benefit each year = added returns minus added costs. Money later is ",
    "worth less than money now, so year *t* is divided by (1 + %.2f)^t (a 5%% ",
    "real rate, the midpoint of OMB Circular A-4's 3%% and 7%%). The sum over ",
    "years 0 to %d is the **net present value (NPV)**. The **break-even ",
    "year** is the first year the running total turns positive."
  ), rate, horizon),
  "",
  paste0(
    "## Inputs for Gregory County (mechanical control, medium infestation, ",
    "no EQIP payment)"
  ),
  "| Input | Value | Where it comes from |",
  "|---|---|---|",
  sprintf(paste0(
    "| Lost grass production per acre of tree canopy (beta) | %s lb | WLFW ",
    "county table: %s tons lost in 2022 x 2,000 / (%s - %s) acres of new ",
    "tree cover since 1990 |"
  ), f2(beta), f2(g$wlfw_loss_tons_2022), f2(g$wlfw_tree_ac_2022),
  f2(g$wlfw_tree_ac_1990)),
  sprintf(paste0(
    "| Tree canopy on a medium-infestation acre (c0) | %.4f | RAP 2022, %s ",
    "region: middle third of pixels with at least %d%% tree cover |"
  ), c0, g$sdsu_region, as.integer(thresh)),
  sprintf(paste0(
    "| Yearly tree-cover growth without control (g) | %.4f | RAP tree acres ",
    "in Gregory, %s (1990) to %s (2022), compound yearly rate |"
  ), growth, f2(g$tree_ac_1990), f2(g$tree_ac_2022)),
  sprintf(paste0(
    "| Share of grass the cattle actually eat | %.2f | NRCS North Dakota ",
    "R1810 (season-long rangeland) |"
  ), he),
  sprintf(paste0(
    "| Pounds of forage in one AUM | %d | SDSU Extension S-0013-51 ",
    "(26 lb a day x 30 days) |"
  ), as.integer(lb_aum)),
  sprintf(paste0(
    "| Value of one AUM | $%s | NASS South Dakota grazing fee per animal ",
    "unit per month, 2025 |"
  ), f2(price)),
  sprintf(paste0(
    "| Treatment cost in year 0 | $%s per acre | NRCS SD 314 \"Mechanical ",
    "Control for Large Shrubs, Medium Infestation\" |"
  ), f2(cost)),
  sprintf(paste0(
    "| Follow-up every %d years | $%s per acre | NRCS SD 314 \"Manual ",
    "Control, Hand Application\" |"
  ), k_retreat, f2(maint)),
  sprintf(paste0(
    "| Years for grass to recover fully | %d | assumption (tested from 1 to ",
    "5 years) |"
  ), as.integer(ramp_yr)),
  "",
  "## The calculation, year by year (printed by the R script)",
  sprintf(paste0(
    "Forage gained = beta x canopy without control x ramp. AUM = forage x ",
    "%.2f / %d. Added returns = AUM x $%s."
  ), he, as.integer(lb_aum), f2(price)),
  "",
  paste0(
    "| t | canopy without control | ramp | forage gained (lb) | AUM | ",
    "added returns ($) | added costs ($) | net ($) | discount factor | ",
    "present value ($) | running total ($) |"
  ),
  "|---|---|---|---|---|---|---|---|---|---|---|",
  rows,
  "",
  sprintf(paste0(
    "**NPV from R: $%s per acre. NPV from the Python Part B script: $%s ",
    "per acre. Difference: $%s.**"
  ), f2(npv_hand), f2(py$npv_script),
  formatC(abs(py$npv_script - npv_hand), format = "e", digits = 2)),
  "",
  "## What it means",
  sprintf(paste0(
    "A medium-infestation acre has about %.0f%% tree canopy. Removing it ",
    "brings back roughly %.2f AUM a year once the grass has recovered, worth ",
    "about $%s at the 2025 grazing fee. That is a few dollars a year against ",
    "a $%s up-front cost, so over %d years the NPV is negative."
  ), 100 * c0, max(aum), f2(max(ret)), f2(cost), as.integer(horizon)),
  sprintf(paste0(
    "Treating a lightly infested acre by hand ($%s per acre) loses much less ",
    "money than treating a heavily infested acre with machinery. That ",
    "comparison of two different acres is hypothesis H-B2; the model does ",
    "not compare treating the same acre now with treating it later, so it is ",
    "not a statement about timing."
  ), f2(maint)),
  paste0(
    "This budget values grazing only, at its rental value. It leaves out ",
    "wildfire risk, wildlife habitat, land value and slowing spread onto ",
    "neighbouring land, so it understates the full benefit of control."
  )
)
writeLines(md, file.path(root, "docs", "worked_example_budget.md"),
           useBytes = TRUE)
cat(sprintf(
  "OK partB_check.R: npv_hand = %.6f, npv_script = %.6f, abs diff = %.3e\n",
  npv_hand, py$npv_script, abs(py$npv_script - npv_hand)
))
