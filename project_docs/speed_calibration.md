# Đo vận tốc xe (km/h) từ camera bằng vạch kẻ đường

Code: `vision/speed.py` (công thức), `vision/measure_speed.py` (chạy trên video), `vision/pipeline.py`
(tuỳ chọn `speed_calibration` của camera). Hiệu chuẩn: `data/calibration/IMG_9468.json`,
`data/calibration/IMG_9472.json`.

## 1. Ý tưởng

Camera nhìn xiên nên xe ở xa trông nhỏ, xe ở gần trông to: 1 pixel ở xa ứng với nhiều mét hơn 1 pixel
ở gần. Vì vậy không thể đổi pixel ra mét bằng một hệ số cố định.

Mặt đường là một mặt phẳng. Ảnh của một mặt phẳng qua camera liên hệ với mặt phẳng thật bằng một
**phép biến đổi phối cảnh (homography) H** (ma trận 3×3). Chỉ cần biết 4 điểm trên đường có toạ độ thật
là tính được H. Khi đó ta "nắn" ảnh thành bản đồ nhìn từ trên xuống, đơn vị mét.

4 điểm đó lấy từ **vạch kẻ đường**, vì kích thước vạch theo quy chuẩn và chu kỳ của nó lặp lại đều.

## 2. Mốc tham chiếu: vạch 2.1 (QCVN 41:2024/BGTVT, Phụ lục G)

Vạch 2.1 là vạch đứt màu trắng phân chia các làn xe cùng chiều: đoạn vạch L1 = 1–3 m, khoảng trống
L2 = 3–9 m, tỉ lệ L1:L2 = 1:3, nét rộng 15 cm.

Quy chuẩn chỉ cho một khoảng, nên chu kỳ thật được xác định từ chính video, bằng 3 phép đo độc lập:

| Kiểm tra | IMG_9468 | IMG_9472 | Kết luận |
|---|---|---|---|
| Tỉ lệ vạch / chu kỳ đo trên ảnh (sau khi bù phối cảnh) | 0,27 | 0,23 | khớp 1:3 (0,25) → đúng vạch 2.1 |
| Chu kỳ / bề rộng làn (mô hình camera điện thoại, f ≈ 1300–1650 px) | 1,07–1,34 | 1,09–1,37 | làn ≈ 3,5 m → chu kỳ ≈ 3,8–4,7 m |
| Chu kỳ chuẩn gần nhất | | | **4 m = vạch 1 m + trống 3 m** (mức thấp nhất của quy chuẩn, hợp với đường đô thị) |

Bề rộng làn lấy **3,5 m**, khớp với tỉ lệ đo được ở trên.

## 3. Vẽ vùng hiệu chuẩn

Trên ảnh tham chiếu (`data/calibration/*_ref.jpg`, khung hình giây thứ 5), chọn **một làn nằm giữa 2
vạch 2.1**. Tứ giác lấy 4 góc là đầu các vạch:

- cạnh xa: đầu vạch thứ 2 trên vạch trái và vạch phải;
- cạnh gần: đầu vạch thứ 7, tức **5 chu kỳ** sau.

Vậy tứ giác ngoài đời là hình chữ nhật **3,5 m × 20 m**. Toạ độ được dò tự động theo độ sáng dọc theo
vạch, sai lệch 1–2 px.

| Video | Góc tứ giác (px, xa-trái, xa-phải, gần-phải, gần-trái) | W × L |
|---|---|---|
| IMG_9468 (cầu vượt AEON Mall) | (703,638) (827,635) (889,930) (623,953) | 3,5 × 20 m |
| IMG_9472 (cầu vượt Điện Biên Phủ) | (682,582) (820,579) (714,898) (407,907) | 3,5 × 20 m |

### Kiểm tra lại hiệu chuẩn bằng những vạch không dùng để vẽ tứ giác

| | IMG_9468 | IMG_9472 |
|---|---|---|
| Khoảng cách giữa các đầu vạch, kể cả ngoài tứ giác (0–24 m) | 3,64–4,16 m (TB ≈ 4,0) | 3,76–4,28 m (TB ≈ 4,0) |
| Chiều dài một vạch (chuẩn 1 m) | 0,95–1,25 m | 0,84–1,06 m |
| Vạch làn thứ 3 (bề rộng làn bên cạnh, không dùng khi hiệu chuẩn) | 7,2–7,4 m → làn rộng 3,7 m | – |

→ Sai số hiệu chuẩn theo chiều dọc đường khoảng **±5 %**.

## 4. Công thức tính vận tốc

