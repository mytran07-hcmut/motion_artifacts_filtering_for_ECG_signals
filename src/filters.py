import numpy as np
from scipy.signal import butter, filtfilt
import pywt

def synthetic_reference(signal, fs=512, cutoff=1.0):
    """Generate a synthetic noise reference from the ECG signal by applying a low-pass filter.
    This extracts the baseline wander and low-frequency motion artifacts."""
    nyq = 0.5 * fs
    normal_cutoff = cutoff / nyq
    # 2nd order Butterworth low-pass filter
    b, a = butter(2, normal_cutoff, btype='low', analog=False)
    
    # Use filtfilt for zero-phase filtering
    ref_signal = filtfilt(b, a, signal)
    return ref_signal

class RLSFilter:
    def __init__(self, filter_order=32, forgetting_factor=0.999, delta=0.1):
        """
        Initialize the RLS (Recursive Least Squares) Filter.
        :param filter_order: Number of weights (M)
        :param forgetting_factor: Lambda (0 < lambda <= 1)
        :param delta: Initialization constant for P matrix
        """
        self.M = filter_order
        self.lam = forgetting_factor
        
        # Initialize weights to zero
        self.w = np.zeros(self.M)
        
        # Initialize inverse correlation matrix P
        self.P = np.eye(self.M) / delta

    def filter(self, d, x):
        """
        Apply RLS filtering.
        :param d: Primary signal (e.g., Raw ECG with noise), array of shape (N,)
        :param x: Reference signal (e.g., Synthetic noise), array of shape (N,)
        :return: e (Filtered clean signal), y (Estimated noise)
        """
        N = len(d)
        e = np.zeros(N) # Error signal (Clean ECG)
        y = np.zeros(N) # Filter output (Estimated Noise)
        
        # We need a buffer for the reference input x of length M
        x_buffer = np.zeros(self.M)
        
        for n in range(N):
            # Shift buffer and insert new sample
            x_buffer[1:] = x_buffer[:-1]
            x_buffer[0] = x[n]
            
            # Calculate Kalman gain vector k(n)
            # k = (P * x_buffer) / (lambda + x_buffer^T * P * x_buffer)
            Px = np.dot(self.P, x_buffer)
            denom = self.lam + np.dot(x_buffer, Px)
            k = Px / denom
            
            # Filter output (Estimated noise)
            y[n] = np.dot(self.w, x_buffer)
            
            # Estimation error (Clean signal)
            e[n] = d[n] - y[n]
            
            # Weight update
            self.w = self.w + k * e[n]
            
            # P matrix update
            # P = (1/lambda) * (P - k * x_buffer^T * P)
            self.P = (self.P - np.outer(k, Px)) / self.lam
            
        return e, y

class WaveletFilter:
    def __init__(self, wavelet='sym4', level=8):
        """
        Initialize the Wavelet Filter.
        :param wavelet: Wavelet type (e.g., 'sym4', 'db4')
        :param level: Decomposition level
        """
        self.wavelet = wavelet
        self.level = level

    def filter(self, signal):
        """
        Apply Wavelet filtering (denoising and baseline wander removal).
        :param signal: 1D array of the input signal
        :return: Filtered clean signal
        """
        # 1. Decompose the signal
        coeffs = pywt.wavedec(signal, self.wavelet, level=self.level)
        
        # coeffs[0] is approximation coefficients (low frequency, baseline wander)
        # coeffs[1:] are detail coefficients (high frequency, noise)
        
        # 2. Remove baseline wander by setting approximation coeffs to zero
        coeffs[0] = np.zeros_like(coeffs[0])
        
        # 3. Thresholding detail coefficients to remove high frequency noise
        # Calculate universal threshold for noise
        # We estimate the noise variance from the first detail coefficient (highest frequency)
        # We use coeffs[-1] because it's the finest detail (highest frequency)
        sigma = np.median(np.abs(coeffs[-1])) / 0.6745
        
        if sigma > 0:
            uthresh = sigma * np.sqrt(2 * np.log(len(signal)))
            
            # Apply soft thresholding
            denoised_coeffs = [coeffs[0]]
            for i in range(1, len(coeffs)):
                denoised_coeffs.append(pywt.threshold(coeffs[i], value=uthresh, mode='soft'))
        else:
            denoised_coeffs = coeffs

        # 4. Reconstruct the signal
        clean_signal = pywt.waverec(denoised_coeffs, self.wavelet)
        
        # Match original length in case of size mismatch due to padding
        return clean_signal[:len(signal)]


