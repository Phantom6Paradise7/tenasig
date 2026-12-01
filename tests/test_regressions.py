"""Regression tests for bugs found on real data."""

from pathlib import Path

import numpy as np
import pytest

from tenasig import detect_r_peaks, match_beats, synthetic_ecg

DATA = Path(__file__).parent / "data" / "ptbxl_00001_lr.npz"


@pytest.fixture(scope="module")
def ptbxl():
    d = np.load(DATA)
    return d["signal"].astype(float), float(d["fs"]), [str(x) for x in d["leads"]]


def test_ptbxl_all_leads_find_same_11_beats(ptbxl):
    sig, fs, leads = ptbxl
    peaks = {lead: detect_r_peaks(sig[:, i], fs, mains_freq=50) for i, lead in enumerate(leads)}
    counts = {lead: p.size for lead, p in peaks.items()}
    assert set(counts.values()) == {11}, counts
    # Every lead marks the same beats, within 30 ms of lead II
    ref = peaks["II"]
    for lead, p in peaks.items():
        assert np.max(np.abs(p - ref)) <= 0.03 * fs, lead


def test_ptbxl_avf_tall_t_waves_not_counted(ptbxl):
    sig, fs, leads = ptbxl
    p = detect_r_peaks(sig[:, leads.index("AVF")], fs, mains_freq=50)
    assert p.size == 11
    assert np.min(np.diff(p)) > 0.8 * fs  # no beat-to-T-wave intervals (~0.3 s)


@pytest.mark.parametrize("lead", ["III", "AVR", "V1"])
def test_ptbxl_inverted_leads_mark_the_negative_qrs(ptbxl, lead):
    sig, fs, leads = ptbxl
    x = sig[:, leads.index(lead)]
    p = detect_r_peaks(x, fs, mains_freq=50)
    # the marked sample is the deepest point of its QRS, well below baseline
    assert np.all(x[p] - np.median(x) < -0.1)


@pytest.mark.parametrize("fs", [100.0, 250.0, 360.0])
@pytest.mark.parametrize("hr", [50.0, 75.0, 110.0])
@pytest.mark.parametrize("t_amp", [1.0, 1.5])
def test_synthetic_tall_t_waves_rejected(fs, hr, t_amp):
    ecg, ref = synthetic_ecg(duration=30, fs=fs, heart_rate=hr, t_amplitude=t_amp,
                             noise=0.02, seed=4)
    m = match_beats(detect_r_peaks(ecg, fs), ref, fs, tolerance=0.05)
    assert m["fp"] == 0 and m["fn"] == 0, m


@pytest.mark.parametrize("fs", [250.0, 500.0])
def test_inverted_synthetic_marks_true_r(fs):
    ecg, ref = synthetic_ecg(duration=20, fs=fs, heart_rate=70, seed=5)
    det = detect_r_peaks(-ecg, fs)
    m = match_beats(det, ref, fs, tolerance=0.05)
    assert m["fp"] == 0 and m["fn"] == 0
    assert np.max(np.abs(det - ref)) <= max(1, int(0.005 * fs))


def test_polarity_override():
    fs = 360.0
    ecg, ref = synthetic_ecg(duration=20, fs=fs, seed=6)
    pos = detect_r_peaks(ecg, fs, polarity="positive")
    np.testing.assert_array_equal(pos, detect_r_peaks(ecg, fs))
    neg = detect_r_peaks(ecg, fs, polarity="negative")
    # forced negative lands on the S wave, just after R
    assert np.all((neg - ref > 0) & (neg - ref <= 0.05 * fs))


def test_bad_polarity_raises():
    with pytest.raises(ValueError):
        detect_r_peaks(np.zeros(1000), 360.0, polarity="up")
