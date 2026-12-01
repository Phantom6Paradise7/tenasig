# Roadmap

Each item below can become a GitHub issue. Items marked **good first issue** need no deep signal-processing background.

## v0.2–v0.3: validated ECG

- [x] Validate on MIT-BIH record 100 (see `VALIDATION.md`)
- [x] Run `examples/validate_mitbih.py` on all 44 non-paced records and add the per-record table to `VALIDATION.md` (v0.3)
- [x] Pan-Tompkins **search-back** for missed beats (v0.3)
- [x] T-wave rejection: Pan-Tompkins slope test plus a width test for low sampling rates (v0.2)
- [x] Handle **inverted leads**: `polarity="auto"` (v0.2)
- [x] Run the detector over all 21,799 PTB-XL records and report cross-lead agreement (v0.3)
- [ ] **Giant-beat lockout:** one very large PVC lifts the threshold and the beats after it are missed (MIT-BIH 228: Se 56%; PTB-XL 00858 V3: 1 of 24 beats). Try Hamilton & Tompkins (1986) median peak levels with a proper learning period (a first attempt cost the first beat of many PTB-XL records)
- [ ] **Low-amplitude leads:** T waves and noise counted on leads with a 0.1–0.2 mV QRS (often III, aVL)
- [ ] **Wide QRS:** on bundle-branch-block beats, `polarity="auto"` can mark the initial spike on some leads and the broad deflection on others (PTB-XL 05547)
- [ ] False beats in ventricular flutter (MIT-BIH 207) and real pauses filled by the search-back
- [ ] **good first issue:** add a `plot_ecg(ecg, fs, peaks)` helper (matplotlib as an optional dependency)
- [ ] **good first issue:** add tests for very short signals near the 2 s limit
- [ ] **good first issue:** add docstring examples that run under `pytest --doctest-modules`

## v0.3: more HRV

- [ ] Ectopic / artefact RR correction (e.g. Malik rule, ±20% of the previous RR)
- [ ] Frequency-domain HRV: LF, HF, LF/HF (Lomb-Scargle so no resampling is needed)
- [ ] Poincaré metrics: SD1, SD2
- [ ] **good first issue:** a `hrv_summary()` that returns a pandas DataFrame when pandas is installed

## v0.4: more signals

- [ ] PPG: peak detection and pulse rate
- [ ] SpO2 from red/IR PPG (ratio-of-ratios, with a clear calibration warning)
- [ ] EMG: envelope (RMS, rectify + low-pass), onset detection
- [ ] Respiration rate from ECG (amplitude / RR modulation)

## Low-cost hardware

- [ ] **good first issue:** example that reads an AD8232 ECG module from an Arduino over serial
- [ ] Real-time (streaming) version of the detector
- [ ] Benchmarks on Raspberry Pi

## Docs and community

- [ ] Documentation site (MkDocs) with a step-by-step Pan-Tompkins tutorial notebook
- [ ] **good first issue:** an Amharic translation of the README
- [ ] **good first issue:** add a CITATION.cff file
- [ ] Publish to PyPI