1. **Chống rung:** video quay cầm tay nên mỗi khung hình được ghép về ảnh tham chiếu bằng homography
   SIFT + RANSAC (`vision/stabilizer.py`). Xe được che đi để không làm lệch phép ghép.
2. **Đổi ra mét:** điểm bánh xe chạm đất `p` (tâm cạnh dưới bbox) → `P = H · p` (mét trên mặt đường).
3. **Vận tốc tức thời trên cửa sổ τ = 1 s** (ByteTrack giữ ID xe):
   `v_k = |P(t_k) − P(t_k − τ)| / τ`
   Lấy hiệu trên 1 giây thay vì giữa 2 khung liên tiếp, vì bbox rung vài pixel mỗi khung.
4. **Bỏ xe đứng yên:** chỉ giữ các mẫu có `v_k ≥ 1 m/s` (3,6 km/h). Xe chờ đèn đỏ không làm giảm
   trung bình.
5. **Bỏ lỗi tracking:** nếu giữa 2 khung xe "nhảy" nhanh hơn 40 m/s (144 km/h), coi là đổi ID và đo lại
   từ đầu.
6. **Vận tốc 1 xe:** `v_xe = trung vị(v_k) × 3,6` (km/h).
7. **Vận tốc làn:** `avg_speed_kmh = trung vị(v_xe)` của các xe trong 60 s gần nhất, kèm
   `speed_samples` là số xe đã đo.

Homography đúng cho **toàn bộ mặt đường phẳng**, không chỉ bên trong tứ giác, nên xe ở các làn bên cạnh
cũng đo được. Vùng đo được giới hạn trong phạm vi đã kiểm chứng bằng vạch: `speed_zone_m`, theo chiều
dọc từ −1 đến 25 m.

## 5. Chạy

```bash
python -m vision.measure_speed data/calibration/IMG_9468.json --start 0 --seconds 30 --fps 10 \
    --out data/videos/speed/IMG_9468
```

Kết quả gồm `IMG_9468.mp4` (video có km/h từng xe và lưới 4 m), `_tracks.csv` (mỗi xe 1 dòng),
`_points.csv` (toạ độ từng khung) và `_summary.json`.

Muốn bật trên web, thêm vào `detector_options` của camera:
`"stabilize": "data/calibration/IMG_9468_ref.jpg"` và `"speed_calibration": {...}`, chép từ file JSON.

## 6. Kết quả và đánh giá

Cấu hình chạy: `models/yolo12m_street_v5.pt` + ByteTrack, `imgsz=960`, 10 fps, CPU. Mỗi video lấy 30 s.
IMG_9472 bắt đầu từ giây thứ 3, vì 3 s đầu ngón tay che ống kính và camera đang zoom, chống rung ghép sai
(xem 6.4).

### 6.1 Kết quả đo

| Video | Số xe đo được | Trung vị | Xe máy (n, trung vị, min–max) | Ô tô (n, trung vị) |
|---|---:|---:|---|---|
| IMG_9468 (0–30 s) | 91 | **33,5 km/h** | 83 xe, 34,0 km/h, 22–51 | 6 xe, 33,0 km/h |
| IMG_9472 (3–33 s) | 92 | **27,9 km/h** | 79 xe, 27,7 km/h, 11–45 | 11 xe, 30,0 km/h |

Các giá trị này hợp lý với đường đô thị Đà Nẵng giờ cao điểm. Video có km/h từng xe và lưới 4 m:
`data/videos/speed/*.mp4`.

### Công thức đánh giá

Với mỗi xe i, gọi `v_i` là vận tốc thuật toán, `r_i` là vận tốc tham chiếu (đi hết ROI hoặc đếm vạch),
và n là số xe:

- Sai số tương đối: `e_i = (v_i − r_i) / r_i × 100 %`
- Sai lệch trung bình tuyệt đối: `MAE = (1/n) Σ |v_i − r_i|` (km/h)
- Thiên lệch: `Bias = (1/n) Σ (v_i − r_i)` (km/h). Dương nghĩa là đo cao hơn tham chiếu.
- Trung vị `|e_i|` và phân vị 90 `P90(|e_i|)`: 90 % số xe có sai số không vượt quá giá trị này.
- Tỉ lệ đạt: số xe có `|e_i| ≤ 5 %` (và ≤ 10 %) chia cho n.
- Sai số thước đo: với các chu kỳ vạch nằm ngoài tứ giác, `(d_k − 4 m) / 4 m`, trong đó `d_k` là khoảng
  cách đo được giữa 2 đầu vạch liên tiếp sau khi nắn phối cảnh.

