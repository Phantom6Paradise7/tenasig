"""ECG cleaning and R-peak detection.

The detector follows the Pan-Tompkins pipeline:

    Pan J, Tompkins WJ. "A Real-Time QRS Detection Algorithm."
    IEEE Trans Biomed Eng. 1985;32(3):230-236.

band-pass (5-15 Hz) -> derivative -> squaring -> moving-window integration
-> adaptive threshold. Search-back for missed beats is not implemented yet
(see ROADMAP.md).
"""

from __future__ import annotations

import numpy as np
from scipy import signal

from .filters import _validate, bandpass, lowpass, notch, remove_baseline

__all__ = ["clean_ecg", "detect_r_peaks"]

_MIN_FS = 100.0


def clean_ecg(x, fs: float, mains_freq: float | None = 50.0) -> np.ndarray:
    """Remove baseline wander, power-line noise and high-frequency noise.

    Steps: 0.5 Hz high-pass, notch at ``mains_freq`` (skip with ``None``),
    40 Hz low-pass.
    """
    x = _validate(x, fs)
    y = remove_baseline(x, fs, cutoff=0.5)
    if mains_freq is not None and mains_freq < fs / 2:
        y = notch(y, fs, freq=mains_freq)
    if 40.0 < fs / 2:
        y = lowpass(y, fs, cutoff=40.0)
    return y


def detect_r_peaks(
    x,
    fs: float,
    refractory: float = 0.2,
    mains_freq: float | None = 50.0,
) -> np.ndarray:
    """Detect R peaks in a single-lead ECG.

    Parameters
    ----------
    x : 1-D ECG signal (any unit).
    fs : sampling rate in Hz (at least 100 Hz).
    refractory : minimum time between beats in seconds (0.2 s = 300 bpm max).
    mains_freq : power-line frequency for cleaning (50 or 60), or None.

    Returns
    -------
    np.ndarray of int, sample indices of R peaks.

    Notes
    -----
    Assumes an upright (positive) R wave. Inverted leads are on the roadmap.
    """
    x = _validate(x, fs)
    if fs < _MIN_FS:
        raise ValueError(f"fs must be at least {_MIN_FS} Hz, got {fs}")
    if x.size < int(2 * fs):
        raise ValueError("need at least 2 seconds of signal")

    # 1. QRS-enhancing chain
    qrs_band = bandpass(x, fs, 5.0, 15.0, order=2)
    deriv = np.gradient(qrs_band)
    squared = deriv**2
    win = max(int(round(0.15 * fs)), 1)
    mwi = np.convolve(squared, np.ones(win) / win, mode="same")

    # 2. Candidate peaks, at most one per refractory period
    distance = max(int(round(refractory * fs)), 1)
    candidates, _ = signal.find_peaks(mwi, distance=distance)
    if candidates.size == 0:
        return np.array([], dtype=int)

    # 3. Adaptive threshold (signal / noise peak running estimates)
    init = mwi[: int(2 * fs)]
    spki = init.max() / 3.0
    npki = init.mean() / 2.0
    threshold = npki + 0.25 * (spki - npki)
    qrs = []
    for p in candidates:
        if mwi[p] > threshold:
            qrs.append(p)
            spki = 0.125 * mwi[p] + 0.875 * spki
        else:
            npki = 0.125 * mwi[p] + 0.875 * npki
        threshold = npki + 0.25 * (spki - npki)

    # 4. Refine each detection to the R-wave maximum in the cleaned signal
    cleaned = clean_ecg(x, fs, mains_freq=mains_freq)
    half = int(round(0.1 * fs))
    r_peaks = []
    for p in qrs:
        lo, hi = max(p - half, 0), min(p + half + 1, x.size)
        r_peaks.append(lo + int(np.argmax(cleaned[lo:hi])))

    r_peaks = np.unique(np.asarray(r_peaks, dtype=int))
    # Refinement can pull two detections onto nearby samples; keep the stronger.
    if r_peaks.size > 1:
        keep = [r_peaks[0]]
        for r in r_peaks[1:]:
            if r - keep[-1] < distance:
                if cleaned[r] > cleaned[keep[-1]]:
                    keep[-1] = r
            else:
                keep.append(r)
        r_peaks = np.asarray(keep, dtype=int)
    return r_peaks
