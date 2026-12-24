# SmartLight Control Center — Tổng quan hiện trạng dự án (Nguồn chuẩn viết báo cáo)

**Cập nhật lần cuối:** 22/12/2026 (nhánh `linh/dev`, commit `da12641`)

> **Mục đích file này:** Gom toàn bộ kiến trúc, tính năng, API, phân quyền, bảo mật, AI/Vision và số liệu thực nghiệm **đúng 100% theo code hiện tại**. Khi viết báo cáo đồ án hoặc làm slide bảo vệ, chỉ bám vào tài liệu này để tránh nhầm với các ý tưởng cũ đã bỏ hoặc chưa triển khai.

---

## 1. Nguồn gốc mã nguồn & phạm vi dự án
- Xây dựng trên lõi nghiên cứu mã nguồn mở **LA-Light** (`Traffic-Alpha/LLM-Assisted-Light`, giấy phép **Apache 2.0**).
- Các file gốc được giữ nguyên không sửa hành vi: `README.md`, `research/run_*.py`, `research/analyze_tsc_results.py`, `la_light/env/`, `la_light/llm/`, `scenarios/`.
- Phần nhóm phát triển mới: `la_light/service/`, `vision/`, `backend/`, `frontend/`, `contracts/`, `docs/`, CI/Docker.

---

## 2. Kiến trúc thực tế (4 tầng)

| Tầng | Thư mục | Công nghệ thật đang dùng | Chức năng chính |
|---|---|---|---|
| **1. Giao diện web** | `frontend/` | React 18, Vite 5, TypeScript, TailwindCSS, Lucide Icons, Leaflet (OSM), Recharts, TanStack Query | Theme sáng/tối (*Control Room*), điều khiển trực tiếp, bản đồ Đà Nẵng, quản lý camera & ROI, đánh giá & so sánh, cấu hình LLM, quản lý user, nhật ký audit |
| **2. Backend API** | `backend/app/` | FastAPI, Pydantic v2, SQLAlchemy 2, **SQLite (WAL)**, JWT HS256, bcrypt, Fernet | REST `/api/*`, WebSocket `/ws/runs/{run_id}`, MJPEG `/api/cameras/{id}/stream`, upload video, bảo mật & audit log |
| **3. Lớp điều khiển & an toàn** | `la_light/service/` | Python 3.12, `SafetyGuard`, `CameraAwareToolsAdapter`, `SimulationSession` / `MockSession` | Hợp nhất dữ liệu Camera-first (`fused`), điều phối 4 bộ điều khiển, khóa an toàn tín hiệu, fallback nhanh khi LLM lỗi/timeout |
| **4. Camera AI & Mô phỏng** | `vision/`, `la_light/env/` | OpenCV, Shapely, Ultralytics **YOLO12m** / YOLO11s, ByteTrack, SIFT, **SUMO + TransSimHub v2.3 (`cdb87ce`)** | Đếm xe theo ROI, đếm qua vạch (`flow_per_min`), chống rung camera, phát hiện đèn nháy khẩn cấp (module riêng), mô phỏng SUMO |

---

## 3. Phân quyền người dùng (4 vai trò — RBAC)
> **Lưu ý:** Đã thay khái niệm cũ `MANAGER` bằng **`supervisor`** (4 vai trò chuẩn).

| Vai trò | Tên hiển thị | Quyền thực tế trong code |
|---|---|---|
| **`admin`** | Quản trị | Toàn quyền: user, cấu hình LLM & test key, thêm/sửa/xóa camera & ROI, upload video, quản lý địa điểm bản đồ, audit log, chạy/dừng/ép pha |
| **`supervisor`** | Giám sát viên | Xem toàn bộ dashboard, bản đồ, camera, lịch sử, so sánh, **audit log**, danh sách LLM profile (chỉ đọc); **được tạm dừng / tiếp tục / dừng khẩn cấp lần chạy và hủy ép pha**; *không* tạo lần chạy mới, *không* tự ép pha mới, *không* sửa user/camera/LLM |
| **`operator`** | Điều hành viên | Tạo/chạy/tạm dừng/dừng lần chạy, ép pha/hủy ép pha, tạo kịch bản sự kiện, bật/tắt preview camera, xem danh sách LLM profile (chỉ đọc) |
| **`viewer`** | Người xem | Chỉ xem: live dashboard, bản đồ, camera/snapshot/stream, lịch sử chạy, so sánh, xuất CSV/JSON |

---

## 4. Điều khiển giao thông & Lõi an toàn (`la_light/service/`)

