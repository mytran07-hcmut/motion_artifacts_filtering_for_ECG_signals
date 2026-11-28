"""Các chỉ số đánh giá chất lượng lọc dùng nhãn R-peak của GUDB."""
import numpy as np
from scipy.signal import butter, filtfilt, find_peaks


def detect_r_peaks(signal, fs):
    """Bộ phát hiện R-peak đơn giản kiểu Pan-Tompkins (cố định, dùng chung cho mọi tín hiệu).

    Bandpass 5-15 Hz -> đạo hàm -> bình phương -> tích phân cửa sổ 150 ms -> tìm đỉnh,
    sau đó tinh chỉnh vị trí về đỉnh |tín hiệu đã bandpass| trong cửa sổ ±75 ms.
    """
    b, a = butter(2, [5 / (fs / 2), 15 / (fs / 2)], btype="band")
    bp = filtfilt(b, a, signal)
    energy = np.gradient(bp) ** 2
    win = max(1, int(0.15 * fs))
    env = np.convolve(energy, np.ones(win) / win, mode="same")

    threshold = 0.3 * np.percentile(env, 99)
    candidates, _ = find_peaks(env, height=threshold, distance=int(0.3 * fs))

    half = int(0.075 * fs)
    peaks = []
    for c in candidates:
        lo, hi = max(0, c - half), min(len(bp), c + half + 1)
        peaks.append(lo + int(np.argmax(np.abs(bp[lo:hi]))))
    return np.unique(np.array(peaks, dtype=int))


def match_peaks(detected, reference, fs, tolerance_s=0.1):
    """So khớp đỉnh phát hiện với nhãn (mỗi nhãn khớp tối đa 1 đỉnh). Trả về TP, FP, FN."""
    tol = int(tolerance_s * fs)
    used = np.zeros(len(detected), dtype=bool)
    tp = 0
    for r in reference:
        if len(detected) == 0:
            break
        dist = np.abs(detected - r)
        dist[used] = np.iinfo(dist.dtype).max
        j = int(np.argmin(dist))
        if dist[j] <= tol:
            used[j] = True
            tp += 1
    fp = len(detected) - tp
    fn = len(reference) - tp
    return tp, fp, fn


def r_peak_scores(signal, annotations, fs):
    """Sensitivity, PPV, F1 của bộ phát hiện R-peak trên tín hiệu so với nhãn chuẩn."""
    detected = detect_r_peaks(signal, fs)
    tp, fp, fn = match_peaks(detected, annotations, fs)
    se = tp / (tp + fn) if tp + fn else np.nan
    ppv = tp / (tp + fp) if tp + fp else np.nan
    f1 = 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else np.nan
    return se, ppv, f1


def template_correlation(signal, annotations, fs, pre_s=0.25, post_s=0.45):
    """Hệ số tương quan Pearson trung bình giữa từng nhịp và nhịp mẫu (trung vị các nhịp).

    Nhịp được cắt quanh các R-peak đã gán nhãn. Nhiễu chuyển động/baseline wander làm các
    nhịp khác nhau -> tương quan thấp. Càng gần 1 càng tốt.
    """
    pre, post = int(pre_s * fs), int(post_s * fs)
    beats = [signal[r - pre:r + post] for r in annotations if r - pre >= 0 and r + post <= len(signal)]
    if len(beats) < 3:
        return np.nan
    beats = np.array(beats)
    template = np.median(beats, axis=0)
    corrs = [np.corrcoef(b, template)[0, 1] for b in beats]
    return float(np.nanmean(corrs))
