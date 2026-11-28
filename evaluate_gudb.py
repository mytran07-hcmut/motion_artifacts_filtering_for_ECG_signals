"""Đánh giá bộ lọc RLS và Wavelet (src/filters.py) trên bộ dữ liệu GUDB.

Ví dụ:
    python evaluate_gudb.py                                  # toàn bộ 25 người x 5 bài (~580 MB tải lần đầu)
    python evaluate_gudb.py --subjects 0 1 2 --experiments sitting walking jogging
    python evaluate_gudb.py --leads cs_V2_V1
    python evaluate_gudb.py --notch 50                       # lọc notch 50 Hz điện lưới trước khi lọc

Lưu ý: kênh Einthoven (điện cực dây rời) của GUDB chứa nhiễu điện lưới 50 Hz rất lớn. Pipeline gốc
không có bước notch nên mặc định giữ nguyên (không notch); dùng --notch 50 để loại nhiễu này trước.
Khi có notch, cột "Raw" là tín hiệu đã notch (đầu vào của RLS/Wavelet).

Bộ lọc được so sánh:
- RLS        : RLS gốc, tham chiếu tổng hợp (low-pass 1.5 Hz của chính ECG), M=32, lambda=1.
- Wavelet    : sym4, ngưỡng mềm universal, bỏ hệ số xấp xỉ.
- RLS_Acc    : RLS đa tham chiếu, tham chiếu = 3 trục gia tốc kế (lọc dải 0.1-15 Hz).
- RLS_AccSyn : RLS đa tham chiếu, tham chiếu = 3 trục gia tốc kế + tham chiếu tổng hợp.
- RLS_AccGated: như RLS_AccSyn nhưng kênh gia tốc kế chỉ được bật khi vận động mạnh
               (cường độ vận động, RMS trượt 2 s của gia tốc, > ngưỡng 4.0; cổng làm mượt 1 s).
  (M=8 mỗi kênh, lambda=1, ngưỡng cổng — chọn bằng dò lưới trên subject 0-4.)

Chỉ số:
- Kurtosis, RMS: giống evaluate.py; tham chiếu "sạch" là bài `sitting` (tương tự Bài 1 của P02).
- R-peak Se/PPV/F1: bộ phát hiện R-peak cố định chạy trên tín hiệu, so với nhãn chuẩn GUDB.
- Template corr: tương quan trung bình giữa từng nhịp và nhịp mẫu (càng gần 1 càng sạch).
"""
import argparse

import numpy as np
import pandas as pd
from scipy.signal import filtfilt, iirnotch

from evaluate import calculate_metrics
from src.filters import (MultiRefRLSFilter, RLSFilter, WaveletFilter, accelerometer_reference,
                         motion_gate, synthetic_reference)
from src.gudb_loader import EXPERIMENTS, LEADS, SUBJECTS, GUDBLoader
from src.gudb_metrics import r_peak_scores, template_correlation

# Tham số giữ nguyên như pipeline P02 (main.py / evaluate.py)
RLS_ORDER = 32
RLS_LAMBDA = 1.0
REF_CUTOFF_HZ = 1.5
WAVELET = "sym4"
# Ở 512 Hz, level 8 -> hệ số xấp xỉ bị loại bỏ có dải 0-1 Hz.
# Ở 250 Hz, level 7 cho cùng dải 0-0.98 Hz (level 8 chỉ còn 0-0.49 Hz).
WAVELET_LEVEL_GUDB = 7

# Biến thể RLS dùng gia tốc kế làm tham chiếu
ACC_BAND_HZ = (0.1, 15.0)
ACC_RLS_ORDER = 8
ACC_RLS_LAMBDA = 1.0
# Ngưỡng cường độ vận động: sitting/maths < 0.9, walking/hand_bike ~0.4-4.5, jogging > 8
ACC_GATE_THRESHOLD = 4.0

FILTERS = ["Raw", "RLS", "Wavelet", "RLS_Acc", "RLS_AccSyn", "RLS_AccGated"]


