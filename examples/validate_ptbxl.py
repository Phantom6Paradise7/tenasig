"""Run the R-peak detector on every PTB-XL record and measure cross-lead agreement.

PTB-XL has no beat-by-beat annotations, so the check is: do all 12 leads of a
record find the same heartbeats? Reads straight from the PhysioNet zip, no
unzipping needed.

    python examples/validate_ptbxl.py path/to/ptb-xl-1.0.3.zip
    python examples/validate_ptbxl.py path/to/ptb-xl-1.0.3.zip --limit 500   # quick test
    python examples/validate_ptbxl.py path/to/ptb-xl-1.0.3.zip --rate 500    # 500 Hz files

Writes to ./ptbxl_results/:
    results.csv   one row per record (beat counts per lead, agreement, spread)
    summary.md    overall numbers, plus a breakdown by rhythm
    worst/        plots of the records with the worst agreement (needs matplotlib)
"""

from __future__ import annotations

import argparse
import ast
import csv
import io
import multiprocessing as mp
import re
import sys
import time
import traceback
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from tenasig import detect_r_peaks

RHYTHMS = ["SR", "AFIB", "STACH", "SARRH", "SBRAD", "PACE", "SVARR", "BIGU",
           "AFLT", "SVTAC", "PSVT", "TRIGU"]
SPREAD_OK = 0.05  # s: a lead "agrees" if its beats are within 50 ms of the consensus


# ---------------------------------------------------------------- reading
def parse_header(text: str):
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    first = lines[0].split()
    n_sig, fs, n_samp = int(first[1]), float(first[2].split("/")[0]), int(first[3])
    names, gains, baselines, fmts = [], [], [], []
    for ln in lines[1 : 1 + n_sig]:
        parts = ln.split()
        fmts.append(parts[1])
        m = re.match(r"([\d.eE+-]+)(?:\((-?\d+)\))?", parts[2])
        gains.append(float(m.group(1)) or 200.0)
        baselines.append(int(m.group(2)) if m.group(2) else int(parts[4]))
        names.append(parts[-1].upper())
    if set(fmts) != {"16"}:
        raise ValueError(f"unsupported WFDB format {fmts}")
    return n_sig, fs, n_samp, names, np.array(gains), np.array(baselines)


def read_record(zf: zipfile.ZipFile, base: str):
    n_sig, fs, n_samp, names, gains, baselines = parse_header(
        zf.read(base + ".hea").decode("ascii", "replace"))
    raw = np.frombuffer(zf.read(base + ".dat"), dtype="<i2")
    raw = raw[: n_samp * n_sig].reshape(n_samp, n_sig)
    return (raw - baselines) / gains, fs, names


def find_records(zf: zipfile.ZipFile, rate: int):
    folder = "records100" if rate == 100 else "records500"
    suffix = "_lr.hea" if rate == 100 else "_hr.hea"
    names = zf.namelist()
    return sorted(n[:-4] for n in names if f"/{folder}/" in "/" + n and n.endswith(suffix))


def load_labels(zf: zipfile.ZipFile):
    """ecg_id -> list of rhythm codes, from ptbxl_database.csv (if present)."""
    db = [n for n in zf.namelist() if n.endswith("ptbxl_database.csv")]
    if not db:
        return {}
    out = {}
    with zf.open(db[0]) as f:
        for row in csv.DictReader(io.TextIOWrapper(f, "utf-8")):
            try:
                codes = ast.literal_eval(row["scp_codes"])
            except (ValueError, SyntaxError):
                codes = {}
            out[int(float(row["ecg_id"]))] = [c for c in codes if c in RHYTHMS]
    return out


# ---------------------------------------------------------------- scoring
def consensus(peaks: dict, fs: float):
    """Majority beat count, and the median beat times over leads with that count."""
    counts = Counter(len(p) for p in peaks.values())
    n_major = max(counts, key=lambda k: (counts[k], k))
    stack = np.array([p for p in peaks.values() if len(p) == n_major])
    return n_major, (np.median(stack, axis=0) if n_major else np.array([]))


