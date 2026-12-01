# Validation

Every number here comes from a script in `examples/` that you can rerun. Caveats
are stated next to the numbers. tenasig is not a medical device.

## Summary (v0.3.0)

| Dataset | Measure | v0.2.1 | v0.3.0 |
|---|---|---|---|
| MIT-BIH Arrhythmia, 44 records, lead MLII | Gross sensitivity | 96.95% | 98.03% |
| | Gross PPV | 99.68% | 99.57% |
| PTB-XL, all 21,799 records (100 Hz) | Records where all 12 leads agree | 51.77% | 55.91% |
| | Leads agreeing with the record's majority | 89.75% | 91.11% |

## MIT-BIH Arrhythmia Database, all 44 non-paced records

Data: MIT-BIH Arrhythmia Database (Moody & Mark 2001, PhysioNet), 48 half-hour
records at 360 Hz, minus the 4 paced records (102, 104, 107, 217) as is usual.
Lead MLII (selected by name; it is channel 0 in every record except 114).
Settings: `detect_r_peaks(x, 360, mains_freq=60)`, matching window 150 ms, all
beat annotations (`NLRBAaJSVrFejnE/fQ?`) used as reference.

Gross over 100,733 annotated beats: **Se 98.03%, PPV 99.57%** (TP 98,753,
FP 428, FN 1,980). v0.2.1: Se 96.95%, PPV 99.68% (TP 97,665, FP 318, FN 3,068).

| Record | Beats | TP | FP | FN | Se | PPV | Se (v0.2.1) | PPV (v0.2.1) |
|---|---|---|---|---|---|---|---|---|
| 100 | 2273 | 2273 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| 101 | 1865 | 1863 | 5 | 2 | 99.89% | 99.73% | 99.89% | 99.73% |
| 103 | 2084 | 2082 | 0 | 2 | 99.90% | 100.00% | 99.71% | 100.00% |
| 105 | 2572 | 2560 | 32 | 12 | 99.53% | 98.77% | 99.42% | 98.76% |
| 106 | 2027 | 1881 | 1 | 146 | 92.80% | 99.95% | 92.70% | 99.95% |
| 108 | 1763 | 1691 | 171 | 72 | 95.92% | 90.82% | 95.63% | 90.89% |
| 109 | 2532 | 2532 | 0 | 0 | 100.00% | 100.00% | 99.80% | 100.00% |
| 111 | 2124 | 2121 | 0 | 3 | 99.86% | 100.00% | 99.39% | 100.00% |
| 112 | 2539 | 2539 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| 113 | 1795 | 1795 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| 114 | 1879 | 1878 | 0 | 1 | 99.95% | 100.00% | 99.89% | 100.00% |
| 115 | 1953 | 1953 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| 116 | 2412 | 2390 | 3 | 22 | 99.09% | 99.87% | 98.80% | 99.87% |
| 117 | 1535 | 1535 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| 118 | 2278 | 2278 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| 119 | 1987 | 1987 | 1 | 0 | 100.00% | 99.95% | 100.00% | 99.95% |
| 121 | 1863 | 1862 | 0 | 1 | 99.95% | 100.00% | 99.89% | 100.00% |
| 122 | 2476 | 2476 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| 123 | 1518 | 1515 | 0 | 3 | 99.80% | 100.00% | 99.80% | 100.00% |
| 124 | 1619 | 1588 | 0 | 31 | 98.09% | 100.00% | 97.96% | 100.00% |
| 200 | 2601 | 2595 | 3 | 6 | 99.77% | 99.88% | 99.77% | 99.96% |
| 201 | 1963 | 1901 | 0 | 62 | 96.84% | 100.00% | 96.48% | 100.00% |
| 202 | 2136 | 2119 | 0 | 17 | 99.20% | 100.00% | 99.06% | 100.00% |
| 203 | 2980 | 2893 | 17 | 87 | 97.08% | 99.42% | 90.81% | 99.60% |
| 205 | 2656 | 2645 | 0 | 11 | 99.59% | 100.00% | 99.59% | 100.00% |
| 207 | 1860 | 1808 | 173 | 52 | 97.20% | 91.27% | 96.99% | 95.50% |
| 208 | 2955 | 2843 | 3 | 112 | 96.21% | 99.89% | 96.01% | 99.93% |
| 209 | 3005 | 3005 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| 210 | 2650 | 2615 | 5 | 35 | 98.68% | 99.81% | 97.62% | 99.85% |
| 212 | 2748 | 2748 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| 213 | 3251 | 3246 | 0 | 5 | 99.85% | 100.00% | 99.72% | 100.00% |
| 214 | 2262 | 2252 | 1 | 10 | 99.56% | 99.96% | 99.51% | 99.96% |
| 215 | 3363 | 3360 | 0 | 3 | 99.91% | 100.00% | 99.85% | 100.00% |
| 219 | 2154 | 2152 | 0 | 2 | 99.91% | 100.00% | 99.68% | 100.00% |
| 220 | 2048 | 2048 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| 221 | 2427 | 2101 | 0 | 326 | 86.57% | 100.00% | 86.53% | 100.00% |
| 222 | 2483 | 2453 | 0 | 30 | 98.79% | 100.00% | 97.30% | 100.00% |
| 223 | 2605 | 2590 | 0 | 15 | 99.42% | 100.00% | 99.27% | 100.00% |
| 228 | 2053 | 1151 | 6 | 902 | 56.06% | 99.48% | 19.39% | 99.25% |
| 230 | 2256 | 2256 | 0 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| 231 | 1571 | 1570 | 0 | 1 | 99.94% | 100.00% | 99.94% | 100.00% |
| 232 | 1780 | 1779 | 7 | 1 | 99.94% | 99.61% | 99.89% | 100.00% |
| 233 | 3079 | 3074 | 0 | 5 | 99.84% | 100.00% | 99.68% | 100.00% |
| 234 | 2753 | 2750 | 0 | 3 | 99.89% | 100.00% | 99.89% | 100.00% |

