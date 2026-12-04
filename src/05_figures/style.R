# Shared figure style for the R exhibits (matches style.py): Okabe-Ito palette,
# sans-serif 9 pt base, 300 dpi PNG plus vector PDF in results/figures/.
suppressPackageStartupMessages(library(ggplot2))

okabe_ito <- c(
  black = "#000000", orange = "#E69F00", sky = "#56B4E9", green = "#009E73",
  yellow = "#F0E442", blue = "#0072B2", vermillion = "#D55E00",
  purple = "#CC79A7", grey = "#999999"
)

theme_pkg <- function() {
  theme_classic(base_size = 9, base_family = "sans") +
    theme(
      plot.title = element_text(size = 10, face = "plain"),
      axis.text = element_text(size = 8, colour = "black"),
      legend.text = element_text(size = 8),
      legend.title = element_text(size = 8),
      plot.caption = element_text(size = 7, colour = "grey30", hjust = 0)
    )
}

save_fig <- function(plot, figs_dir, name, width, height) {
  ggsave(file.path(figs_dir, paste0(name, ".png")), plot,
         width = width, height = height, dpi = 300, units = "in")
  pdf_device <- if (capabilities("cairo")) cairo_pdf else "pdf"
  ggsave(file.path(figs_dir, paste0(name, ".pdf")), plot,
         width = width, height = height, units = "in", device = pdf_device)
  cat("OK figure", name, "\n")
}
