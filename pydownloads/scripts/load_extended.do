* Run from pydownloads/scripts. See readme.md for the BigQuery export.
confirm file "../data/pypi_experiment_timeseries_extended.csv"

tempfile assignment
import delimited "../data/fin_dataset_treat_control.csv", stringcols(1) clear
isid file_project
keep file_project treatment
rename treatment assigned
assert _N == 23965
assert inlist(assigned, 0, 1)
count if assigned == 1
assert r(N) == 4823
save "`assignment'"

import delimited "../data/pypi_experiment_timeseries_extended.csv", stringcols(1 2) asdouble clear
assert _N == 5128510
merge m:1 file_project using "`assignment'", assert(match) nogen
assert treatment == assigned
drop assigned
rename date date_str
gen date = date(date_str, "YMD")
encode file_project, gen(pkg)
isid pkg date, sort
by pkg: assert _N == 214 & date == td(01apr2023) + _n - 1
assert !missing(downloads, tt_downloads) & downloads >= 0 & downloads == floor(downloads)
by pkg: gen double cumulative_check = sum(downloads)
assert tt_downloads == cumulative_check
drop cumulative_check

* Published analysis cutoff. Counts alone cannot establish when the last
* scripted downloads occurred or were recorded.
gen cutoff_date = td(08jun2023)
gen t = date - cutoff_date
local delta_days_obs = td(31oct2023) - td(08jun2023) + 1
