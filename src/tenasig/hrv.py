"""Heart rate and time-domain heart rate variability (HRV).

Definitions follow the Task Force of the European Society of Cardiology and
the North American Society of Pacing and Electrophysiology (1996),
"Heart rate variability: standards of measurement, physiological
interpretation and clinical use." Circulation 93(5):1043-1065.
"""

from __future__ import annotations

import numpy as np

__all__ = ["rr_intervals", "heart_rate", "hrv_time"]


def rr_intervals(r_peaks, fs: float) -> np.ndarray:
    """RR intervals in milliseconds from R-peak sample indices."""
    r = np.asarray(r_peaks)
    if r.ndim != 1:
        raise ValueError("r_peaks must be 1-D")
    if fs <= 0:
        raise ValueError("fs must be positive")
    if r.size < 2:
        raise ValueError("need at least 2 R peaks")
    if np.any(np.diff(r) <= 0):
        raise ValueError("r_peaks must be strictly increasing")
    return np.diff(r) / fs * 1000.0


def heart_rate(r_peaks, fs: float) -> float:
    """Mean heart rate in beats per minute."""
    rr = rr_intervals(r_peaks, fs)
    return float(60000.0 / rr.mean())


def hrv_time(rr_ms) -> dict:
    """Time-domain HRV metrics from RR intervals in ms.

    Returns a dict with:
      mean_rr (ms), mean_hr (bpm), sdnn (ms, sample std),
      rmssd (ms), pnn50 (% of successive differences > 50 ms).

    Feed it normal-to-normal intervals only: remove ectopic beats and
    artefacts first, or the values will be misleading.
    """
    rr = np.asarray(rr_ms, dtype=float)
    if rr.ndim != 1 or rr.size < 3:
        raise ValueError("need a 1-D array of at least 3 RR intervals")
    if np.any(rr <= 0) or not np.all(np.isfinite(rr)):
        raise ValueError("RR intervals must be positive and finite")
    diff = np.diff(rr)
    return {
        "mean_rr": float(rr.mean()),
        "mean_hr": float(60000.0 / rr.mean()),
        "sdnn": float(rr.std(ddof=1)),
        "rmssd": float(np.sqrt(np.mean(diff**2))),
        "pnn50": float(100.0 * np.mean(np.abs(diff) > 50.0)),
    }
