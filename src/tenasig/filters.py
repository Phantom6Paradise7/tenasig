"""Zero-phase filters for physiological signals.

All filters use forward-backward filtering (``sosfiltfilt`` / ``filtfilt``),
so they add no phase delay: peaks stay where they were in time.
"""

from __future__ import annotations

import numpy as np
from scipy import signal

__all__ = ["bandpass", "highpass", "lowpass", "notch", "remove_baseline"]


def _validate(x, fs: float) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    if x.ndim != 1:
        raise ValueError(f"signal must be 1-D, got shape {x.shape}")
    if x.size == 0:
        raise ValueError("signal is empty")
    if not np.all(np.isfinite(x)):
        raise ValueError("signal contains NaN or inf")
    if not np.isfinite(fs) or fs <= 0:
        raise ValueError(f"fs must be a positive number, got {fs}")
    return x


def _check_freq(freq: float, fs: float, name: str) -> None:
    nyq = fs / 2.0
    if not 0 < freq < nyq:
        raise ValueError(f"{name}={freq} Hz must be between 0 and Nyquist ({nyq} Hz)")


def _min_len(order: int) -> int:
    # sosfiltfilt default padlen is 3 * (2 * n_sections + 1) roughly; be safe.
    return 3 * (2 * order + 1) + 1


def _apply_sos(x: np.ndarray, sos: np.ndarray, order: int) -> np.ndarray:
    if x.size <= _min_len(order):
        raise ValueError(
            f"signal too short ({x.size} samples) for an order-{order} filter"
        )
    return signal.sosfiltfilt(sos, x)


def bandpass(x, fs: float, low: float, high: float, order: int = 4) -> np.ndarray:
    """Butterworth band-pass filter (zero phase)."""
    x = _validate(x, fs)
    _check_freq(low, fs, "low")
    _check_freq(high, fs, "high")
    if low >= high:
        raise ValueError(f"low ({low}) must be below high ({high})")
    sos = signal.butter(order, [low, high], btype="bandpass", fs=fs, output="sos")
    return _apply_sos(x, sos, order)


def highpass(x, fs: float, cutoff: float, order: int = 4) -> np.ndarray:
    """Butterworth high-pass filter (zero phase)."""
    x = _validate(x, fs)
    _check_freq(cutoff, fs, "cutoff")
    sos = signal.butter(order, cutoff, btype="highpass", fs=fs, output="sos")
    return _apply_sos(x, sos, order)


def lowpass(x, fs: float, cutoff: float, order: int = 4) -> np.ndarray:
    """Butterworth low-pass filter (zero phase)."""
    x = _validate(x, fs)
    _check_freq(cutoff, fs, "cutoff")
    sos = signal.butter(order, cutoff, btype="lowpass", fs=fs, output="sos")
    return _apply_sos(x, sos, order)


def notch(x, fs: float, freq: float = 50.0, quality: float = 30.0) -> np.ndarray:
    """Remove power-line interference at ``freq`` Hz.

    The default is 50 Hz, the mains frequency in Ethiopia, most of Africa,
    Europe and Asia. Use ``freq=60`` in the Americas.
    """
    x = _validate(x, fs)
    _check_freq(freq, fs, "freq")
    b, a = signal.iirnotch(freq, quality, fs=fs)
    if x.size <= 3 * max(len(a), len(b)):
        raise ValueError(f"signal too short ({x.size} samples) for the notch filter")
    return signal.filtfilt(b, a, x)


def remove_baseline(x, fs: float, cutoff: float = 0.5, order: int = 2) -> np.ndarray:
    """Remove slow baseline wander (breathing, electrode movement)."""
    return highpass(x, fs, cutoff, order=order)
