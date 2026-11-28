import matplotlib.pyplot as plt
import numpy as np

def plot_channels(data_df, fs=512, title="ECG Channels"):
    "Plot all 3 channels to compare signal quality."
    n_samples = len(data_df)
    time = np.arange(n_samples) / fs
    
    fig, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=True)
    
    for i, col in enumerate(['channel_1', 'channel_2', 'channel_3']):
        axes[i].plot(time, data_df[col], label=col)
        axes[i].set_ylabel('Amplitude')
        axes[i].legend(loc='upper right')
        axes[i].grid(True, linestyle='--', alpha=0.6)
        
    axes[-1].set_xlabel('Time (seconds)')
    fig.suptitle(title)
    plt.tight_layout()
    plt.show()

def plot_rls_results(time, raw_ecg, ref_noise, clean_ecg, title="RLS Filtering Results"):
    "Plot Raw ECG, Synthetic Reference, and Filtered Clean ECG."
    fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
    
    # 1. Raw ECG
    axes[0].plot(time, raw_ecg, color='blue', label='Raw ECG (d)')
    axes[0].set_title('Primary Signal: Raw ECG with Artifacts')
    axes[0].set_ylabel('Amplitude')
    axes[0].grid(True, linestyle='--', alpha=0.6)
    axes[0].legend(loc='upper right')
    
    # 2. Synthetic Reference
    axes[1].plot(time, ref_noise, color='orange', label='Synthetic Reference (x)')
    axes[1].set_title('Reference Signal: Low-pass filtered (Baseline Wander / Motion)')
    axes[1].set_ylabel('Amplitude')
    axes[1].grid(True, linestyle='--', alpha=0.6)
    axes[1].legend(loc='upper right')
    
    # 3. Filtered Clean ECG
    axes[2].plot(time, clean_ecg, color='green', label='Clean ECG (e)')
    axes[2].set_title('Output: RLS Filtered ECG')
    axes[2].set_ylabel('Amplitude')
    axes[2].set_xlabel('Time (seconds)')
    axes[2].grid(True, linestyle='--', alpha=0.6)
    axes[2].legend(loc='upper right')
    
    fig.suptitle(title, fontsize=14)
    plt.tight_layout()
    plt.show()

def plot_comparison(time, raw_ecg, rls_ecg, wavelet_ecg, title="Filtering Comparison: RLS vs Wavelet"):
    """Plot Raw ECG, RLS filtered ECG, and Wavelet filtered ECG."""
    fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
    
    # 1. Raw ECG
    axes[0].plot(time, raw_ecg, color='blue', label='Raw ECG')
    axes[0].set_title('Primary Signal: Raw ECG with Artifacts')
    axes[0].set_ylabel('Amplitude')
    axes[0].grid(True, linestyle='--', alpha=0.6)
    axes[0].legend(loc='upper right')
    
    # 2. RLS Filtered
    axes[1].plot(time, rls_ecg, color='green', label='RLS Clean ECG')
    axes[1].set_title('Output 1: RLS Filtered ECG')
    axes[1].set_ylabel('Amplitude')
    axes[1].grid(True, linestyle='--', alpha=0.6)
    axes[1].legend(loc='upper right')
    
    # 3. Wavelet Filtered
    axes[2].plot(time, wavelet_ecg, color='purple', label='Wavelet Clean ECG')
    axes[2].set_title('Output 2: Wavelet Filtered ECG')
    axes[2].set_ylabel('Amplitude')
    axes[2].set_xlabel('Time (seconds)')
    axes[2].grid(True, linestyle='--', alpha=0.6)
    axes[2].legend(loc='upper right')
    
    fig.suptitle(title, fontsize=14)
    plt.tight_layout()
    plt.show()

def plot_filters(time, signals, title="Filtering Comparison"):
    """Vẽ nhiều tín hiệu (dict {tên: mảng}) thành các hàng xếp chồng, dùng chung trục thời gian."""
    n = len(signals)
    fig, axes = plt.subplots(n, 1, figsize=(12, 2.2 * n + 1), sharex=True)
    axes = np.atleast_1d(axes)
    colors = ['blue', 'green', 'purple', 'darkorange', 'crimson', 'teal']
    for ax, (name, sig), c in zip(axes, signals.items(), colors * 2):
        ax.plot(time, sig, color=c, label=name, linewidth=0.8)
        ax.set_ylabel('Amplitude')
        ax.grid(True, linestyle='--', alpha=0.6)
        ax.legend(loc='upper right')
    axes[-1].set_xlabel('Time (seconds)')
    fig.suptitle(title, fontsize=14)
    plt.tight_layout()
    plt.show()