### 6.2 Đối chiếu 1: thời gian xe đi hết ROI 20 m (mọi xe đi trọn ROI)

Tứ giác dài đúng 5 chu kỳ vạch (20 m). Cạnh xa và cạnh gần của nó là 2 vạch ngang đường. Với mỗi xe đi
qua cả 2 cạnh: `v_ROI = 20 m / (t_gần − t_xa)`. Thời điểm cắt cạnh được nội suy giữa 2 khung hình.
Cách này **không dùng homography và không dùng bộ ước lượng** (cửa sổ 1 s, trung vị).
Chạy bằng `python -m vision.validate_speed <calib.json> <prefix>`.

| Video | Số xe | Sai lệch TB tuyệt đối | Sai lệch TB (thiên lệch) | Trung vị \|sai %\| | P90 \|sai %\| | Trong ±5 % |
|---|---:|---:|---:|---:|---:|---:|
| IMG_9468 | 77 | 0,21 km/h | +0,17 km/h | 0,4 % | 1,3 % | 77/77 |
| IMG_9472 | 64 | 0,21 km/h | 0,00 km/h | 0,5 % | 1,6 % | 64/64 |

### 6.3 Đối chiếu 2: đếm vạch trên ảnh gốc (8 xe IMG_9468)

Trên từng khung hình **gốc**, không ghép ảnh, dò các đầu vạch dọc 2 vạch làn rồi xem xe đã đi qua bao
nhiêu chu kỳ 4 m theo thời gian (`--mode dash`). Cách này chỉ dùng chu kỳ 4 m, không dùng tứ giác.

| Xe | Loại | Đếm vạch | Thuật toán | Sai lệch |
|---|---|---:|---:|---:|
| #166 | xe máy | 28,6 | 28,8 | +0,5 % |
| #418 | xe máy | 34,0 | 34,3 | +0,9 % |
| #637 | xe máy | 50,7 | 50,8 | +0,3 % |
| #40 | xe máy | 30,6 | 30,8 | +0,8 % |
| #550 | xe máy | 36,6 | 37,1 | +1,5 % |
| #572 | xe máy | 38,4 | 38,7 | +0,7 % |
| #620 | xe máy | 43,8 | 44,8 | +2,3 % |
| #24 | ô tô | 15,1 → **đếm tay 23,9** | 24,2 | +1,3 % so với đếm tay |

Ô tô #24 che vạch bên phải, và thân xe màu trắng bị dò nhầm là vạch sơn, nên phép đếm tự động sai. Đếm
bằng mắt trên vạch trái: xe đi từ vị trí −0,23 đến 5,74 chu kỳ, tức 23,9 m trong 3,6 s = 23,9 km/h. Thuật
toán ra 24,2 km/h.

IMG_9472 không dùng được phép đếm vạch trên ảnh gốc, vì camera bị xoay mạnh (đường chéo ~35°): "cùng
một hàng ảnh" không còn là "cùng một khoảng cách trên đường".

### 6.4 Tổng hợp sai số

| Nguồn sai số | Độ lớn | Cách kiểm |
|---|---|---|
| Thước đo (chu kỳ vạch 4 m, phép nắn phối cảnh) | ≈ ±5 % | khoảng cách các vạch ngoài tứ giác: 3,6–4,3 m (mục 3) |
| Thuật toán so với cách đo "đi hết ROI" | P90 ≤ 1,6 % | mục 6.2 (141 xe) |
| Thuật toán so với đếm vạch trên ảnh gốc | ≤ 2,3 % (7 xe máy), 1,3 % (ô tô, đếm tay) | mục 6.3 |
| Chống rung sai khi ống kính bị che hoặc zoom mạnh | lớn (tứ giác trượt khỏi làn) | xem video; đã cắt 3 s đầu IMG_9472 |

**Kết luận:** sai số tổng khoảng **±5–6 %**, tức ±2 km/h ở 35 km/h. Phần lớn đến từ việc giả định chu kỳ
vạch 4 m, chứ không phải từ thuật toán. Muốn tốt hơn, đo 1 chu kỳ vạch ngoài thực địa cho mỗi camera.

Lưu ý: mục 6.2 và mục 6.1 cùng dùng chung bước phát hiện xe, tracking và chống rung. Vì vậy 6.2 kiểm tra
phần công thức (homography + ước lượng), còn độ chính xác của thước đo thì do mục 3 và 6.3 kiểm tra.

## 7. Giới hạn

