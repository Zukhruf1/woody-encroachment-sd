* Part C — Stata equivalent of the main PPML (DISPLAY ONLY: Stata is not installed on the build machine;
* the model was estimated in Python statsmodels and R fixest::fepois and the two agree; decision log D-002, D-037).
* Input: results/tables/partC_model_data.csv (estimation sample, N = 50 complete-case counties).
* Robust (HC0-type) SEs: Stata's vce(robust) for poisson applies an n/(n-1) small-sample factor, so its SEs
* would differ from the reported HC0 SEs by a factor of sqrt(50/49) ≈ 1.010.

version 18
clear all
set more off
capture log close
log using "results/logs/partC_ppml_stata.log", replace text

import delimited "results/tables/partC_model_data.csv", clear stringcols(1)

* Main model: EQIP 314+338 practice obligations FY2014–2023, exposure = rangeland acres
poisson eqip_314_338_n tree_chg_pp_1990_2012 tree_share_pct_1990 log_rangeland_ac ///
        cattle_per_rangeland_ac_2017 west_river gpgi, offset(log_offset) vce(robust)
estimates store main

* H-C1: two-sided z-test on the pre-period encroachment coefficient; IRR and 95% CI
test tree_chg_pp_1990_2012 = 0
poisson, irr

* H-C2: one-sided test that GPGI counties receive more practices
local z = _b[gpgi] / _se[gpgi]
display "H-C2 one-sided p = " normal(-`z')

* Same model with ppmlhdfe (ssc install ppmlhdfe; ssc install reghdfe; ssc install ftools)
* ppmlhdfe eqip_314_338_n tree_chg_pp_1990_2012 tree_share_pct_1990 log_rangeland_ac ///
*         cattle_per_rangeland_ac_2017 west_river gpgi, exposure(rangeland_ac) vce(robust)

* Robustness: without GPGI
poisson eqip_314_338_n tree_chg_pp_1990_2012 tree_share_pct_1990 log_rangeland_ac ///
        cattle_per_rangeland_ac_2017 west_river, offset(log_offset) vce(robust)
estimates store nogpgi

* Tables (ssc install estout)
esttab main nogpgi using "results/tables/partC_models_stata.tex", replace se star(* 0.10 ** 0.05 *** 0.01) ///
       label title("EQIP 314+338 practices and pre-period encroachment (PPML)")

log close
