"""Build the April–October 2023 PyPI panel used in Tables B.3 and B.4."""

import argparse
import hashlib
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
ASSIGNMENTS = DATA / "fin_dataset_treat_control.csv"
OUTPUT = DATA / "pypi_experiment_timeseries_extended.csv"
DAYS = pd.date_range("2023-04-01", "2023-10-31").strftime("%Y-%m-%d")
INSTALLERS = {
    "pip",
    "setuptools",
    "Nexus",
    "pdm",
    "Homebrew",
    "Artifactory",
    "OS",
    "Bazel",
    "pex",
    "conda",
    "chaquopy",
}
# Package order follows the assignment CSV. Within each package, counts are
# chronological signed 64-bit little-endian integers, including the zero days.
COUNTS_SHA256 = "2c90fdb4d8242fb923b27166b6a313417f6eea397d48913f0aeab92470b74e4a"
ASSIGNMENTS_SHA256 = "b11af0c717f26ad191c4421c6745182f02fa22d860dcb197a5f76a5e41eed148"


def assignments():
    if hashlib.sha256(ASSIGNMENTS.read_bytes()).hexdigest() != ASSIGNMENTS_SHA256:
        raise ValueError("Expected the original package assignments")
    return pd.read_csv(ASSIGNMENTS, keep_default_na=False, index_col="file_project")[
        "treatment"
    ]


def daily_counts(paths, packages):
    counts = np.zeros((len(packages), len(DAYS)), dtype="<i8")
    for path in paths:
        for raw in pd.read_csv(
            path,
            chunksize=250_000,
            keep_default_na=False,
            usecols=["file_project", "date", "installer_name", "downloads"],
            dtype={"file_project": str, "date": str, "downloads": "int64"},
        ):
            human = raw[raw.installer_name.isin(INSTALLERS) & raw.date.isin(DAYS)]
            rows = packages.get_indexer(human.file_project)
            if (rows < 0).any() or (human.downloads < 0).any():
                raise ValueError("Unexpected package or negative download count")
            # Several eligible installers can contribute to the same package-day.
            np.add.at(counts, (rows, DAYS.get_indexer(human.date)), human.downloads)
    return counts


def panel(arm, counts):
    cumulative = counts.cumsum(axis=1)
    # Preserve the auxiliary IV script's proxy. The cumulative difference
    # covers June 4–8 and is set to zero by construction for controls.
    change = (
        cumulative[:, DAYS.get_loc("2023-06-08")]
        - cumulative[:, DAYS.get_loc("2023-06-03")]
    )
    proxy = change * arm.to_numpy()
    return pd.DataFrame(
        {
            "file_project": arm.index.repeat(len(DAYS)),
            "date": np.tile(DAYS, len(arm)),
            "downloads": counts.ravel(),
            "tt_downloads": cumulative.ravel(),
            "treatment": arm.to_numpy().repeat(len(DAYS)),
            "diff_intervention": proxy.repeat(len(DAYS)),
            "treated": (proxy >= 50).astype(int).repeat(len(DAYS)),
        }
    )


def build(paths):
    arm = assignments()
    counts = daily_counts(paths, arm.index)
    digest = hashlib.sha256(counts).hexdigest()
    if digest != COUNTS_SHA256:
        raise ValueError(
            f"Daily counts differ from the reference panel ({digest}). "
            "Check for omitted or overlapping exports and source revisions."
        )
    return panel(arm, counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path, help="Installer CSV or CSV.gz")
    args = parser.parse_args()
    data = build(args.files)
    with tempfile.TemporaryDirectory(dir=DATA) as tmp:
        path = Path(tmp) / OUTPUT.name
        data.to_csv(path, index=False)
        path.replace(OUTPUT)
    print(f"Wrote {len(data):,} package-days to {OUTPUT}")


if __name__ == "__main__":
    main()