- Giả định mặt đường phẳng. Dốc hoặc cầu vượt cong làm sai số tăng.
- Chu kỳ vạch suy ra từ tỉ lệ đo được và bề rộng làn chuẩn; mỗi tuyến đường có thể sơn khác. Muốn chắc
  chắn thì đo 1 chu kỳ ngoài thực địa (một lần cho mỗi camera).
- Điểm bám là cạnh dưới bbox. Khi xe bị che một phần, điểm này nhảy và tạo nhiễu; trung vị theo thời
  gian làm giảm ảnh hưởng nhưng không loại bỏ hết.
- Video file chạy ở 10 fps. Camera thật cần ≥ 10 fps để ByteTrack bám xe máy ổn định.

## 8. Tự hiệu chuẩn (không cần vạch, áp dụng cho mọi video)

Vạch kẻ đường ở các mục trên chỉ dùng làm **nhãn (ground truth)**. Khi chạy thật, hệ thống phải tự ra km/h
từ những gì YOLO thấy. Code: `vision/autocalib.py`; chấm điểm: `vision/eval_autocalib.py`,
`vision/autocalib_eval.py`.

### 8.1 Các phương pháp đã thử

Mọi phương pháp dùng chung một bộ track (YOLO v6 + ByteTrack + chống rung) và cùng `SpeedEstimator`. Chỉ
khác nhau ở cách dựng mặt phẳng đường:

- **B0:** một hệ số m/px cho cả ảnh, lấy từ chiều ngang trung vị của ô tô. Đây là cách cũ.
- **M1 / M2:** điểm tụ của đường lấy từ quỹ đạo xe; tiêu cự lấy theo góc nhìn giả định (50–80°); thước đo là
  ô tô 1,8 m (M1) hoặc xe máy 0,74 m (M2).
- **M3:** điểm tụ đường từ quỹ đạo xe; **điểm tụ thẳng đứng** từ cột và mép nhà (đoạn thẳng LSD + RANSAC)
  dùng để tính tiêu cự `f² = −(v₁ − c)·(v₃ − c)` và pháp tuyến mặt đường; thước đo là ô tô hoặc xe máy.

### 8.2 Kết quả so với nhãn vạch kẻ đường (92 xe mỗi video)

| Phương pháp | IMG_9468 MAE | sai số trung vị | IMG_9472 MAE | sai số trung vị |
|---|---:|---:|---:|---:|
| B0 m/px cố định | 14,8 km/h | 45 % | 20,3 km/h | 74 % |
| M1 FOV 60° + ô tô | 24,2 | 71 % | 3,3 | 12 % |
| M2 FOV 60° + xe máy | 7,8 | 23 % | **1,5** | **4,8 %** |
| M2 FOV 70° + xe máy | **0,7** | **1,9 %** | 3,5 | 13 % |
| M3 VP thẳng đứng + ô tô | 20,5 | 60 % | 3,2 | 12 % |
| **M3 VP thẳng đứng + xe máy (chọn)** | **3,2** | **9,2 %** | **1,9** | **6,5 %** |

Nhận xét:

- **Xe máy là thước tốt.** Đo trên nhãn, chiều ngang hộp bao xe máy là 0,74 m và gần như không đổi theo
  khoảng cách (0,76 m ở gần, 0,73 m ở xa). Ô tô thì dao động 1,2–2,6 m vì bị che và bị nhìn xiên.
- **Tiêu cự quyết định tỉ lệ theo chiều dọc đường.** Chiều ngang và chiều cao của xe không phụ thuộc tiêu
  cự (đã kiểm), nên không thay được bước 2. Góc nhìn cố định chỉ đúng cho từng video: IMG_9472 có zoom nên
  tiêu cự lớn hơn. M3 tự đo tiêu cự (1514 và 1668 px; giá trị cho sai số 0 là khoảng 1350 và 1600 px), nên
  là phương pháp duy nhất tốt trên cả hai video.
- M3 cho kết quả hơi cao (+5–9 %) vì tiêu cự đo được hơi lớn. Mới có 2 video nên chưa hiệu chỉnh hệ số này,
  để tránh khớp quá mức (overfit).

### 8.3 Các bảo vệ khi chạy trên video lạ

- Chỉ dùng **phần quỹ đạo nằm trong ROI làn tới** và **quỹ đạo thẳng** (RMS ≤ 4 px), vì ở ngã tư nhiều xe rẽ.
- Điểm tụ đường phải nằm **phía trên** mọi điểm xe chạm đường.
- Bỏ các đoạn thẳng của vạch làn khi tìm điểm tụ thẳng đứng.
- Nếu tiêu cự đo được nằm ngoài khoảng 0,5–1,6 × chiều rộng ảnh (góc nhìn khoảng 35–90°) thì dùng góc mặc
  định 60°.

