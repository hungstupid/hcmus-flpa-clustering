"""Check the paper comparisons used in the submitted numeric tables."""

from pathlib import Path

import pandas as pd
import pytest

from scripts.compare_results import compare
from scripts.report_tables import number


ROOT = Path(__file__).resolve().parents[1]


def test_figure1_deviations_and_resolution_flags(tmp_path):
    compare(ROOT / "results/e1", ROOT / "results/author/e1",
            ROOT / "data/figure1_reference.csv", tmp_path)
    actual = pd.read_csv(tmp_path / "e1_figure1.csv")
    saved = pd.read_csv(ROOT / "results/comparison/e1_figure1.csv")
    pd.testing.assert_frame_equal(actual, saved, rtol=1e-12, atol=1e-12)
    low = actual[actual.read_status == "low_resolution"]
    assert len(low) == 3
    for row in low.itertuples():
        baseline = row.mean_seconds_approx
        expected = 100 * (row.runtime_seconds_mean - baseline) / baseline
        assert row.relative_deviation_pct == pytest.approx(expected)
    unavailable = actual.read_status.isin(["clipped", "absent_size"])
    assert actual.loc[unavailable, "relative_deviation_pct"].isna().all()


def test_rounding_distinguishes_small_differences_from_zero_and_missing():
    assert number(-0.000025, 4) == number(0.000025, 4) == r"$\approx 0$"
    assert number(-0.00015, 3) == r"$\approx 0$"
    assert number(-0.002, 3) == "$-0.002$"
    assert number(0, 3) == "$0.000$"
    assert number(float("nan"), 3) == "--"
