"""Run the R-peak detector on every PTB-XL record and measure cross-lead agreement.

PTB-XL has no beat-by-beat annotations, so the leads of each record are compared
with each other. Two metrics:

Vote consensus (main metric). A beat is real if at least 7 of the 12 leads have a
detection within 150 ms of it. Each lead is then scored against those beats
(sensitivity, PPV). The timing spread across leads is reported separately, so a
lead that marks a different landmark of the same beat (e.g. a pacemaker spike
instead of the wide QRS after it) is not counted as a missed or extra beat.

Count agreement (old metric, kept for comparison). A lead agrees if it finds the
majority beat count of the record and every beat is within 50 ms of the median
across agreeing leads. This mixes up "missed or extra beat" with "different
landmark in the same beat".

Reads straight from the PhysioNet zip, no unzipping needed.

    python examples/validate_ptbxl.py path/to/ptb-xl-1.0.3.zip
    python examples/validate_ptbxl.py path/to/ptb-xl-1.0.3.zip --limit 500   # quick test
    python examples/validate_ptbxl.py path/to/ptb-xl-1.0.3.zip --rate 500    # 500 Hz files

Writes to ./ptbxl_results/:
    results.csv   one row per record (per-lead TP/FP/FN, failure type, both metrics)
    summary.md    overall numbers, per lead, timing spread, failure types, by rhythm
    worst/        plots of the records with the most errors (needs matplotlib)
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

from tenasig import clean_ecg, detect_r_peaks

RHYTHMS = ["SR", "AFIB", "STACH", "SARRH", "SBRAD", "PACE", "SVARR", "BIGU",
           "AFLT", "SVTAC", "PSVT", "TRIGU"]
SPREAD_OK = 0.05  # s: old metric, a lead's beats must be within 50 ms of the consensus
VOTE_WINDOW = 0.15  # s: vote metric, a lead "has" a beat if it detects within 150 ms
EDGE = 0.25  # s: an error this close to the start or end of the record is an "edge" error
LOW_AMP_MV, LOW_AMP_REL = 0.3, 0.25  # lead QRS below 0.3 mV or 25 % of the largest lead
# Failure type of a lead with errors (first match wins), see classify_lead()
LEAD_TYPES = ["lockout", "edge", "low amplitude", "T wave", "extra beat", "missed beat",
              "missed and extra"]
# SCP codes cross-tabulated against "landmark only" records
MORPH_CODES = ["PACE", "CLBBB", "CRBBB", "IVCD", "WPW", "PVC"]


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
    """ecg_id -> list of all SCP codes, from ptbxl_database.csv (if present)."""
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
            out[int(float(row["ecg_id"]))] = list(codes)
    return out


# ---------------------------------------------------------------- old metric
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


# ---------------------------------------------------------------- vote metric
def vote_consensus(peaks: dict, fs: float, window: float = VOTE_WINDOW, min_votes=None):
    """Beats that at least ``min_votes`` leads agree on (default: a majority, 7 of 12).

    Greedy clustering of all leads' detections: repeatedly take the detection whose
    +-``window`` neighbourhood holds detections from the most leads (ties: the most
    compact one), give it the nearest unassigned detection of each of those leads,
    and accept the cluster as a beat if it has at least ``min_votes`` leads. Each
    lead contributes at most one detection per beat.

    Returns (beats, members): beat times (median of the member detections, in
    samples, sorted) and, per beat, a dict lead -> detection sample.
    """
    leads = list(peaks)
    if min_votes is None:
        min_votes = len(leads) // 2 + 1
    times = np.concatenate([np.asarray(peaks[ld], float) for ld in leads] or [np.zeros(0)])
    owner = np.concatenate([np.full(len(peaks[ld]), i) for i, ld in enumerate(leads)]
                           or [np.zeros(0, int)]).astype(int)
    if times.size == 0:
        return np.zeros(0), []
    dist = np.abs(times[:, None] - times[None, :])
    near = dist <= window * fs
    free = np.ones(times.size, bool)
    clusters = []
    while free.any():
        best = None
        for i in np.flatnonzero(free):
            members = {}
            for j in np.flatnonzero(near[i] & free):
                ld = owner[j]
                if ld not in members or dist[i, j] < dist[i, members[ld]]:
                    members[ld] = j
            key = (len(members), -sum(dist[i, j] for j in members.values()))
            if best is None or key > best[0]:
                best = (key, members)
        (votes, _), members = best
        if votes < min_votes:
            break
        idx = list(members.values())
        free[idx] = False
        clusters.append((float(np.median(times[idx])),
                         {leads[owner[j]]: int(times[j]) for j in idx}))
    clusters.sort(key=lambda c: c[0])
    return np.array([c[0] for c in clusters]), [c[1] for c in clusters]


def lead_errors(p, beats, members, lead):
    """TP count, FP detection samples and FN beat times of one lead."""
    used = {m[lead] for m in members if lead in m}
    fp = [int(t) for t in p if int(t) not in used]
    fn = [float(b) for b, m in zip(beats, members) if lead not in m]
    return len(used), fp, fn


def classify_lead(tp, fp, fn, beats, n, fs, amp, amp_max):
    """Failure type of a lead with at least one error (see LEAD_TYPES)."""
    n_beats = len(beats)
    edge = EDGE * fs
    errors = list(fp) + list(fn)
    if n_beats >= 2 and tp <= n_beats / 2:
        return "lockout"
    if all(t < edge or t > n - 1 - edge for t in errors):
        return "edge"
    if amp < LOW_AMP_MV or amp < LOW_AMP_REL * amp_max:
        return "low amplitude"
    if fp and not fn:
        after = [t - beats[beats < t].max() if np.any(beats < t) else -1.0 for t in fp]
        if all(0.15 * fs <= a <= 0.5 * fs for a in after):
            return "T wave"
        return "extra beat"
    if fn and not fp:
        return "missed beat"
    return "missed and extra"


def score_record(args):
    zip_path, base = args
    try:
        with zipfile.ZipFile(zip_path) as zf:
            sig, fs, names = read_record(zf, base)
        n = sig.shape[0]
        peaks, errors = {}, []
        for i, name in enumerate(names):
            try:
                peaks[name] = detect_r_peaks(sig[:, i], fs, mains_freq=50)
            except ValueError as e:
                errors.append(f"{name}: {e}")
                peaks[name] = np.array([], dtype=int)
        ecg_id = int(re.search(r"(\d{5})_[lh]r$", base).group(1))

        # old metric
        n_major, cons = consensus(peaks, fs)
        agree, spreads = 0, []
        for p in peaks.values():
            ok, spread = lead_agrees(p, cons, fs)
            agree += ok
            if spread is not None:
                spreads.append(spread)

        # vote metric
        beats, members = vote_consensus(peaks, fs)
        beat_spread = [(max(m.values()) - min(m.values())) / fs for m in members]
        bi = np.round(beats).astype(int)
        amps = {}
        for i, name in enumerate(names):
            x = clean_ecg(sig[:, i], fs, 50)
            w = int(round(0.1 * fs))
            amps[name] = (float(np.median([np.ptp(x[max(b - w, 0) : b + w + 1]) for b in bi]))
                          if bi.size else 0.0)
        amp_max = max(amps.values()) if amps else 0.0
        per_lead, n_ok = {}, 0
        for name in names:
            tp, fp, fn = lead_errors(peaks[name], beats, members, name)
            typ = ("" if not fp and not fn
                   else classify_lead(tp, fp, fn, beats, n, fs, amps[name], amp_max))
            n_ok += typ == ""
            per_lead.update({f"tp_{name}": tp, f"fp_{name}": len(fp), f"fn_{name}": len(fn),
                             f"type_{name}": typ, f"amp_{name}": round(amps[name], 3)})
        hr = 60.0 * fs / np.median(np.diff(beats)) if len(beats) > 1 else float("nan")
        return {
            "ecg_id": ecg_id, "base": base, "fs": fs, "n_leads": len(names),
            "vote_beats": len(beats), "hr": round(hr, 1), "vote_leads_ok": n_ok,
            "vote_max_spread_ms": round(1000 * max(beat_spread), 1) if beat_spread else "",
            "vote_beats_spread_gt50": sum(s > SPREAD_OK for s in beat_spread),
            "vote_spreads_ms": " ".join(f"{1000 * s:.0f}" for s in beat_spread),
            "beats": n_major, "leads_agree": agree,
            "max_spread_ms": round(1000 * max(spreads), 1) if spreads else "",
            "errors": "; ".join(errors),
            **{f"n_{k}": len(v) for k, v in peaks.items()}, **per_lead,
        }
    except Exception:  # keep going; report the crash in the CSV
        return {"base": base, "errors": "CRASH " + traceback.format_exc(limit=1).strip()}


# ---------------------------------------------------------------- output
def pct(a, b):
    return f"{100 * a / b:.2f}%" if b else "n/a"


def write_summary(rows, labels, out: Path, elapsed: float):
    ok_rows = [r for r in rows if "leads_agree" in r]
    crashes = [r for r in rows if "leads_agree" not in r]
    n = len(ok_rows)
    leads = [k[3:] for k in ok_rows[0] if k.startswith("tp_")] if ok_rows else []
    leads_total = sum(r["n_leads"] for r in ok_rows)

    # vote metric
    v_full = sum(r["vote_leads_ok"] == r["n_leads"] for r in ok_rows)
    v_ge11 = sum(r["vote_leads_ok"] >= r["n_leads"] - 1 for r in ok_rows)
    v_leads = sum(r["vote_leads_ok"] for r in ok_rows)
    v_none = sum(r["vote_beats"] == 0 for r in ok_rows)
    tot = Counter()
    by_lead = {ld: Counter() for ld in leads}
    for r in ok_rows:
        for ld in leads:
            for k in ("tp", "fp", "fn"):
                by_lead[ld][k] += r[f"{k}_{ld}"]
                tot[k] += r[f"{k}_{ld}"]

    def se_ppv(c):
        return pct(c["tp"], c["tp"] + c["fn"]), pct(c["tp"], c["tp"] + c["fp"])

    spreads = np.array([float(s) for r in ok_rows for s in r["vote_spreads_ms"].split()])
    rec_spread = sum(r["vote_beats_spread_gt50"] > 0 for r in ok_rows)

    # old metric
    full = sum(r["leads_agree"] == r["n_leads"] for r in ok_rows)
    ge11 = sum(r["leads_agree"] >= r["n_leads"] - 1 for r in ok_rows)
    leads_ok = sum(r["leads_agree"] for r in ok_rows)
    zero = sum(r["beats"] == 0 for r in ok_rows)
    lead_err = sum(bool(r["errors"]) for r in ok_rows)

    # failure types (vote metric)
    lead_types, rec_types = Counter(), Counter()
    for r in ok_rows:
        types = {r[f"type_{ld}"] for ld in leads} - {""}
        for ld in leads:
            if r[f"type_{ld}"]:
                lead_types[r[f"type_{ld}"]] += 1
        for t in types:
            rec_types[t] += 1
    landmark = [r for r in ok_rows
                if r["vote_leads_ok"] == r["n_leads"] and r["leads_agree"] < r["n_leads"]]
    land_codes = Counter()
    for r in landmark:
        codes = [c for c in MORPH_CODES if c in labels.get(r["ecg_id"], [])]
        for c in codes or ["(none of these)"]:
            land_codes[c] += 1
    code_total = Counter(c for r in ok_rows for c in labels.get(r["ecg_id"], [])
                         if c in MORPH_CODES)

    by_rhythm = defaultdict(lambda: [0, 0, 0])
    for r in ok_rows:
        for code in [c for c in labels.get(r["ecg_id"], []) if c in RHYTHMS] or ["(none)"]:
            by_rhythm[code][2] += 1
            by_rhythm[code][0] += r["vote_leads_ok"] == r["n_leads"]
            by_rhythm[code][1] += r["leads_agree"] == r["n_leads"]

    q = (lambda p: f"{np.percentile(spreads, p):.0f} ms") if spreads.size else (lambda p: "n/a")
    se, ppv = se_ppv(tot)
    lines = [
        "# PTB-XL cross-lead agreement",
        "",
        f"Records: {n} scored, {len(crashes)} crashed. Run time {elapsed / 60:.1f} min.",
        "",
        "## Vote consensus (main metric)",
        "",
        f"A beat is real if at least 7 of 12 leads have a detection within "
        f"{int(VOTE_WINDOW * 1000)} ms of it. Each lead is scored against those beats; "
        "timing is reported separately below.",
        "",
        "| Measure | Value |",
        "|---|---|",
        f"| Records where every lead matches the consensus (no FP, no FN) | {v_full} "
        f"({pct(v_full, n)}) |",
        f"| Records where all but at most one lead match | {v_ge11} ({pct(v_ge11, n)}) |",
        f"| Leads matching, overall | {v_leads} / {leads_total} "
        f"({pct(v_leads, leads_total)}) |",
        f"| Consensus beats | {sum(r['vote_beats'] for r in ok_rows)} |",
        f"| Gross sensitivity, all leads | {se} (TP {tot['tp']}, FN {tot['fn']}) |",
        f"| Gross PPV, all leads | {ppv} (FP {tot['fp']}) |",
        f"| Records with no consensus beat | {v_none} |",
        "",
        "### Per lead",
        "",
        "| Lead | Se | PPV | FN | FP |",
        "|---|---|---|---|---|",
        *[f"| {ld} | {se_ppv(c)[0]} | {se_ppv(c)[1]} | {c['fn']} | {c['fp']} |"
          for ld, c in by_lead.items()],
        "",
        "### Timing spread across leads (consensus beats)",
        "",
        "Spread = latest minus earliest detection of the same beat across the leads that "
        "found it. At 100 Hz one sample is 10 ms.",
        "",
        "| Measure | Value |",
        "|---|---|",
        f"| Median / 95th percentile / max spread | {q(50)} / {q(95)} / {q(100)} |",
        f"| Beats with spread > 50 ms | {int((spreads > 50).sum())} of {spreads.size} "
        f"({pct(int((spreads > 50).sum()), spreads.size)}) |",
        f"| Beats with spread > 100 ms | {int((spreads > 100).sum())} "
        f"({pct(int((spreads > 100).sum()), spreads.size)}) |",
        f"| Records with at least one beat spread > 50 ms | {rec_spread} "
        f"({pct(rec_spread, n)}) |",
        "",
        "## Failure types (vote metric)",
        "",
        "Each lead with at least one FP or FN gets the first type that fits: "
        "**lockout** (found half the beats or fewer); **edge** (every error within "
        f"{int(EDGE * 1000)} ms of the start or end); **low amplitude** (lead QRS under "
        f"{LOW_AMP_MV} mV or under {int(LOW_AMP_REL * 100)} % of the record's largest lead); "
        "**T wave** (only extra beats, all 150-500 ms after a consensus beat); "
        "**extra beat**; **missed beat**; **missed and extra**.",
        "",
        "| Type | Leads | Records with such a lead |",
        "|---|---|---|",
        *[f"| {t} | {lead_types[t]} ({pct(lead_types[t], leads_total)} of leads) | "
          f"{rec_types[t]} ({pct(rec_types[t], n)}) |" for t in LEAD_TYPES],
        "",
        f"**Landmark only:** {len(landmark)} records ({pct(len(landmark), n)}) pass the vote "
        "metric but fail the old one, i.e. every lead finds every beat but some leads mark "
        "a different point of it (> 50 ms apart). By SCP code:",
        "",
        "| Code | Landmark-only records | All records with the code |",
        "|---|---|---|",
        *[f"| {c} | {land_codes[c]} | {code_total[c] if c in MORPH_CODES else ''} |"
          for c in [*MORPH_CODES, "(none of these)"]],
        "",
        "## By rhythm label",
        "",
        "| Rhythm | Records | Every lead matches (vote) | All leads agree (old) |",
        "|---|---|---|---|",
        *[f"| {k} | {t} | {pct(a, t)} | {pct(b, t)} |"
          for k, (a, b, t) in sorted(by_rhythm.items(), key=lambda kv: -kv[1][2])],
        "",
        "## Count agreement (old metric, for comparison)",
        "",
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
    ]
    if crashes:
        lines += ["", "## Crashes", "", *[f"- {r['base']}: {r['errors']}" for r in crashes[:50]]]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return "\n".join(lines)


def n_errors(r):
    return sum(r[k] for k in r if k.startswith(("fp_", "fn_")))


def plot_worst(rows, zip_path, out: Path, k: int):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed: skipping plots")
        return
    worst = sorted((r for r in rows if "leads_agree" in r and n_errors(r)),
                   key=lambda r: (-n_errors(r), r["ecg_id"]))[:k]
    (out / "worst").mkdir(exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        for r in worst:
            sig, fs, names = read_record(zf, r["base"])
            peaks = {}
            for i, name in enumerate(names):
                try:
                    peaks[name] = detect_r_peaks(sig[:, i], fs, mains_freq=50)
                except ValueError:
                    peaks[name] = np.array([], dtype=int)
            beats, _ = vote_consensus(peaks, fs)
            t = np.arange(sig.shape[0]) / fs
            fig, axs = plt.subplots(len(names), 1, figsize=(12, 1.3 * len(names)), sharex=True)
            for ax, (i, name) in zip(axs, enumerate(names)):
                x = clean_ecg(sig[:, i], fs, 50)
                p = peaks[name]
                bad = bool(r[f"fp_{name}"] or r[f"fn_{name}"])
                for b in beats:
                    ax.axvline(b / fs, color="#8c8", lw=0.6)
                ax.plot(t, x, lw=0.7, color="#b00" if bad else "#234")
                ax.plot(p / fs, x[p], "o", ms=3, color="#e80")
                ax.set_ylabel(name, rotation=0, labelpad=16, fontsize=8)
                ax.text(1.0, 0.5, f"{len(p)} {r[f'type_{name}']}", transform=ax.transAxes,
                        fontsize=7)
            fig.suptitle(f"{r['ecg_id']:05d}: {r['vote_leads_ok']}/{r['n_leads']} leads match "
                         f"the {r['vote_beats']} consensus beats (green)", fontsize=10)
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
