# Báo cáo Kiểm thử Phần mềm — SmartLight Control Center

**Ngày thực hiện:** 22/12/2026  
**Nhánh / commit:** `linh/dev` (`81c1673`)  
**Môi trường:** Linux, Python `3.12.13`, Node.js `22.22.0`, Vitest `2.1.9`, pytest `9.2.0`

---

## 1. Tổng quan kết quả kiểm thử

| Cổng kiểm thử | Lệnh chạy | Kết quả | Thời gian |
|---|---|---|---|
| **Backend + Service + Vision (`pytest`)** | `pytest -m "not sumo and not llm and not model" --cov=...` | **169 passed, 0 failed, 7 deselected** | 81.85 s |
| **Độ phủ mã nguồn Python (`pytest-cov`)** | Tổng hợp `backend/app`, `la_light/service`, `vision` | **92%** (`3960 / 4326` dòng) | – |
| **Frontend Lint & TypeCheck** | `eslint . && tsc -b --noEmit` | **PASS (0 lỗi)** | ~20 s |
| **Frontend Unit/Integration (`vitest`)** | `npx vitest run` | **17 passed, 0 failed** (2 file test) | 2.40 s |
| **Frontend Production Build** | `tsc -b && vite build` | **PASS (`dist/` 880 kB / gzip 257 kB)** | 8.16 s |
| **Python Lint & Format (`ruff`)** | `ruff check` + `ruff format --check` | **PASS (74 file sạch)** | ~1 s |
| **OpenAPI Contract Check** | `python -m backend.scripts.export_openapi --check` | **PASS (`up to date`)** | ~1 s |

> *Ghi chú:* 7 test bị bỏ qua bằng marker (`sumo`, `llm`, `model`) là các test yêu cầu cửa sổ SUMO-GUI, API key LLM sống, hoặc chạy trọng số PyTorch trực tiếp trên video thật. Các thực nghiệm **SUMO thật + LLM thật** đã được chạy riêng ngày 21/12/2026 (xem [TONG_QUAN_HIEN_TAI.md](TONG_QUAN_HIEN_TAI.md) mục 8).

---

## 2. Độ phủ mã nguồn chi tiết (`pytest-cov`)

### 2.1 Backend (`backend/app/`)
| Module | Stmts | Miss | Coverage |
|---|---:|---:|---:|
| `models.py` | 120 | 0 | **100%** |
| `schemas.py` | 291 | 0 | **100%** |
| `api/llm_profiles.py` | 53 | 0 | **100%** |
| `api/locations.py` | 68 | 0 | **100%** |
| `api/auth.py` | 50 | 1 | **98%** |
| `db.py` | 23 | 1 | **96%** |
| `deps.py` | 70 | 3 | **96%** |
| `services/camera_service.py` | 54 | 2 | **96%** |
| `services/report_service.py` | 28 | 1 | **96%** |
| `api/runs.py` | 97 | 5 | **95%** |
| `api/users.py` | 65 | 4 | **94%** |
| `api/ws.py` | 46 | 3 | **93%** |
| `errors.py` | 24 | 2 | **92%** |
| `services/run_manager.py` | 279 | 23 | **92%** |
| `api/scenarios.py` | 70 | 6 | **91%** |
| `login_guard.py` | 47 | 4 | **91%** |
| `api/audit.py` | 19 | 2 | **89%** |
| `audit.py` | 18 | 2 | **89%** |
| `security.py` | 37 | 4 | **89%** |
| `tickets.py` | 36 | 4 | **89%** |
| `api/cameras.py` | 195 | 38 | **81%** |
| `main.py` | 92 | 23 | **75%** |
| `config.py` | 42 | 12 | **71%** |

### 2.2 Lớp điều khiển & an toàn (`la_light/service/`)
| Module | Stmts | Miss | Coverage |
|---|---:|---:|---:|
| `mock_session.py` | 145 | 1 | **99%** |
| `messages.py` | 57 | 2 | **96%** |
| `safety.py` | 110 | 6 | **95%** |
| `config.py` | 64 | 5 | **92%** |
| `controllers.py` | 135 | 13 | **90%** |
| `session.py` | 216 | 30 | **86%** |
| `camera_provider.py` | 60 | 12 | **80%** |

