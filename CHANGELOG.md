# Changelog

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
