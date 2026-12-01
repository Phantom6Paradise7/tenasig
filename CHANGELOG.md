# Changelog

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
