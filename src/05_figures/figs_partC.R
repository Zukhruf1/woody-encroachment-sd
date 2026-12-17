# Part C key-finding figures (ggplot2), built from results/tables only.
# figC1_specifications  IRR and 95% CI of pre-period encroachment across all
#                       Part C specifications, with a line at 1.
# figC2_permutation     permutation distribution of the coefficient (1,000
#                       shuffles) with the observed value marked.
# figC3_scatter         pre-period encroachment vs EQIP 314+338 obligations
#                       per 1,000 acres, Gregory and Charles Mix labelled.
args <- commandArgs(trailingOnly = FALSE)
script <- sub("--file=", "", args[grep("--file=", args)])
here <- dirname(normalizePath(script))
root <- normalizePath(file.path(here, "..", ".."))
source(file.path(here, "style.R"))
tables <- file.path(root, "results", "tables")
figs <- file.path(root, "results", "figures")
enc <- "tree_chg_pp_1990_2012"

main <- read.csv(file.path(tables, "partC_main_python.csv"))
app <- read.csv(file.path(tables, "partC_appendix.csv"))
spec <- rbind(main[main$term == enc, names(app)], app[app$term == enc, ])

# specification label, appendix model name, group
specs <- data.frame(
  label = c(
    "Main: PPML, robust (HC0) SE",
    "Main, HC3 small-sample SE",
    "Without the GPGI control",
    "Drop Gregory",
    "Drop Charles Mix",
    "Drop Gregory and Charles Mix",
    "Drop Black Hills counties",
    "Negative binomial (NB2)",
    "OLS on log(1 + count), exp(b)",
    "Suppressed counts at lower bound"
  ),
  model = c(
    "PPML main (count, HC0)",
    "PPML main, HC3 robust SE",
    "PPML without GPGI (count)",
    "PPML drop Gregory",
    "PPML drop Charles Mix",
    "PPML drop Gregory and Charles Mix",
    "PPML drop Black Hills (Pennington, Lawrence, Custer)",
    "Negative binomial (NB2), HC0",
    "OLS log(1+count), HC3",
    "PPML, suppressed counts at lower bound (imputation sensitivity)"
  ),
  group = c(
    "main", "inference", "controls", "two counties", "two counties",
    "two counties", "sample", "estimator", "estimator", "sample"
  )
)
d <- merge(specs, spec, by = "model", sort = FALSE)
stopifnot(nrow(d) == nrow(specs))
# OLS on log(1+count) has no IRR column: exp(b) is the proportional effect on
# (1 + count), shown on the same multiplicative scale
ols <- d$model == "OLS log(1+count), HC3"
d$irr[ols] <- exp(d$coef[ols])
d$irr_ci_low[ols] <- exp(d$ci_low[ols])
d$irr_ci_high[ols] <- exp(d$ci_high[ols])
d$label <- factor(d$label, levels = rev(specs$label))
d$highlight <- ifelse(d$group == "two counties", "two counties", "other")
d$highlight[d$group == "main"] <- "main"
d$ptxt <- sprintf("p = %s,  n = %d", formatC(d$p, format = "g", digits = 2),
                  as.integer(d$n))

c1 <- ggplot(d, aes(x = irr, y = label, colour = highlight)) +
  geom_vline(xintercept = 1, linetype = "dashed", colour = "grey40") +
  geom_errorbar(aes(xmin = irr_ci_low, xmax = irr_ci_high), width = 0.25,
                orientation = "y") +
  geom_point(size = 2) +
  geom_text(aes(x = 40, label = ptxt), hjust = 0, size = 2.6,
            colour = "black") +
  scale_x_log10(breaks = c(0.5, 1, 2, 4, 8, 16),
                limits = c(0.4, 160)) +
  scale_colour_manual(
    values = c(main = okabe_ito[["black"]],
               `two counties` = okabe_ito[["vermillion"]],
               other = okabe_ito[["blue"]]),
    breaks = c("main", "two counties", "other"),
    labels = c("main specification", "dropping Gregory / Charles Mix",
               "other checks"),
    name = NULL
  ) +
  labs(
    x = "Incidence rate ratio per pp of 1990-2012 tree-cover gain (log scale)",
    y = NULL,
    title = "EQIP 314+338 obligations and earlier encroachment: all specifications",
    caption = paste0(
      "Points: estimate; bars: 95% CI. The association holds without either ",
      "county alone but not without both.\nThe Cook's-distance drop is ",
      "omitted (degenerate fit; decision log D-043).\nSources: ",
      "results/tables/partC_main_python.csv, partC_appendix.csv."
    )
  ) +
  theme_pkg() +
  theme(legend.position = "bottom", plot.caption.position = "plot")
save_fig(c1, figs, "figC1_specifications", 7.4, 4.4)

perm <- read.csv(file.path(tables, "partC_permutation_draws.csv"))
pl <- read.csv(file.path(tables, "partC_placebo.csv"))
stopifnot(nrow(perm) == pl$n_perm)
c2 <- ggplot(perm, aes(x = beta_perm)) +
  geom_histogram(bins = 40, fill = okabe_ito[["sky"]], colour = "white",
                 linewidth = 0.2) +
  geom_vline(xintercept = pl$beta_real, colour = okabe_ito[["vermillion"]],
             linewidth = 0.9) +
  geom_vline(xintercept = -pl$beta_real, colour = okabe_ito[["vermillion"]],
             linewidth = 0.5, linetype = "dashed") +
  # label sits to the left of the observed-coefficient line so it stays inside the plot panel
  annotate("text", x = pl$beta_real, y = Inf, vjust = 1.5, hjust = 1.05,
           size = 2.8,
           label = sprintf("observed b = %.2f\ntwo-sided p = %.3f",
                           pl$beta_real, pl$p_perm_two_sided)) +
  labs(
    x = "PPML coefficient on pre-period encroachment, shuffled data",
    y = "Number of shuffles",
    title = "Permutation test: 1,000 random reassignments of encroachment",
    caption = paste0(
      "Solid line: observed coefficient; dashed: its mirror image (two-sided ",
      "test).\nSource: results/tables/partC_permutation_draws.csv."
    )
  ) +
  theme_pkg()
save_fig(c2, figs, "figC2_permutation", 5.6, 3.6)

md <- read.csv(file.path(tables, "partC_model_data.csv"))
md$per_1000ac <- md$eqip_314_338_n / exp(md$log_offset) * 1000
md$lab <- ifelse(md$county_name %in% c("Gregory", "Charles Mix"),
                 md$county_name, NA)
c3 <- ggplot(md, aes(x = tree_chg_pp_1990_2012, y = per_1000ac)) +
  geom_point(aes(colour = !is.na(lab)), size = 1.8, alpha = 0.85) +
  geom_text(aes(label = lab), hjust = -0.15, vjust = 0.4, size = 2.8,
            na.rm = TRUE) +
  scale_colour_manual(values = c(`FALSE` = okabe_ito[["blue"]],
                                 `TRUE` = okabe_ito[["vermillion"]]),
                      guide = "none") +
  labs(
    x = "Change in tree-covered share, 1990-2012 (pp)",
    y = "EQIP 314+338 obligations per 1,000 acres, FY2014-2023",
    title = "Two counties carry most of the EQIP brush and burning activity",
    caption = paste0(
      "50 counties with published totals (16 with suppressed totals are not ",
      "shown).\nSource: results/tables/partC_model_data.csv."
    )
  ) +
  theme_pkg()
save_fig(c3, figs, "figC3_scatter", 5.6, 3.8)
