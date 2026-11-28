"""Sinh toàn bộ hình cho slide báo cáo GUDB.

Chạy từ thư mục gốc của project:
    python report_slides/make_figures.py
Hình được lưu vào report_slides/figures/*.pdf (vector, chèn trực tiếp vào Beamer).
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.signal import filtfilt, iirnotch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from evaluate_gudb import ACC_GATE_THRESHOLD, apply_filters  # noqa: E402
from src.filters import accelerometer_reference, motion_intensity  # noqa: E402
from src.gudb_loader import EXPERIMENTS, GUDBLoader  # noqa: E402

OUT = os.path.join(ROOT, "report_slides", "figures")
os.makedirs(OUT, exist_ok=True)
FS = 250

# --- Bảng màu cố định: mỗi bộ lọc luôn một màu ở mọi hình ---------------------
COLOR = {
    "Raw": "#8a8985",          # xám trung tính = tín hiệu gốc
    "RLS": "#2a78d6",          # xanh dương
    "Wavelet": "#eb6834",      # cam
    "RLS_Acc": "#1baf7a",      # xanh ngọc
    "RLS_AccSyn": "#eda100",   # vàng
    "RLS_AccGated": "#6250d6",  # tím
}
LABEL = {
    "Raw": "Raw", "RLS": "RLS gốc", "Wavelet": "Wavelet", "RLS_Acc": "RLS-Acc",
    "RLS_AccSyn": "RLS-AccSyn", "RLS_AccGated": "RLS-AccGated",
}
EXP_VI = {"sitting": "Ngồi", "maths": "Làm toán", "walking": "Đi bộ",
          "hand_bike": "Đạp tay", "jogging": "Chạy bộ"}
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({
    "font.size": 11, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2,
    "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "savefig.bbox": "tight", "savefig.pad_inches": 0.03,
    "lines.linewidth": 1.0,
})

loader = GUDBLoader()
df = pd.read_csv("gudb_evaluation_results_notch50.csv")
df_nonotch = pd.read_csv("gudb_evaluation_results.csv")


def save(fig, name):
    fig.savefig(os.path.join(OUT, name))
    plt.close(fig)
    print("saved", name)


def stacked_signals(t, sigs, name, figsize=(10, 4.2), title_right=None):
    fig, axes = plt.subplots(len(sigs), 1, figsize=figsize, sharex=True)
    for ax, (key, s) in zip(axes, sigs.items()):
        ax.plot(t, s, color=COLOR[key], lw=0.9)
        ax.text(1.005, 0.5, LABEL[key], transform=ax.transAxes, va="center", ha="left",
                color=INK, fontsize=11, fontweight="bold")
        ax.set_yticks([])
        ax.grid(axis="y", visible=False)
    axes[-1].set_xlabel("Thời gian (s)")
    save(fig, name)


# 1) Ví dụ trước/sau khi lọc — chạy bộ, chest strap -----------------------------
r = loader.load_record(0, "jogging")
sig = apply_filters(r["cs_V2_V1"], FS, notch_hz=50, acc=r["acc"])
sl = slice(30 * FS, 38 * FS)
t = np.arange(len(sig["Raw"]))[sl] / FS
stacked_signals(t, {k: sig[k][sl] for k in ("Raw", "RLS", "Wavelet")}, "example_jogging.pdf")

# 2) Biến thể dùng gia tốc kế trên cùng đoạn --------------------------------------
stacked_signals(t, {k: sig[k][sl] for k in ("Raw", "RLS_Acc", "RLS_AccGated")}, "example_acc.pdf")

# 3) Nhiễu điện lưới 50 Hz trên Einthoven II + Wavelet mất QRS --------------------
r = loader.load_record(0, "walking")
s_no = apply_filters(r["einthoven_II"], FS, notch_hz=None)
s_n = apply_filters(r["einthoven_II"], FS, notch_hz=50)
sl = slice(20 * FS, 26 * FS)
t = np.arange(len(s_no["Raw"]))[sl] / FS
fig, axes = plt.subplots(3, 1, figsize=(10, 4.4), sharex=True)
rows = [("Raw (chưa notch)", s_no["Raw"], COLOR["Raw"]),
        ("Wavelet, chưa notch", s_no["Wavelet"], COLOR["Wavelet"]),
        ("Wavelet, có notch 50 Hz", s_n["Wavelet"], COLOR["Wavelet"])]
for ax, (lab, s, c) in zip(axes, rows):
    ax.plot(t, s[sl], color=c, lw=0.8)
    ax.text(1.005, 0.5, lab, transform=ax.transAxes, va="center", ha="left", fontsize=10.5,
            color=INK, fontweight="bold")
    ax.set_yticks([])
    ax.grid(axis="y", visible=False)
anno = r["anno_cables"]
for a_ in anno[(anno >= sl.start) & (anno < sl.stop)]:
    for ax in axes:
        ax.axvline(a_ / FS, color=INK2, lw=0.6, ls=":", zorder=0)
axes[-1].set_xlabel("Thời gian (s)  —  đường chấm: vị trí R-peak chuẩn")
save(fig, "mains_50hz.pdf")


# 4) Biểu đồ cột nhóm theo bài đo ------------------------------------------------
def grouped_bars(data, filters, metric, name, ylim, ylabel, leads=("cs_V2_V1", "einthoven_II"),
                 figsize=(10.5, 3.7)):
    d = data.dropna(subset=[f"Raw_{metric}"])
    fig, axes = plt.subplots(1, len(leads), figsize=figsize, sharey=True)
    axes = np.atleast_1d(axes)
    lead_title = {"cs_V2_V1": "Đai ngực (chest strap)", "einthoven_II": "Dây điện cực (Einthoven II)"}
    n = len(filters)
    width = 0.8 / n
    x = np.arange(len(EXPERIMENTS))
    for ax, lead in zip(axes, leads):
        m = d[d.Lead == lead].groupby("Experiment")[[f"{f}_{metric}" for f in filters]].mean().loc[EXPERIMENTS]
        for i, f in enumerate(filters):
            ax.bar(x + (i - (n - 1) / 2) * width, m[f"{f}_{metric}"], width=width * 0.88,
                   color=COLOR[f], label=LABEL[f])
        ax.set_xticks(x, [EXP_VI[e] for e in EXPERIMENTS])
        ax.set_title(lead_title[lead], fontsize=11.5, color=INK)
        ax.set_ylim(*ylim)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel(ylabel)
    axes[0].legend(ncol=n, loc="upper left", bbox_to_anchor=(0, 1.22), fontsize=10.5)
    save(fig, name)


grouped_bars(df, ["Raw", "RLS", "Wavelet"], "TemplateCorr", "bars_templatecorr.pdf",
             (0.4, 1.0), "Tương quan nhịp – nhịp mẫu")
grouped_bars(df_nonotch, ["Raw", "RLS", "Wavelet"], "F1", "bars_f1_nonotch.pdf",
             (0.6, 1.02), "F1 phát hiện R-peak", leads=("einthoven_II",), figsize=(6.5, 3.4))
grouped_bars(df, ["Raw", "RLS", "Wavelet"], "F1", "bars_f1_notch.pdf",
             (0.6, 1.02), "F1 phát hiện R-peak", leads=("einthoven_II",), figsize=(6.5, 3.4))
grouped_bars(df, ["RLS", "RLS_Acc", "RLS_AccSyn", "RLS_AccGated"], "TemplateCorr", "bars_acc_variants.pdf",
             (0.4, 1.0), "Tương quan nhịp – nhịp mẫu")

# 5) Chênh lệch so với RLS gốc (cả 2 kênh gộp) ------------------------------------
d = df.dropna(subset=["Raw_TemplateCorr"])
fig, ax = plt.subplots(figsize=(9.5, 3.3))
variants = ["RLS_AccSyn", "RLS_AccGated"]
x = np.arange(len(EXPERIMENTS))
width = 0.36
for i, v in enumerate(variants):
    diff = (d[f"{v}_TemplateCorr"] - d["RLS_TemplateCorr"]).groupby(d.Experiment).mean().loc[EXPERIMENTS]
    bars = ax.bar(x + (i - 0.5) * width, diff, width=width * 0.88, color=COLOR[v], label=LABEL[v])
    for b, val in zip(bars, diff):
        ax.text(b.get_x() + b.get_width() / 2, val + (0.0012 if val >= 0 else -0.0012), f"{val:+.3f}",
                ha="center", va="bottom" if val >= 0 else "top", fontsize=8.5, color=INK2)
ax.axhline(0, color=INK2, lw=0.8)
ax.set_xticks(x, [EXP_VI[e] for e in EXPERIMENTS])
ax.set_ylabel("Chênh lệch so với RLS gốc")
ax.set_ylim(-0.012, 0.027)
ax.grid(axis="x", visible=False)
ax.legend(loc="upper left")
save(fig, "diff_vs_rls.pdf")

# 6) Cường độ vận động theo bài đo + ngưỡng cổng ---------------------------------
rows = []
for s in range(25):
    for e in EXPERIMENTS:
        rec = loader.load_record(s, e)
        rows.append((e, np.median(motion_intensity(accelerometer_reference(rec["acc"], FS), FS))))
mi = pd.DataFrame(rows, columns=["exp", "median"])
fig, ax = plt.subplots(figsize=(8.5, 3.2))
rng = np.random.default_rng(0)
for i, e in enumerate(EXPERIMENTS):
    v = mi[mi.exp == e]["median"].values
    ax.scatter(i + rng.uniform(-0.15, 0.15, len(v)), v, s=28, color=COLOR["RLS"], alpha=0.75,
               edgecolor="white", linewidth=0.8, zorder=3)
ax.axhline(ACC_GATE_THRESHOLD, color=COLOR["RLS_AccGated"], lw=2)
ax.text(-0.3, ACC_GATE_THRESHOLD * 1.12, f"ngưỡng = {ACC_GATE_THRESHOLD:g}  (trên ngưỡng → bật gia tốc kế)",
        color=INK, fontsize=10)
ax.set_yscale("log")
ax.set_xticks(range(len(EXPERIMENTS)), [EXP_VI[e] for e in EXPERIMENTS])
ax.set_ylabel("Cường độ vận động\n(trung vị mỗi bản ghi, thang log)")
ax.grid(axis="x", visible=False)
save(fig, "motion_intensity.pdf")

# 7) Thành phần nhịp tim trong gia tốc kế khi ngồi yên ----------------------------
rec = loader.load_record(0, "sitting")
acc = accelerometer_reference(rec["acc"], FS)
ecg = rec["cs_V2_V1"]
ecg = filtfilt(*iirnotch(50, 30, fs=FS), ecg - ecg.mean())
pre, post = int(0.2 * FS), int(0.6 * FS)
idx = [i for i in rec["anno_cs"] if pre <= i < len(ecg) - post]
tt = (np.arange(-pre, post)) / FS * 1000
fig, axes = plt.subplots(2, 1, figsize=(7.5, 3.6), sharex=True)
axes[0].plot(tt, np.mean([ecg[i - pre:i + post] for i in idx], axis=0), color=COLOR["Raw"], lw=1.6)
axes[0].text(1.01, 0.5, "ECG\ntrung bình", transform=axes[0].transAxes, va="center", fontsize=10)
axes[1].plot(tt, np.mean([acc[i - pre:i + post, 1] for i in idx], axis=0), color=COLOR["RLS_Acc"], lw=1.6)
axes[1].text(1.01, 0.5, "Gia tốc trục Y\ntrung bình", transform=axes[1].transAxes, va="center", fontsize=10)
for ax in axes:
    ax.axvline(0, color=INK2, lw=0.7, ls=":")
    ax.set_yticks([])
axes[1].set_xlabel("Thời gian so với R-peak (ms)")
save(fig, "acc_heartbeat.pdf")