### 4.1 Cấu trúc pha đèn (`4way` & `3way`)
- **`4way` (ngã tư — 4 pha):**
  - **Pha 0:** `E0--s`, `E0--r`, `-E1--s`, `-E1--r` (trục thứ nhất đi thẳng & rẽ phải)
  - **Pha 1:** `E0--l`, `-E1--l` (trục thứ nhất rẽ trái)
  - **Pha 2:** `E2--s`, `E2--r`, `-E3--s`, `-E3--r` (trục vuông góc đi thẳng & rẽ phải)
  - **Pha 3:** `E2--l`, `-E3--l` (trục vuông góc rẽ trái)
- **`3way` (ngã ba — 3 pha):** Pha 0 (`-E1--r`, `-E1--s`), Pha 1 (`E0--l`, `E0--s`), Pha 2 (`E2--l`, `E2--r`).

### 4.2 Bộ điều khiển thật đang có
- **`llm`** *(LA-Light)*: trực tiếp chọn pha đèn tiếp theo mỗi bước (~5s mô phỏng) kèm giải thích bằng ngôn ngữ tự nhiên. Hỗ trợ mọi API tương thích OpenAI.
- **`maxpressure`**: chọn pha có tổng độ chiếm dụng lớn nhất (từ cảm biến hoặc dữ liệu đã hợp nhất).
- **`fixtime`**: đèn chu kỳ cố định (mặc định 20s xanh/pha).
- **`manual`**: giữ pha hiện tại, đổi pha qua thao tác ép pha (`override`).
> **Lưu ý khi viết báo cáo:** Hệ thống hiện dùng **Max-Pressure + FixTime + LLM** (*không* dùng Webster).

### 4.3 Cơ chế an toàn & chống treo
- **Fallback nhanh khi LLM lỗi/timeout** (`la_light/service/config.py`, `controllers.py`):
  - `timeout_seconds = 10.0`, `max_retries = 0`.
  - Lỗi API/timeout/429 ở lượt đầu → **chuyển thẳng sang Max-Pressure** (`source = "traditional_fallback"`), không ngồi chờ retry.
- **Khối khóa an toàn tất định `SafetyGuard`** (`la_light/service/safety.py`):
  - Kiểm tra **ma trận xung đột (`find_phase_conflicts`)** — không bao giờ cho 2 hướng xung đột cùng xanh.
  - Kẹp cứng **`min_green_s = 5.0`**, **`max_green_s = 90.0`**, kèm metadata **`yellow_s >= 3.0`** & **`all_red_s >= 2.0`**.
  - Kích hoạt **`FAILSAFE`** (xoay vòng cố định an toàn) khi mất toàn bộ tín hiệu đầu vào quá **`failsafe_offline_s = 30.0`**.

### 4.4 Hợp nhất dữ liệu Camera + SUMO (`observation_source`)
- **`detector`**: chỉ dùng cảm biến vòng từ E2 mô phỏng trong SUMO.
- **`camera`**: chỉ dùng dữ liệu từ Camera YOLO.
- **`fused` (Camera-first hybrid):** với từng hướng (`movement_id`), nếu camera đang `ok` và có ROI phủ hướng đó → **ưu tiên dùng `occupancy_est` của camera** (nhãn **`CAM`** trên UI); hướng nào chưa có camera hoặc camera `offline` → **tự động bù từ cảm biến SUMO** (nhãn **`SUMO`** trên UI). Gợi ý `Max-Pressure` cũng được tính lại trên chính dữ liệu hợp nhất đó.

### 4.5 Số liệu đầu vào mà LLM thực sự nhận mỗi bước
1. **Camera (`snapshot.camera` + tool `get_camera_observation`):** `status`, `fps`, `captured_at`, `vehicle_count`, `occupancy_est` (%), `line_count`, `flow_per_min` (nếu có vạch đếm), và `classes` (5 lớp: `car`, `motorcycle`, `bus`, `truck`, `emergency`).
2. **SUMO:** `sim_time`, `current_phase_id`, `occupancy` (%), `detector_state` (`Work` / `Not Work`), `emergency_vehicles` (loại xe, hướng, khoảng cách mét, tốc độ, thời gian chờ, pha mở đường), `accidents`, `blocked_movements`.
3. **Gợi ý chuyên gia:** `occupancy_sources` (`camera` / `sumo`) và `expert_advice` (điểm Max-Pressure từng pha).
4. **Ngữ cảnh tĩnh (nạp 1 lần đầu episode):** cấu trúc nút giao, số làn, bảng pha, ràng buộc điều khiển.

---

