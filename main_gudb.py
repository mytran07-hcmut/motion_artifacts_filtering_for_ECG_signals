"""Áp dụng các bộ lọc (RLS, Wavelet, RLS dùng gia tốc kế) lên một bản ghi GUDB và vẽ so sánh.

Ví dụ:
    python main_gudb.py --subject 0 --experiment jogging --lead cs_V2_V1
    python main_gudb.py --subject 3 --experiment walking --lead einthoven_II --start 20 --duration 10 --notch 50
"""
import argparse

import numpy as np

from evaluate_gudb import apply_filters
from src.gudb_loader import EXPERIMENTS, LEADS, GUDBLoader
from src.visualize import plot_filters


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--subject", type=int, default=0)
    parser.add_argument("--experiment", default="jogging", choices=EXPERIMENTS)
    parser.add_argument("--lead", default="cs_V2_V1", choices=list(LEADS))
    parser.add_argument("--start", type=float, default=0.0, help="Giây bắt đầu đoạn hiển thị")
    parser.add_argument("--duration", type=float, default=None, help="Độ dài đoạn hiển thị (giây); mặc định toàn bộ")
    parser.add_argument("--notch", type=float, default=None, metavar="HZ", help="Lọc notch điện lưới (vd. 50)")
    parser.add_argument("--cache-dir", default="./dataset/GUDB")
    args = parser.parse_args()

    loader = GUDBLoader(cache_dir=args.cache_dir)
    print(f"Loading GUDB subject {args.subject:02d}, {args.experiment}, lead {args.lead}...")
    record = loader.load_record(args.subject, args.experiment)
    fs = record["fs"]

    # Lọc trên toàn bộ bản ghi (để RLS hội tụ), chỉ cắt khi hiển thị
    signals = apply_filters(record[args.lead], fs, args.notch, acc=record["acc"])
    gate = signals.pop("_gate")
    print(f"Cổng gia tốc kế bật trong {np.mean(gate > 0.5) * 100:.1f}% thời gian")
    n = len(signals["Raw"])

    time = np.arange(n) / fs
    i0 = int(args.start * fs)
    i1 = n if args.duration is None else min(n, i0 + int(args.duration * fs))
    sl = slice(i0, i1)

    title = f"Filtering Comparison on {args.lead} | GUDB subject {args.subject:02d} ({args.experiment})"
    plot_filters(time[sl], {name: sig[sl] for name, sig in signals.items()}, title=title)


if __name__ == "__main__":
    main()
