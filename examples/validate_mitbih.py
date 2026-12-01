"""Score the R-peak detector on the MIT-BIH Arrhythmia Database (PhysioNet).

    pip install -e ".[validation]"
    python examples/validate_mitbih.py

Downloads records from PhysioNet on first run. To score local files instead
(e.g. the MIT-BIH record 100 shipped in wfdb-python's sample-data folder):

    python examples/validate_mitbih.py path/to/sample-data 100

Uses lead MLII (selected by name: it is channel 0 in every record except 114,
where the channels are swapped) and the standard 150 ms matching window.
Non-beat annotations are ignored. Also prints how far each annotated beat is from
the nearest detection, for normal (N), ventricular (V) and other beats.
"""

import sys
from collections import defaultdict

import numpy as np
import wfdb

from tenasig import detect_r_peaks, match_beats

RECORDS = [
    "100", "101", "103", "105", "106", "108", "109", "111", "112", "113",
    "114", "115", "116", "117", "118", "119", "121", "122", "123", "124",
    "200", "201", "202", "203", "205", "207", "208", "209", "210", "212",
    "213", "214", "215", "219", "220", "221", "222", "223", "228", "230",
    "231", "232", "233", "234",
]  # 48 records minus the 4 paced ones (102, 104, 107, 217)
BEAT_SYMBOLS = set("NLRBAaJSVrFejnE/fQ?")

LOCAL_DIR = sys.argv[1] if len(sys.argv) > 1 else None
if len(sys.argv) > 2:
    RECORDS = sys.argv[2:]


def _load(rec):
    if LOCAL_DIR:
        path = f"{LOCAL_DIR}/{rec}"
        return wfdb.rdrecord(path), wfdb.rdann(path, "atr")
    return wfdb.rdrecord(rec, pn_dir="mitdb"), wfdb.rdann(rec, "atr", pn_dir="mitdb")


total = {"tp": 0, "fp": 0, "fn": 0}
errors = defaultdict(list)  # beat type -> placement error (ms) of the nearest detection
print(f"{'rec':>4} {'beats':>6} {'TP':>6} {'FP':>5} {'FN':>5} {'Se':>7} {'PPV':>7}")
for rec in RECORDS:
    record, ann = _load(rec)
    ref = [s for s, sym in zip(ann.sample, ann.symbol) if sym in BEAT_SYMBOLS]
    fs = record.fs
    x = record.p_signal[:, record.sig_name.index("MLII")]
    det = detect_r_peaks(x, fs, mains_freq=60)  # US recordings
    m = match_beats(det, ref, fs, tolerance=0.15)
    for s, sym in zip(ann.sample, ann.symbol):
        if sym in BEAT_SYMBOLS and det.size:
            e = det[np.argmin(np.abs(det - s))] - s
            if abs(e) <= 0.15 * fs:
                errors["N" if sym == "N" else "V" if sym == "V" else "other"].append(1000 * e / fs)
    for k in total:
        total[k] += m[k]
    print(f"{rec:>4} {len(ref):6d} {m['tp']:6d} {m['fp']:5d} {m['fn']:5d} "
          f"{m['sensitivity']:7.4f} {m['ppv']:7.4f}")

se = total["tp"] / (total["tp"] + total["fn"])
ppv = total["tp"] / (total["tp"] + total["fp"])
print(f"\nGross: Se {se:.4f}  PPV {ppv:.4f}")
print(f"TP {total['tp']}, FP {total['fp']}, FN {total['fn']}")


print("\nBeat placement: nearest detection within 150 ms of each annotated beat")
print(f"{'type':>6} {'beats':>7} {'median':>8} {'p95':>8} {'>50 ms':>8}")
for k in ("N", "V", "other"):
    a = np.abs(errors[k])
    if a.size:
        print(f"{k:>6} {a.size:7d} {np.median(a):6.1f}ms {np.percentile(a, 95):6.1f}ms "
              f"{100 * np.mean(a > 50):7.2f}%")
