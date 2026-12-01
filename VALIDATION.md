# Validation

## MIT-BIH Arrhythmia Database, record 100

Data: record 100 from the MIT-BIH Arrhythmia Database (Moody & Mark 2001, PhysioNet),
30 min, 360 Hz, 2273 annotated beats (2239 N, 33 A, 1 V).
Settings: `detect_r_peaks(x, 360, mains_freq=60)`, matching window 150 ms.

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
