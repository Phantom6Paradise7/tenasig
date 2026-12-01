# Validation

## MIT-BIH Arrhythmia Database, record 100

Data: record 100 from the MIT-BIH Arrhythmia Database (Moody & Mark 2001, PhysioNet),
30 min, 360 Hz, 2273 annotated beats (2239 N, 33 A, 1 V).
Settings: `detect_r_peaks(x, 360, mains_freq=60)`, matching window 150 ms. Results are the same for v0.1 and v0.2.

| Lead | Reference beats | Detected | TP | FP | FN | Sensitivity | PPV |
|---|---|---|---|---|---|---|---|
| MLII | 2273 | 2273 | 2273 | 0 | 0 | 100.00% | 100.00% |
| V5 | 2273 | 2268 | 2268 | 0 | 5 | 99.78% | 100.00% |

R-peak timing on MLII versus the annotations: median error 0.0 ms, 95th percentile of absolute error 2.8 ms.

HRV from the detected beats closely matches HRV from the annotated beats (MLII; HRV here uses all beats, including the 34 non-normal ones):

| Metric | From detected beats | From annotations |
|---|---|---|
| Mean RR (ms) | 794.6 | 794.6 |
| SDNN (ms) | 48.5 | 48.8 |
| RMSSD (ms) | 62.4 | 63.2 |
| pNN50 (%) | 10.3 | 10.0 |

**Caveat:** record 100 is one of the easiest records in the database (mostly normal sinus rhythm, clean signal). These results say the pipeline works on real data; they do not show performance on noisy or arrhythmic records. The full 44-record run is on the roadmap.

Reproduce:

```bash
pip install -e ".[validation]"
git clone --depth 1 https://github.com/MIT-LCP/wfdb-python.git
python examples/validate_mitbih.py wfdb-python/sample-data 100
```

## PTB-XL, records 00001 to 00006 (100 Hz, 12 leads, 10 s each)

PTB-XL has no beat-by-beat annotations, so the check is whether all 12 leads of a
record find the same heartbeats. Settings: `detect_r_peaks(x, 100, mains_freq=50)`.

| Record | Beats | Heart rate | Leads agreeing (v0.1) | Leads agreeing (v0.2.1) | Max spread vs lead II |
|---|---|---|---|---|---|
| 00001 | 11 | 64 bpm | 11/12 (aVF: T waves counted) | 12/12 | 20 ms |
| 00002 | 8 | 47 bpm | not run | 12/12 | 30 ms |
| 00003 | 11 | 64 bpm | not run | 12/12 | 20 ms |
| 00004 | 13 | 75 bpm | not run | 12/12 | 30 ms |
| 00005 | 11 | 66 bpm | not run | 12/12 | 10 ms |
| 00006 | 13 | 83 bpm | 11/12 in v0.2.0 (aVL: 2 T waves counted) | 12/12 | 20 ms |
| **Total** | | | | **72/72** | |

At 100 Hz one sample is 10 ms, so a 20–30 ms spread is 2–3 samples. Some of it is
real: different leads see the QRS peak at slightly different times, and on leads where
the QRS points down the beat is placed on the negative deflection.

Bugs found here and fixed (see CHANGELOG.md):
- v0.1, 00001 aVF: tall T waves counted as beats (21 instead of 11).
- v0.1, 00001 III/aVR/V1: beat marked on a small positive bump instead of the negative QRS.
- v0.2.0, 00006 aVL: tall, opposite-sign T waves; one belonged to a beat cut off at the
  start of the recording, before the detector had a reference QRS.

All six records are regression tests in `tests/data/` (CC BY 4.0, see the README there).

**Caveat:** six records, all fairly clean sinus rhythm. The next step is to run all
21,799 PTB-XL records (see ROADMAP.md).

Source: Wagner P et al. PTB-XL, a large publicly available electrocardiography dataset.
PhysioNet, https://doi.org/10.13026/kfzx-aw45.
