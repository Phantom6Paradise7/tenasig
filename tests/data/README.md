# Test data

`ptbxl_0000N_lr.npz` (N = 1 to 6): PTB-XL records 00001 to 00006, 100 Hz version,
12 leads, 10 s each.

Arrays: `signal` (1000 × 12, mV, float32), `fs` (100), `leads` (lead names).
Converted from the WFDB `.dat` files (16-bit, 1000 units per mV); values otherwise unchanged.

Source: Wagner P, Strodthoff N, Bousseljot R, Samek W, Schaeffter T. PTB-XL, a large
publicly available electrocardiography dataset (version 1.0.3). PhysioNet (2022).
https://doi.org/10.13026/kfzx-aw45. Licensed under CC BY 4.0.

Why it's here: on this record, lead aVF has T waves about as tall as the R waves,
and leads III, aVR and V1 have negative QRS complexes. v0.1 counted the aVF
T waves as beats (21 instead of 11) and placed beats off the QRS on the
inverted leads. On record 00006, lead aVL has T waves as tall as its QRS and of
opposite sign; an earlier v0.2 draft counted two of them (one belonging to a beat
cut off at the start of the recording). `tests/test_regressions.py` keeps all
these fixed.