### 2.3 Thị giác máy tính (`vision/`)
| Module | Stmts | Miss | Coverage |
|---|---:|---:|---:|
| `counter.py` | 39 | 0 | **100%** |
| `line_counter.py` | 121 | 1 | **99%** |
| `types.py` | 44 | 1 | **98%** |
| `custom_detector.py` | 69 | 3 | **96%** |
| `detector.py` | 45 | 2 | **96%** |
| `emergency_lights.py` | 95 | 4 | **96%** |
| `pipeline.py` | 175 | 9 | **95%** |
| `stabilizer.py` | 70 | 9 | **87%** |
| `sources.py` | 180 | 38 | **79%** |

---

## 3. Ma trận truy vết yêu cầu → bộ kiểm thử

| Nhóm kiểm thử | Loại | File test | Phạm vi xác minh |
|---|---|---|---|
| **Xác thực & Quản lý user** | Integration | `backend/tests/test_auth_users.py` | Đăng nhập, JWT, tạo/sửa/khóa user, chống tự hạ quyền admin |
| **Phân quyền toàn bộ REST route** | Security / Integration | `backend/tests/test_permissions.py` | Kiểm tra `401/403` trên **mọi `/api/*` route** cho cả 4 vai trò (`admin`, `supervisor`, `operator`, `viewer`), kiểm tra role lấy từ DB (không tin token giả mạo) |
| **Quyền riêng vai trò `supervisor`** | Integration | `backend/tests/test_supervisor_role.py` | Giám sát viên được xem LLM profiles, tạm dừng/tiếp tục/dừng/hủy override; bị chặn `403` khi tạo run/override/quản lý user; seed 10 nút Đà Nẵng idempotent |
| **Bảo mật nâng cao (Production Hardening)** | Unit + Integration | `backend/tests/test_security_hardening.py` | `LoginGuard` (khóa sau 5 lần sai → `429 TOO_MANY_ATTEMPTS`), `TicketStore` (hết hạn & single-use), security headers (`nosniff`, `DENY`, `strict-origin-when-cross-origin`), `AuditLog`, thu hồi JWT bằng `logout-all` (`401 TOKEN_REVOKED`) |
| **Upload video & che mật khẩu RTSP** | Integration | `backend/tests/test_camera_uploads.py` | Upload video qua `POST /api/cameras/videos`, kiểm tra định dạng, phân quyền admin |
| **Quản lý tài nguyên & camera** | Integration | `backend/tests/test_resources.py` | CRUD LLM profile (mã hóa Fernet, ẩn `api_key`), camera & ROI, chạy mô phỏng kèm quan sát camera (`test_run_with_camera_observation`) |
| **Bản đồ địa điểm Đà Nẵng** | Integration | `backend/tests/test_locations.py` | CRUD `/api/locations`, ràng buộc camera cùng `scenario`, hiển thị `active_run_id` |
| **Vòng đời lần chạy & WebSocket** | Integration | `backend/tests/test_runs.py`, `test_run_lifecycle.py`, `test_ws.py` | Tạo/dừng/tạm dừng/ép pha, phát lại steps, xuất CSV/JSON, so sánh runs, kiểm tra JSON Schema của WebSocket |
| **Khóa an toàn tín hiệu (`SafetyGuard`)** | Unit | `la_light/service/tests/test_safety.py` | Không có xung đột pha trên cả `3way`/`4way`, phát hiện xung đột, kẹp `min_green`/`max_green`, metadata vàng/đỏ toàn phần, kích hoạt & phục hồi `FAILSAFE` |
| **Hợp nhất `Camera-first fused`** | Unit | `la_light/service/tests/test_fused_camera_first.py` | Ưu tiên số liệu camera khi `ok`, tự bù cảm biến SUMO khi thiếu ROI hoặc camera `offline` |
| **Vòng lặp điều khiển & LLM fallback** | Unit + Integration | `la_light/service/tests/test_session.py` | Tool calling, parse JSON, retry 1 lần khi sai định dạng, fallback ngay sang Max-Pressure khi API lỗi |
| **Vision ROI, ByteTrack, tốc độ & chống rung** | Unit | `vision/tests/test_vision.py`, `test_custom_detector.py`, `test_line_counting.py`, `test_line_speed.py` | `occupancy_est`, `line_count`, `flow_per_min`, `avg_speed_px_s`, `avg_speed_kmh`, `clearance_rate_per_min`, bầu chọn nhãn theo track, bỏ qua frame trễ |
| **Phát hiện đèn nháy khẩn cấp** | Unit + Integration | `vision/tests/test_emergency_lights.py` | Phân biệt dao động đèn đỏ/xanh vs nắng trôi/dải đỏ tĩnh/lóe sáng đơn lẻ; tích hợp vào `CameraPipeline` xuất `emergency_flashing_count` |
| **Giao diện Frontend** | Unit + Component | `frontend/src/test/frontend.test.tsx`, `map.test.tsx` | State reducer WebSocket, hiển thị bản đồ, popup địa điểm, nút tạo lần chạy |

