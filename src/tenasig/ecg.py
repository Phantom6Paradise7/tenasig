"""ECG cleaning and R-peak detection.

The detector follows the Pan-Tompkins pipeline:

    Pan J, Tompkins WJ. "A Real-Time QRS Detection Algorithm."
    IEEE Trans Biomed Eng. 1985;32(3):230-236.

band-pass (5-15 Hz) -> derivative -> squaring -> moving-window integration
-> adaptive threshold with T-wave rejection -> refinement to the dominant QRS
deflection. Search-back for missed beats is not implemented yet (see ROADMAP.md).
"""

from __future__ import annotations

import numpy as np
from scipy import signal

from .filters import _validate, bandpass, lowpass, notch, remove_baseline

__all__ = ["clean_ecg", "detect_r_peaks"]

_MIN_FS = 100.0

# T-wave rejection, for candidates within 360 ms of the previous beat
# (ratios are against the median of the last 8 accepted beats):
_T_SLOPE = 0.5  # slope ratio below this -> T wave (Pan & Tompkins 1985)
_T_SLOPE_WIDE = 0.75  # ... or slope ratio below this
_T_WIDTH = 1.8  # ... together with a half-height width ratio above this
_GLOBAL_MIN_BEATS = 4  # whole-record re-check needs at least this many detections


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
    polarity: str = "auto",
) -> np.ndarray:
    """Detect R peaks (QRS fiducial points) in a single-lead ECG.

    Parameters
    ----------
    x : 1-D ECG signal (any unit).
    fs : sampling rate in Hz (at least 100 Hz).
    refractory : minimum time between beats in seconds (0.2 s = 300 bpm max).
    mains_freq : power-line frequency for cleaning (50 or 60), or None.
    polarity : where to place each beat inside its QRS complex.
        ``"auto"`` (default) uses the dominant QRS deflection of the lead:
        the positive peak on upright leads, the negative peak on leads whose
        QRS points down (often III, aVR, V1). ``"positive"`` always uses the
        maximum, ``"negative"`` always the minimum.

    Returns
    -------
    np.ndarray of int, sample indices of the detected beats.

    Notes
    -----
    T-wave rejection extends Pan & Tompkins (1985). A candidate within 360 ms
    of the previous beat is treated as a T wave if its maximum slope is under
    half the typical QRS slope, or under 0.75 of it while also being more than
    1.8 times as wide. The width test catches tall T waves at low sampling
    rates (e.g. 100 Hz), where the slope test alone is not enough. A second
    pass then drops any detection that is both under half the record's median
    QRS slope and over 1.8 times its median width (this catches T waves at the
    start of a recording, before the running estimates have settled).

    A beat whose peak would be the first or last sample is not reported: its
    true peak is outside the recording (or it is an edge artifact).
    """
    if polarity not in ("auto", "positive", "negative"):
        raise ValueError(f"polarity must be 'auto', 'positive' or 'negative', got {polarity!r}")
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
    #    with T-wave rejection, measured on the cleaned (0.5-40 Hz) signal.
    cleaned = clean_ecg(x, fs, mains_freq=mains_freq)
    abs_clean = np.abs(cleaned)
    abs_slope = np.abs(np.gradient(cleaned))
    slope_half = max(int(round(0.075 * fs)), 1)
    peak_half = int(round(0.1 * fs))
    t_wave_window = int(round(0.36 * fs))

    def max_slope(i):
        return abs_slope[max(i - slope_half, 0) : i + slope_half + 1].max()

    def wave_width(i):
        lo = max(i - peak_half, 0)
        m = lo + int(np.argmax(abs_clean[lo : i + peak_half + 1]))
        return signal.peak_widths(abs_clean, [m], rel_height=0.5)[0][0]

    init = mwi[: int(2 * fs)]
    spki = init.max() / 3.0
    npki = init.mean() / 2.0
    threshold = npki + 0.25 * (spki - npki)
    qrs, slopes, widths = [], [], []
    for p in candidates:
        is_beat = mwi[p] > threshold
        slope = width = None
        if is_beat and qrs and p - qrs[-1] < t_wave_window:
            slope, width = max_slope(p), wave_width(p)
            slope_ratio = slope / np.median(slopes[-8:])
            width_ratio = width / max(np.median(widths[-8:]), 1.0)
            if slope_ratio < _T_SLOPE or (
                slope_ratio < _T_SLOPE_WIDE and width_ratio > _T_WIDTH
            ):
                is_beat = False  # T wave
        if is_beat:
            qrs.append(p)
            slopes.append(slope if slope is not None else max_slope(p))
            widths.append(width if width is not None else wave_width(p))
            spki = 0.125 * mwi[p] + 0.875 * spki
        else:
            npki = 0.125 * mwi[p] + 0.875 * npki
        threshold = npki + 0.25 * (spki - npki)

    if not qrs:
        return np.array([], dtype=int)

    # 3b. Second pass against the whole record. Early on, the running medians
    #     rest on one or two beats (and the first detection may itself be the
    #     T wave of a beat cut off at the start), so re-check every detection
    #     against the median QRS of the record. Both conditions must hold.
    if len(qrs) >= _GLOBAL_MIN_BEATS:
        s_med, w_med = np.median(slopes), max(np.median(widths), 1.0)
        qrs = [
            p
            for p, s_, w_ in zip(qrs, slopes, widths)
            if not (s_ / s_med < _T_SLOPE and w_ / w_med > _T_WIDTH)
        ]

    # 4. Refine each detection to the QRS peak in the cleaned signal
    windows = [(max(p - peak_half, 0), min(p + peak_half + 1, x.size)) for p in qrs]
    if polarity == "auto":
        pos = np.median([cleaned[lo:hi].max() for lo, hi in windows])
        neg = np.median([-cleaned[lo:hi].min() for lo, hi in windows])
        polarity = "negative" if neg > pos else "positive"
    sign = 1.0 if polarity == "positive" else -1.0
    oriented = sign * cleaned
    r_peaks = [lo + int(np.argmax(oriented[lo:hi])) for lo, hi in windows]

    r_peaks = np.unique(np.asarray(r_peaks, dtype=int))
    # Refinement can pull two detections onto nearby samples; keep the stronger.
    if r_peaks.size > 1:
        keep = [r_peaks[0]]
        for r in r_peaks[1:]:
            if r - keep[-1] < distance:
                if oriented[r] > oriented[keep[-1]]:
                    keep[-1] = r
            else:
                keep.append(r)
        r_peaks = np.asarray(keep, dtype=int)
    # 5. A beat must peak inside the recording. If the maximum is the first or
    #    last sample, it is a filter edge transient, baseline drift, or a QRS cut
    #    off by the end of the recording whose true peak lies outside it. Same
    #    convention as scipy.signal.find_peaks, which never returns the end samples.
    return r_peaks[(r_peaks > 0) & (r_peaks < x.size - 1)]
