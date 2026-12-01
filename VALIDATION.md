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

## PTB-XL, record 00001 (100 Hz, 12 leads, 10 s)

PTB-XL has no beat-by-beat annotations, so the check is agreement across the 12 leads
of the same heartbeats. Settings: `detect_r_peaks(x, 100, mains_freq=50)`.

| Version | Leads with 11 beats | Problem |
|---|---|---|
| v0.1 | 11 of 12 | aVF: 21 beats (tall T waves counted as beats). III, aVR, V1: beat marked on a small positive bump instead of the negative QRS, up to ~50 ms off |
| v0.2 | 12 of 12 | none: every lead marks the same 11 beats, within 20 ms of lead II (2 samples at 100 Hz) |

This record is kept as a regression test in `tests/data/` (CC BY 4.0, see the README there).

Source: Wagner P et al. PTB-XL, a large publicly available electrocardiography dataset.
PhysioNet, https://doi.org/10.13026/kfzx-aw45.