---

## 4. Nhật ký lỗi phát hiện & đã khắc phục trong quá trình kiểm thử

| Mã | Lỗi phát hiện | Nguyên nhân gốc | Cách khắc phục | Commit |
|---|---|---|---|---|
| **BUG-01** | `ModuleNotFoundError: No module named 'tshub.tshub_env'` khi chạy SUMO thật | `requirements-sim.txt` không ghim phiên bản → kéo `TransSimHub 3.0.0` (đổi cấu trúc module) | Ghim `tshub @ git+https://github.com/Traffic-Alpha/TransSimHub.git@cdb87ce` (`v2.3`) | `1bb1529` |
| **BUG-02** | Groq bị treo tới `61s/bước` khi gặp rate limit 429 | `timeout_seconds=60.0` quá dài và SDK mặc định `max_retries=2` (exponential backoff) | Giảm `timeout_seconds=10.0`, đặt `max_retries=0`, fallback thẳng sang Max-Pressure khi lỗi API | `5288e8c` |
| **BUG-03** | `test_run_with_camera_observation` fail ngẫu nhiên (flaky) | Mock run 80s kết thúc trước khi luồng camera kịp encode khung hình đầu tiên | Chờ camera chuyển khác `offline` trước khi `POST /api/runs` | `3b8096a` |
| **BUG-04** | `EmergencyLightDetector` báo nhầm (`FP=1`) trên ca lóe sáng đơn lẻ | `min_transitions=2` chấp nhận 1 lần lên–xuống duy nhất | Tăng `min_transitions=3` (yêu cầu lặp lại ≥ 1.5 chu kỳ nháy) | `db7dd0e` |
| **BUG-05** | `SafetyGuard` giữ cứng pha 0 ngay ở bước đầu tiên (`t=0`) | Chưa phân biệt quyết định khởi tạo với các lần đổi pha sau | Bỏ qua `min_green` ở lần quyết định đầu tiên (`first_decision`) | `709c030` |
| **BUG-06** | `POST /api/auth/logout-all` làm fail hàng loạt test sau trong `test_permissions.py` | Vòng lặp test gọi theo thứ tự alphabet → thu hồi token của fixture giữa chừng | Bỏ qua `/api/auth/logout-all` trong vòng lặp quét route (đã test riêng ở `test_security_hardening.py`) | `da12641` |
| **BUG-07** | Đổi `role` trả `401` thay vì `403` trong `test_role_comes_from_the_database_not_the_token` | Tăng `token_version` cả khi đổi `role` (trong khi RBAC đã đọc role trực tiếp từ DB) | Chỉ tăng `token_version` khi đặt lại mật khẩu, khóa tài khoản, hoặc gọi `logout-all` | `da12641` |
| **BUG-08** | Trang `Camera & ROI` không phát video ở chế độ `CAMERA_STREAM_MODE=static` | `CamerasPage.tsx` chưa truyền prop `staticMode` vào `<CameraStream />` | Đọc `camera_stream_mode` từ `/api/health` và truyền `staticMode={staticMode}` | `4fc5f59` |
| **BUG-09** | `contracts/openapi.json` lệch 1 dòng trên CI Python 3.12 | FastAPI 0.168 thêm `"format": "binary"` cho trường upload file | Regen đồng bộ `contracts/openapi.json` và `frontend/src/api/schema.d.ts` | `8eebebf` |
