"""Loader cho bộ dữ liệu GUDB (Glasgow University ECG Database).

Nguồn: https://berndporr.github.io/ECG-GUDB/
- 25 người đo (subject 0..24), mỗi người 5 bài đo, mỗi bài 2 phút.
- Tần số lấy mẫu: 250 Hz.
- File ECG.tsv có 6 cột (không tiêu đề, cách nhau bởi khoảng trắng):
    0: chest strap V2-V1   (đai ngực)
    1: Einthoven II        (dây điện cực rời)
    2: Einthoven III
    3-5: gia tốc kế X, Y, Z
  Einthoven I = II - III.
- Nhãn R-peak (chỉ số mẫu) nằm trong annotation_cs.tsv (cho đai ngực) và
  annotation_cables.tsv (cho Einthoven). Một số bản ghi không có nhãn.

Dữ liệu được tải về lần đầu và lưu cache tại `cache_dir` để các lần sau chạy offline.
"""
import os
import time
import urllib.error
import urllib.request

import numpy as np

GUDB_URL = "https://berndporr.github.io/ECG-GUDB/experiment_data"
GUDB_FS = 250
SUBJECTS = list(range(25))
EXPERIMENTS = ["sitting", "maths", "walking", "hand_bike", "jogging"]

# Kênh -> file nhãn R-peak tương ứng
LEADS = {
    "cs_V2_V1": "annotation_cs.tsv",
    "einthoven_I": "annotation_cables.tsv",
    "einthoven_II": "annotation_cables.tsv",
    "einthoven_III": "annotation_cables.tsv",
}


class GUDBLoader:
    def __init__(self, cache_dir="./dataset/GUDB", base_url=GUDB_URL):
        self.cache_dir = cache_dir
        self.base_url = base_url
        self.fs = GUDB_FS

    def _fetch(self, subject, experiment, file_name):
        """Trả về đường dẫn file local (tải về nếu chưa có), hoặc None nếu file không tồn tại."""
        rel = os.path.join("subject_%02d" % subject, experiment, file_name)
        local_path = os.path.join(self.cache_dir, rel)
        missing_marker = local_path + ".missing"

        if os.path.exists(local_path):
            return local_path
        if os.path.exists(missing_marker):
            return None

        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        url = "%s/subject_%02d/%s/%s" % (self.base_url, subject, experiment, file_name)
        content = self._download(url, missing_marker)
        if content is None:
            return None

        tmp_path = local_path + ".part"
        with open(tmp_path, "wb") as f:
            f.write(content)
        os.replace(tmp_path, local_path)
        return local_path

    @staticmethod
    def _download(url, missing_marker, retries=5):
        """Tải URL, thử lại khi lỗi mạng/lỗi server tạm thời (5xx). Trả về None nếu 404."""
        for attempt in range(retries):
            try:
                with urllib.request.urlopen(url, timeout=60) as resp:
                    return resp.read()
            except urllib.error.HTTPError as err:
                if err.code == 404:
                    open(missing_marker, "w").close()  # ghi nhớ để không hỏi lại server
                    return None
                if err.code < 500 or attempt == retries - 1:
                    raise
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                if attempt == retries - 1:
                    raise
            time.sleep(2 ** attempt)

    def load_record(self, subject, experiment):
        """Đọc một bản ghi GUDB.

        :return: dict gồm các kênh ECG (mV), gia tốc kế, nhãn R-peak (hoặc None) và fs.
        """
        if experiment not in EXPERIMENTS:
            raise ValueError(f"experiment phải thuộc {EXPERIMENTS}")

        ecg_path = self._fetch(subject, experiment, "ECG.tsv")
        if ecg_path is None:
            raise FileNotFoundError(f"Không có ECG.tsv cho subject {subject}, {experiment}")
        data = np.loadtxt(ecg_path)
        ecg_mv = data[:, 0:3] * 1e3  # Volt -> mV (cùng thang biên độ với dữ liệu P02)

        record = {
            "subject": subject,
            "experiment": experiment,
            "fs": self.fs,
            "cs_V2_V1": ecg_mv[:, 0],
            "einthoven_II": ecg_mv[:, 1],
            "einthoven_III": ecg_mv[:, 2],
            "einthoven_I": ecg_mv[:, 1] - ecg_mv[:, 2],
            "acc": data[:, 3:6],
        }

        for key, fname in (("anno_cs", "annotation_cs.tsv"), ("anno_cables", "annotation_cables.tsv")):
            path = self._fetch(subject, experiment, fname)
            record[key] = np.loadtxt(path, dtype=int, ndmin=1) if path else None

        return record

    @staticmethod
    def annotations_for_lead(record, lead):
        """Lấy nhãn R-peak phù hợp với kênh đã chọn."""
        if lead not in LEADS:
            raise ValueError(f"lead phải thuộc {list(LEADS)}")
        return record["anno_cs"] if lead == "cs_V2_V1" else record["anno_cables"]
