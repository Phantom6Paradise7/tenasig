import math

import numpy as np
import pytest

from tenasig import heart_rate, hrv_time, match_beats, rr_intervals


def test_hrv_time_hand_computed():
    # diffs: +10, -20, +10 -> RMSSD = sqrt(600/3) = sqrt(200)
    # deviations from 800: 0, 10, -10, 0 -> SDNN = sqrt(200/3)
    m = hrv_time([800, 810, 790, 800])
    assert m["mean_rr"] == pytest.approx(800.0)
    assert m["mean_hr"] == pytest.approx(75.0)
    assert m["rmssd"] == pytest.approx(math.sqrt(200))
    assert m["sdnn"] == pytest.approx(math.sqrt(200 / 3))
    assert m["pnn50"] == pytest.approx(0.0)


def test_pnn50_counts_strictly_above_50():
    # diffs: 50 (not counted), 60 (counted), -100 (counted)
    m = hrv_time([800, 850, 910, 810])
    assert m["pnn50"] == pytest.approx(100 * 2 / 3)


def test_rr_and_heart_rate():
    fs = 250.0
    r = np.array([0, 250, 500, 750])  # 1 s apart
    np.testing.assert_allclose(rr_intervals(r, fs), [1000, 1000, 1000])
    assert heart_rate(r, fs) == pytest.approx(60.0)


@pytest.mark.parametrize(
    "call",
    [
        lambda: rr_intervals([5], 250),
        lambda: rr_intervals([5, 3, 9], 250),
        lambda: rr_intervals([0, 10], 0),
        lambda: hrv_time([800, 800]),
        lambda: hrv_time([800, -1, 800]),
        lambda: hrv_time([800, np.nan, 800]),
    ],
)
def test_hrv_bad_inputs(call):
    with pytest.raises(ValueError):
        call()


def test_match_beats_counts():
    fs = 100.0
    ref = [100, 200, 300, 400]
    det = [102, 199, 350, 401, 600]  # 350 is 0.5 s off -> FP, and 300 -> FN
    m = match_beats(det, ref, fs, tolerance=0.15)
    assert (m["tp"], m["fp"], m["fn"]) == (3, 2, 1)
    assert m["sensitivity"] == pytest.approx(0.75)
    assert m["ppv"] == pytest.approx(0.6)


def test_match_beats_one_to_one():
    # Two detections near one reference: only one may match.
    m = match_beats([99, 101], [100], 100.0)
    assert (m["tp"], m["fp"], m["fn"]) == (1, 1, 0)


def test_match_beats_empty():
    m = match_beats([], [10, 20], 100.0)
    assert (m["tp"], m["fn"], m["f1"]) == (0, 2, 0.0)
