"""Synthetic ECG for demos and tests.

Each beat is a sum of five Gaussian waves (P, Q, R, S, T). This is not a
physiological model; it is a simple, reproducible signal with known R-peak
locations, so detectors can be tested without downloading data.
"""

from __future__ import annotations

import numpy as np

__all__ = ["synthetic_ecg"]

# (offset from R peak in s, amplitude in mV, width (std) in s)
_WAVES = (
    (-0.20, 0.15, 0.025),  # P
    (-0.03, -0.10, 0.010),  # Q
    (0.00, 1.00, 0.010),  # R
    (0.03, -0.25, 0.010),  # S
    (0.25, 0.30, 0.040),  # T
)


def synthetic_ecg(
    duration: float = 10.0,
    fs: float = 360.0,
    heart_rate: float = 60.0,
    rr_std: float = 0.0,
    noise: float = 0.0,
    baseline_wander: float = 0.0,
    powerline: float = 0.0,
    mains_freq: float = 50.0,
    t_amplitude: float = 0.30,
    seed: int | None = None,
):
    """Generate a synthetic ECG.

    Parameters
    ----------
    duration : seconds of signal.
    fs : sampling rate in Hz.
    heart_rate : mean heart rate in beats per minute.
    rr_std : standard deviation of RR intervals in seconds (beat-to-beat variability).
    noise : standard deviation of white noise in mV.
    baseline_wander : amplitude (mV) of a 0.3 Hz baseline drift.
    powerline : amplitude (mV) of mains interference at ``mains_freq``.
    t_amplitude : T-wave height in mV (R wave is 1 mV). Raise it to test
        T-wave rejection.
    seed : random seed for reproducibility.

    Returns
    -------
    ecg : np.ndarray, the signal in mV.
    r_peaks : np.ndarray of int, true R-peak sample indices.
    """
    if duration <= 0 or fs <= 0 or heart_rate <= 0:
        raise ValueError("duration, fs and heart_rate must be positive")
    rng = np.random.default_rng(seed)
    n = int(round(duration * fs))
    t = np.arange(n) / fs
    rr_mean = 60.0 / heart_rate

    beats = []
    tb = 0.35
    while tb < duration - 0.35:
        beats.append(tb)
        rr = rng.normal(rr_mean, rr_std) if rr_std > 0 else rr_mean
        tb += max(rr, 0.25)
    beats = np.asarray(beats)

    ecg = np.zeros(n)
    half = int(0.6 * fs)  # only evaluate each beat near its own samples
    for b in beats:
        c = int(round(b * fs))
        lo, hi = max(c - half, 0), min(c + half, n)
        tt = t[lo:hi]
        for k, (off, amp, width) in enumerate(_WAVES):
            if k == 4:
                amp = t_amplitude
            ecg[lo:hi] += amp * np.exp(-((tt - b - off) ** 2) / (2 * width**2))

    if baseline_wander:
        ecg += baseline_wander * np.sin(2 * np.pi * 0.3 * t)
    if powerline:
        ecg += powerline * np.sin(2 * np.pi * mains_freq * t)
    if noise:
        ecg += rng.normal(0.0, noise, n)

    r_peaks = np.round(beats * fs).astype(int)
    return ecg, r_peaks