Where it still fails:
- **228 (Se 56%)**: frequent large PVCs. A very large ectopic beat lifts the
  running signal level and the normal beats after it fall under the threshold
  (the "lockout", also seen on PTB-XL). In an experiment, Hamilton & Tompkins
  (1986) median peak levels raised 228 to 95.6%, but cost the first beat of many
  PTB-XL records, so they are not in v0.3.0 (see ROADMAP.md).
- **221 (Se 87%)**, **106 (93%)**: atrial fibrillation with PVCs (221) and
  frequent PVCs (106). Not investigated yet.
- **207 (PPV 91%)** and **108 (PPV 91%)**: false beats. 207 contains a
  ventricular flutter episode; the search-back added 88 of its 173 false beats.
  108 is known for large P waves and noise; not investigated yet.

Reproduce (MIT-BIH is downloaded from PhysioNet, or pass a local folder):

```bash
pip install -e ".[validation]"
python examples/validate_mitbih.py
python examples/validate_mitbih.py path/to/mitdb        # local copy
```

### Record 100 in detail (v0.2)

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

**Caveat:** record 100 is one of the easiest records in the database (mostly normal sinus rhythm, clean signal). v0.3.0 still scores 2273/2273 on MLII with no false beats. See the 44-record table above for the harder records.

Reproduce:

```bash
pip install -e ".[validation]"
git clone --depth 1 https://github.com/MIT-LCP/wfdb-python.git
python examples/validate_mitbih.py wfdb-python/sample-data 100
```

## PTB-XL, all 21,799 records (100 Hz, 12 leads, 10 s each)

Data: PTB-XL version 1.0.3 (Wagner et al., PhysioNet), the 100 Hz files.
PTB-XL has no beat-by-beat annotations, so the check is whether the 12 leads of a
record find the same heartbeats. Settings: `detect_r_peaks(x, 100, mains_freq=50)`.
A lead **agrees** if it finds the majority beat count of the record and each of its
beats is within 50 ms of the consensus (the median time across agreeing leads).

**What this does and does not show.** Agreement is a consistency check, not
accuracy: if every lead misses the same beat, the record still "agrees". It is
also strict: a record with eleven perfect leads and one noisy, nearly flat lead
fails. Use it to compare versions and to find failure cases, not as a
sensitivity figure.

| Measure | v0.2.1 | + edge rule | + search-back (v0.3.0) |
|---|---|---|---|
| Records where all leads agree | 11,286 (51.77%) | 11,735 (53.83%) | 12,187 (55.91%) |
| Records where all but at most one lead agree | 16,245 (74.52%) | 16,813 (77.13%) | 17,024 (78.10%) |
| Leads agreeing, overall (of 261,588) | 234,776 (89.75%) | 237,092 (90.64%) | 238,331 (91.11%) |
| Records with no beats found / crashes | 0 / 0 | 0 / 0 | 0 / 0 |