### 8.4 Áp dụng cho 5 video AI (demo web)

`python -m vision.render_demo data/calibration/demo_videos.json` tạo `data/videos/precomputed/ai_*_yolo.mp4`
và `.json` (thông số hiệu chuẩn, thống kê mỗi giây).

| Video | f (px) | Camera cao | Xe có vận tốc | Trung vị | Xe ưu tiên |
|---|---:|---:|---:|---:|---|
| ai_ambulance_a | 1583 | 3,9 m | 40 | 12,5 km/h | #56 |
| ai_ambulance_b | 2018 | 3,4 m | 31 | 14,3 km/h | #22 |
| ai_light_traffic | 873 | 4,9 m | 9 | 41,1 km/h | – |
| ai_stalled_sedan | 1043 | 3,2 m | 30 | 20,9 km/h | – |
| ai_traffic | 1052 | 4,2 m | 31 | 38,0 km/h | – |

Riêng `ai_ambulance_a`, điểm tụ đường được **khai báo tay** (giao điểm 2 cạnh bên ROI). Lý do: video AI có
phối cảnh không nhất quán (mép đường hội tụ ở (817, 4), vạch làn ở (464, 4)), và quỹ đạo xe không cho điểm
tụ hợp lý. Video quay thật không gặp vấn đề này. Với video AI, km/h chỉ mang tính minh hoạ.

Xe ưu tiên: một track được tính là xe ưu tiên khi có ít nhất 5 hộp `emergency` với độ tin cậy ≥ 0,7 (ngưỡng
của model v6). 3 video không có xe cứu thương không bị báo nhầm.

## 9. Thời gian thoát làn (cho LLM ra quyết định)

Code: `vision/clearance.py`. Có trong observation của camera
(`movements[m].clearance_time_s`, `discharge_per_min`, `clearance_basis`) và trong snapshot gửi LLM
(`la_light/service/camera_provider.py`). Prompt cũng giải thích ý nghĩa: ưu tiên pha xanh cho hướng
cần nhiều thời gian xả hàng chờ hơn.

**Định nghĩa:** thời gian để toàn bộ số xe đang nằm trong ROI làn tới đi qua vạch dừng. Vạch dừng là cạnh
gần camera nhất của ROI.

| Trường hợp | Công thức | `clearance_basis` |
|---|---|---|
| Đã đo được tốc độ xả (≥ 2 xe đi qua vạch trong ≥ 3 s gần nhất, cửa sổ 30 s) | `T = N_trong_ROI / r`, với `r` = số xe qua vạch / thời gian | `discharge_rate` |
| Chưa có xe nào qua vạch nhưng làn đang chạy (v ≥ 1 m/s) | `T = d_xa_nhất / v_làn`, với `d` đo bằng mét trên mặt đường | `distance_speed` |
| Làn đứng yên (v < 1 m/s, ví dụ đèn đỏ) | không có số | `stopped` |
| Chưa biết vận tốc (giây đầu tiên) | không có số | `unknown` |
| ROI trống | `T = 0` | `empty` |

Tốc độ xả `r` là số **đo thật** nên đã gồm cả thời gian khởi động của hàng chờ và khoảng cách giữa các xe.
Một xe chỉ được tính là "đã thoát" khi đi từ trong ROI ra ngoài qua vạch dừng; xe đi ngược chiều vào ROI
không được tính.

Kết quả trên 7 video demo (giá trị trung vị theo từng giây):

| Video | Vận tốc trung vị | Thời gian thoát làn (min / trung vị / max) |
|---|---:|---|
| IMG_9468 (thật) | 36,5 km/h | 1,0 / 2,8 / 4,4 s |
| IMG_9472 (thật) | 29,3 km/h | 1,7 / 3,3 / 5,3 s |
| ai_ambulance_a | 12,5 km/h | 4,3 / 6,0 / 16,4 s |
| ai_ambulance_b | 14,3 km/h | 4,4 / 6,9 / 10,7 s |
| ai_light_traffic | 41,1 km/h | 1,1 / 6,0 / 10,0 s |
| ai_stalled_sedan | 20,9 km/h | 9,0 / **14,0** / 28,5 s (làn có xe chết máy nên thoát chậm nhất) |
| ai_traffic | 38,0 km/h | 1,7 / 2,8 / 7,2 s |

Test: `vision/tests/test_clearance.py` (8 ca, gồm cả pipeline) và
`la_light/service/tests/test_camera_provider_clearance.py` (snapshot LLM).
