import numpy as np
import pytest

from tenasig import bandpass, highpass, lowpass, notch, remove_baseline


def _power_at(x, fs, freq):
    spec = np.abs(np.fft.rfft(x)) ** 2
    freqs = np.fft.rfftfreq(x.size, 1 / fs)
    return spec[np.argmin(np.abs(freqs - freq))]


FS = 500.0
T = np.arange(int(10 * FS)) / FS


@pytest.mark.parametrize("mains", [50.0, 60.0])
def test_notch_removes_mains(mains):
    x = np.sin(2 * np.pi * 10 * T) + np.sin(2 * np.pi * mains * T)
    y = notch(x, FS, freq=mains)
    drop_db = 10 * np.log10(_power_at(x, FS, mains) / _power_at(y, FS, mains))
    keep_db = 10 * np.log10(_power_at(x, FS, 10) / _power_at(y, FS, 10))
    assert drop_db > 30
    assert abs(keep_db) < 0.5


def test_remove_baseline_kills_drift_keeps_signal():
    x = 2 * np.sin(2 * np.pi * 0.1 * T) + np.sin(2 * np.pi * 10 * T)
    y = remove_baseline(x, FS)
    assert _power_at(y, FS, 0.1) < 0.01 * _power_at(x, FS, 0.1)
    assert _power_at(y, FS, 10) > 0.95 * _power_at(x, FS, 10)


def test_bandpass_passes_band_blocks_outside():
    x = sum(np.sin(2 * np.pi * f * T) for f in (1, 10, 100))
    y = bandpass(x, FS, 5, 15)
    assert _power_at(y, FS, 10) > 0.9 * _power_at(x, FS, 10)
    assert _power_at(y, FS, 1) < 0.01 * _power_at(x, FS, 1)
    assert _power_at(y, FS, 100) < 0.01 * _power_at(x, FS, 100)


def test_filters_are_zero_phase():
    # A symmetric pulse should stay centred after filtering.
    x = np.zeros(2000)
    x[1000] = 1.0
    for y in (lowpass(x, FS, 40), bandpass(x, FS, 5, 15)):
        assert int(np.argmax(np.abs(y))) == 1000


@pytest.mark.parametrize(
    "call",
    [
        lambda: lowpass(np.zeros((10, 10)), FS, 40),  # 2-D
        lambda: lowpass(np.array([]), FS, 40),  # empty
        lambda: lowpass(np.array([1.0, np.nan] * 100), FS, 40),  # NaN
        lambda: lowpass(np.zeros(1000), -1, 40),  # bad fs
        lambda: lowpass(np.zeros(1000), FS, 300),  # above Nyquist
        lambda: bandpass(np.zeros(1000), FS, 20, 10),  # low > high
        lambda: highpass(np.zeros(5), FS, 1),  # too short
        lambda: notch(np.zeros(1000), 80.0, freq=50.0),  # mains above Nyquist
    ],
)
def test_bad_inputs_raise(call):
    with pytest.raises(ValueError):
        call()
