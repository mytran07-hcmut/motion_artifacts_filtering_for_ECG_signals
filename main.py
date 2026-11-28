import os
import numpy as np
from src.data_loader import DataLoader
from src.filters import synthetic_reference, RLSFilter, WaveletFilter
from src.visualize import plot_channels, plot_rls_results, plot_comparison

def main():
    # Configuration
    dataset_dir = "./dataset"
    file_name = "P02 6 L1-L06.csv" # Example file: Bài 2, lần 1 (Right arm swing)
    phase = "action" # We want to look at the action phase where motion artifacts happen
    fs = 512
    
    # 1. Load Data
    print(f"Loading data from {file_name}, phase: {phase}...")
    loader = DataLoader(dataset_dir)
    segment_info = loader.get_segment_info(file_name, phase=phase)
    
    if segment_info is None:
        print("Segment not found!")
        return
        
    print(f"Found segment: {segment_info['label']}, from sample {segment_info['start_sample']} to {segment_info['end_sample']}")
    data_df = loader.load_segment_data(file_name, segment_info)
    
    # 2. Visualize all 3 channels to decide which one to use
    # print(\"Plotting all 3 channels...\")
    # plot_channels(data_df, fs=fs, title=f\"ECG Channels for {file_name} - {segment_info['label']}\")
    # Note: I am commenting this out for the automated run. We will select channel_1 for now.
    
    # We will use channel_2 for the analysis
    primary_channel = 'channel_2'
    raw_ecg = data_df[primary_channel].values
    
    # Normalize the raw ECG signal to zero mean for better filter stability
    raw_ecg = raw_ecg - np.mean(raw_ecg)
    
    # 3. Generate Synthetic Reference
    print("Generating synthetic reference (low-pass filtering)...")
    ref_noise = synthetic_reference(raw_ecg, fs=fs, cutoff=1.5) # Cutoff at 1.5Hz to capture baseline wander and slow motion
    
    # 4. Apply RLS Filter
    print("Applying RLS Filter...")
    # Parameters for RLS
    M = 32 # Filter order
    lam = 1.0 # Forgetting factor (set to 1.0 for stability on long signals)
    
    rls_filter = RLSFilter(filter_order=M, forgetting_factor=lam)
    clean_ecg_rls, estimated_noise = rls_filter.filter(raw_ecg, ref_noise)
    
    # 5. Apply Wavelet Filter
    print("Applying Wavelet Filter...")
    wavelet_filter = WaveletFilter(wavelet='sym4', level=8)
    clean_ecg_wavelet = wavelet_filter.filter(raw_ecg)
    
    # 6. Visualize Results
    print("Plotting Comparison Results...")
    time = np.arange(len(raw_ecg)) / fs
    plot_title = f"Filtering Comparison on {primary_channel} | {file_name} ({segment_info['label']})"
    plot_comparison(time, raw_ecg, clean_ecg_rls, clean_ecg_wavelet, title=plot_title)

if __name__ == "__main__":
    main()