The v0.3.0 column was run on the search-back commit. The later v0.3.0 commits only
silence a scipy warning and fix the MIT-BIH script; they do not change detections
(MIT-BIH output checked identical).

By lead (lead finds the majority beat count), v0.2.1 → v0.3.0:
I 92.54 → 93.66%, II 92.96 → 93.82%, III 85.20 → 88.15%, aVR 93.95 → 94.68%,
aVL 86.83 → 89.29%, aVF 87.90 → 89.72%, V1 92.72 → 94.51%, V2 93.60 → 95.15%,
V3 94.22 → 95.08%, V4 95.31 → 96.05%, V5 96.05 → 96.61%, V6 95.70 → 96.43%.

By rhythm label (from `scp_codes`; records where all leads agree):

| Rhythm | Records | v0.2.1 | v0.3.0 |
|---|---|---|---|
| SR (sinus rhythm) | 16,748 | 55.15% | 59.35% |
| AFIB | 1,514 | 34.35% | 38.84% |
| STACH | 826 | 38.98% | 45.04% |
| SARRH | 772 | 46.89% | 50.52% |
| (no rhythm label) | 769 | 50.46% | 53.45% |
| SBRAD | 637 | 56.20% | 59.50% |
| PACE | 294 | 6.46% | 7.82% |
| SVARR | 157 | 39.49% | 40.13% |
| BIGU | 82 | 18.29% | 17.07% |
| AFLT | 73 | 20.55% | 26.03% |
| SVTAC | 27 | 37.04% | 37.04% |
| PSVT | 24 | 37.50% | 41.67% |
| TRIGU | 20 | 5.00% | 10.00% |

### What the failures are (v0.2.1 run)

Of the 10,513 records that failed in v0.2.1: 5,783 had a lead with extra beats,
4,392 a lead with missed beats, and 1,131 failed only on beat placement. Looking
at plots of failing leads, the main types were:

1. **Record edges** (fixed in v0.3.0). Beats reported on the first or last
   sample: filter edge transients, baseline ramps, and QRS complexes cut off by
   the end of the recording that some leads reported and others did not.
2. **Missed small beats** (fixed in v0.3.0 by the search-back). Beat-to-beat
   amplitude changes; squaring in the integrator turns a half-height beat into a
   quarter-energy one, under the threshold.
3. **Low-amplitude leads** (open). Leads whose QRS axis is nearly perpendicular
   to the lead (often III, aVL) have a QRS of 0.1–0.2 mV, about the size of the
   T wave or the noise; T waves and noise get counted.
4. **Giant ectopic beats** (open). One very large PVC or artefact lifts the
   signal level and the lead loses most of its beats (618 records in v0.2.1 had a
   lead with half its beats or fewer, e.g. 00858 V3 found 1 of 24 beats).
5. **Wide QRS / bundle branch block** (open). On a biphasic wide QRS, `polarity="auto"`
   places the beat on the initial spike in some leads and on the broad deflection
   up to ~130 ms later in others (e.g. 05547). RR intervals within each lead are
   still consistent.
6. **Paced rhythms, bigeminy, trigeminy** (open): see the rhythm table.

Regression fixtures from this run are in `tests/data/` (see the README there).

Reproduce (reads straight from the PhysioNet zip; about 30 min with 3–4 worker processes):

```bash
python examples/validate_ptbxl.py path/to/ptb-xl-1.0.3.zip
```

### PTB-XL records 00001 to 00006 in detail (v0.2)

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


## Synthetic signals

`tests/` also checks the detector on synthetic ECG with known beat times:
40–180 bpm, 100–1000 Hz, noise, baseline wander, 50/60 Hz mains, tall T waves,
inverted signals, and (v0.3.0) every 4th beat at 35–40% amplitude.

## Sources

- Moody GB, Mark RG. The impact of the MIT-BIH Arrhythmia Database. *IEEE Eng
  Med Biol.* 2001;20(3):45–50. https://doi.org/10.13026/C2F305
- Wagner P, Strodthoff N, Bousseljot R, Samek W, Schaeffter T. PTB-XL, a large
  publicly available electrocardiography dataset (version 1.0.3). PhysioNet
  (2022). https://doi.org/10.13026/kfzx-aw45
- Goldberger AL et al. PhysioBank, PhysioToolkit, and PhysioNet. *Circulation.*
  2000;101(23):e215–e220.
