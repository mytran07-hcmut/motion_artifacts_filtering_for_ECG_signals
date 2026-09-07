# Dataset ECG - P02

## 1. Mục đích

Thư mục này chứa dữ liệu ECG của người đo số 2 (`P02`) trong các bài đo vận động/hô hấp. Mỗi file CSV tương ứng với một bài đo và một lần lặp.

## 2. Cách đọc tên file

Mẫu tên file:

```text
P02 <bài> L<lần>-L06.csv
```

- `P02`: người đo số 2.
- `<bài>`: số bài đo, từ 1 đến 6.
- `L<lần>`: lần lặp của bài, ví dụ `L1`, `L2`, `L3`.
- `L06`: mã chương trình đo trên máy; không dùng để xác định bài đo.
- Một số file có khoảng trắng khác nhau trước `-L06`, nhưng ý nghĩa tên file không thay đổi.

Ví dụ: `P02 2 L3 -L06.csv` = người số 2, Bài 2, lần 3.

## 3. Cấu trúc CSV

- File không có dòng tiêu đề.
- Mỗi dòng là một mẫu dữ liệu.
- Có 3 cột số, lần lượt giữ nguyên thứ tự xuất ra từ máy (`channel_1`, `channel_2`, `channel_3`). CSV hiện không chứa metadata để xác định tên kênh/đơn vị điện áp chi tiết hơn.
- Dữ liệu được phân cách bằng tab.
- Tốc độ lấy mẫu dùng để quy đổi thời gian: **512 mẫu/giây (512 Hz)**.
- Với chỉ số dòng bắt đầu từ 1:

```text
thời_gian_giây = (chỉ_số_dòng - 1) / 512
```

Thời lượng file được tính theo `số dòng / 512`. Nếu cần số mẫu theo một mốc thời gian `t`, dùng xấp xỉ `t * 512` mẫu.

## 4. Mốc thời gian chuẩn của từng bài

Các mốc dưới đây tính từ mẫu đầu tiên của file. Nếu file ngắn hơn thời lượng chuẩn, phần thiếu được quy ước là **phần cuối của bài**, không phải phần đầu.

| Bài | Đoạn thời gian | Nội dung |
|---|---:|---|
| 1 | 0-120 s | Ngồi yên, thở tự nhiên |
| 2 | 0-30 s | Đứng yên, đoạn tham chiếu |
| 2 | 30-60 s | Vung tay phải |
| 2 | 60-120 s | Đứng yên nghỉ |
| 3 | 0-30 s | Đứng yên, đoạn tham chiếu |
| 3 | 30-60 s | Vung tay trái |
| 3 | 60-120 s | Đứng yên nghỉ |
| 4 | 0-30 s | Ngồi yên, đoạn tham chiếu |
| 4 | 30-40 s | Đứng lên và giữ tư thế đứng |
| 4 | 40-100 s | Ngồi lại và nghỉ |
| 5 | 0-30 s | Đứng yên, đoạn tham chiếu |
| 5 | 30-90 s | Đi bộ bình thường |
| 5 | 90-150 s | Đứng/ngồi yên nghỉ |
| 6 | 0-10 s | Ngồi yên, đoạn tham chiếu |
| 6 | 10-40 s | Thở sâu theo nhịp |
| 6 | 40-50 s | Thở bình thường/nghỉ |

## 5. Mốc theo chỉ số dòng

Các mốc mẫu cố định được tính với 512 Hz:

| Bài | Mốc thời gian | Chỉ số dòng kết thúc đoạn (tính từ 1) |
|---|---|---:|
| 1 | 120 s | 61440 |
| 2-3 | 30 s / 60 s / 120 s | 15360 / 30720 / 61440 |
| 4 | 30 s / 40 s / 100 s | 15360 / 20480 / 51200 |
| 5 | 30 s / 90 s / 150 s | 15360 / 46080 / 76800 |
| 6 | 10 s / 40 s / 50 s | 5120 / 20480 / 25600 |

Ví dụ với Bài 2:

- Dòng 1-15360: tham chiếu.
- Dòng 15361-30720: vung tay phải.
- Dòng 30721 đến dòng cuối: nghỉ.
- Nếu dòng cuối nhỏ hơn 61440, phần còn thiếu nằm ở cuối đoạn nghỉ.

## 6. Kiểm tra thời lượng thực tế

Thời lượng chuẩn đã dùng:

- Bài 1: 120 s.
- Bài 2: 120 s.
- Bài 3: 120 s.
- Bài 4: 100 s.
- Bài 5: 150 s (`30 + 60 + 60` s).
- Bài 6: 50 s (`10 + 30 + 10` s).

