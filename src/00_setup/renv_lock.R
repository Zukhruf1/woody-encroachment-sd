# Pin the R packages used by the pipeline (renv.lock). Writes renv.lock at the project root.
.libPaths(c(Sys.getenv("R_LIBS_USER"), .libPaths()))
args <- commandArgs(trailingOnly = FALSE)
root <- normalizePath(file.path(dirname(sub("--file=", "", args[grep("--file=", args)])), "..", ".."))
pkgs <- c("fixest", "modelsummary", "ggplot2", "renv")
renv::snapshot(project = root, lockfile = file.path(root, "renv.lock"), packages = pkgs, prompt = FALSE)
cat("OK renv.lock written\n")