def lead_agrees(p, cons, fs):
    if len(p) != len(cons):
        return False, None
    if len(p) == 0:
        return True, 0.0
    spread = float(np.max(np.abs(p - cons)) / fs)
    return spread <= SPREAD_OK, spread


def score_record(args):
    zip_path, base = args
    try:
        with zipfile.ZipFile(zip_path) as zf:
            sig, fs, names = read_record(zf, base)
        peaks, errors = {}, []
        for i, name in enumerate(names):
            try:
                peaks[name] = detect_r_peaks(sig[:, i], fs, mains_freq=50)
            except ValueError as e:
                errors.append(f"{name}: {e}")
        n_major, cons = consensus(peaks, fs)
        agree, spreads, counts = 0, [], {}
        for name, p in peaks.items():
            ok, spread = lead_agrees(p, cons, fs)
            agree += ok
            counts[name] = len(p)
            if spread is not None:
                spreads.append(spread)
        hr = 60.0 * fs / np.median(np.diff(cons)) if len(cons) > 1 else float("nan")
        ecg_id = int(re.search(r"(\d{5})_[lh]r$", base).group(1))
        return {
            "ecg_id": ecg_id, "base": base, "fs": fs, "n_leads": len(names),
            "beats": n_major, "hr": round(hr, 1), "leads_agree": agree,
            "max_spread_ms": round(1000 * max(spreads), 1) if spreads else "",
            "errors": "; ".join(errors), **{f"n_{k}": v for k, v in counts.items()},
        }
    except Exception:  # keep going; report the crash in the CSV
        return {"base": base, "errors": "CRASH " + traceback.format_exc(limit=1).strip()}


# ---------------------------------------------------------------- output
def write_summary(rows, labels, out: Path, elapsed: float):
    ok_rows = [r for r in rows if "leads_agree" in r]
    crashes = [r for r in rows if "leads_agree" not in r]
    n = len(ok_rows)
    full = sum(r["leads_agree"] == r["n_leads"] for r in ok_rows)
    ge11 = sum(r["leads_agree"] >= r["n_leads"] - 1 for r in ok_rows)
    leads_total = sum(r["n_leads"] for r in ok_rows)
    leads_ok = sum(r["leads_agree"] for r in ok_rows)
    zero = sum(r["beats"] == 0 for r in ok_rows)
    lead_err = sum(bool(r["errors"]) for r in ok_rows)

    by_lead = defaultdict(lambda: [0, 0])
    for r in ok_rows:
        for k, v in r.items():
            if k.startswith("n_") and k != "n_leads":
                by_lead[k[2:]][1] += 1
                by_lead[k[2:]][0] += v == r["beats"]

    by_rhythm = defaultdict(lambda: [0, 0])
    for r in ok_rows:
        for code in labels.get(r["ecg_id"], []) or ["(none)"]:
            by_rhythm[code][1] += 1
            by_rhythm[code][0] += r["leads_agree"] == r["n_leads"]

    pct = lambda a, b: f"{100 * a / b:.2f}%" if b else "n/a"  # noqa: E731
    lines = [
        "# PTB-XL cross-lead agreement",
        "",
        f"Records: {n} scored, {len(crashes)} crashed. Run time {elapsed / 60:.1f} min.",
        f"A lead agrees if it finds the same number of beats as the majority of leads and "
        f"each beat is within {int(SPREAD_OK * 1000)} ms of the consensus time.",
        "",
        "| Measure | Value |",
        "|---|---|",
        f"| Records where all leads agree | {full} ({pct(full, n)}) |",
        f"| Records where all but at most one lead agree | {ge11} ({pct(ge11, n)}) |",
        f"| Leads agreeing, overall | {leads_ok} / {leads_total} ({pct(leads_ok, leads_total)}) |",
        f"| Records with no beats found | {zero} |",
        f"| Records with a lead the detector refused | {lead_err} |",
        "",
        "## By lead (lead matches the majority beat count)",
        "",
        "| Lead | Agree |",
        "|---|---|",
        *[f"| {k} | {pct(a, t)} |" for k, (a, t) in by_lead.items()],
        "",
        "## By rhythm label (records where all leads agree)",
        "",
        "| Rhythm | Records | All leads agree |",
        "|---|---|---|",
        *[f"| {k} | {t} | {pct(a, t)} |"
          for k, (a, t) in sorted(by_rhythm.items(), key=lambda kv: -kv[1][1])],
    ]
    if crashes:
        lines += ["", "## Crashes", "", *[f"- {r['base']}: {r['errors']}" for r in crashes[:50]]]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return "\n".join(lines)


