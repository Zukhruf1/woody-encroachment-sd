# Install the R packages the pipeline uses (fixest and modelsummary for Part C, ggplot2 for the Part C and D figures; renv to pin versions).
# Exact versions are recorded in renv.lock; restore them with renv::restore().
lib <- Sys.getenv("R_LIBS_USER")
if (lib == "") lib <- file.path(Sys.getenv("USERPROFILE"), "R", "win-library", paste(R.version$major, sub("\\..*", "", R.version$minor), sep = "."))
dir.create(lib, recursive = TRUE, showWarnings = FALSE)
.libPaths(c(lib, .libPaths()))
options(repos = c(CRAN = "https://cloud.r-project.org"))
pkgs <- c("fixest", "modelsummary", "ggplot2", "renv")
for (p in pkgs) {
  if (!requireNamespace(p, quietly = TRUE)) {
    message("Installing ", p)
    tryCatch(install.packages(p, lib = lib),
             error = function(e) message("FAILED ", p, ": ", conditionMessage(e)))
  }
}
ip <- installed.packages(lib.loc = .libPaths())
for (p in pkgs) cat(sprintf("%s\t%s\n", p, if (p %in% rownames(ip)) ip[p, "Version"] else "NOT INSTALLED"))
if (!all(pkgs %in% rownames(ip))) quit(status = 1)