def accelerometer_reference(acc, fs, band=(0.1, 15.0)):
    """Chuẩn bị tham chiếu nhiễu chuyển động từ gia tốc kế.

    Lọc dải (Butterworth bậc 2, zero-phase) để loại thành phần trọng lực/tư thế (DC) và
    nhiễu cảm biến tần số cao, giữ dải tần của nhiễu chuyển động.
    :param acc: mảng (N,) hoặc (N, C) — mỗi cột là một trục.
    :return: mảng (N, C)
    """
    acc = np.asarray(acc, dtype=float)
    if acc.ndim == 1:
        acc = acc[:, None]
    nyq = 0.5 * fs
    b, a = butter(2, [band[0] / nyq, band[1] / nyq], btype='band')
    return filtfilt(b, a, acc - acc.mean(axis=0), axis=0)


class MultiRefRLSFilter:
    """RLS với nhiều kênh tham chiếu (vd. 3 trục gia tốc kế).

    Mỗi kênh tham chiếu có một bộ FIR M hệ số; vector hồi quy là ghép các buffer của
    tất cả các kênh (độ dài C*M). Công thức cập nhật giống RLSFilter.
    """

    def __init__(self, filter_order=16, forgetting_factor=0.999, delta=0.1):
        self.M = filter_order
        self.lam = forgetting_factor
        self.delta = delta

    def filter(self, d, X):
        """
        :param d: tín hiệu chính (ECG có nhiễu), shape (N,)
        :param X: tham chiếu, shape (N,) hoặc (N, C)
        :return: e (ECG đã lọc), y (nhiễu ước lượng)
        """
        X = np.asarray(X, dtype=float)
        if X.ndim == 1:
            X = X[:, None]
        N, C = X.shape
        L = C * self.M

        w = np.zeros(L)
        P = np.eye(L) / self.delta
        buf = np.zeros((C, self.M))
        e = np.zeros(N)
        y = np.zeros(N)

        for n in range(N):
            buf[:, 1:] = buf[:, :-1]
            buf[:, 0] = X[n]
            u = buf.ravel()

            Pu = P @ u
            k = Pu / (self.lam + u @ Pu)
            y[n] = w @ u
            e[n] = d[n] - y[n]
            w += k * e[n]
            P = (P - np.outer(k, Pu)) / self.lam

        return e, y


def motion_intensity(acc_ref, fs, window_s=2.0):
    """Cường độ vận động: RMS trượt (cửa sổ `window_s` giây) của độ lớn vector gia tốc đã lọc dải.

    :param acc_ref: đầu ra của accelerometer_reference, shape (N, C)
    :return: mảng (N,), cùng đơn vị với gia tốc kế
    """
    power = np.sum(np.asarray(acc_ref) ** 2, axis=1)
    win = max(1, int(window_s * fs))
    return np.sqrt(np.convolve(power, np.ones(win) / win, mode='same'))


def motion_gate(acc_ref, fs, threshold, window_s=2.0, smooth_s=1.0):
    """Cổng vận động trong [0, 1]: 1 khi cường độ vận động > threshold, 0 khi dưới.

    Cổng nhị phân được làm mượt bằng trung bình trượt `smooth_s` giây để chuyển trạng thái êm.
    """
    hard = (motion_intensity(acc_ref, fs, window_s) > threshold).astype(float)
    win = max(1, int(smooth_s * fs))
    return np.clip(np.convolve(hard, np.ones(win) / win, mode='same'), 0.0, 1.0)
