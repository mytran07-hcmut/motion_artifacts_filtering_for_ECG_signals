import os
import pandas as pd
import numpy as np
from scipy.stats import kurtosis
from src.data_loader import DataLoader
from src.filters import synthetic_reference, RLSFilter, WaveletFilter

def calculate_metrics(signal):
    """Tính toán các chỉ số thống kê cho tín hiệu."""
    # Loại bỏ giá trị trung bình để tính RMS chuẩn xác hơn
    sig_centered = signal - np.mean(signal)
    
    # 1. Kurtosis (Độ nhọn)
    k = kurtosis(sig_centered, fisher=False) 
    
    # 2. RMS (Root Mean Square) - Đại diện cho năng lượng tín hiệu/nhiễu
    rms = np.sqrt(np.mean(sig_centered**2))
    
    return k, rms

def evaluate_all():
    dataset_dir = "./dataset"
    loader = DataLoader(dataset_dir)
    fs = 512
    primary_channel = 'channel_2'

    # --- BƯỚC 1: Tính toán chỉ số chuẩn từ BÀI 1 (Clean Ground Truth) ---
    print("Đang phân tích Bài 1 (Nhịp tim gốc sạch) làm tham chiếu...")
    ref_info = loader.get_segment_info("P02 1-L06.csv", phase="action") # Bài 1 chỉ có phase action dài 120s
    ref_df = loader.load_segment_data("P02 1-L06.csv", ref_info)
    clean_ecg = ref_df[primary_channel].values
    clean_ecg = clean_ecg - np.mean(clean_ecg)
    
    clean_kurtosis, clean_rms = calculate_metrics(clean_ecg)
    print(f"  -> Clean Kurtosis: {clean_kurtosis:.2f}")
    print(f"  -> Clean RMS: {clean_rms:.3f}\n")

    # --- BƯỚC 2: Chạy đánh giá trên các bài đo có nhiễu (Bài 2 -> Bài 6) ---
    results = []
    
    # Lấy danh sách các đoạn 'action' của các bài khác bài 1
    action_segments = loader.segments_df[
        (loader.segments_df['phase'] == 'action') & 
        (loader.segments_df['exercise'] != 1)
    ]

    print("Đang đánh giá các bộ lọc trên các đoạn có nhiễu động (action phase)...")
    
    for index, row in action_segments.iterrows():
        file_name = row['file']
        ex = row['exercise']
        trial = row['trial']
        
        print(f"Processing {file_name} (Bài {ex}, Lần {trial})...")
        
        # Load dữ liệu
        data_df = loader.load_segment_data(file_name, row)
        raw_ecg = data_df[primary_channel].values
        raw_ecg = raw_ecg - np.mean(raw_ecg)
        
        # Lọc RLS
        ref_noise = synthetic_reference(raw_ecg, fs=fs, cutoff=1.5)
        rls_filter = RLSFilter(filter_order=32, forgetting_factor=1.0)
        clean_ecg_rls, _ = rls_filter.filter(raw_ecg, ref_noise)
        
        # Lọc Wavelet
        wavelet_filter = WaveletFilter(wavelet='sym4', level=8)
        clean_ecg_wavelet = wavelet_filter.filter(raw_ecg)
        
        # Tính metrics
        raw_k, raw_rms = calculate_metrics(raw_ecg)
        rls_k, rls_rms = calculate_metrics(clean_ecg_rls)
        wav_k, wav_rms = calculate_metrics(clean_ecg_wavelet)
        
        results.append({
            'Exercise': ex,
            'Trial': trial,
            'File': file_name,
            'Raw_Kurtosis': raw_k,
            'RLS_Kurtosis': rls_k,
            'Wavelet_Kurtosis': wav_k,
            'Raw_RMS': raw_rms,
            'RLS_RMS': rls_rms,
            'Wavelet_RMS': wav_rms
        })

    # --- BƯỚC 3: Tổng hợp kết quả ---
    results_df = pd.DataFrame(results)
    
    print("\n" + "="*60)
    print("KẾT QUẢ ĐÁNH GIÁ TRUNG BÌNH (AVERAGE METRICS)")
    print("="*60)
    
    avg_raw_k = results_df['Raw_Kurtosis'].mean()
    avg_rls_k = results_df['RLS_Kurtosis'].mean()
    avg_wav_k = results_df['Wavelet_Kurtosis'].mean()
    
    avg_raw_rms = results_df['Raw_RMS'].mean()
    avg_rls_rms = results_df['RLS_RMS'].mean()
    avg_wav_rms = results_df['Wavelet_RMS'].mean()
    
    print(f"1. KURTOSIS (Càng gần {clean_kurtosis:.2f} (Bài 1) càng tốt)")
    print(f"   - Tín hiệu gốc (Raw):   {avg_raw_k:.2f}")
    print(f"   - Lọc RLS:              {avg_rls_k:.2f}")
    print(f"   - Lọc Wavelet:          {avg_wav_k:.2f}")
    
    print(f"\n2. RMS / BIÊN ĐỘ NHIỄU (Càng gần {clean_rms:.3f} (Bài 1) càng tốt)")
    print(f"   - Tín hiệu gốc (Raw):   {avg_raw_rms:.3f} (Bị vọt do nhiễu)")
    print(f"   - Lọc RLS:              {avg_rls_rms:.3f}")
    print(f"   - Lọc Wavelet:          {avg_wav_rms:.3f}")
    print("="*60)
    
    # Lưu ra CSV
    out_path = "evaluation_results.csv"
    results_df.to_csv(out_path, index=False)
    print(f"\nĐã lưu kết quả chi tiết từng file vào: {out_path}")

if __name__ == "__main__":
    evaluate_all()
