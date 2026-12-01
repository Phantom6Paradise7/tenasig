"""Scoring a beat detector against reference annotations.

Uses the usual matching rule: a detection is a true positive if it lies
within ``tolerance`` seconds of an unmatched reference beat (ANSI/AAMI EC57
uses 150 ms).
"""

from __future__ import annotations

import numpy as np

__all__ = ["match_beats"]


def match_beats(detected, reference, fs: float, tolerance: float = 0.15) -> dict:
    """Greedy one-to-one matching of detected vs reference beats.

    Returns a dict with tp, fp, fn, sensitivity, ppv (positive predictive
    value) and f1.
    """
    det = np.sort(np.asarray(detected, dtype=int))
    ref = np.sort(np.asarray(reference, dtype=int))
    tol = int(round(tolerance * fs))
    used = np.zeros(det.size, dtype=bool)
    tp = 0
    for r in ref:
        lo = np.searchsorted(det, r - tol, side="left")
        hi = np.searchsorted(det, r + tol, side="right")
        best, best_dist = -1, None
        for i in range(lo, hi):
            if not used[i]:
                d = abs(int(det[i]) - int(r))
                if best_dist is None or d < best_dist:
                    best, best_dist = i, d
        if best >= 0:
            used[best] = True
            tp += 1
    fp = int(det.size - tp)
    fn = int(ref.size - tp)
    se = tp / (tp + fn) if tp + fn else 0.0
    ppv = tp / (tp + fp) if tp + fp else 0.0
    f1 = 2 * se * ppv / (se + ppv) if se + ppv else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "sensitivity": se, "ppv": ppv, "f1": f1}
