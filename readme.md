### Social Proof is in the Pudding: The (Non)-Impact of Social Proof on Software Downloads

Open-source software is widely used in commercial applications. Pair that with the fact that when choosing open-source software for a new problem, developers often use social proof as a cue. These two facts raise concern that bad actors can game social proof metrics to induce the use of malign software. We study the question using two field experiments. On the largest developer platform, GitHub, we buy `stars' for a random set of GitHub repositories of new Python packages and estimate their impact on package downloads. We find no discernible impact. In another field experiment, we manipulate the number of human downloads for Python packages. Again, we find little effect.

Archived replication data: [Harvard Dataverse](https://doi.org/10.7910/DVN/7HWPYZ).

### Key Findings

- **GitHub Stars Experiment**: Buying stars for repositories had no detectable effect on PyPI downloads
- **PyPI Downloads Experiment**: The gap in median cumulative downloads stayed near 75 at the July through October snapshots. We found no significant change in the trend or in GitHub engagement.

### Repository Structure

```
├── github_exp/          # GitHub Stars Experiment
├── pydownloads/         # PyPI Downloads Experiment
└── lit/                 # Literature
```

---

## GitHub Stars Experiment (`github_exp/`)

**Pipeline:**

1. `sample_and_random_assign/` - Sample new PyPI packages, verify GitHub URLs, random treatment assignment
2. `get_baseline_profile/` - Collect baseline repo/user metrics before treatment
3. *[Treatment applied externally - purchasing stars]*
4. `get_metrics/` - Collect post-treatment PyPI download counts
5. `get_stargazers_profile/` - Profile the purchased stargazers
6. `baltest/` - Balance tests between treatment and control
7. `metrics-timeseries/` - Time series analysis of outcomes
8. `gh_archive/` - GitHub Archive data pipeline (details below)

### GH Archive Pipeline (`github_exp/gh_archive/`)

Two-stage pipeline to extract repository activity from BigQuery's GitHub Archive.

**Stage 1: Pull Events from BigQuery**

`gharchive_pull_events_2023.py` queries the `githubarchive.month.*` tables for all events related to a list of repositories for each month of 2023. Outputs one parquet file per month.

```bash
python3 github_exp/gh_archive/gharchive_pull_events_2023.py \
  --input "https://raw.githubusercontent.com/themains/social_proof_stars/refs/heads/main/github_exp/baltest/input/repo_baselines.csv" \
  --project your-gcp-project-id \
  --outdir ./gh_events_2023_parquet
```

**Stage 2: Aggregate to Repo-Month Covariates**

`aggregate_repo_month.py` reads the parquet files and computes per-repo, per-month metrics.

```bash
python3 github_exp/gh_archive/aggregate_repo_month.py \
  --indir ./gh_events_2023_parquet \
  --make_wide
```

**Output:**
- `repo_month_covariates_2023_long.csv`: One row per repo-month
- `repo_month_covariates_2023_wide.csv`: One row per repo, columns for each month (with `--make_wide`)

**Metrics computed:** `events_total`, `stars_added`, `forks`, `push_events`, `commits`, `prs_opened`, `issues_opened`, `issue_comments`, `pr_review_comments`, `releases_published`, `unique_actors`, `active_days`, `first_event_ts`, `last_event_ts`

---

## PyPI Downloads Experiment (`pydownloads/`)

### Reproducing Figure 3 and Tables B.3 and B.4

The [published paper](https://tsjournal.org/index.php/jots/article/download/286/101) follows all 23,965 assigned packages from April 1 through October 31, 2023. The earlier [CSV](pydownloads/data/pypi_experiment_timeseries.csv) covers May 21 through July 20 for 23,916 packages. Keep that file for the early scripts. The extended scripts require a separate `pypi_experiment_timeseries_extended.csv`.

1. Use daily installer exports if you have them. To rebuild them from [public PyPI logs](https://packaging.python.org/en/latest/guides/analyzing-pypi-package-downloads/), load [the assignment CSV](pydownloads/data/fin_dataset_treat_control.csv) as a BigQuery table with a string `file_project` column. Substitute its table name below. Check the scan estimate before running the query, which may incur charges. Export the result as CSV or gzip-compressed CSV, with headers in each shard.

```sql
SELECT DATE(d.timestamp) AS date, d.file.project AS file_project,
       d.details.installer.name AS installer_name, COUNT(*) AS downloads
FROM `bigquery-public-data.pypi.file_downloads` AS d
JOIN `your_project.your_dataset.assignments` AS a
  ON d.file.project = a.file_project
WHERE d.timestamp >= TIMESTAMP('2023-04-01')
  AND d.timestamp < TIMESTAMP('2023-11-01')
GROUP BY 1, 2, 3
```

2. From the repository root, run the following commands with the paths to all nonoverlapping exports. The builder applies Table B.2's installer list, fills absent package-days with zero, and accumulates counts from April 1. It checks the assignment file and all 5,128,510 daily counts against SHA-256 digests before writing the panel. The five installer exports used for this check span a longer period. Restricting them to April–October 2023 reproduces every daily count in a separately assembled panel. A changed source or incomplete export can fail this check.

```bash
uv run --with pandas --with numpy python pydownloads/scripts/build_extended.py /path/to/exports/*.csv.gz
uv run --with pandas --with numpy --with scipy python pydownloads/scripts/check_extended.py
```

3. Run [the extended notebook](pydownloads/scripts/consolidate_pypi_downloads_extended.ipynb) from `pydownloads/scripts/` with pandas, NumPy, Matplotlib and seaborn to produce the figures. In Stata, from that same directory, run `do post_treat_analyses_extended.do` with `estout` and `qreg2` installed. The two tables compare packages by assignment. The separate `post_treat_analyses_late_extended.do` uses a proxy for receipt and requires `ivreg2`. The proxy flags assigned packages with at least 50 downloads over June 4–8 and sets all controls to zero. Ordinary traffic can cross that threshold. The proxy cannot verify delivery.

The Python check reproduces point estimates. Run `python pydownloads/scripts/test_extended.py` with pandas, NumPy and SciPy for an offline test of the builder. For July 8 through October 8, the treated-minus-control differences in cumulative medians are 75, 74, 72 and 74. The median regression fits a line to all package-days within each arm from June 8 through October 31 (146 dates spanning 145 days). The difference in slopes is −0.0148 downloads per day. Use the Stata scripts for the reported standard errors.

**Timing.** June 8 is the paper's cutoff. From June 9 through 14, 231 treated package-days and 35 control package-days had exactly 100 downloads, the number attempted per assigned package. Counts alone cannot distinguish scripted from subsequent downloads or establish when the last scripted downloads were recorded. As an exploratory check, the difference in median *additional* downloads through October 31 is 33 starting June 9, 10 starting June 16 and 9 starting July 1. These contrasts measure changes within packages over different windows. They answer a different question from the slope comparison.

### Earlier experiment materials

The original notebooks document sampling and intervention. Replicating the analyses requires no live treatment.

1. `scripts/01_data_gather_and_prep.ipynb` - Query BigQuery for PyPI download data, prepare dataset
2. `scripts/02_var_panel_ols.ipynb` - VAR analysis of pre-treatment download patterns
3. `scripts/03_do_treatment.ipynb` - Historical treatment code
4. `scripts/04_analyze_results.ipynb` - Analyze treatment effects on downloads
5. `scripts/fetch_github_urls.py` - Map PyPI packages to GitHub repositories

---

### Authors

Lucas Shen, Gaurav Sood, and Daniel Weitzel