## 5. Computer Vision (`vision/`) & Model thật trong repo
- **Model mặc định:** `models/yolo12m_street_v5.pt` (**YOLO12m**, 5 lớp `car, motorcycle, bus, truck, emergency`, imgsz `960`). Theo handoff A2 trên video test `IMG_9472`: **F1 `0.813`, mAP50 `0.866`** *(điểm yếu nhất: lớp `truck` F1 ~`0.66`)*.
- **Model dự phòng:** `models/traffic_best.pt` (**YOLO11s**, 4 lớp `car, motorcycle, bus, truck`, imgsz `640`, mAP50 `0.764`).
- **Pipeline hiện có:**
  - `counter.py`: đếm xe theo đa giác ROI + `occupancy_est = diện tích(⋃ hộp xe ∩ ROI) / diện tích(ROI) × 100`.
  - `line_counter.py`: đếm xe qua vạch 2 điểm bằng **ByteTrack** + bầu chọn nhãn theo track → `line_count`, `flow_per_min`.
  - `stabilizer.py`: chống rung camera bằng **SIFT + homography** (~25 ms/khung).
  - `emergency_lights.py`: `EmergencyLightDetector` (phân tích dao động HSV đỏ/xanh theo thời gian để phân biệt xe cứu thương bật đèn nháy vs tắt đèn — *đã có module + unit test, **chưa** gắn vào `CameraPipeline`*).
- **Kết quả kiểm tra thực tế trên video đã tải:**
  - `IMG_9468.MOV` (cầu vượt trước AEON Mall Đà Nẵng, 1080p): bắt **50 xe** (`car: 17`, `motorcycle: 32`, `bus: 1`).
  - `IMG_9472.MOV` (cầu vượt Điện Biên Phủ Đà Nẵng, 1080p): bắt **36 xe** (`car: 11`, `motorcycle: 23`, `bus: 1`, `truck: 1` — tách chuẩn cả xe máy và xe tải SPX), `~0.91 s/frame` trên CPU.
  - Video ngã tư góc thẳng 90° từ drone (`aerial_chapultepec_4way.webm`): `yolo12m_street_v5.pt` bị lệch domain (`0 xe`), `traffic_best.pt` bắt `5 xe`.

---

## 6. Bảo mật & Vận hành Production (`backend/`)
- **Xác thực:** JWT `HS256` + mật khẩu **bcrypt** + kiểm tra `user.is_active` và **`user.token_version`** ở mỗi request.
- **Thu hồi token (`POST /api/auth/logout-all`):** tăng `token_version` khi đổi mật khẩu, khóa tài khoản hoặc bấm đăng xuất tất cả thiết bị → JWT cũ trả `401 TOKEN_REVOKED`.
- **Chống brute-force (`login_guard.py`):** khóa tạm 5 phút (`429 TOO_MANY_ATTEMPTS`) sau 5 lần đăng nhập sai theo `(ip, username)`.
- **Short-lived ticket (`tickets.py` + `POST /api/auth/ticket`):** hỗ trợ `?ticket=` cho WebSocket và MJPEG stream để không lộ JWT dài hạn trên URL (vẫn giữ `?token=` tương thích ngược).
- **Mã hóa bí mật:** API key của LLM mã hóa **Fernet** (`SecretBox`) trong DB, không bao giờ trả key gốc (chỉ trả `api_key_hint`).
- **Che mật khẩu camera RTSP** với tài khoản không phải `admin`.
- **Audit Logs (`AuditLog` + `GET /api/audit-logs` + trang `/audit`):** ghi `auth.login`, `auth.login_failed`, `auth.logout_all`, `user.create`, `user.update`, `user.disable` (chỉ `admin` & `supervisor` xem được).
- **HTTP Security Headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`.
- **Upload video (`POST /api/cameras/videos`):** chỉ `admin`, kiểm tra định dạng video.
- **Chặn path traversal:** `resolve_event_config()` khóa file YAML trong `scenarios/<scenario>/events/`, SPA fallback khóa trong `frontend/dist/`.

---

## 7. Bản đồ Đà Nẵng & UI vận hành
- Tâm bản đồ mặc định đã đổi từ Hà Nội sang **Đà Nẵng (`16.06117, 108.2208`)**.
- Script seed idempotent **`backend/scripts/seed_danang_locations.py`** chứa **10 nút giao thật** lấy tọa độ từ **OpenStreetMap Nominatim API**:
  1. Cầu Rồng (Bạch Đằng – Nguyễn Văn Linh)
  2. Nguyễn Văn Linh – Hoàng Diệu
  3. Nguyễn Văn Linh – Phan Châu Trinh
  4. Điện Biên Phủ – Nguyễn Tri Phương
  5. Lê Duẩn – Ngô Gia Tự
  6. Cầu Sông Hàn (Trần Phú – Lê Duẩn)
  7. 2 Tháng 9 – Phan Đăng Lưu
  8. Ngô Quyền – Võ Văn Kiệt
  9. Ngô Quyền – Phạm Văn Đồng
  10. Tôn Đức Thắng – Hoàng Thị Loan
- Đã gỡ toàn bộ lựa chọn & nhãn **mock** khỏi giao diện vận hành (chỉ giữ `MockSession`/`MockDetector` ở tầng test & CI).
- Thanh điều hướng nhóm gọn: **Giám sát** (`Điều khiển trực tiếp`, `Bản đồ Đà Nẵng`), **Camera** (`Camera & ROI`), **Đánh giá** (`Lần chạy`, `So sánh`, `Kịch bản`), **Quản trị** (`Cấu hình LLM`, `Người dùng`, `Nhật ký hệ thống`).

---

## 8. Kết quả thực nghiệm thật (SUMO `SIM_MODE=real`, ngày 21/12/2026)
- **Kịch bản:** `4way / special_vehicles_accident.yaml` (`num_seconds = 320`, **233 xe**, **2 xe cứu thương**, **2 tai nạn chặn làn**).
- **LLM đo được:** `cx/gpt-6.1-sol(high)` qua `https://llm.tanlinh.dev/v1` (mọi số liệu lấy từ `tripinfo.xml`):