def plot_worst(rows, zip_path, out: Path, k: int):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed: skipping plots")
        return
    from tenasig import clean_ecg
    worst = sorted((r for r in rows if "leads_agree" in r),
                   key=lambda r: (r["leads_agree"] - r["n_leads"], r["ecg_id"]))[:k]
    (out / "worst").mkdir(exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        for r in worst:
            if r["leads_agree"] == r["n_leads"]:
                break
            sig, fs, names = read_record(zf, r["base"])
            t = np.arange(sig.shape[0]) / fs
            fig, axs = plt.subplots(len(names), 1, figsize=(12, 1.3 * len(names)), sharex=True)
            for ax, (i, name) in zip(axs, enumerate(names)):
                x = clean_ecg(sig[:, i], fs, 50)
                try:
                    p = detect_r_peaks(sig[:, i], fs, mains_freq=50)
                except ValueError:
                    p = np.array([], dtype=int)
                bad = len(p) != r["beats"]
                ax.plot(t, x, lw=0.7, color="#b00" if bad else "#234")
                ax.plot(p / fs, x[p], "o", ms=3, color="#e80")
                ax.set_ylabel(name, rotation=0, labelpad=16, fontsize=8)
                ax.text(1.0, 0.5, f"{len(p)}", transform=ax.transAxes, fontsize=8)
            fig.suptitle(f"{r['ecg_id']:05d}: {r['leads_agree']}/{r['n_leads']} leads agree, "
                         f"majority {r['beats']} beats", fontsize=10)
            fig.tight_layout()
            fig.savefig(out / "worst" / f"{r['ecg_id']:05d}.png", dpi=80)
            plt.close(fig)


# ---------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("zip", help="path to ptb-xl-1.0.3.zip")
    ap.add_argument("--rate", type=int, choices=[100, 500], default=100)
    ap.add_argument("--limit", type=int, default=0, help="only the first N records")
    ap.add_argument("--workers", type=int, default=max(mp.cpu_count() - 1, 1))
    ap.add_argument("--plots", type=int, default=40, help="plot the N worst records")
    ap.add_argument("--out", default="ptbxl_results")
    a = ap.parse_args(argv)

    out = Path(a.out)
    out.mkdir(exist_ok=True)
    with zipfile.ZipFile(a.zip) as zf:
        bases = find_records(zf, a.rate)
        labels = load_labels(zf)
    if not bases:
        sys.exit(f"no {a.rate} Hz records found in {a.zip}")
    if a.limit:
        bases = bases[: a.limit]
    print(f"{len(bases)} records, {a.workers} workers")

    t0, rows = time.time(), []
    with mp.Pool(a.workers) as pool:
        for i, row in enumerate(pool.imap_unordered(score_record, [(a.zip, b) for b in bases],
                                                    chunksize=16), 1):
            rows.append(row)
            if i % 500 == 0 or i == len(bases):
                print(f"  {i}/{len(bases)}  ({time.time() - t0:.0f} s)", flush=True)
    rows.sort(key=lambda r: r.get("ecg_id", 0))

    fields = list(dict.fromkeys(k for r in rows for k in r))
    with open(out / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print()
    print(write_summary(rows, labels, out, time.time() - t0))
    plot_worst(rows, a.zip, out, a.plots)
    print(f"\nWrote {out / 'results.csv'}, {out / 'summary.md'} and {out / 'worst'}/")


if __name__ == "__main__":
    main()