| File | Bài/lần | Số mẫu | Thực tế (s) | Lệch so với chuẩn |
|---|---:|---:|---:|---:|
| `P02 1-L06.csv` | 1/1 | 62464 | 122.000 | +2.000 |
| `P02 2 L1-L06.csv` | 2/1 | 60380 | 117.930 | -2.070 |
| `P02 2 L2-L06.csv` | 2/2 | 60130 | 117.441 | -2.559 |
| `P02 2 L3 -L06.csv` | 2/3 | 60512 | 118.188 | -1.812 |
| `P02 3 L1-L06.csv` | 3/1 | 60104 | 117.391 | -2.609 |
| `P02 3 L2 -L06.csv` | 3/2 | 60214 | 117.605 | -2.395 |
| `P02 3 L3-L06.csv` | 3/3 | 60354 | 117.879 | -2.121 |
| `P02 4 L1 -L06.csv` | 4/1 | 50264 | 98.172 | -1.828 |
| `P02 4 L2-L06.csv` | 4/2 | 50230 | 98.105 | -1.895 |
| `P02 4 L3-L06.csv` | 4/3 | 50264 | 98.172 | -1.828 |
| `P02 5 L1-L06.csv` | 5/1 | 75328 | 147.125 | -2.875 |
| `P02 5 L2-L06.csv` | 5/2 | 76140 | 148.711 | -1.289 |
| `P02 5 L3-L06.csv` | 5/3 | 75270 | 147.012 | -2.988 |
| `P02 6 L1-L06.csv` | 6/1 | 26656 | 52.062 | +2.062 |
| `P02 6 L2-L06.csv` | 6/2 | 24698 | 48.238 | -1.762 |

### Diễn giải phần thiếu/thừa

- Nếu thời lượng thực tế nhỏ hơn chuẩn, dữ liệu kết thúc sớm ở đoạn cuối của bài; phần hành động và các đoạn trước đó vẫn được tính theo mốc chuẩn ở Mục 4.
- Nếu thời lượng thực tế lớn hơn chuẩn, các mẫu sau mốc chuẩn được ghi là phần dư sau khi bài đã kết thúc, chưa có nhãn hành động riêng.
- Tất cả file hiện có lệch không quá khoảng 3 giây so với thời lượng chuẩn.

## 7. Lưu ý khi phân tích

- Không dùng `L06` để suy ra loại bài; dùng số bài và số lần trong tên file.
- Không tự động gán tên sinh lý cho 3 cột CSV nếu chưa có tài liệu kỹ thuật của máy đo.
- Khi cắt đoạn dữ liệu, ưu tiên dùng chỉ số dòng và tốc độ 512 Hz thay vì giá trị tín hiệu trong các cột.
- Các mốc chuẩn là mốc quy ước của protocol. Do CSV không có cột timestamp và không có log nút bắt đầu/dừng, không thể xác định chính xác hơn thời điểm người đo thực sự bắt đầu động tác bên trong từng đoạn.

## 8. File nhãn `segments.csv`

`segments.csv` là file label cấp đoạn. Mỗi dòng mô tả một đoạn liên tục trong một file dữ liệu; không phải mỗi dòng là một mẫu tín hiệu. File này dùng để biết mẫu nào thuộc đoạn tham chiếu, hành động, nghỉ hoặc phần dư.

### Ý nghĩa các cột

- `file`: tên CSV nguồn, phải khớp chính xác với tên file trong thư mục.
- `participant`, `exercise`, `trial`: thông tin được tách từ tên file.
- `segment_id`: số thứ tự đoạn trong một file, bắt đầu từ 1.
- `phase`: loại đoạn, gồm `reference`, `action`, `recovery` hoặc `extra`.
- `label`: nhãn hành động cụ thể, ví dụ `right_arm_swing`, `walking`, `deep_breathing`.
- `start_sample`: chỉ số mẫu bắt đầu, **tính từ 0** và bao gồm mẫu này.
- `end_sample`: chỉ số mẫu kết thúc, **không bao gồm mẫu này**. Vì vậy đoạn có `start_sample=15360` và `end_sample=30720` gồm các mẫu 15360 đến 30719.
- `start_sec`, `end_sec`: thời gian tương ứng, tính bằng `sample / 512`.
- `expected_end_sample`, `expected_end_sec`: mốc kết thúc theo protocol, dùng để nhận biết đoạn bị thiếu hoặc có phần dư.
- `status`: `complete`, `truncated_at_end` hoặc `extra_after_protocol`.
- `note`: diễn giải ngắn bằng tiếng Việt.

### Ví dụ đọc nhãn

Trong `P02 2 L1-L06.csv`:

- Mẫu 0-15359: đứng yên tham chiếu.
- Mẫu 15360-30719: vung tay phải.
- Mẫu 30720-60379: nghỉ; file kết thúc ở 117.929688 giây.
- Protocol yêu cầu đến mẫu 61439, nên phần thiếu 2.070312 giây nằm ở cuối đoạn nghỉ.

Các nhãn trong `segments.csv` là nhãn suy ra từ protocol vì CSV gốc không có timestamp hoặc mốc sự kiện được ghi trực tiếp. Khi cần gán nhãn cho từng mẫu để huấn luyện mô hình, có thể mở rộng mỗi đoạn thành các dòng theo công thức:

```text
sample_label = segments.csv[start_sample:end_sample]
```
