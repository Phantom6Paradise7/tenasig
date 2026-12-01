# Test data

`ptbxl_00001_lr.npz`: record 00001 (100 Hz version), 12 leads, 10 s, from PTB-XL.

Arrays: `signal` (1000 × 12, mV, float32), `fs` (100), `leads` (lead names).
Converted from the WFDB files with `wfdb.rdrecord`; values otherwise unchanged.

Source: Wagner P, Strodthoff N, Bousseljot R, Samek W, Schaeffter T. PTB-XL, a large
publicly available electrocardiography dataset (version 1.0.3). PhysioNet (2022).
https://doi.org/10.13026/kfzx-aw45. Licensed under CC BY 4.0.

Why it's here: on this record, lead aVF has T waves about as tall as the R waves,
and leads III, aVR and V1 have negative QRS complexes. v0.1 counted the aVF
T waves as beats (21 instead of 11) and placed beats off the QRS on the
inverted leads. `tests/test_regressions.py` keeps both bugs fixed.
