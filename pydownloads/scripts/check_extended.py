"""Check published point estimates and report diagnostics on intervention timing."""

import hashlib

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

from build_extended import COUNTS_SHA256, DAYS, OUTPUT, assignments


def median_slope(cumulative):
    # At any fixed slope, the intercept minimizing absolute error is the median
    # residual. Each arm has its own intercept and slope in Table B.3.
    t = np.arange(cumulative.shape[1])

    def loss(slope):
        residual = cumulative - t * slope
        return np.abs(residual - np.median(residual)).sum()

    result = minimize_scalar(loss, method="brent", tol=1e-6)
    if not result.success:
        raise RuntimeError(result.message)
    return result.x


def integer_counts(downloads):
    # Casting first would silently truncate fractional counts before hashing.
    if not pd.api.types.is_integer_dtype(downloads):
        raise ValueError("Expected integer download counts")
    return downloads.to_numpy(dtype="<i8")


def main():
    arm = assignments()
    data = pd.read_csv(OUTPUT, keep_default_na=False, dtype={"file_project": str})
    expected = pd.MultiIndex.from_product([arm.index, DAYS])
    if not data.set_index(["file_project", "date"]).index.equals(expected):
        raise ValueError("Expected one row per assigned package and day in panel order")
    np.testing.assert_array_equal(data.treatment, arm.to_numpy().repeat(len(DAYS)))
    daily = integer_counts(data.downloads).reshape(len(arm), len(DAYS))
    if hashlib.sha256(daily).hexdigest() != COUNTS_SHA256:
        raise ValueError("Daily counts differ from the reference panel")
    cumulative = daily.cumsum(axis=1)
    np.testing.assert_array_equal(data.tt_downloads, cumulative.ravel())
    window = (DAYS >= "2023-06-04") & (DAYS <= "2023-06-08")
    proxy = daily[:, window].sum(axis=1) * arm.to_numpy()
    np.testing.assert_array_equal(data.diff_intervention, proxy.repeat(len(DAYS)))
    np.testing.assert_array_equal(data.treated, (proxy >= 50).repeat(len(DAYS)))
    print(f"{len(arm):,} packages, {len(DAYS)} days, {len(data):,} observations")
    controls, treated = (arm.to_numpy() == i for i in (0, 1))
    dates = DAYS.get_indexer([f"2023-{m:02d}-08" for m in range(7, 11)])
    snapshots = cumulative[:, dates]
    for stat, target in [
        (np.median, [75, 74, 72, 74]),
        (np.mean, [89549.9, 123138.4, 150802.9, 168361.2]),
    ]:
        gap = stat(snapshots[treated], axis=0) - stat(snapshots[controls], axis=0)
        np.testing.assert_allclose(gap, target, atol=0.05, rtol=0)
        print(f"July–October {stat.__name__} differences", gap.round(1))

    start = DAYS.get_loc("2023-06-08")
    post = cumulative[:, start:]
    t = np.arange(post.shape[1], dtype=float)
    t -= t.mean()
    slopes = post @ t / (t @ t)
    mean_gap = slopes[treated].mean() - slopes[controls].mean()
    median_gap = median_slope(post[treated]) - median_slope(post[controls])
    np.testing.assert_allclose(mean_gap, 849.0, atol=0.05)
    np.testing.assert_allclose(median_gap, -0.0148, atol=0.0001)
    print(f"Trend differences per day, median {median_gap:.4f}, mean {mean_gap:.1f}")

    window = daily[:, (DAYS >= "2023-06-09") & (DAYS <= "2023-06-14")]
    for name, idx in (("treated", treated), ("controls", controls)):
        print(
            f"June 9–14, {name}, package-days at exactly 100",
            (window[idx] == 100).sum(),
        )
    for first in ("2023-06-09", "2023-06-16", "2023-07-01"):
        increments = daily[:, DAYS >= first].sum(axis=1)
        print(
            f"Downloads from {first} through October 31, group medians",
            np.median(increments[treated]),
            np.median(increments[controls]),
        )


if __name__ == "__main__":
    main()
