# Part D key-finding figure (ggplot2).
# figD1_adoption  county share of cattle operations reporting rotational or
#                 management-intensive grazing (2022) vs 1990-2012 tree-cover
#                 change, with the fitted fractional-logit curve and its 95% CI
#                 (other regressors at their sample means; from
#                 results/tables/partD_fit_curve.csv, written by
#                 partD_adoption.py from the H-D1 model).
args <- commandArgs(trailingOnly = FALSE)
script <- sub("--file=", "", args[grep("--file=", args)])
here <- dirname(normalizePath(script))
root <- normalizePath(file.path(here, "..", ".."))
source(file.path(here, "style.R"))
tables <- file.path(root, "results", "tables")
figs <- file.path(root, "results", "figures")

p <- read.csv(file.path(root, "data", "clean", "county_panel.csv"),
              colClasses = c(fips = "character"))
fit <- read.csv(file.path(tables, "partD_fit_curve.csv"))
ame <- read.csv(file.path(tables, "partD_ame.csv"))
ame <- ame[ame$model == "H-D1 main", ]
xs <- c("beef_cows_head_2022", "pasture_share_lif_2022",
        "avg_farm_size_ac_2022", "producer_age_avg_yr_2022", "west_river")
p <- p[!is.na(p$rotgraze_share_cattle_ops_2022), ]
p$in_model <- ifelse(complete.cases(p[, xs]) & p$beef_cows_head_2022 > 0,
                     "in the H-D1 model", "control withheld (not in model)")
stopifnot(sum(p$in_model == "in the H-D1 model") == ame$n)

d1 <- ggplot() +
  geom_ribbon(data = fit, aes(x = tree_chg_pp_1990_2012, ymin = ci_low,
                              ymax = ci_high),
              fill = okabe_ito[["sky"]], alpha = 0.35) +
  geom_line(data = fit, aes(x = tree_chg_pp_1990_2012, y = fit),
            colour = okabe_ito[["blue"]], linewidth = 0.9) +
  geom_point(data = p, aes(x = tree_chg_pp_1990_2012,
                           y = rotgraze_share_cattle_ops_2022,
                           shape = in_model), size = 1.8,
             colour = okabe_ito[["black"]], alpha = 0.8) +
  scale_shape_manual(values = c(`in the H-D1 model` = 16,
                                `control withheld (not in model)` = 1),
                     name = NULL) +
  scale_y_continuous(labels = function(v) paste0(round(100 * v), "%")) +
  labs(
    x = "Change in tree-covered share, 1990-2012 (pp)",
    y = "Rotational / MIG grazing operations\nper cattle operation, 2022",
    title = "Rotational grazing and earlier encroachment: no detectable link",
    caption = sprintf(paste0(
      "Line and band: fitted fractional logit with 95%% CI, other ",
      "regressors at sample means. AME = %.4f per pp\n(95%% CI %.3f to %.3f, ",
      "n = %d). Sources: data/clean/county_panel.csv; ",
      "results/tables/partD_fit_curve.csv."
    ), ame$ame, ame$ci_low, ame$ci_high, as.integer(ame$n))
  ) +
  theme_pkg() +
  theme(legend.position = "bottom")
save_fig(d1, figs, "figD1_adoption", 5.8, 4.0)