def apply_filters(raw, fs, notch_hz=None, acc=None):
    """Chạy pipeline: trừ trung bình -> RLS (tham chiếu tổng hợp), Wavelet, và nếu có `acc`
    thì thêm hai biến thể RLS dùng gia tốc kế làm tham chiếu.

    :param notch_hz: nếu khác None, lọc notch (zero-phase, Q=30) tại tần số này trước khi lọc.
    :param acc: gia tốc kế shape (N, 3), hoặc None.
    :return: dict {tên bộ lọc: tín hiệu}, gồm cả "Raw" (đầu vào của các bộ lọc).
    """
    raw = raw - np.mean(raw)
    if notch_hz:
        b, a = iirnotch(notch_hz, Q=30, fs=fs)
        raw = filtfilt(b, a, raw)
    ref_noise = synthetic_reference(raw, fs=fs, cutoff=REF_CUTOFF_HZ)
    rls_ecg, _ = RLSFilter(filter_order=RLS_ORDER, forgetting_factor=RLS_LAMBDA).filter(raw, ref_noise)
    wav_ecg = WaveletFilter(wavelet=WAVELET, level=WAVELET_LEVEL_GUDB).filter(raw)
    out = {"Raw": raw, "RLS": rls_ecg, "Wavelet": wav_ecg}

    if acc is not None:
        acc_ref = accelerometer_reference(acc, fs, band=ACC_BAND_HZ)
        out["RLS_Acc"], _ = MultiRefRLSFilter(ACC_RLS_ORDER, ACC_RLS_LAMBDA).filter(raw, acc_ref)
        out["RLS_AccSyn"], _ = MultiRefRLSFilter(ACC_RLS_ORDER, ACC_RLS_LAMBDA).filter(
            raw, np.column_stack([acc_ref, ref_noise]))
        gate = motion_gate(acc_ref, fs, ACC_GATE_THRESHOLD)
        out["RLS_AccGated"], _ = MultiRefRLSFilter(ACC_RLS_ORDER, ACC_RLS_LAMBDA).filter(
            raw, np.column_stack([acc_ref * gate[:, None], ref_noise]))
        out["_gate"] = gate
    return out


def evaluate_record(record, lead, notch_hz=None):
    fs = record["fs"]
    signals = apply_filters(record[lead], fs, notch_hz, acc=record["acc"])
    gate = signals.pop("_gate")
    anno = GUDBLoader.annotations_for_lead(record, lead)

    row = {"Subject": record["subject"], "Experiment": record["experiment"], "Lead": lead,
           "Has_Annotation": anno is not None, "Gate_On_Fraction": float(np.mean(gate > 0.5))}
    for name, sig in signals.items():
        k, rms = calculate_metrics(sig)
        row[f"{name}_Kurtosis"] = k
        row[f"{name}_RMS"] = rms
        if anno is not None:
            se, ppv, f1 = r_peak_scores(sig, anno, fs)
            row[f"{name}_Se"] = se
            row[f"{name}_PPV"] = ppv
            row[f"{name}_F1"] = f1
            row[f"{name}_TemplateCorr"] = template_correlation(sig, anno, fs)
    return row


def print_summary(df):
    metrics = [("TemplateCorr", "càng gần 1 càng tốt"), ("F1", "phát hiện R-peak, càng gần 1 càng tốt"),
               ("Kurtosis", ""), ("RMS", "mV")]
    for lead, df_lead in df.groupby("Lead"):
        print("\n" + "=" * 78)
        print(f"KẾT QUẢ TRUNG BÌNH THEO BÀI ĐO — kênh {lead}")
        print("=" * 78)
        exps = [e for e in EXPERIMENTS if e in set(df_lead["Experiment"])]
        for m, note in metrics:
            table = pd.DataFrame(index=exps)
            for f in FILTERS:
                col = f"{f}_{m}"
                if col in df_lead:
                    table[f] = df_lead.groupby("Experiment")[col].mean()
            if m == "TemplateCorr":
                table["Gate_On_%"] = df_lead.groupby("Experiment")["Gate_On_Fraction"].mean() * 100
            if table.empty:
                continue
            print(f"\n[{m}]" + (f" ({note})" if note else ""))
            with pd.option_context("display.width", 200, "display.float_format", "{:.3f}".format):
                print(table)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--subjects", type=int, nargs="+", default=SUBJECTS)
    parser.add_argument("--experiments", nargs="+", default=EXPERIMENTS, choices=EXPERIMENTS)
    parser.add_argument("--leads", nargs="+", default=["cs_V2_V1", "einthoven_II"], choices=list(LEADS))
    parser.add_argument("--notch", type=float, default=None, metavar="HZ",
                        help="Lọc notch điện lưới (vd. 50) trước khi áp dụng RLS/Wavelet")
    parser.add_argument("--cache-dir", default="./dataset/GUDB")
    parser.add_argument("--out", default="gudb_evaluation_results.csv")
    args = parser.parse_args()

    loader = GUDBLoader(cache_dir=args.cache_dir)
    rows = []
    for subj in args.subjects:
        for exp in args.experiments:
            print(f"Subject {subj:02d} | {exp:<9} ...", flush=True)
            try:
                record = loader.load_record(subj, exp)
            except FileNotFoundError as err:
                print(f"  bỏ qua: {err}")
                continue
            for lead in args.leads:
                rows.append(evaluate_record(record, lead, args.notch))

    df = pd.DataFrame(rows)
    df.to_csv(args.out, index=False)
    print_summary(df)
    print(f"\nĐã lưu kết quả chi tiết vào: {args.out}")


if __name__ == "__main__":
    main()
