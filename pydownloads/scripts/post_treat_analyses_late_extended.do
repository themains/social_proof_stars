set more off
include load_extended.do

* The historical receipt proxy uses June 4-8 counts, with controls set to zero.
local base = td(03jun2023) - td(01apr2023) + 1
local end = td(08jun2023) - td(01apr2023) + 1
by pkg: assert diff_intervention == treatment * (tt_downloads[`end'] - tt_downloads[`base'])
assert treated == (diff_intervention >= 50)

eststo clear
// =============================================================
// Means only (LATE)
// =============================================================
* --------------------------------------------------------------
* Snapshot at 8 Jul (1 month after the 8 Jun cutoff)
local _post_snapshot_date 2023-07-08
eststo: ivreg2 tt_downloads (i.treated = i.treatment) if date==date("`_post_snapshot_date'", "YMD"), r first
    sum `e(depvar)' if e(sample)
    local ymean: display %9.1fc `r(mean)'
    estadd local ymean "`ymean'"
    local nobs: display %9.0fc `e(N)'
    estadd local nobs "`nobs'"
    estadd local n_packages "`nobs'"
    estadd local n_days 1

* --------------------------------------------------------------
* Snapshot at 8 Aug (2 months)
local _post_snapshot_date 2023-08-08
eststo: ivreg2 tt_downloads (i.treated = i.treatment) if date==date("`_post_snapshot_date'", "YMD"), r first
    sum `e(depvar)' if e(sample)
    local ymean: display %9.1fc `r(mean)'
    estadd local ymean "`ymean'"
    local nobs: display %9.0fc `e(N)'
    estadd local nobs "`nobs'"
    estadd local n_packages "`nobs'"
    estadd local n_days 1

* --------------------------------------------------------------
* Snapshot at 8 Sep (3 months)
local _post_snapshot_date 2023-09-08
eststo: ivreg2 tt_downloads (i.treated = i.treatment) if date==date("`_post_snapshot_date'", "YMD"), r first
    sum `e(depvar)' if e(sample)
    local ymean: display %9.1fc `r(mean)'
    estadd local ymean "`ymean'"
    local nobs: display %9.0fc `e(N)'
    estadd local nobs "`nobs'"
    estadd local n_packages "`nobs'"
    estadd local n_days 1

* --------------------------------------------------------------
* Snapshot at 8 Oct (4 months)
local _post_snapshot_date 2023-10-08
eststo: ivreg2 tt_downloads (i.treated = i.treatment) if date==date("`_post_snapshot_date'", "YMD"), r first
    sum `e(depvar)' if e(sample)
    local ymean: display %9.1fc `r(mean)'
    estadd local ymean "`ymean'"
    local nobs: display %9.0fc `e(N)'
    estadd local nobs "`nobs'"
    estadd local n_packages "`nobs'"
    estadd local n_days 1

* --------------------------------------------------------------
* Post-treat differences allowing for dynamics
eststo: ivreg2 tt_downloads t (i.treated i.treated#c.t = i.treatment i.treatment#c.t) if date>=cutoff_date, cluster(pkg) first
    sum `e(depvar)' if e(sample)
    local ymean: display %9.1fc `r(mean)'
    estadd local ymean "`ymean'"
    local nobs: display %9.0fc `e(N)'
    estadd local nobs "`nobs'"
    local n_pkg: display %9.0fc `e(N_clust)'
    estadd local n_packages "`n_pkg'"
    estadd local n_days `delta_days_obs'


local savepath using ../tabs/pypi_exp_regtable_late_extended.tex
local fmt %9.1fc
#delimit;
esttab `savepath',
    cell(
        b (    fmt(`fmt') star)
        se(par fmt(`fmt'))
        ci(par(\multicolumn{1}{c}{\text{[$ \:\text{to}\: $]}}) fmt(`fmt'))
        p (par(\multicolumn{1}{c}{\text{$<p= >$}})         fmt(%9.3f))
    )
    collabels(, none)
    nonumber
    nomtitle
    noobs
    noomitted
    nobaselevels
    star(+ 0.1 * 0.05 ** 0.01 *** 0.001)
    coeflabels(
        _cons "Constant"
        1.treated "Received treatment"
        t "Linear trend"
        1.treated#c.t "Received treatment $ \times$ Linear trend"
    )
    order(
        1.treated
        t
        1.treated#c.t
    )
    scalar(
        "ymean Mean of outcome"
        "n_packages Package observations"
        "n_days Day observations"
        "nobs Package-day observations"
    )
    fragment
    substitute(\_ _)
    booktab
    replace
;
#delimit cr