| Chỉ số | `FixTime`<br>(`run_eece15dd55c8`) | `Max-Pressure`<br>(`run_7bf267780ea2`) | **`LLM`**<br>(`run_d798b68a0577`) | **LLM so với FixTime** |
|---|---:|---:|---:|---|
| Xe cứu thương: thời gian chờ | `32.0 s` | `22.0 s` | **`0.0 s`** | **↓ 100%** |
| Xe cứu thương: thời gian đi | `55.0 s` | `50.0 s` | **`26.0 s`** | **↓ 52.7%** |
| Xe thường: thời gian chờ TB | `33.6 s` | `11.9 s` | **`17.0 s`** | **↓ 49.3%** |
| Xe thường: thời gian đi TB | `63.6 s` | `40.5 s` | **`46.6 s`** | **↓ 26.6%** |
| Tỷ lệ hoàn thành chuyến | `76.0%` | `82.8%` | **`78.1%`** | **↑ +2.1 điểm %** |
| Fallback / lỗi LLM | – | – | **`0 / 45` bước** | 100% hợp lệ |
| LLM trùng Max-Pressure | – | – | **`88.9%`** | Chủ động bẻ pha khi có xe cứu thương |

- **Đánh đổi cần nêu trung thực:** so với `Max-Pressure` thuần, xe thường chậm hơn ~`6.1 s` do LLM ưu tiên nhường Pha 1 cho 2 xe cứu thương.
- **Thử nghiệm Groq (`openai/gpt-oss-120b`):** gọi lẻ rất nhanh (`~369–545 ms`), nhưng khi chạy ReAct liên tục 45 bước gặp rate limit (`17–61 s/bước`) → hiện đã bật timeout 10s + `max_retries=0` để fallback nhanh về Max-Pressure.

---

## 9. Trạng thái kiểm thử & CI (đã verify ngày 22/12/2026)
- **`ruff check` & `ruff format --check`:** pass (73 file).
- **`export_openapi --check`:** `contracts/openapi.json` khớp code (`frontend/src/api/schema.d.ts` đã đồng bộ).
- **`pytest` (mock mode):** **167/167 pass** (gồm `test_safety.py`, `test_security_hardening.py`, `test_permissions.py`, `test_supervisor_role.py`, `test_fused_camera_first.py`, `test_emergency_lights.py`).
- **Frontend:** `tsc --noEmit` 0 lỗi, Vitest **17/17 pass**, `vite build` thành công.
- **Ghim phiên bản mô phỏng:** `requirements-sim.txt` đã ghim **`TransSimHub` về commit `cdb87ce` (`v2.3`)** để tương thích `tshub.tshub_env` (yêu cầu **Python ≥ 3.12**).

---

## 10. Những thứ **CHƯA** có (không ghi nhầm là "đã hoàn thành" trong báo cáo!)
- Chưa có: **PostgreSQL / Redis / Nginx** (hiện chạy SQLite WAL + FastAPI).
- Chưa có: **Webster controller**, **LLM Supervisor 3 tầng** (chỉ chỉnh trọng số 30–60s), **dự báo lưu lượng LSTM/Prophet**.
- Chưa có: **làm mờ biển số**, **cảnh báo Telegram/Email**, **tích hợp tủ đèn thật (NTCIP)**.
- Chưa gắn: **`EmergencyLightDetector`** vào `CameraPipeline`, chưa có **`StallDetector`** (phát hiện xe đứng yên nghi tai nạn), chưa có **`edge_agent.py`**.
- **Chưa validate `EmergencyLightDetector`** trên video xe cứu thương **góc camera giao thông thật** (mới test trên clip tổng hợp & clip góc ngang Wikimedia).
- **Đồng bộ Git:** các nâng cấp mới nhất (`SafetyGuard`, `login_guard`, `tickets`, `token_version`, `audit_logs`, `AuditLogsPage`) đang nằm trên **`origin/linh/dev`** (`da12641`); **`origin/main`** đang có 3 commit mới của Bình (`4517c92`, `f781630`, `f03f2c6`) chờ merge chung.
