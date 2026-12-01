"""Quickstart: detect beats and compute HRV on a synthetic noisy ECG."""

from tenasig import detect_r_peaks, hrv_time, match_beats, rr_intervals, synthetic_ecg

fs = 360.0
ecg, true_peaks = synthetic_ecg(
    duration=60, fs=fs, heart_rate=72, rr_std=0.04,
    noise=0.05, baseline_wander=0.5, powerline=0.3, seed=0,
)

peaks = detect_r_peaks(ecg, fs, mains_freq=50)
score = match_beats(peaks, true_peaks, fs)
print(f"Detected {peaks.size} beats (true: {true_peaks.size})")
print(f"Sensitivity {score['sensitivity']:.3f}, PPV {score['ppv']:.3f}")

for name, value in hrv_time(rr_intervals(peaks, fs)).items():
    print(f"{name:>8}: {value:.2f}")
