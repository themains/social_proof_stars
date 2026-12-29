"""Small offline checks, with no download logs or BigQuery access required."""

import tempfile
import unittest
from pathlib import Path

import pandas as pd

from build_extended import assignments, build, daily_counts, panel
from check_extended import integer_counts


class Downloads(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.csv = Path(tmp.name) / "installers.csv"
        self.csv.write_text(
            "date,file_project,installer_name,downloads\n"
            "2023-03-31,a,pip,100\n"
            "2023-04-01,a,pip,2\n"
            "2023-04-01,a,conda,3\n"
            "2023-04-01,a,Browser,90\n"
            "2023-06-03,a,pip,5\n"
            "2023-06-04,a,pip,49\n"
            "2023-06-08,a,pip,1\n"
            "2023-06-08,b,pip,99\n"
            "2023-10-31,b,setuptools,7\n"
            "2023-11-01,b,pip,100\n"
        )

    def test_assignment_and_coverage(self):
        arm = assignments()
        self.assertTrue(arm.index.is_unique)
        self.assertEqual(arm.value_counts().to_dict(), {0: 19142, 1: 4823})
        with self.assertRaisesRegex(ValueError, "Daily counts differ"):
            build([self.csv])

    def test_counts_before_hashing(self):
        self.assertEqual(integer_counts(pd.Series([5, 0])).tolist(), [5, 0])
        with self.assertRaisesRegex(ValueError, "integer download counts"):
            integer_counts(pd.Series([5.9, 0]))

    def test_installer_filter_calendar_and_proxy(self):
        arm = pd.Series([1, 0, 1], index=["a", "b", "c"])
        counts = daily_counts([self.csv], arm.index)
        self.assertEqual(counts.shape, (3, 214))
        self.assertEqual(counts.sum(axis=1).tolist(), [60, 106, 0])
        frame = panel(arm, counts)
        self.assertFalse(frame.duplicated(["file_project", "date"]).any())
        first = frame[frame.date == "2023-04-01"]
        last = frame[frame.date == "2023-10-31"]
        self.assertEqual(first.downloads.tolist(), [5, 0, 0])
        self.assertEqual(last.tt_downloads.tolist(), [60, 106, 0])
        self.assertEqual(last.diff_intervention.tolist(), [50, 0, 0])
        self.assertEqual(last.treated.tolist(), [1, 0, 0])
        self.assertEqual(last.treatment.tolist(), [1, 0, 1])


if __name__ == "__main__":
    unittest.main()
