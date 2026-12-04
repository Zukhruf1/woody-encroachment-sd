# Part C (R implementation, scorecard check V3): the same PPML estimated with fixest::fepois on the same estimation sample
# (results/tables/partC_model_data.csv, written by partC_ppml.py from data/clean/county_panel.csv).
# Robust SEs HC0: vcov = "hetero" with ssc(adj = FALSE, cluster.adj = FALSE) (decision log D-037).
# Writes partC_main_R.csv and regression tables via modelsummary (.tex, .csv, .md → .docx with pandoc).
.libPaths(c(Sys.getenv("R_LIBS_USER"), .libPaths()))
suppressPackageStartupMessages({ library(fixest); library(modelsummary) })
args <- commandArgs(trailingOnly = FALSE)
root <- normalizePath(file.path(dirname(sub("--file=", "", args[grep("--file=", args)])), "..", ".."))
tb <- file.path(root, "results", "tables")
d <- read.csv(file.path(tb, "partC_model_data.csv"), colClasses = c(fips = "character"))
stopifnot(nrow(d) == 50)
f_main <- eqip_314_338_n ~ tree_chg_pp_1990_2012 + tree_share_pct_1990 + log_rangeland_ac +
  cattle_per_rangeland_ac_2017 + west_river + gpgi
hc0 <- ssc(adj = FALSE, cluster.adj = FALSE)
m1 <- fepois(f_main, data = d, offset = ~log_offset, vcov = "hetero", ssc = hc0)
m2 <- fepois(update(f_main, . ~ . - gpgi), data = d, offset = ~log_offset, vcov = "hetero", ssc = hc0)
du <- d[!is.na(d$eqip_314_338_usd_2025), ]
m3 <- fepois(update(f_main, eqip_314_338_usd_2025 ~ .), data = du, offset = ~log_offset, vcov = "hetero", ssc = hc0)
ct <- coeftable(m1)
out <- data.frame(term = rownames(ct), coef = ct[, 1], se = ct[, 2], z = ct[, 3], p = ct[, 4], n = nobs(m1), row.names = NULL)
out$term[out$term == "(Intercept)"] <- "const"
write.csv(out, file.path(tb, "partC_main_R.csv"), row.names = FALSE)
models <- list("PPML count (main)" = m1, "PPML count, no GPGI" = m2, "PPML obligations (real 2025 $)" = m3)
lab <- c(tree_chg_pp_1990_2012 = "Tree-cover change 1990–2012 (pp)", tree_share_pct_1990 = "Tree cover 1990 (%)",
         log_rangeland_ac = "log rangeland acres", cattle_per_rangeland_ac_2017 = "Cattle per rangeland acre (2017)",
         west_river = "West River", gpgi = "GPGI county", "(Intercept)" = "Constant")
note <- "PPML with offset log(rangeland acres); robust (HC0) standard errors in parentheses. EQIP practices 314+338, FY2014–2023. Association, not a causal effect."
for (ext in c("tex", "csv", "md")) {
  modelsummary(models, output = file.path(tb, paste0("partC_models.", ext)), coef_map = lab, exponentiate = FALSE,
               statistic = "({std.error})", stars = c("*" = 0.1, "**" = 0.05, "***" = 0.01), gof_map = c("nobs"), notes = note)
}
system2("pandoc", c(shQuote(file.path(tb, "partC_models.md")), "-o", shQuote(file.path(tb, "partC_models.docx"))))
cat("OK partC_ppml.R: beta_enc =", coef(m1)[["tree_chg_pp_1990_2012"]], " se =", se(m1)[["tree_chg_pp_1990_2012"]], "\n")
