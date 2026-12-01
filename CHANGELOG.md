# Changelog

## 0.3.0

Found by the first run over all 21,799 PTB-XL records and all 44 MIT-BIH records
(see VALIDATION.md for the full before/after numbers).

- **Beats reported on the first or last sample.** Filter edge transients and
  baseline ramps at the ends of a recording were reported as beats, and a QRS cut
  off by the end of a recording was reported by some leads but not others
  (PTB-XL 00067, 01530, 01394). A beat whose peak would be the first or last
  sample is no longer reported.
- **Search-back for missed beats** (Pan & Tompkins 1985). Small beats in an
  otherwise regular rhythm were missed (PTB-XL 00057 lead III: 6 of 11 beats).
  Any RR gap longer than 1.66 median RR intervals is searched again, and the
  steepest QRS-like candidate in it is accepted. Candidates are judged on QRS
  slope and width in the cleaned signal rather than on half the integrator
  threshold, because at 100 Hz a narrow QRS can sit at noise level in the
  5–15 Hz integrator. This can fill a real pause with a P wave or noise.
- scipy's `PeakPropertyWarning` no longer leaks out of `detect_r_peaks`.
- `examples/validate_mitbih.py` selects lead MLII by name (record 114 has its
  channels swapped and was scored on V5) and prints TP/FP/FN per record.
- New regression fixtures: PTB-XL 00039, 00057, 00067, 00163, 01394, 01530.

Results: MIT-BIH (44 records, MLII) gross Se 96.95% → 98.03%, PPV 99.68% →
99.57%. PTB-XL records where all 12 leads agree 51.77% → 55.91%.

## 0.2.1

- **T wave at the start of a recording counted as a beat.** Found on PTB-XL 00006, lead
  aVL, where the T waves are as tall as the QRS and of opposite sign. The first
  detection was the T wave of a beat cut off at the start, so the running T-wave check
  had a bad reference. A second pass now re-checks every detection against the
  record's median QRS slope and width (needs at least 4 detections).
- Regression fixtures: PTB-XL records 00002 to 00006. All 72 leads of the 6 records
  now agree on their beats.

## 0.2.0

Fixed two bugs found on PTB-XL record 00001:

- **T waves counted as beats.** On leads where the T wave is as tall as the R wave
  (aVF on this record), the detector counted 21 beats instead of 11. Candidates within
  360 ms of the previous beat are now rejected as T waves using the Pan-Tompkins slope
  test plus a width test. The width test is needed at low sampling rates (100 Hz),
  where the slope test alone misses tall T waves.
- **Wrong beat position on inverted leads.** On leads with a negative QRS (III, aVR, V1)
  the beat was placed on a small positive bump, up to ~50 ms away. New
  `polarity="auto"` (default) places beats on the dominant QRS deflection;
  `"positive"` and `"negative"` force it.

Also added `t_amplitude` to `synthetic_ecg` and regression tests in
`tests/test_regressions.py`.

## 0.1.0

First release: filters, Pan-Tompkins R-peak detection, time-domain HRV, beat matching,
synthetic ECG.
