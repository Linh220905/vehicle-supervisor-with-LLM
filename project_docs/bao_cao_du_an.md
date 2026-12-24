# BÁO CÁO ĐỒ ÁN MÔN CÔNG NGHỆ PHẦN MỀM

# SmartLight Control Center: Phần mềm điều khiển đèn giao thông tích hợp camera và LLM

| | |
|---|---|
| **Repo** | GitHub `binhhu1602/vehicle-supervisor-with-LLM-`, nhánh `main` |
| **Thư mục** | `P:\CNMPP\LLM-Assisted-Light` |
| **Nền tảng mã nguồn** | LA-Light (Traffic-Alpha/LLM-Assisted-Light), giấy phép Apache 2.0 |
| **Ngày lập báo cáo** | 17/12/2026 |
| **Tài liệu gốc dùng để lập báo cáo** | `README_DOAN.md`, `AGENTS.md`, `project_docs/SRS.md`, `project_docs/architecture.md`, `project_docs/test_plan.md`, `project_docs/user_manual.md`, `project_docs/handoff/A0–A5.md`, mã nguồn trong `backend/`, `frontend/`, `vision/`, `la_light/service/` |

> **Cách đọc báo cáo.** Mọi con số trong báo cáo được đếm trực tiếp từ mã nguồn hoặc lấy từ tài liệu kiểm thử của nhóm. Chỗ nào chưa kiểm chứng được thì ghi rõ là *chưa kiểm chứng*. Báo cáo cũng tách rõ phần chạy **thật** (SUMO, LLM thật, model thật) và phần **giả lập** (chế độ mock).

---

## Mục lục

1. [Giới thiệu](#1-giới-thiệu)
2. [Yêu cầu](#2-yêu-cầu)
3. [Kiến trúc](#3-kiến-trúc)
4. [Thiết kế chi tiết](#4-thiết-kế-chi-tiết)
5. [Phân quyền và bảo mật](#5-phân-quyền-và-bảo-mật)
6. [Triển khai](#6-triển-khai)
7. [Kiểm thử](#7-kiểm-thử)
8. [Quản lý dự án](#8-quản-lý-dự-án)
9. [Kết quả, hạn chế và hướng phát triển](#9-kết-quả-hạn-chế-và-hướng-phát-triển)
10. [Phụ lục](#10-phụ-lục)

---

## 1. Giới thiệu

### 1.1 Bối cảnh

Đèn tín hiệu chạy chu kỳ cố định và các thuật toán cổ điển như Max-Pressure xử lý kém các tình huống bất thường: xe cứu thương cần ưu tiên, tai nạn chặn một làn, cảm biến vòng từ bị hỏng. Dự án nghiên cứu **LA-Light** (WANG Maonan và cộng sự) đề xuất dùng mô hình ngôn ngữ lớn (LLM) đóng vai "cảnh sát giao thông": LLM gọi các công cụ (tool) để quan sát nút giao, rồi chọn pha đèn và giải thích lý do. Tuy nhiên LA-Light chỉ là mã nghiên cứu chạy bằng dòng lệnh. Nó không có camera, giao diện, quản lý người dùng hay lưu trữ lịch sử.

### 1.2 Mục tiêu

Xây dựng **SmartLight Control Center**, một ứng dụng web cho trung tâm điều hành giao thông, có các chức năng sau (`README_DOAN.md` mục 1.2):

- **Giám sát trực tiếp** một nút giao: trạng thái đèn, mật độ từng hướng, xe ưu tiên, sự cố, hình camera có khung nhận diện xe.
- **Điều khiển bằng LLM** có giải thích cho từng quyết định. Khi LLM lỗi thì tự chuyển sang Max-Pressure. Người vận hành có thể **ép pha** khi cần.
- **Đếm xe bằng camera** và đưa kết quả cho LLM như một nguồn quan sát. Bộ nhận diện là plugin, đã gắn model YOLO do nhóm huấn luyện.
- **Chạy kịch bản** có tai nạn, xe ưu tiên, cảm biến hỏng, rồi **so sánh** LLM với Max-Pressure và đèn cố định.
- **Quản lý** người dùng (4 vai trò), camera và vùng ROI, cấu hình LLM, kịch bản sự kiện, địa điểm trên bản đồ, lịch sử chạy.

### 1.3 Phạm vi

| Trong phạm vi | Ngoài phạm vi |
|---|---|
| Một nút giao mỗi lần chạy (kịch bản `3way`, `4way` của LA-Light) | Điều phối nhiều nút giao |
| Ra quyết định trên mô phỏng SUMO (`SIM_MODE=real`) hoặc dữ liệu giả lập (`SIM_MODE=mock`) | Kết nối tủ điều khiển đèn thật ngoài đường |
| Camera: file video, luồng RTSP, ảnh chụp SUMO-GUI, camera giả lập | Lắp đặt camera ngoài thực địa |
| Mỗi thời điểm chỉ một lần chạy hoạt động | Nhiều phiên mô phỏng song song |
| Bộ nhận diện xe dạng plugin (`mock` hoặc model của nhóm) | Huấn luyện model bên trong phần mềm (model được huấn luyện ở project riêng `camera-perception`) |

Điểm cần nói rõ ngay từ đầu: **đèn mà hệ thống điều khiển là đèn trong mô phỏng SUMO** (hoặc trong mô phỏng giả lập). Camera có thể là video hay camera thật, nhưng hệ thống không điều khiển đèn ngoài đời (mục 9.2).

### 1.4 Nguồn gốc mã nguồn

Đồ án xây dựng trên LA-Light ([Traffic-Alpha/LLM-Assisted-Light](https://github.com/Traffic-Alpha/LLM-Assisted-Light)), giấy phép Apache 2.0 (xem `LICENSE`). Lịch sử git giữ nguyên commit của tác giả gốc.

| Phần | Nguồn |
|---|---|
| `la_light/` (trừ `la_light/service/`), `scenarios/`, `assets/`, `docs/`, `run_*.py`, `analyze_tsc_results.py`, `README.md` | Dự án gốc LA-Light, **giữ nguyên, không sửa** |
| `la_light/service/`, `vision/`, `backend/`, `frontend/`, `contracts/`, `project_docs/`, `Dockerfile`, `docker-compose.yml`, `.github/`, `README_DOAN*.md`, `AGENTS.md` | Nhóm đồ án phát triển |

Thống kê lịch sử git (`git log`): 75 commit. Trong đó 67 commit của tác giả gốc (`wmn7`: 44, `WANG Maonan`: 23) và 8 commit của nhóm (`cong binh`: 4, `Nguyen Cong Binh`: 4), từ 06/12/2026 đến 15/12/2026.

Quy mô phần nhóm viết (đếm bằng `wc -l` trên file đang có trong repo): `backend/app` khoảng 2 390 dòng Python, `vision/` khoảng 1 220 dòng, `la_light/service/` khoảng 1 250 dòng, `frontend/src` khoảng 3 190 dòng (không tính file sinh `schema.d.ts`), test Python khoảng 1 970 dòng.

---

## 2. Yêu cầu

Bản đầy đủ nằm ở `project_docs/SRS.md`. Mục này tóm tắt các ý chính.

### 2.1 Tác nhân và vai trò

| Tác nhân | Loại | Quyền chính |
|---|---|---|
| **Admin** (Quản trị) | Người dùng | Toàn quyền: người dùng, cấu hình LLM, camera và ROI, địa điểm, cộng thêm mọi quyền của Operator |
| **Operator** (Vận hành) | Người dùng | Quyền của Supervisor, cộng thêm: tạo lần chạy, ép pha, tạo file sự kiện, bật/tắt xem trước camera |
| **Supervisor** (Giám sát viên) | Người dùng | Quyền của Viewer, cộng thêm: tạm dừng, tiếp tục, dừng lần chạy, hủy ép pha, xem trang camera và cấu hình LLM (chỉ đọc). Không tạo lần chạy, không ép pha |
| **Viewer** (Người xem) | Người dùng | Chỉ xem: giám sát, bản đồ, lịch sử, so sánh, xuất báo cáo |
| Camera | Hệ thống ngoài | File video, camera IP (RTSP/HTTP), ảnh chụp SUMO-GUI |
| Dịch vụ LLM | Hệ thống ngoài | API tương thích OpenAI (OpenAI, DeepSeek, Gemini, Ollama...) |
| SUMO | Hệ thống ngoài | Trình mô phỏng giao thông, gọi qua TransSimHub và TraCI/libsumo; đóng vai tủ điều khiển đèn |

Vai trò `supervisor` được thêm ngày 17/12/2026 (`backend/app/deps.py: control_or_admin`, test `backend/tests/test_supervisor_role.py`).

### 2.2 Use case chính

| ID | Use case | Tác nhân chính |
|---|---|---|
| UC01 | Đăng nhập, đăng xuất | Tất cả |
| UC02 | Quản lý người dùng và phân quyền | Admin |
| UC03 | Quản lý cấu hình LLM, kiểm tra kết nối | Admin |
| UC04 | Quản lý camera, vẽ ROI, xem trước | Admin (xem trước: Operator) |
| UC05 | Quản lý kịch bản sự kiện | Operator |
| UC06 | Tạo và bắt đầu lần chạy | Operator |
| UC07 | Tạm dừng, tiếp tục, dừng lần chạy | Supervisor |
| UC08 | Giám sát trực tiếp | Viewer |
| UC09 | Can thiệp thủ công (ép pha trong N bước; hủy ép pha: Supervisor) | Operator |
| UC10 | Xem lịch sử, phát lại từng bước | Viewer |
| UC11 | So sánh lần chạy, xuất CSV/JSON | Viewer |
| UC12 | Quản lý địa điểm trên bản đồ | Admin |

Vai trò cao hơn kế thừa quyền của vai trò thấp hơn: Admin → Operator → Supervisor → Viewer. Sơ đồ use case: `project_docs/diagrams/use_case.puml`. Đặc tả chi tiết UC02, UC04, UC06, UC07, UC08, UC09 (luồng chính, luồng ngoại lệ, mã lỗi) nằm ở `project_docs/SRS.md` mục 3.

UC12 **Bản đồ giao thông** (task T47): quản lý địa điểm (`/api/locations`), trang Bản đồ dùng Leaflet + OpenStreetMap, tạo lần chạy từ một địa điểm.

```mermaid
flowchart LR
    V([Viewer]) --- UC01[UC01 Đăng nhập] & UC08[UC08 Giám sát trực tiếp] & UC10[UC10 Lịch sử, phát lại] & UC11[UC11 So sánh, xuất file]
    S([Supervisor]) --- UC07[UC07 Tạm dừng / tiếp tục / dừng] & UC09h[UC09 Hủy ép pha]
    O([Operator]) --- UC05[UC05 Kịch bản sự kiện] & UC06[UC06 Tạo lần chạy] & UC09[UC09 Ép pha] & UC04p[UC04 Xem trước camera]
    A([Admin]) --- UC02[UC02 Người dùng] & UC03[UC03 Cấu hình LLM] & UC04[UC04 Camera, ROI] & MAP[UC12 Địa điểm bản đồ]
    S -. kế thừa .-> V
    O -. kế thừa .-> S
    A -. kế thừa .-> O
```

### 2.3 Yêu cầu chức năng

| ID | Yêu cầu | UC | Kiểm thử |
|---|---|---|---|
| FR-01 | Xác thực JWT; 4 vai trò `admin`/`operator`/`supervisor`/`viewer`; tài khoản bị khóa không đăng nhập được | UC01–02 | `test_auth_users.py`, `test_supervisor_role.py`, `test_permissions.py`, `roles.test.tsx` |
| FR-02 | Lưu cấu hình LLM; API key mã hóa (Fernet), API chỉ trả về 4 ký tự cuối; có nút kiểm tra kết nối | UC03 | `test_llm_profile_*`, `test_api_key_encrypted_at_rest` |
| FR-03 | Camera với nguồn `video_file`/`rtsp`/`sumo_screenshot`/`mock`; ROI là đa giác chuẩn hóa 0..1 gắn `movement_id`; xem trước, ảnh chụp, luồng MJPEG; tải video lên máy chủ | UC04 | `test_camera_*`, `test_camera_uploads.py`, `vision/tests` |
| FR-04 | Tạo file sự kiện qua form; kiểm tra tên đường, cảm biến, mã trùng bằng đúng bộ phân tích của lõi | UC05 | `test_scenarios_and_event_configs` |
| FR-05 | Chọn bộ điều khiển `llm`/`maxpressure`/`fixtime`/`manual` | UC06 | `test_session.py` |
| FR-06 | Chọn nguồn quan sát `detector`/`camera`/`fused`. Với `fused`, hướng nào camera có số liệu thì dùng camera, hướng còn lại dùng cảm biến. LLM có thêm tool `get_camera_observation` | UC06 | `test_camera_mode_mp_and_llm_snapshot`, `test_run_with_camera_observation`, `test_fused_camera_first.py` |
| FR-07 | Đẩy trạng thái mỗi bước qua WebSocket ngay sau khi bước xong; message đúng JSON Schema | UC08 | `test_ws.py` |
| FR-08 | Hiển thị giải thích, tool đã gọi, độ trễ, so sánh với Max-Pressure | UC08 | `frontend.test.tsx`, e2e |
| FR-09 | Ép pha có ghi nhật ký người thực hiện và thời điểm; hủy ép pha | UC09 | `test_pause_resume_override_stop`, `test_override_applies_to_decisions` |
| FR-10 | LLM lỗi hoặc trả kết quả sai thì dùng Max-Pressure và phát cảnh báo `LLM_FALLBACK` | UC08 | `test_llm_api_error_falls_back_to_mp` |
| FR-11 | Lưu mọi bước (trạng thái + quyết định); phát lại theo thanh trượt | UC10 | `test_create_run_and_finish` |
| FR-12 | So sánh thời gian di chuyển và thời gian chờ, tách xe thường và xe ưu tiên; xuất CSV/JSON | UC11 | `test_compare_and_export` |
| FR-13 | Cảnh báo khi trạng thái chuyển: xe ưu tiên, tai nạn, hỏng cảm biến, mất camera | UC08 | `test_alerts_fire_once_per_transition`, `test_camera_offline_alert` |
| FR-14 | **Đếm xe bằng YOLO:** nhận diện 5 lớp xe trên mỗi khung hình. Xe được gán vào ROI theo điểm neo. Hệ thống ước lượng độ chiếm dụng theo từng hướng; tùy chọn đếm qua vạch bằng ByteTrack để ra lưu lượng xe/phút; ổn định ảnh khi camera rung | UC04, UC08 | `test_real_model_counts_vehicles_on_sample`, `test_counter_assigns_by_anchor_and_estimates_occupancy`, `test_counts_each_track_once_inside_the_lane`, `test_flow_per_minute`, `test_stabilizer_recovers_a_camera_shift` |
| FR-15 | **Max-Pressure:** chọn pha có tổng độ chiếm dụng lớn nhất trên tập hướng mà pha đó cho đi (`phase2movements` của lõi). Dùng làm bộ điều khiển, lời khuyên cho LLM và phương án dự phòng; tính được từ cảm biến hoặc từ camera | UC06, UC08 | `test_maxpressure_session_emits_valid_messages`, `test_session_maxpressure_real_sumo`, `test_camera_mode_mp_and_llm_snapshot` |
| FR-16 | **Ràng buộc an toàn khi chuyển pha:** mọi quyết định (LLM, MP, đèn cố định, ép pha) chỉ là chỉ số pha trong `0..phase_num-1`. Pha nằm ngoài khoảng này không bao giờ được gửi tới SUMO | UC06, UC09 | `test_llm_api_error_falls_back_to_mp`, `test_runs.py` (`INVALID_PHASE`) |
| FR-17 | Quản lý địa điểm nút giao trên bản đồ (Leaflet + OpenStreetMap); tạo lần chạy từ một địa điểm | UC12 | `test_locations.py`, `map.test.tsx` |

### 2.4 Yêu cầu phi chức năng

Mỗi yêu cầu có chỉ tiêu đo được, cách đo và kết quả đo gần nhất.

| ID | Loại | Yêu cầu (chỉ tiêu đo được) | Cách đo | Kết quả |
|---|---|---|---|---|
| NFR-01 | Khả năng kiểm thử | 100% use case UC01–UC12 chạy được ở `SIM_MODE=mock` trên máy **không** cài SUMO, không có API key LLM, không có GPU | Chạy `pytest -m "not sumo and not llm"` và demo mock | 63/63 test đạt (06/12/2026) |
| NFR-02 | Cài đặt | Máy có Docker: chạy được bằng **1 lệnh** `docker compose up --build`. Không có Docker: chạy được bằng các lệnh pip/npm ở README_DOAN mục 9 | Làm theo README trên máy sạch | Lệnh pip/npm: đạt. Docker: chưa build thử |
| NFR-03 | Bảo mật | 0 API key dạng rõ trong mã nguồn và trong DB; mật khẩu admin đặt qua biến `ADMIN_PASSWORD` trong `.env` (giá trị mặc định `admin123` chỉ dùng cho demo, phải đổi khi triển khai). API trả tối đa 4 ký tự cuối của key. Mật khẩu băm bcrypt. Token hết hạn sau 720 phút. Đổi vai trò hoặc khóa tài khoản có hiệu lực ở **request kế tiếp** | `test_api_key_encrypted_at_rest`, `test_permissions.py` | Đạt |
| NFR-04 | Chất lượng mã | Độ phủ test backend ≥ 70% | `pytest --cov` | 91% |
| NFR-05 | Khả dụng | 100% nhãn giao diện bằng tiếng Việt. Không có thanh cuộn ngang ở độ rộng 1280px và 390px (điện thoại) | E2E Playwright ở 1500px và 390px | Đạt, 0 lỗi console |
| NFR-06 | Tương thích | CLI gốc `run_*.py` chạy hết kịch bản, không lỗi, kết quả giữ nguyên định dạng | `test_cli_still_runs` | Đạt |
| NFR-07 | Chịu lỗi | (a) Camera không có khung hình mới quá **3 giây** thì chuyển `offline`, và cảnh báo `CAMERA_OFFLINE` phát ở bước quyết định kế tiếp. Với `fused`, cùng bước đó dùng cảm biến cho mọi hướng. (b) Mỗi lời gọi LLM chờ tối đa **10 giây**. Lỗi hoặc sai định dạng thì nhắc lại tối đa **1 lần**, rồi dùng Max-Pressure **trong cùng bước**. (c) Camera RTSP mất kết nối thì thử lại mỗi **5 giây**. (d) Lỗi camera hoặc LLM làm **0** lần chạy chuyển `failed` | `test_pipeline_runs_and_goes_offline_when_stale`, `test_camera_offline_alert`, `test_fuse_occupancy_offline_camera_uses_all_sumo`, `test_llm_api_error_falls_back_to_mp` | Đạt |
| NFR-08 | Bảo trì | `contracts/openapi.json` có 0 khác biệt so với code. 100% message WebSocket khớp `ws_messages.schema.json` | `export_openapi --check`, `test_ws.py` | Đạt |
| NFR-09 | Hiệu năng | Bộ nhận diện YOLO xử lý một khung 1080p trong ≤ **50 ms** trên GPU RTX 5060 Ti (≥ 20 khung/giây) | Đo trên video IMG_9472, ảnh 960px | ~17 ms/khung |
| NFR-10 | Độ chính xác | Trên video kiểm thử IMG_9472 (không dùng để huấn luyện, nhãn kiểm tay): **F1 ≥ 0.75** và **mAP50 ≥ 0.80** | `camera-perception/scripts/eval_street_test.py` | F1 0.813, mAP50 0.866 (lớp yếu nhất: truck, F1 ~0.66) |
| NFR-11 | Khả dụng | Mất kết nối WebSocket thì giao diện tự kết nối lại. Độ trễ tăng dần 0,5 s → 1 s → 2 s..., tối đa **10 giây** giữa hai lần thử | Mã `useRunSocket.ts`, ngắt mạng thủ công | Đạt |
| NFR-12 | An toàn | Mỗi lần đổi pha có đúng **3 giây** vàng + đỏ. Mỗi pha xanh kéo dài **≥ 5 giây** (một bước) với LLM, Max-Pressure, thủ công; riêng đèn cố định: thời gian xanh mỗi pha **4–3599 giây** | Cấu hình TransSimHub `choose_next_phase` (`yellow_time=3`, `delta_time=5`); `RunConfig.validate()` và API kiểm tra thời gian xanh của đèn cố định; ca TC-SAFE ở [test_plan.md](test_plan.md) | Đạt, do lõi mô phỏng bảo đảm |

### 2.5 Cơ chế an toàn và chế độ suy giảm

Phần mềm không điều khiển tủ đèn thật nên không có chế độ FAILSAFE nháy vàng ở cấp phần cứng. An toàn được bảo đảm bằng sáu lớp sau (SRS mục 2.5):

| Lớp | Cơ chế | Yêu cầu |
|---|---|---|
| 1. Pha hợp lệ | Bộ điều khiển chỉ chọn **chỉ số pha** trong khoảng `0..phase_num-1`, không bật từng đèn riêng lẻ. Mỗi pha là tổ hợp không xung đột lấy từ mạng SUMO, nên hai hướng xung đột không thể cùng xanh | FR-16 |
| 2. Kiểm tra đầu ra | Pha do LLM trả về nằm ngoài khoảng hợp lệ thì hệ thống nhắc lại 1 lần, vẫn sai thì dùng Max-Pressure. Pha ép không tồn tại thì trả lỗi `INVALID_PHASE` | FR-10, FR-16 |
| 3. Chuyển pha | Mỗi lần đổi pha, hệ thống luôn chèn 3 giây vàng + đỏ. Mỗi pha xanh kéo dài ít nhất một bước (5 giây) | NFR-12 |
| 4. Suy giảm khi mất camera | Camera không có khung hình mới quá 3 giây thì chuyển `offline` và phát cảnh báo `CAMERA_OFFLINE`. Ở chế độ `fused`, hệ thống chuyển sang cảm biến SUMO cho mọi hướng. Mô phỏng không dừng. Ở chế độ `camera` (không có cảm biến), bộ điều khiển LLM và Max-Pressure chuyển sang luân phiên pha, mỗi pha xanh 20 giây (nguồn `fixtime`), cho tới khi camera có hình lại | FR-06, FR-13, NFR-07 |
| 5. Suy giảm khi mất LLM | Hết thời gian chờ (10 giây) hoặc lỗi API thì dùng Max-Pressure ngay trong bước đó và phát cảnh báo `LLM_FALLBACK` | FR-10, NFR-07 |
| 6. Con người can thiệp | Operator ép pha trong N bước. Supervisor/Operator tạm dừng hoặc dừng lần chạy | FR-09, UC07 |

---

## 3. Kiến trúc

Tài liệu gốc: `project_docs/architecture.md`; sơ đồ PlantUML trong `project_docs/diagrams/`: use case (`use_case.puml`), thành phần (`component.puml`), lớp (`class.puml`), ERD (`erd.puml`), tuần tự (`seq_start_run.puml`, `seq_live_monitor.puml`, `seq_override.puml`), activity (`activity_decision_step.puml`, `activity_start_run.puml`), trạng thái (`state_run.puml`, `state_signal_camera.puml`).

### 3.1 Các tầng và thành phần

| Tầng | Thư mục | Vai trò |
|---|---|---|
| 1. Giao diện web | `frontend/` | React 18, Vite 5, TypeScript, Tailwind, React Router, TanStack Query, Recharts, Leaflet. 11 trang (mục 5.3) |
| 2. Backend | `backend/app/` | FastAPI chạy trong một tiến trình: `api/` (8 router), `services/` (`RunManager`, `CameraService`, `report_service`), `models.py` (SQLAlchemy 2), SQLite chế độ WAL |
| 3a. Lớp điều khiển | `la_light/service/` | `SimulationSession`, `MockSession`; bộ điều khiển `llm`, `maxpressure`, `fixtime`, `manual`; `CameraAwareToolsAdapter` (thêm tool `get_camera_observation`) |
| 3b. Camera | `vision/` | `CameraPipeline`: nguồn hình, bộ nhận diện (`MockDetector` hoặc `CustomDetector` YOLO), chống rung, đếm theo ROI, đếm qua vạch |
| 4. Lõi LA-Light | `la_light/env`, `la_light/llm` | TransSimHub + SUMO + sự kiện; agent ReAct + tools. **Có sẵn, không sửa** |

```mermaid
flowchart TB
    subgraph Browser["Trình duyệt (React SPA)"]
        Pages["11 trang: Tổng quan, Giám sát, Bản đồ, Lần chạy, Chi tiết, So sánh,<br/>Camera, Kịch bản, Cấu hình LLM, Người dùng, Đăng nhập"]
        Client["api/client.ts + schema.d.ts (sinh từ OpenAPI)<br/>useRunSocket (WebSocket)"]
    end
    subgraph Backend["backend/app (FastAPI, 1 tiến trình)"]
        API["api/: auth, users, llm_profiles, cameras,<br/>locations, scenarios, runs, ws"]
        Deps["deps.py: current_user, require_roles"]
        RM["services/run_manager.py<br/>RunManager"]
        CS["services/camera_service.py<br/>CameraService"]
        Rep["services/report_service.py"]
        DB[("SQLite smartlight.db<br/>8 bảng")]
    end
    subgraph Service["la_light/service"]
        Sess["SimulationSession | MockSession"]
        Ctrl["Controllers: LLM, MaxPressure,<br/>FixTime, Manual"]
        CamAd["CameraAwareToolsAdapter<br/>(camera_provider.py)"]
    end
    subgraph Vision["vision/"]
        Pipe["CameraPipeline (luồng camera-id)"]
        Src["sources.py: VideoFile, Rtsp,<br/>SumoScreenshot, Mock"]
        Det["detector.py / custom_detector.py<br/>MockDetector | CustomDetector (YOLO)"]
        Stab["stabilizer.py"]
        Cnt["counter.py LaneCounter<br/>line_counter.py LineCounter"]
    end
    subgraph Core["Lõi LA-Light (không sửa)"]
        Env["la_light/env: TransSimHub + SUMO"]
        Agent["la_light/llm: ReAct agent, tools, prompts"]
    end
    LLMAPI[["Dịch vụ LLM<br/>(API tương thích OpenAI)"]]
    Cam[["Camera / file video"]]

    Pages --> Client
    Client -- "REST /api/* (JWT)" --> API
    Client -- "WebSocket /ws/runs/{id}?token=" --> API
    Client -- "MJPEG /api/cameras/{id}/stream" --> API
    API --> Deps
    API --> RM & CS & Rep
    RM --> DB
    API --> DB
    RM -- "luồng run-id" --> Sess
    CS --> Pipe
    Sess --> Ctrl --> CamAd
    CamAd -- "latest_observation()" --> Pipe
    Pipe --> Src & Det & Stab & Cnt
    Cam --> Src
    Sess --> Env
    Ctrl --> Agent --> LLMAPI
```

### 3.2 Mô hình luồng (threading)

| Luồng | Công việc | Chia sẻ dữ liệu qua |
|---|---|---|
| Vòng lặp asyncio (uvicorn) | HTTP, WebSocket | `RunManager.subscribers` (chỉ vòng lặp này truy cập) |
| `run-<id>` (đúng 1 luồng) | `session.run()`: **mọi** lời gọi SUMO/TraCI/libsumo, gọi LLM | `on_event` ghi DB rồi `loop.call_soon_threadsafe` để phát WebSocket |
| `camera-<id>` (mỗi camera một luồng) | Đọc khung hình, nhận diện, chống rung, đếm, mã hóa JPEG | `CameraPipeline` giữ kết quả mới nhất dưới khóa |
| Luồng HTTP gọi lệnh điều khiển | pause, resume, stop, override | `SessionControl` (Event + Lock) |

Quy tắc cứng: không luồng nào ngoài `run-<id>` được chạm vào SUMO. Vì vậy camera `sumo_screenshot` chụp ảnh trong `after_step_hook` của luồng mô phỏng rồi đẩy ảnh sang luồng camera. Mỗi lúc chỉ có một lần chạy hoạt động; `RunManager.start()` giữ `_start_lock` trong suốt lúc kiểm tra và khởi động, nên hai `POST /runs` đồng thời không tạo được hai lần chạy (lỗi đã sửa ngày 08/12/2026, test `backend/tests/test_run_lifecycle.py`).

### 3.3 Luồng dữ liệu: camera → bộ đếm → LLM/Max-Pressure → đèn

```mermaid
flowchart LR
    F["Khung hình<br/>(video / RTSP / SUMO-GUI / mock)"] --> D["Bộ nhận diện<br/>detect(frame) → list[Detection]"]
    D --> S{"stabilize?"}
    S -- có --> H["Stabilizer: homography<br/>khung hiện tại → ảnh tham chiếu"]
    S -- không --> R
    H --> R["LaneCounter: điểm neo của hộp<br/>nằm trong ROI nào"]
    R --> O["CameraObservation<br/>vehicle_count, occupancy_est,<br/>classes (+ line_count, flow_per_min)"]
    R --> L["LineCounter (tùy chọn):<br/>xe cắt vạch trong ROI"] --> O
    O -- "latest_observation()" --> P["camera_provider.py<br/>CameraAwareToolsAdapter"]
    P -- "observation_source = camera:<br/>occupancy và MP tính từ camera" --> C
    P -- "observation_source = fused:<br/>ưu tiên camera, hướng thiếu số liệu dùng cảm biến" --> C
    C{"Bộ điều khiển"} -- llm --> LLM["Agent ReAct gọi LLM API<br/>→ {decision, explanation}"]
    C -- maxpressure --> MP["Max-Pressure"]
    LLM -- "sai định dạng 2 lần / lỗi API" --> MP
    LLM --> Ph["Pha đèn"]
    MP --> Ph
    Ph --> K{"0 ≤ pha < số pha?"}
    K -- "có: env.step(phase)" --> SUMO["Đèn trong SUMO<br/>đổi pha: 3 s vàng + đỏ, xanh ≥ 5 s"]
```

Ba nguồn quan sát (`observation_source`):

- `detector`: độ chiếm dụng lấy từ cảm biến vòng từ E2 của SUMO; không dùng camera.
- `camera`: độ chiếm dụng và lời khuyên Max-Pressure tính từ camera (`camera_occupancy()` trong `la_light/service/messages.py`); prompt của LLM có thêm đoạn "Camera mode".
- `fused` (ưu tiên camera, `fuse_occupancy()` trong `la_light/service/messages.py`): hướng nào camera có số liệu thì dùng camera, hướng còn lại dùng cảm biến; `occupancy_source` cho biết nguồn của từng hướng. Snapshot gửi LLM và `expert_advice` tính trên độ chiếm dụng kết hợp này. Bộ điều khiển Max-Pressure và phương án dự phòng của LLM vẫn tính từ cảm biến. Camera offline thì mọi hướng dùng cảm biến. Tool `get_camera_observation` trả toàn bộ observation (cả `classes`, `line_count`, `flow_per_min` nếu có).

Lưu ý: camera xử lý theo thời gian thực, độc lập với đồng hồ mô phỏng. Ở mỗi bước quyết định, session chỉ lấy observation **mới nhất** của camera. Nếu camera là video ngoài đời thì xe trong video không phải xe trong SUMO (xem mục 9.2).

### 3.4 Sơ đồ tuần tự: một bước quyết định (SUMO thật, bộ điều khiển LLM, nguồn `fused`)

```mermaid
sequenceDiagram
    autonumber
    participant Cam as CameraPipeline<br/>(luồng camera-id)
    participant Ses as SimulationSession<br/>(luồng run-id)
    participant Ctl as LLMController
    participant Ag as ReAct agent<br/>(la_light/llm)
    participant API as Dịch vụ LLM
    participant Env as TSHub + SUMO
    participant RM as RunManager
    participant DB as SQLite
    participant WS as Trình duyệt (WebSocket)

    Ses->>Cam: latest_observation()
    Cam-->>Ses: CameraObservation (ok / degraded / offline)
    Ses->>Ses: build_state() → IntersectionState
    Ses->>RM: on_event(step.state)
    RM-->>WS: step.state (call_soon_threadsafe)
    opt Trạng thái chuyển (xe ưu tiên, tai nạn, cảm biến hỏng, mất camera)
        Ses->>RM: event.alert
        RM-->>WS: event.alert
    end
    alt Đang ép pha (override)
        Ses->>Ses: dùng pha của operator, source = manual_override
    else Bộ điều khiển quyết định
        Ses->>Ctl: decide(ctx)
        Ctl->>Ag: run(prompt + snapshot có camera và expert_advice MP)
        loop tối đa max_tool_rounds vòng gọi tool
            Ag->>API: chat completion (danh sách tool)
            API-->>Ag: tool call (get_traffic_snapshot, get_camera_observation, ...)
        end
        API-->>Ag: JSON {decision, explanation}
        Ag-->>Ctl: phản hồi
        alt Phản hồi sai định dạng hoặc pha không hợp lệ
            Ctl->>Ag: nhắc lại một lần (không cho gọi tool)
            Ag->>API: chat completion
            API-->>Ag: phản hồi lần 2
        end
        alt Vẫn sai hoặc lỗi API
            Ctl->>Ctl: Max-Pressure, source = traditional_fallback
            Ses->>RM: event.alert LLM_FALLBACK
        else Hợp lệ
            Ctl->>Ctl: source = llm, giữ lời giải thích
        end
        Ctl-->>Ses: DecisionResult (phase_id, mp_phase_id, tool_calls, độ trễ)
    end
    Ses->>RM: on_event(step.decision)
    RM->>DB: INSERT run_steps (state + decision)
    RM-->>WS: step.decision
    Ses->>Env: env.step(phase_id)
    opt Camera sumo_screenshot
        Ses->>Cam: after_step_hook → capture(conn) → push_frame
    end
```

### 3.5 Giao tiếp REST và WebSocket

- **REST** `/api/*`: mọi lệnh (tạo lần chạy, tạm dừng, ép pha, CRUD). Xác thực bằng header `Authorization: Bearer <jwt>`. Riêng thẻ `<img>` (ảnh chụp, MJPEG) và link tải file không gửi được header nên truyền `?token=<jwt>` (`authUrl()` ở frontend).
- **WebSocket** `/ws/runs/{run_id}?token=<jwt>`: **chỉ để đẩy dữ liệu** từ server xuống (quyết định thiết kế D4). Lệnh điều khiển không đi qua WebSocket.
- **MJPEG** `/api/cameras/{id}/stream?annotated=`: luồng ảnh có chú thích.
- Lỗi REST luôn có dạng `{"error": {"code", "message", "details"}}`, kể cả lỗi 404 và lỗi validation 422.

### 3.6 Chế độ mock và chế độ real

Biến `SIM_MODE` trong `.env` quyết định `RunManager._build_session()` tạo `MockSession` hay `SimulationSession` (`backend/app/services/run_manager.py`).

| Thành phần | `SIM_MODE=mock` | `SIM_MODE=real` |
|---|---|---|
| Mô phỏng | `MockSession` (`la_light/service/mock_session.py`): độ chiếm dụng sinh bằng hàm sin cộng nhiễu; xe cứu thương ở giây 20–70, tai nạn 150–200, cảm biến hỏng 300–350; cấu trúc nút giao lấy từ mạng SUMO thật | `SimulationSession`: SUMO thật qua TransSimHub, sự kiện từ file YAML |
| **LLM** | **Giả lập bằng luật**, không gọi API: có xe cứu thương thì chọn pha phục vụ nó, còn lại theo Max-Pressure; độ trễ ngẫu nhiên 800–2 500 ms; 3% số bước giả lập lỗi để thử `LLM_FALLBACK`. Không cần cấu hình LLM | Gọi LLM thật (API tương thích OpenAI) qua agent ReAct của lõi; bắt buộc có cấu hình LLM (`LLM_PROFILE_REQUIRED`) |
| Chỉ số kết quả | **Số liệu giả** (`_fake_metrics`): luôn 420 xe thường, 2 xe ưu tiên, 100% hoàn thành, thời gian chờ ≈ 21 s × hệ số theo bộ điều khiển; có cờ `"mock": true` | Đọc `tripinfo.xml` bằng `analyze_tsc_results.summarize_tripinfo` |
| Camera | Pipeline camera chạy **thật** ở cả hai chế độ (không phụ thuộc `SIM_MODE`). Camera giả lập (`mock`) hoặc video/RTSP thật với model thật đều dùng được | Như mock; thêm nguồn `sumo_screenshot` (cần `use_gui=true`) |
| Camera đến LLM | Observation có trong `step.state.camera`; nguồn `camera` thay độ chiếm dụng và MP. **Nhưng "LLM" là luật giả lập** nên camera không đến LLM thật | Camera đến LLM thật qua `CameraAwareToolsAdapter` (`la_light/service/camera_provider.py`) |

Kết luận quan trọng: **chỉ ở `SIM_MODE=real` với một cấu hình LLM thì số xe đếm từ camera mới thực sự được gửi tới LLM để phân tích.** Ở mock, giao diện vẫn hiển thị quyết định "LLM" kèm giải thích, nhưng đó là luật mô phỏng.

---

## 4. Thiết kế chi tiết

### 4.1 Mô hình dữ liệu

Nguồn: `backend/app/models.py` (SQLAlchemy 2). Có 8 bảng; ID dạng chuỗi có tiền tố (`usr_`, `llm_`, `cam_`, `loc_`, `run_`) cộng 12 ký tự hex.

| Bảng | Trường chính | Ghi chú |
|---|---|---|
| `users` | `id`, `username` (duy nhất), `password_hash` (bcrypt), `role` (`admin`/`operator`/`supervisor`/`viewer`), `is_active`, `created_at` | Xóa người dùng chỉ khóa tài khoản (`is_active=false`), giữ lịch sử |
| `llm_profiles` | `name`, `model`, `base_url`, `api_key_encrypted` (Fernet), `api_key_hint` (4 ký tự cuối), `temperature`, `max_iterations`, `max_tool_rounds`, `extra_body`, `created_by` | API key không bao giờ được trả qua API |
| `cameras` | `name`, `source_type`, `uri`, `scenario`, `detector`, `detector_options` (JSON), `target_fps`, `confidence`, `anchor` | `detector_options` chứa cả `count_lines`, `stabilize`, `imgsz`, `device`... |
| `camera_rois` | `camera_id` (xóa dây chuyền), `movement_id`, `polygon` (JSON, tọa độ 0..1) | Một hướng có thể có nhiều ROI |
| `locations` | `name`, `address`, `description`, `latitude`, `longitude`, `scenario`, `camera_id` (`ON DELETE SET NULL`) | Liên kết với lần chạy **qua camera** |
| `runs` | `scenario`, `event_config`, `controller`, `observation_source`, `llm_profile_id`, `camera_id`, `num_seconds`, `use_gui`, `sim_mode`, `status`, `created_by`, các mốc thời gian, `steps`, `static_info`, `summary`, `error` | `status`: `queued`, `running`, `paused`, `stopping`, `finished`, `stopped`, `failed` |
| `run_steps` | `run_id`, `step`, `sim_time`, `phase_id`, `source`, `explanation`, `mp_phase_id`, `state` (JSON), `decision` (JSON) | Duy nhất theo `(run_id, step)`; dùng cho phát lại |
| `override_logs` | `run_id`, `user_id`, `phase_id` (`null` = hủy ép pha), `hold_steps`, `created_at` | Nhật ký can thiệp |

```mermaid
erDiagram
    users ||--o{ runs : "created_by"
    users ||--o{ llm_profiles : "created_by"
    users ||--o{ override_logs : "user_id"
    llm_profiles ||--o{ runs : "llm_profile_id"
    cameras ||--o{ camera_rois : "camera_id"
    cameras ||--o{ runs : "camera_id"
    cameras ||--o{ locations : "camera_id"
    runs ||--o{ run_steps : "run_id"
    runs ||--o{ override_logs : "run_id"

    users {
        string id PK
        string username
        string password_hash
        string role
        bool is_active
    }
    llm_profiles {
        string id PK
        string model
        string base_url
        text api_key_encrypted
        string api_key_hint
    }
    cameras {
        string id PK
        string source_type
        string uri
        string scenario
        string detector
        json detector_options
    }
    camera_rois {
        int id PK
        string camera_id FK
        string movement_id
        json polygon
    }
    locations {
        string id PK
        float latitude
        float longitude
        string scenario
        string camera_id FK
    }
    runs {
        string id PK
        string controller
        string observation_source
        string status
        string sim_mode
        json summary
    }
    run_steps {
        int id PK
        string run_id FK
        int step
        int phase_id
        string source
        json decision
    }
    override_logs {
        int id PK
        string run_id FK
        string user_id FK
        int phase_id
        int hold_steps
    }
```

Khi khởi động, các lần chạy đang dở từ phiên trước được đánh dấu `failed` (`RunManager.recover_orphans`). Nếu bảng `users` trống thì tạo tài khoản admin từ `ADMIN_USERNAME` và `ADMIN_PASSWORD` (`seed_admin` trong `backend/app/main.py`).

### 4.2 Thiết kế API REST

OpenAPI được **sinh từ code**: `backend/app/schemas.py` → `python -m backend.scripts.export_openapi` → `contracts/openapi.json` → `npm run gen:api` → `frontend/src/api/schema.d.ts`. CI kiểm tra ba file không lệch nhau.

Đếm từ `contracts/openapi.json` (đã sinh lại ngày 17/12/2026) và các decorator `@router.*` trong `backend/app/api/*.py`: **31 đường dẫn, 43 thao tác REST**, cộng 1 endpoint WebSocket. Hai cách đếm khớp nhau. Thao tác thứ 43 là `POST /cameras/videos` (tải video lên), thêm ngày 17/12. Cột "Quyền" lấy từ tham số `Depends(...)` của từng hàm (`admin_only`, `operator_or_admin`, `control_or_admin`, `any_user` trong `backend/app/deps.py`; `control_or_admin` = supervisor, operator, admin).

| # | Method | Path (tiền tố `/api`) | Quyền | Mô tả |
|---|---|---|---|---|
| 1 | GET | `/health` | công khai | `{status, version, sim_mode, active_run_id}` |
| 2 | POST | `/auth/login` | công khai | `{username, password}` → `{access_token, user}` |
| 3 | GET | `/auth/me` | mọi người dùng | Người dùng hiện tại |
| 4 | GET | `/users` | admin | Danh sách người dùng |
| 5 | POST | `/users` | admin | Tạo người dùng (mật khẩu ≥ 6 ký tự) |
| 6 | PATCH | `/users/{id}` | admin | Đổi mật khẩu, vai trò, khóa/mở; không tự hạ quyền mình (`CANNOT_DEMOTE_SELF`) |
| 7 | DELETE | `/users/{id}` | admin | Khóa tài khoản; không tự khóa mình (`CANNOT_DISABLE_SELF`) |
| 8 | GET | `/llm-profiles` | supervisor, operator, admin | Không trả `api_key`, chỉ `api_key_hint` |
| 9 | POST | `/llm-profiles` | admin | Tạo cấu hình LLM |
| 10 | PATCH | `/llm-profiles/{id}` | admin | Sửa cấu hình |
| 11 | DELETE | `/llm-profiles/{id}` | admin | Xóa cấu hình |
| 12 | POST | `/llm-profiles/{id}/test` | admin | Gọi thử model → `{ok, latency_ms, message}` |
| 13 | GET | `/cameras` | mọi người dùng | Danh sách, kèm `rois`, `preview_running`; người không phải admin thấy `uri` đã che tài khoản (`rtsp://***@host:554/path`) |
| 14 | POST | `/cameras` | admin | Tạo camera; camera `mock` không gửi ROI thì có ROI mặc định; link `rtsp` phải bắt đầu bằng `rtsp://`, `rtsps://`, `http://` hoặc `https://` (400 `CAMERA_URI_INVALID`) |
| 15 | GET | `/cameras/{id}` | mọi người dùng | Chi tiết camera (che tài khoản trong `uri` như trên) |
| 16 | PATCH | `/cameras/{id}` | admin | Sửa; `rois` thay toàn bộ (409 `CAMERA_IN_USE` nếu lần chạy đang dùng) |
| 17 | DELETE | `/cameras/{id}` | admin | Xóa (409 `CAMERA_IN_USE` nếu lần chạy đang dùng) |
| 18 | POST | `/cameras/{id}/preview/start` | operator, admin | Bật xem trước |
| 19 | POST | `/cameras/{id}/preview/stop` | operator, admin | Tắt xem trước (409 `CAMERA_IN_USE` nếu lần chạy đang dùng) |
| 20 | GET | `/cameras/{id}/observation` | mọi người dùng | `CameraObservation` |
| 21 | GET | `/cameras/{id}/snapshot.jpg?annotated=` | mọi người dùng | Ảnh JPEG; 409 `NO_FRAME` nếu camera chưa chạy |
| 22 | GET | `/cameras/{id}/stream?annotated=` | mọi người dùng | Luồng MJPEG |
| 43 | POST | `/cameras/videos` | admin | Tải file video lên máy chủ (multipart, trường `file`); trả `uri`, `width`, `height`, `fps`, `duration_seconds` |
| 23 | GET | `/locations` | mọi người dùng | Địa điểm, kèm `camera_name`, `camera_running`, `active_run_id`, `active_run_status` |
| 24 | POST | `/locations` | admin | Tạo; camera phải cùng `scenario` (`CAMERA_SCENARIO_MISMATCH`) |
| 25 | GET | `/locations/{id}` | mọi người dùng | Chi tiết |
| 26 | PATCH | `/locations/{id}` | admin | Sửa; `camera_id: null` để bỏ gắn camera |
| 27 | DELETE | `/locations/{id}` | admin | Xóa |
| 28 | GET | `/scenarios` | mọi người dùng | `{name, movements, phase_movements, edges, event_configs[]}` |
| 29 | GET | `/scenarios/{s}/events/{name}` | mọi người dùng | Nội dung file sự kiện |
| 30 | POST | `/scenarios/{s}/events` | operator, admin | Tạo file sự kiện từ form |
| 31 | POST | `/runs` | operator, admin | Tạo lần chạy (201); 409 `RUN_ALREADY_ACTIVE` |
| 32 | GET | `/runs?status=&scenario=&controller=&limit=&offset=` | mọi người dùng | `{items, total}` |
| 33 | GET | `/runs/compare?ids=a,b` | mọi người dùng | `{rows: CompareRow[]}` |
| 34 | GET | `/runs/{id}` | mọi người dùng | Kèm `static_info`, `summary` |
| 35 | GET | `/runs/{id}/steps?from_step=&limit=&include_state=` | mọi người dùng | Các bước đã lưu |
| 36 | GET | `/runs/{id}/overrides` | mọi người dùng | Nhật ký can thiệp |
| 37 | GET | `/runs/{id}/export?format=csv\|json` | mọi người dùng | Xuất file |
| 38 | POST | `/runs/{id}/pause` | supervisor, operator, admin | 409 `RUN_NOT_ACTIVE` nếu không hoạt động |
| 39 | POST | `/runs/{id}/resume` | supervisor, operator, admin | Tiếp tục |
| 40 | POST | `/runs/{id}/stop` | supervisor, operator, admin | Dừng |
| 41 | POST | `/runs/{id}/override` | operator, admin | `{phase_id, hold_steps}` (1–100); ghi `override_logs` |
| 42 | DELETE | `/runs/{id}/override` | supervisor, operator, admin | Hủy ép pha |
| WS | — | `/ws/runs/{run_id}?token=` | mọi người dùng có token hợp lệ | Đóng `4401` nếu token sai, `4404` nếu không có lần chạy |

Phân bố theo quyền: 2 công khai, 16 cho mọi người dùng đã đăng nhập, 5 cho supervisor/operator/admin, 5 cho operator và admin, 15 chỉ admin.

**Tải video lên (`POST /api/cameras/videos`, thêm ngày 17/12/2026).** Cho phép admin ngồi ở máy client tạo camera `video_file` mà không cần truy cập ổ đĩa máy chủ:

- Chỉ admin; thân request dạng multipart, trường `file`.
- Chỉ nhận các đuôi trong danh sách cho phép (`.mp4`, `.mov`, `.avi`, `.mkv`, `.webm`, `.m4v`, `.mpg`, `.mpeg`, `.ts`); sai đuôi trả 400 `VIDEO_TYPE_NOT_ALLOWED`.
- Tên file được làm sạch và thêm tiền tố uuid, nên không thể ghi ra ngoài thư mục `VIDEOS_DIR/uploads` (mặc định `data/videos/uploads`).
- Quá `MAX_UPLOAD_MB` (mặc định 2048) trả 413 `VIDEO_TOO_LARGE`; file rỗng trả 400 `VIDEO_EMPTY`.
- Server thử giải mã khung đầu bằng OpenCV; không giải mã được thì xóa file và trả 400 `VIDEO_UNREADABLE`.
- Trả về `uri` (đường dẫn trên máy chủ), `width`, `height`, `fps`, `duration_seconds`.

Contract đã được sinh lại theo đúng quy trình (`contracts/openapi.json`, `frontend/src/api/schema.d.ts`), và chỉ **thêm** trường hay thao tác mới. Trên trang Camera, form có mục "Tải video từ máy này lên máy chủ", hiển thị tiến độ tải (hàm `upload()` trong `frontend/src/api/client.ts`) và tự điền đường dẫn máy chủ vào ô `uri`.

**Link camera mạng.** Nguồn `rtsp` nay mang nhãn "Camera mạng (RTSP / HTTP / HLS)". Backend chỉ nhận link bắt đầu bằng `rtsp://`, `rtsps://`, `http://` hoặc `https://`; link khác (ví dụ `file://`) trả 400 `CAMERA_URI_INVALID`.

**RunCreate** (thân của `POST /runs`):

```json
{"scenario": "4way", "event_config": "scenarios/4way/events/special_vehicles_accident.yaml",
 "controller": "llm", "observation_source": "fused", "llm_profile_id": "llm_xxx", "camera_id": "cam_xxx",
 "num_seconds": 600, "use_gui": false, "fixtime_green_seconds": 20}
```

Các lỗi khi tạo lần chạy (`run_manager.py`): `RUN_ALREADY_ACTIVE`, `EVENT_CONFIG_NOT_FOUND` (file ngoài `scenarios/<kịch bản>/events/`, ví dụ `../../etc/passwd`), `CAMERA_REQUIRED`, `CAMERA_NOT_FOUND`, `CAMERA_SCENARIO_MISMATCH`, `SUMO_GUI_REQUIRED`, `LLM_PROFILE_REQUIRED` (chỉ ở `real`), `DETECTOR_NOT_IMPLEMENTED`, `INVALID_RUN_CONFIG`.

### 4.3 Thông điệp WebSocket

Nguồn: `contracts/ws_messages.schema.json` (viết tay; có 16 định nghĩa trong `$defs`) và `frontend/src/api/types.ts`. Mọi message có dạng `{"type", "run_id", "ts", "data"}`. Ngay khi kết nối, server gửi `run.status`, `run.static`, bước gần nhất (`step.state`, `step.decision`) và `run.summary` nếu lần chạy đã kết thúc, nên client vào muộn vẫn có đủ dữ liệu.

| `type` | `data` | Khi nào |
|---|---|---|
| `run.status` | `{status, error}` | Khi trạng thái đổi |
| `run.static` | `{scenario, controller, observation_source, phase_count, phase_movements, permissive_movements, movements, layout, control_constraints}` | Một lần lúc bắt đầu |
| `step.state` | `IntersectionState`: `sim_time`, `current_phase_id`, `occupancy` (`null` = không có dữ liệu), `occupancy_source`, `detector_state`, `emergency_vehicles`, `accidents`, `blocked_movements`, `camera` | Mỗi bước, trước quyết định |
| `step.decision` | `Decision`: `step`, `phase_id`, `source` (`llm`, `traditional_fallback`, `maxpressure`, `fixtime`, `manual`, `manual_override`), `explanation`, `mp_phase_id`, `matches_mp`, `tool_calls`, `llm_latency_ms`, `decision_latency_ms`, `override` | Mỗi bước |
| `event.alert` | `{level, code, message, details}`; `code`: `EMERGENCY_APPROACHING`, `ACCIDENT`, `SENSOR_FAILURE`, `CAMERA_OFFLINE`, `LLM_FALLBACK`, `OVERRIDE` | Khi tình huống bắt đầu (không lặp lại) |
| `run.summary` | `RunSummary` kèm `metrics` | Khi kết thúc |
| `pong` | — | Trả lời `{"type":"ping"}` của client |

Mọi message do `SimulationSession`, `MockSession` và backend phát ra đều được test đối chiếu với schema này. Frontend tự kết nối lại khi mất kết nối, độ trễ tăng dần tối đa 10 giây.

**CameraObservation** (một phần của `step.state` và trả về từ `/cameras/{id}/observation`):

```json
{"camera_id": "cam_01", "captured_at": "2026-12-06T08:00:00.000Z", "status": "ok", "fps": 4.8, "total_detections": 17,
 "movements": {"E0--s": {"vehicle_count": 5, "occupancy_est": 32.5, "classes": {"car": 3, "motorcycle": 2},
                         "line_count": 120, "line_classes": {"motorcycle": 100, "car": 20}, "flow_per_min": 14.0}}}
```

`status` là `ok`, `degraded` (FPS dưới 50% `target_fps`) hoặc `offline` (quá `stale_seconds` = 3 s không có khung mới; khi đó `movements = {}`). Ba trường `line_count`, `line_classes`, `flow_per_min` là trường tùy chọn mới (T36); A2 đã ghi yêu cầu `@A0` bổ sung chúng vào schema và `README_DOAN.md` mục 5.4.

### 4.4 Pipeline camera (`vision/`)

| File | Vai trò |
|---|---|
| `vision/types.py` | `Detection` (hộp pixel, `label`, `confidence`, `track_id`), `RoiConfig` (đa giác ≥ 3 điểm, tọa độ 0..1), `CameraConfig` |
| `vision/sources.py` | `VideoFileSource` (phát lặp theo tốc độ gốc, bỏ khung trễ theo đồng hồ), `RtspSource` (tự kết nối lại sau 5 s), `SumoScreenshotSource`/`PushFrameSource`, `MockFrameSource` |
| `vision/detector.py` | Interface `VehicleDetector.detect(frame) -> list[Detection]`, `MockDetector`, `load_detector()` (đổi lớp bằng `VISION_DETECTOR_CLASS`) |
| `vision/custom_detector.py` | `CustomDetector`: model YOLO của nhóm qua `ultralytics` |
| `vision/stabilizer.py` | Chống rung bằng homography |
| `vision/counter.py` | `LaneCounter`: gán xe vào ROI, tính `vehicle_count`, `occupancy_est`, `classes` |
| `vision/line_counter.py` | `LineCounter`: đếm xe cắt vạch theo từng hướng, cần `track_id` |
| `vision/pipeline.py` | `CameraPipeline`: luồng nền nguồn → nhận diện → chống rung → đếm → ảnh JPEG thô và có chú thích |
| `vision/check_detector.py` | `python -m vision.check_detector <ảnh|video>` để thử nhanh bộ nhận diện |

**Bộ nhận diện của nhóm.** Hai trọng số đã commit trong `models/`:

| File | Kiến trúc | Lớp | Ảnh | Kết quả (theo handoff A2 và docstring) |
|---|---|---|---|---|
| `models/yolo12m_street_v5.pt` (40,8 MB, **mặc định** nếu có) | YOLO12m | `car`, `motorcycle`, `bus`, `truck`, `emergency` | 960 | Trên video giữ riêng IMG_9472 (nhãn kiểm tay): F1 0,813, mAP50 0,866; khoảng 17 ms/khung 1080p trên RTX 5060 Ti. Lớp yếu nhất: `truck` (F1 ≈ 0,66, chỉ 22 hộp test) |
| `models/traffic_best.pt` (19,2 MB, dự phòng) | YOLO11s | `car`, `motorcycle`, `bus`, `truck` | 640 | mAP50 0,764, mAP50-95 0,560 trên cảnh chưa thấy |

Các con số mAP/F1 do nhóm đo ở project `camera-perception`; báo cáo này không đo lại.

`CustomDetector` chuẩn hóa nhãn (`motorbike` → `motorcycle`, `ambulance` → `emergency`...), bỏ hộp lớn hơn `max_box_frac` (0,35) khung hình, và đọc `imgsz` từ file `.pt`. Các tùy chọn đặt theo từng camera qua `detector_options`: `model_path`, `imgsz`, `iou`, `device`, `half`, `track`, `max_box_frac`, `classes`.

**ROI và điểm neo.** ROI là đa giác chuẩn hóa 0..1 gắn với một `movement_id` (dạng `<edge>--<l|s|r>`, ví dụ `E0--s`, `-E1--l`), nên không phụ thuộc độ phân giải. Một xe thuộc ROI đầu tiên chứa **điểm neo** của hộp: `bottom_center` (giữa cạnh dưới, chỗ bánh xe chạm đường; dùng cho camera nhìn xiên) hoặc `center` (camera nhìn từ trên xuống). Độ chiếm dụng ước lượng:

`occupancy_est = diện tích(hợp các hộp xe ∩ ROI) / diện tích(ROI) × 100`

**Chống rung (`stabilize`).** ROI và vạch được vẽ trên một **ảnh tham chiếu**. Với mỗi khung, `Stabilizer` tính homography từ khung hiện tại về ảnh tham chiếu bằng SIFT (1 000 điểm trên ảnh thu nhỏ 1/3, che các hộp xe, lọc RANSAC; khoảng 25 ms/khung trên CPU). Hộp xe được chiếu sang tọa độ tham chiếu trước khi gán ROI; ảnh chú thích vẽ ROI theo khung hiện tại. Nếu một khung không khớp được thì giữ homography tốt gần nhất. Cấu hình: `detector_options.stabilize = true` (khung đầu làm tham chiếu) hoặc đường dẫn ảnh tham chiếu.

**Đếm qua vạch.** Mỗi hướng có thể có một vạch (2 điểm chuẩn hóa) trong `detector_options.count_lines`. Xe được đếm một lần khi điểm neo đi qua vạch **và** nằm trong ROI của hướng đó. Loại xe được bầu theo cả track, trọng số là độ tin cậy. Khi camera có vạch, pipeline tự bật ByteTrack; nên dùng `target_fps` ≥ 10 (A2 đo: ở 10 fps hướng `-E1--s` mất khoảng 8% xe máy, nên camera demo dùng 15 fps).

**Ảnh chú thích.** Từ 17/12/2026, `annotate()` trong `vision/pipeline.py` vẽ hộp xe được đếm (điểm neo trong một ROI) màu đỏ, còn hộp ngoài mọi ROI vẽ khung xám mảnh. Số đếm không đổi; chỉ hình ảnh phản ánh đúng xe nào được đếm (mục 7.5).

### 4.5 Bộ điều khiển và cơ chế dự phòng của LLM

Nguồn: `la_light/service/controllers.py`.

| Bộ điều khiển | Cách chọn pha | `source` |
|---|---|---|
| `MaxPressureController` | Pha có tổng độ chiếm dụng lớn nhất; dùng `phase2movements` của lõi (ở 3way bỏ hướng rẽ phải nhường đường). Ở nguồn `camera` thì tính từ độ chiếm dụng camera | `maxpressure` |
| `FixTimeController` | Xoay vòng các pha, mỗi pha `fixtime_green_seconds` (mặc định 20 s) | `fixtime` |
| `ManualController` | Giữ pha hiện tại; operator đổi bằng ép pha | `manual` |
| `LLMController` | Agent ReAct `SimplifiedReActAgent` của lõi, với `TSCToolsAdapter` (nguồn `detector`) hoặc `CameraAwareToolsAdapter` (nguồn `camera`/`fused`) | `llm` hoặc `traditional_fallback` |
| Ép pha (mọi bộ điều khiển) | `SessionControl.take_override()` trả pha của operator trong N bước | `manual_override` |

Thủ tục quyết định của `LLMController.decide()` sao chép đúng `run_llm_tsc.py` của lõi:

1. `begin_decision()` tạo snapshot (độ chiếm dụng, xe ưu tiên, tai nạn, trạng thái cảm biến, `expert_advice` của Max-Pressure, và `camera` nếu có).
2. Agent gọi LLM; LLM có thể gọi tool (tối đa `max_tool_rounds` vòng, mặc định 2) rồi trả JSON `{decision, explanation}`.
3. Nếu phản hồi sai định dạng hoặc số pha ngoài khoảng hợp lệ thì **nhắc lại một lần** bằng `PromptManager.get_error_handling_prompt()`, lần này không cho gọi tool.
4. Vẫn sai, hoặc API lỗi (mất mạng, hết hạn mức) thì dùng **Max-Pressure**: `get_traditional_fallback_phase()` của lõi, hoặc MP tính từ camera nếu nguồn là `camera`. `source = traditional_fallback`; session phát cảnh báo `LLM_FALLBACK`.
5. Ghi nhớ snapshot và pha vào `EpisodeMemory`; trả về `mp_phase_id` để giao diện hiển thị LLM có trùng MP hay không.

### 4.6 Ràng buộc an toàn khi chuyển pha

Phần mềm **không bật từng đèn**; mọi bộ điều khiển chỉ trả về một **chỉ số pha**. Các pha được định nghĩa sẵn trong mạng SUMO, mỗi pha là một tổ hợp hướng không xung đột. Việc bật đèn và chuyển tiếp do TransSimHub (`choose_next_phase`) làm:

| Ràng buộc | Nơi bảo đảm | Giá trị |
|---|---|---|
| Pha hợp lệ | `LLMController.decide()` kiểm tra `0 ≤ phase_id < phase_num`, sai thì nhắc lại rồi dùng MP; `RunManager.override()` trả `INVALID_PHASE` | Không có quyết định ngoài khoảng tới SUMO |
| Không hai hướng xung đột cùng xanh | Pha lấy từ `*.net.xml`; phần mềm chỉ chọn pha | Bảo đảm bởi thiết kế (chưa có test đọc trạng thái đèn, xem test_plan TC-SAFE-05) |
| Chuyển tiếp vàng + đỏ | `choose_next_phase.set_next_phases()`: đổi pha thì đặt pha vàng trước | `yellow_time = 3` giây |
| Xanh tối thiểu | Quyết định kế tiếp chỉ đến sau `delta_time` | 5 giây (đèn cố định: `fixtime_green_seconds`, 4–3599 s) |
| Ép pha | Chuyển sang pha ép cũng đi qua pha vàng như mọi lần đổi pha | Giữ 1–100 bước |

Chế độ suy giảm khi mất camera hoặc mất LLM: xem mục 2.5 và sơ đồ `state_signal_camera.puml`.

### 4.7 Sơ đồ activity và sơ đồ trạng thái

| Sơ đồ | File | Nội dung |
|---|---|---|
| Activity: một bước quyết định | `diagrams/activity_decision_step.puml` | Hai làn song song. Luồng camera: đọc khung → YOLO → chống rung → gán ROI → đếm vạch. Luồng mô phỏng: tạm dừng/dừng → lấy observation → cảnh báo → ép pha hoặc bộ điều khiển (LLM có nhánh nhắc lại và dự phòng MP) → pha vàng → SUMO |
| Activity: UC06 tạo lần chạy | `diagrams/activity_start_run.puml` | Chuỗi kiểm tra và mã lỗi trước khi tạo lần chạy |
| Trạng thái: lần chạy | `diagrams/state_run.puml` | 7 trạng thái `Run.status`, trạng thái con Tự động / Ép pha |
| Trạng thái: đèn và camera | `diagrams/state_signal_camera.puml` | Xanh pha k → vàng 3 s → xanh pha j; camera `ok` / `degraded` / `offline` |

Sơ đồ trạng thái của lần chạy (bản Mermaid, cùng nội dung với `state_run.puml`):

```mermaid
stateDiagram-v2
    [*] --> queued : POST /api/runs
    queued --> running : luồng run-id khởi động SUMO
    queued --> failed : lỗi khởi tạo
    running --> paused : pause (Supervisor/Operator/Admin)
    paused --> running : resume
    running --> stopping : stop
    paused --> stopping : stop
    stopping --> stopped : xong bước hiện tại
    running --> finished : hết xe / hết thời gian
    running --> failed : SUMO lỗi
    state running {
        [*] --> TuDong
        TuDong --> EpPha : override (Operator)
        EpPha --> TuDong : hết N bước / hủy ép pha
    }
    finished --> [*]
    stopped --> [*]
    failed --> [*]
```

Sơ đồ trạng thái của camera:

```mermaid
stateDiagram-v2
    [*] --> ok : khung hình đầu tiên
    ok --> degraded : FPS < 50% target_fps
    degraded --> ok : FPS hồi phục
    ok --> offline : không có khung mới > 3 s
    degraded --> offline : không có khung mới > 3 s
    offline --> ok : có khung mới (RTSP thử lại mỗi 5 s)
```

### 4.8 Thiết kế giao diện

Mỗi vai trò có một không gian làm việc riêng (`frontend/src/roles.ts`): tiêu đề, trang chủ và menu khác nhau, cùng một bảng màu. Giao diện chỉ ẩn những gì vai trò không dùng được; quyền thật do backend kiểm tra.

| Vai trò | Trang chủ | Menu |
|---|---|---|
| Admin | `/overview` (Tổng quan hệ thống) | Hệ thống: Tổng quan, Người dùng, Cấu hình LLM · Hạ tầng: Camera & ROI, Địa điểm, Kịch bản · Giám sát: Giám sát, Lần chạy, So sánh |
| Operator | `/monitor` (Trung tâm điều khiển) | Điều khiển: Giám sát & điều khiển, Lần chạy, Bản đồ · Chuẩn bị: Kịch bản sự kiện, Camera (xem trước) · Tham khảo: So sánh, Cấu hình LLM |
| Supervisor | `/monitor` (Bàn giám sát) | Giám sát: Giám sát, Bản đồ, Camera · Đánh giá: Lần chạy, So sánh · Tham khảo: Cấu hình LLM |
| Viewer | `/monitor` (Màn hình theo dõi) | Theo dõi: Giám sát, Bản đồ · Báo cáo: Lịch sử lần chạy, So sánh & xuất báo cáo |

Luồng màn hình chính:

```mermaid
flowchart LR
    Login[Đăng nhập] --> Home{Vai trò}
    Home -- admin --> Ov[Tổng quan] --> Users[Người dùng] & LLM[Cấu hình LLM] & Cams[Camera & ROI]
    Home -- operator/supervisor/viewer --> Mon[Giám sát trực tiếp]
    Map[Bản đồ] -- "Tạo lần chạy tại đây" --> Runs[Lần chạy: form tạo]
    Runs -- "Bắt đầu chạy" --> Mon
    Mon -- "kết thúc" --> Detail[Chi tiết lần chạy: phát lại, xuất CSV/JSON]
    Runs --> Detail --> Cmp[So sánh]
    Cams -- "Vẽ vùng ROI" --> Roi[Trình vẽ ROI và vạch đếm]
```

Trang **Giám sát trực tiếp** là màn hình chính, gồm: sơ đồ nút giao (màu làn theo độ chiếm dụng, đèn, 🚑, ⚠️), thanh độ chiếm dụng kèm số xe camera, hình camera có khung nhận diện, dòng quyết định (giải thích, tool LLM đã gọi, trùng MP hay không), danh sách cảnh báo, biểu đồ áp lực theo pha, và thanh điều khiển (`RunControls`: tạm dừng, tiếp tục, dừng, ép pha) hiện theo quyền. Ma trận quyền theo trang ở mục 5.3.

---

## 5. Phân quyền và bảo mật

### 5.1 Cơ chế xác thực

- **Mật khẩu** băm bằng bcrypt (`passlib`, `backend/app/security.py`).
- **Token** JWT HS256, payload `{sub: user_id, role, exp}`, hết hạn sau `JWT_EXPIRE_MINUTES` (mặc định 720 phút = 12 giờ). Khi giải mã, `jwt.decode(..., algorithms=["HS256"])` chỉ chấp nhận HS256, nên token `alg: none` hoặc dùng thuật toán khác bị từ chối.
- **Vai trò được đọc lại từ DB ở mỗi request.** `user_from_token()` (`backend/app/deps.py`) chỉ lấy `sub` trong token, rồi `db.get(User, sub)`; nếu không có hoặc `is_active = false` thì trả 401. `require_roles()` so sánh `user.role` **của bản ghi DB**, không dùng trường `role` trong token. Hệ quả:
  - Admin hạ vai trò hoặc khóa một tài khoản thì quyền mất ngay ở request tiếp theo, không phải chờ token hết hạn.
  - Sửa trường `role` trong token (dù có ký lại) cũng không nâng được quyền nếu không có `JWT_SECRET`.
- **Bốn mức kiểm tra** (`deps.py`): `any_user = current_user` (mọi người dùng đang hoạt động), `control_or_admin = require_roles("admin", "supervisor", "operator")`, `operator_or_admin = require_roles("admin", "operator")`, `admin_only = require_roles("admin")`. Thiếu hoặc sai token trả 401 `UNAUTHORIZED`; đúng token nhưng sai vai trò trả 403 `FORBIDDEN`.
- **Nguồn token:** header `Authorization: Bearer`, hoặc `?token=` cho `<img>`/MJPEG/tải file. WebSocket dùng cùng hàm `user_from_token()` và đóng với mã 4401 khi token sai.
- **Frontend** lưu token trong `localStorage` (`frontend/src/api/client.ts`). Khi API trả 401, `AuthContext` tự đăng xuất.

### 5.2 Ma trận quyền theo API

Tổng hợp từ bảng mục 4.2 (✓ = được phép; ✗ = 403; mọi thao tác trừ `/health` và `/auth/login` trả 401 nếu không có token hợp lệ).

| Nhóm chức năng | Viewer | Supervisor | Operator | Admin |
|---|:-:|:-:|:-:|:-:|
| `/health`, `/auth/login` (công khai) | ✓ | ✓ | ✓ | ✓ |
| `/auth/me`; WebSocket giám sát | ✓ | ✓ | ✓ | ✓ |
| Xem lần chạy, bước, nhật ký can thiệp, so sánh, xuất CSV/JSON | ✓ | ✓ | ✓ | ✓ |
| Xem camera, observation, ảnh chụp, MJPEG | ✓ | ✓ | ✓ | ✓ |
| Xem địa điểm, kịch bản, file sự kiện | ✓ | ✓ | ✓ | ✓ |
| Xem danh sách cấu hình LLM (không có key) | ✗ | ✓ | ✓ | ✓ |
| Tạm dừng, tiếp tục, dừng lần chạy; hủy ép pha | ✗ | ✓ | ✓ | ✓ |
| Tạo lần chạy, ép pha | ✗ | ✗ | ✓ | ✓ |
| Bật/tắt xem trước camera | ✗ | ✗ | ✓ | ✓ |
| Tạo file sự kiện | ✗ | ✗ | ✓ | ✓ |
| Tạo/sửa/xóa camera và ROI; tải video lên | ✗ | ✗ | ✗ | ✓ |
| Tạo/sửa/xóa địa điểm | ✗ | ✗ | ✗ | ✓ |
| Tạo/sửa/xóa/kiểm tra cấu hình LLM | ✗ | ✗ | ✗ | ✓ |
| Quản lý người dùng | ✗ | ✗ | ✗ | ✓ |
| Thấy đầy đủ tài khoản trong link camera (`uri`) | ✗ (thấy `***@`) | ✗ | ✗ | ✓ |

Ma trận này được kiểm chứng tự động bằng `backend/tests/test_permissions.py` (mục 7.6) và `backend/tests/test_supervisor_role.py` (cột Supervisor).

### 5.3 Ma trận quyền theo trang giao diện

Nguồn: `frontend/src/roles.ts` (`ROUTE_ROLES`, `WORKSPACES`), `frontend/src/App.tsx` (`RequireAuth roles`), `frontend/src/components/Layout.tsx` (menu lọc theo `can(...)`) và các lệnh `can(...)` trong `frontend/src/pages/*.tsx`. Giao diện chỉ **ẩn** nút để dễ dùng; quyền thật do backend kiểm tra.

| Trang (đường dẫn) | Viewer | Supervisor | Operator | Admin |
|---|---|---|---|---|
| Đăng nhập (`/login`) | công khai | công khai | công khai | công khai |
| Tổng quan (`/overview`) | Không vào được | Không vào được | Không vào được | Trang chủ: số người dùng theo vai trò, lối tắt quản trị |
| Giám sát trực tiếp (`/monitor`) | Xem (có thông báo "chế độ chỉ xem") | Xem + tạm dừng / tiếp tục / dừng / hủy ép pha | Thêm ép pha | Như Operator |
| Bản đồ (`/map`) | Xem địa điểm, camera đang chạy | Như Viewer | Thêm "Tạo lần chạy tại đây", camera tự bật xem trước | Thêm, sửa, xóa địa điểm |
| Lần chạy (`/runs`) | Xem danh sách | Xem danh sách | Thêm form tạo lần chạy | Như Operator |
| Chi tiết lần chạy (`/runs/:id`) | Xem, phát lại, tải CSV/JSON | Như Viewer | Như Viewer | Như Viewer |
| So sánh (`/compare`) | Xem | Xem | Xem | Xem |
| Camera (`/cameras`) | Không vào được | Xem hình ảnh và số đếm | Thêm nút bật/tắt xem trước | Thêm, sửa, xóa camera, tải video, tab "Vẽ vùng ROI" |
| Kịch bản (`/scenarios`) | Không vào được | Không vào được | Xem pha, file sự kiện, nút "Sự kiện mới" | Như Operator |
| Cấu hình LLM (`/settings`) | Không vào được | Chỉ xem | Chỉ xem | Thêm, sửa, xóa, Kiểm tra |
| Người dùng (`/users`) | Không vào được | Không vào được | Không vào được | Toàn quyền |

Như vậy giao diện có **11 trang** (11 file trong `frontend/src/pages/`) và 11 route, cộng một route `*` báo "Không tìm thấy trang".

### 5.4 Mã hóa API key (Fernet)

- `SecretBox` (`backend/app/security.py`) mã hóa API key bằng Fernet trước khi ghi vào `llm_profiles.api_key_encrypted`.
- Khóa lấy từ `FERNET_KEY`; nếu để trống thì **suy ra từ `JWT_SECRET`** (SHA-256 của `"smartlight:" + JWT_SECRET`). Hệ quả: đổi `JWT_SECRET` khi `FERNET_KEY` trống thì mọi API key đã lưu không giải mã được nữa (lỗi "Cannot decrypt API key"), phải nhập lại.
- API chỉ trả `api_key_hint` (dấu "…" cộng 4 ký tự cuối). Test `test_api_key_encrypted_at_rest` kiểm tra DB không chứa key dạng rõ.
- Key chỉ được giải mã trong `RunManager._start()` để truyền cho `LLMSettings` của lần chạy.

### 5.5 Các biện pháp khác đã có

- File sự kiện: tên chỉ gồm `[A-Za-z0-9_-]`; đường dẫn bị giới hạn trong `scenarios/<kịch bản>/events`, nên không đọc hay ghi được ra ngoài (test tham số hóa với `../../etc/passwd`).
- Admin không tự hạ quyền hay tự khóa mình, nên hệ thống không bị mất admin cuối cùng theo cách này.
- Tài khoản bị khóa không đăng nhập được, và token cũ của tài khoản đó lập tức trả 401.
- Route SPA fallback trong `main.py` chỉ phục vụ file nằm trong `frontend/dist` (kiểm tra `dist.resolve() in target.parents`).
- **Che tài khoản trong link camera** (sửa ngày 17/12/2026): `redact_credentials()` và `_out(camera, ctx, user)` trong `backend/app/api/cameras.py` thay phần `user:pass` của `uri` bằng `***` khi người gọi không phải admin (ví dụ `rtsp://***@host:554/path`). Admin vẫn thấy link đầy đủ để sửa. Test: `test_camera_login_in_the_link_is_only_shown_to_admins`.
- **Tải video lên an toàn:** chỉ admin; danh sách đuôi cho phép; tên file có tiền tố uuid và không thoát được khỏi `VIDEOS_DIR/uploads`; giới hạn dung lượng; file không giải mã được bị xóa (mục 4.2).
- API không bao giờ trả `password_hash` (có test kiểm tra).
- Lỗi một camera hoặc LLM không làm dừng mô phỏng (NFR-07).

### 5.6 Lưu ý bảo mật khi triển khai

**Bắt buộc trước khi cho người khác dùng:**

1. Đổi `JWT_SECRET` thành chuỗi ngẫu nhiên dài. Giá trị mặc định là `change-me`; ai biết giá trị này có thể tự ký token cho `sub` của admin.
2. Đặt `FERNET_KEY` riêng (`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`) và sao lưu nó. Mất khóa là mất mọi API key đã lưu.
3. Đổi mật khẩu admin. Mặc định là `admin` / `admin123`; `ADMIN_PASSWORD` chỉ dùng khi DB còn trống, nên nếu DB đã có admin thì đổi ở trang *Người dùng*.
4. Không commit `.env`, `smartlight.db`, API key (đã có trong `.gitignore`).

**Giới hạn hiện tại, cần biết:**

- Ứng dụng chỉ chạy **HTTP**, chưa có TLS. Mật khẩu và token đi dạng rõ trên mạng. Chỉ nên dùng trong **mạng LAN tin cậy**. Nếu cần ra Internet thì đặt sau reverse proxy có HTTPS (ví dụ Caddy, nginx) hoặc dùng VPN; không nên mở cổng 8000 thẳng ra Internet.
- Token nằm trong URL (`?token=`) có thể lưu vào lịch sử trình duyệt hoặc log proxy. Chấp nhận được trong LAN; triển khai công khai nên dùng cookie HttpOnly.
- Token lưu trong `localStorage` có thể bị đọc nếu giao diện dính lỗi XSS.
- Chưa có giới hạn số lần đăng nhập sai (không tìm thấy cơ chế rate limit nào trong `backend/`). Không có thu hồi token phía server ngoài việc khóa tài khoản.
- Lỗi lộ tài khoản camera trong `uri` (Viewer thấy được `rtsp://user:pass@...`) được phát hiện khi viết bản đầu của báo cáo và **đã sửa ngày 17/12/2026** (mục 5.5). Mật khẩu camera vẫn được lưu dạng rõ trong cột `cameras.uri` của DB, không mã hóa như API key LLM; ai có file `smartlight.db` vẫn đọc được.
- Admin nhập được đường dẫn file bất kỳ trên máy chủ cho camera `video_file`, và `POST /llm-profiles/{id}/test` gọi tới `base_url` bất kỳ. Cả hai chỉ dành cho admin, nên chấp nhận được với giả định admin là người tin cậy.
- File video tải lên chiếm ổ đĩa máy chủ (tối đa 2 GB mỗi file theo mặc định) và hiện chưa có chức năng xóa từ giao diện; cần dọn thư mục `data/videos/uploads` bằng tay.

---

## 6. Triển khai

### 6.1 Ba vai trò máy: server, client, dev

| | **Server** (máy chủ, ví dụ PC ở nhà có RTX 5060 Ti) | **Client** (máy người dùng) | **Dev** (máy lập trình) |
|---|---|---|---|
| Chạy gì | `uvicorn backend.app.main:app --host 0.0.0.0 --port 8000`: API, WebSocket, MJPEG **và** giao diện đã build (`frontend/dist`) | Chỉ trình duyệt: `http://<IP-máy-chủ>:8000` | `uvicorn ... --reload` + `npm run dev` (Vite ở cổng 5173, proxy `/api`, `/ws` sang 8000) |
| Cần cài | Python 3.11, `backend/requirements.txt`; tùy chọn: PyTorch CUDA + `vision/requirements-model.txt` (model), `requirements-sim.txt` (SUMO) | Không cần cài gì | Python, Node.js 20, `backend/requirements-dev.txt` (pytest, ruff...), `npm install` |
| Dữ liệu | `smartlight.db`, `results/`, `models/*.pt`, `data/videos/` (video và ảnh tham chiếu), `.env` | Không có (token trong `localStorage`) | DB riêng để thử |
| Camera | Pipeline chạy trên server; file video nằm **trên server** (chép sẵn, hoặc admin tải lên từ client); camera IP phải truy cập được **từ server** | Xem ảnh MJPEG từ server; admin tải video từ máy mình lên server hoặc nhập link camera mạng qua trang Camera | Thường dùng camera `mock` |
| Giao diện thấy gì | — | Theo vai trò tài khoản (mục 5.3) | Như client, cộng Swagger UI `/docs` |

Giao diện client và server là **cùng một ứng dụng web**; khác nhau chỉ ở vai trò tài khoản đăng nhập. Không có bản cài riêng cho client.

```mermaid
flowchart LR
    subgraph LAN["Mạng LAN"]
        subgraph Server["Máy chủ Windows 11 (RTX 5060 Ti)"]
            UV["uvicorn :8000<br/>FastAPI + frontend/dist"]
            DB[("smartlight.db")]
            GPU["CameraPipeline + YOLO<br/>(PyTorch CUDA cu128)"]
            SUMO["SUMO + TransSimHub<br/>(SIM_MODE=real, tùy chọn)"]
            FS[("models/*.pt<br/>data/videos/")]
            UV --- DB
            UV --- GPU
            UV --- SUMO
            GPU --- FS
        end
        C1["Client: trình duyệt<br/>Admin / Operator / Viewer"]
        C2["Client: điện thoại<br/>(giao diện 390px)"]
        IPC["Camera IP<br/>RTSP / HTTP"]
        C1 -- "HTTP :8000 REST + WS + MJPEG" --> UV
        C2 -- "HTTP :8000" --> UV
        IPC -- "rtsp:// (server kéo luồng)" --> GPU
    end
    LLM[["Dịch vụ LLM trên Internet<br/>(OpenAI, DeepSeek, Gemini...)"]]
    OSM[["tile.openstreetmap.org<br/>(nền bản đồ)"]]
    UV -- "HTTPS" --> LLM
    C1 -. "trình duyệt tải ảnh nền" .-> OSM
    subgraph Dev["Máy dev"]
        Vite["npm run dev :5173<br/>proxy /api, /ws"] --> UVd["uvicorn --reload :8000"]
    end
    Dev -- "git push / PR" --> GH[["GitHub + CI Actions"]]
    GH -- "git pull" --> Server
```

### 6.2 Cài đặt máy chủ trên Windows

Các lệnh dưới đây chạy trong PowerShell, tại thư mục gốc repo (`README_DOAN.md` mục 9, đã kiểm chứng trên Windows 11, Python 3.11, Node 20):

```powershell
git clone https://github.com/binhhu1602/vehicle-supervisor-with-LLM-.git LLM-Assisted-Light
cd LLM-Assisted-Light
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item .env.example .env        # rồi sửa JWT_SECRET, FERNET_KEY, ADMIN_PASSWORD (mục 5.6)
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

`frontend/dist` cần có sẵn để backend phục vụ giao diện. Nếu chưa có thì build một lần bằng Node 20: `cd frontend; npm ci; npm run build`.

Để máy khác trong LAN truy cập được:

- Chạy uvicorn với `--host 0.0.0.0`. Mặc định uvicorn chỉ nghe `127.0.0.1`.
- Mở cổng 8000 trên Windows Firewall cho mạng **Private**, ví dụ (PowerShell quyền Administrator): `New-NetFirewallRule -DisplayName "SmartLight 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private`.
- Đặt IP cố định cho máy chủ, hoặc giữ chỗ DHCP trên router, để client luôn dùng một địa chỉ.
- `CORS_ORIGINS` chỉ cần khi chạy Vite dev server; ở chế độ triển khai, giao diện và API cùng nguồn (cùng cổng 8000).
- Máy chủ phải bật khi có người dùng. Nên tắt chế độ ngủ của Windows.

Chạy SUMO thật (tùy chọn): `pip install -r requirements-sim.txt`, rồi trong `.env` đặt `SIM_MODE=real` và `SUMO_HOME=<kết quả của python -c "import sumo; print(sumo.SUMO_HOME)">`. Trên Windows, backend nạp `libsumo` trước SQLite (`preload_libsumo` trong `main.py`) để tránh lỗi "DLL load failed while importing _libsumo".

### 6.3 GPU (RTX 5060 Ti)

RTX 5060 Ti thuộc thế hệ Blackwell, nên cần bản PyTorch build với **CUDA 12.8 trở lên** (ví dụ chỉ mục `cu128` hoặc `cu130`). Bản PyTorch build với CUDA cũ hơn không chạy được trên GPU này.

**Cách nhanh (thêm ngày 17/12/2026):** script `vision/setup_gpu.ps1` làm các bước sau:

1. Đọc phiên bản driver bằng `nvidia-smi`. Driver ≥ 580 thì cài bản `cu130` (PyTorch 2.14); driver ≥ 570 thì cài bản `cu128` (PyTorch 2.11).
2. Cài `ultralytics` mà không kéo theo `opencv-python`, nên không xung đột với `opencv-python-headless`.
3. Chạy đo tốc độ model đường phố trên GPU.

Ngoài ra, cấu hình camera không còn ép `device: cpu`, nên pipeline tự dùng GPU khi có. **Chưa kiểm chứng:** script chưa được chạy trên máy RTX 5060 Ti, vì máy đó không ở cùng chỗ với nhóm khi viết báo cáo.

**Cách thủ công**, theo `vision/requirements-model.txt`: cài PyTorch **trước**, sau đó mới cài `ultralytics`:

```powershell
.\.venv\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
.\.venv\Scripts\python.exe -m pip install -r vision\requirements-model.txt     # ultralytics>=8.3, lap>=0.5
.\.venv\Scripts\python.exe -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
.\.venv\Scripts\python.exe -m vision.check_detector anh_nga_tu.jpg --out ket_qua.jpg
```

**Xung đột OpenCV.** Backend dùng `opencv-python-headless`; `ultralytics` kéo theo `opencv-python`. Cả hai gói cùng cung cấp module `cv2`, cài chồng lên nhau sẽ gây lỗi. Sau khi cài, nên kiểm tra `pip list` chỉ còn `opencv-python-headless`. Nếu `opencv-python` đã bị kéo vào thì gỡ nó và cài lại bản headless (`pip uninstall -y opencv-python`, rồi `pip install --force-reinstall opencv-python-headless`). Ngày 16/12/2026, nhóm cài trên máy CPU theo hướng không để `opencv-python` vào môi trường.

Sau khi cài: camera chọn bộ nhận diện `custom`; `detector_options.device` để trống thì tự dùng GPU nếu có; có thể đặt `"half": true` để chạy FP16. Video HD nên đặt `"imgsz": 960`.

Hiệu năng (mục 7.5): nhóm đo khoảng 17 ms/khung cho bước nhận diện trên RTX 5060 Ti, toàn pipeline (nhận diện, chống rung, vẽ, mã hóa JPEG) khoảng 76 ms/khung, tức khoảng 10 fps thực tế. Trên máy chỉ có CPU, camera trong ứng dụng chạy khoảng 1–1,5 fps.

### 6.4 Docker

```bash
docker compose up --build                                  # mock, http://localhost:8000
INSTALL_SUMO=true SIM_MODE=real docker compose up --build  # thêm SUMO
docker build -t smartlight --build-arg INSTALL_MODEL=true . # thêm model (PyTorch CPU)
```

- `Dockerfile` có hai giai đoạn: `node:20-alpine` build giao diện, rồi `python:3.11-slim` chạy uvicorn. Dữ liệu (`smartlight.db`, `results/`) nằm ở volume `/data`.
- Image **không** chép `models/` và `data/videos/`; phải mount (`./models:/app/models:ro`, `./data/videos:/app/data/videos:ro`, có sẵn dòng gợi ý trong `docker-compose.yml`).
- `INSTALL_MODEL=true` cài **PyTorch CPU**. Image hiện chưa hỗ trợ GPU NVIDIA; muốn dùng RTX 5060 Ti thì chạy trực tiếp trên Windows (mục 6.3).
- **Chưa kiểm chứng:** theo handoff A0, chưa build thử Docker trên máy nào của nhóm (máy phát triển không có Docker).

---

## 7. Kiểm thử

### 7.1 Chiến lược

| Mức | Công cụ | Phạm vi | Chạy ở CI |
|---|---|---|---|
| Unit | pytest, Vitest | Bộ đếm ROI, đếm qua vạch, chống rung, detector, controller, reducer WebSocket, tiện ích giao diện | Có |
| Tích hợp (service) | pytest + `FakeEnv` + `FakeLLM` | `SimulationSession` với môi trường giả: pause/stop/override, cảnh báo, LLM lỗi, chế độ camera | Có |
| Tích hợp (API) | pytest + FastAPI `TestClient` | Endpoint, phân quyền, WebSocket, lưu DB, xem trước camera | Có |
| Hợp đồng | jsonschema, `export_openapi --check`, `openapi-typescript` | Mọi message WS khớp schema; `openapi.json` và `schema.d.ts` khớp code | Có |
| Hệ thống (SUMO thật) | pytest `-m sumo` | Max-Pressure trên SUMO thật (3way, 4way), API ở `SIM_MODE=real`, CLI gốc vẫn chạy | Có (không chặn merge) |
| End-to-end giao diện | Playwright (chạy tay) | Đăng nhập → tạo lần chạy → giám sát → ép pha → camera/ROI → chi tiết → so sánh → điện thoại | Không |

**Marker pytest** (`pytest.ini`): `sumo` (cần SUMO + TransSimHub + `SUMO_HOME`), `llm` (cần API key thật), `model` (cần trọng số và `ultralytics`). Test `model` còn có `skipif`, nên tự bỏ qua khi thiếu trọng số, thư viện hoặc video. CI (`.github/workflows/ci.yml`) có 3 job: `python` (ruff, kiểm tra OpenAPI, `pytest -m "not sumo and not llm"` kèm coverage), `sumo` (`continue-on-error: true`), `frontend` (`gen:api` + `git diff --exit-code`, lint, test, build).

### 7.2 Số lượng test (đếm tĩnh từ mã nguồn, 17/12/2026)

| File | Hàm test | Ghi chú |
|---|---:|---|
| `backend/tests/test_auth_users.py` | 9 | |
| `backend/tests/test_locations.py` | 4 | |
| `backend/tests/test_resources.py` | 9 | |
| `backend/tests/test_run_lifecycle.py` | 6 | |
| `backend/tests/test_runs.py` | 8 | 1 hàm tham số hóa 4 trường hợp → 11 ca |
| `backend/tests/test_ws.py` | 3 | |
| `backend/tests/test_real_sumo.py` | 1 | `sumo` |
| `backend/tests/test_permissions.py` | 9 | Kiểm thử phân quyền cho cả 43 thao tác REST; có tham số hóa nên số ca lớn hơn nhiều (mục 7.6) |
| `backend/tests/test_camera_uploads.py` | 6 | Tải video lên, link camera mạng |
| `la_light/service/tests/test_session.py` | 14 | 1 hàm tham số hóa 4 bộ điều khiển × 2 kịch bản → 21 ca |
| `la_light/service/tests/test_session_sumo.py` | 2 | `sumo`; tham số hóa 3way/4way → 3 ca |
| `vision/tests/test_vision.py` | 12 | 1 hàm tham số hóa 2 trường hợp → 13 ca |
| `vision/tests/test_custom_detector.py` | 8 | 2 ca `model` |
| `vision/tests/test_line_counting.py` | 14 | 1 ca `model` (cần video IMG_9472, không có trong repo) |
| `frontend/src/test/frontend.test.tsx` | 8 | Vitest |
| `frontend/src/test/map.test.tsx` | 9 | Vitest |

Bảng trên đếm số **hàm** test. Số **ca** thực tế lớn hơn vì có tham số hóa:

- Trước khi có `test_permissions.py` và `test_camera_uploads.py`, bộ mock (`-m "not sumo and not llm"`) có 98 ca: backend 42, service 21, vision 35 (trong đó 3 ca `model`). Con số này khớp với lần chạy 97 đạt, 1 bỏ qua (mục 7.5).
- Sau khi thêm hai file trên, bộ mock đầy đủ chạy được **152 đạt, 1 bỏ qua** ngày 17/12/2026 (mục 7.5). Số ca không suy ra được bằng đếm tĩnh, vì `test_permissions.py` tham số hóa theo bảng quyền.
- Bộ SUMO có 4 ca; frontend có 17 ca Vitest.

### 7.3 Ca kiểm thử theo yêu cầu

Bảng đầy đủ ở `project_docs/test_plan.md` mục 3. Một số ca tiêu biểu:

| Yêu cầu | Ca kiểm thử | Kỳ vọng |
|---|---|---|
| FR-01 | `test_auth_users.py::test_login_wrong_password`, `test_requires_token`, `test_roles`, `test_admin_cannot_lock_self` | Sai mật khẩu → 401; Viewer gọi API quản trị → 403; tài khoản khóa → 403 khi đăng nhập |
| FR-02 | `test_resources.py::test_llm_profile_crud_hides_key`, `test_api_key_encrypted_at_rest` | Không trả `api_key`; DB không chứa key dạng rõ |
| FR-07 | `test_ws.py` (3 ca) | Message khớp schema; client vào muộn nhận snapshot; token sai → 4401 |
| FR-09 | `test_runs.py::test_pause_resume_override_stop`, `test_override_applies_to_decisions` | Đúng N bước `manual_override`; nhật ký có 2 dòng |
| FR-10 | `test_session.py::test_llm_api_error_falls_back_to_mp` | Mọi bước `traditional_fallback` = pha MP; có `LLM_FALLBACK` |
| NFR-06 | `test_session_sumo.py::test_cli_still_runs` | `run_fixtime.py` vẫn chạy |

### 7.4 Kết quả chính thức gần nhất trong `project_docs/test_plan.md` (06/12/2026)

| Bộ | Kết quả |
|---|---|
| Python, mock (`-m "not sumo and not llm"`) | 63/63 đạt |
| Python, SUMO thật (`-m sumo`) | 4/4 đạt |
| Frontend Vitest | 8/8 đạt |
| `ruff check` + `ruff format --check` | sạch |
| ESLint + `tsc --noEmit` | sạch |
| `export_openapi --check` | khớp |
| E2E Playwright (Chromium headless, 1500px và 390px) | đủ luồng, 0 lỗi console |
| Độ phủ (mock) | 91% tổng (`backend/app/api` 82–100%, `services` 90–96%, `la_light/service` 86–99%, `vision` 76–100%) |

Từ sau ngày 06/12, số test đã tăng (T30 model, T31 video, T36 đếm vạch, T47 bản đồ, sửa `RunManager`), nhưng `test_plan.md` chưa được cập nhật. Các lỗi tìm thấy khi kiểm thử (B1–B4: chuỗi pha khác nhau do `--random`, MP chế độ camera khác lõi ở 3way, trùng mã làn mock, lỗi DLL libsumo) và cách sửa ghi ở `test_plan.md` mục 5.

### 7.5 Kết quả kiểm tra trong phiên làm việc 15–17/12/2026

| Ngày | Nội dung | Kết quả |
|---|---|---|
| 15/12 | Kéo nhánh `main` trên GitHub (đã bị force-push); commit mới `bb3d760` thêm trọng số `models/yolo12m_street_v5.pt` và `models/traffic_best.pt` vào repo | Clone về là có model, không phải chép tay |
| 15–16/12 | Chạy ứng dụng ở **mock**: đăng nhập; chạy Max-Pressure trên 4way `special_vehicles_accident` (120 s); xem trang Giám sát, Bản đồ, So sánh | Mọi trang hoạt động. Bảng kết quả hiện 420/420 xe hoàn thành, thời gian chờ trung bình 20,4 s. **Lưu ý:** ở mock đây là số liệu giả do `MockSession._fake_metrics()` sinh ra (luôn 420 xe, thời gian chờ ≈ 21 s ± 1 với Max-Pressure). Số liệu này chỉ chứng minh luồng chạy, không phản ánh hiệu quả điều khiển |
| 16/12 | Máy chỉ có CPU (GPU tích hợp AMD): cài PyTorch bản CPU và `ultralytics`, không để `opencv-python` vào môi trường (xung đột `cv2` với `opencv-python-headless`) | Model nhận diện được 23 xe trên một khung của video giữ riêng IMG_9472. Camera video trong ứng dụng chạy khoảng 1–1,5 fps trên CPU (so với khoảng 17 ms/khung cho bước nhận diện trên RTX 5060 Ti theo số đo của nhóm) |
| 16/12 | **Phát hiện và sửa lỗi ROI.** Video IMG_9472 quay cầm tay nên khung hình bị lia và zoom; ROI cố định trôi khỏi mặt đường | Sửa bằng cấu hình camera: chọn ảnh tham chiếu là **khung 390**, bật `stabilize` với ảnh đó, vẽ lại ROI trên ảnh tham chiếu, đặt `imgsz: 960` |
| 17/12 | **Phân tích xe đỗ.** 153 khung (1 khung/giây), tọa độ đã chống rung về ảnh tham chiếu. Chỉ 3 xe đứng yên quá 30 s: SUV trắng đỗ ở lề phải (68 s, nằm **trong** ROI `-E1--s` nên bị đếm nhầm); xe máy trên vỉa hè trái (ngoài ROI); ô tô dừng sát dải phân cách (đang ở làn xe chạy, vẫn đếm) | **Quyết định:** không lọc xe "không di chuyển", vì xe dừng đèn đỏ chính là hàng chờ bộ điều khiển cần biết. Thay vào đó, ROI chỉ phủ làn xe chạy: cạnh ngoài ROI phải đổi thành (0,69; 0,43) → (1,0; 0,76) trên ảnh tham chiếu. Kết quả: loại 74/77 lần phát hiện SUV đỗ, giữ 99,7% (1 852/1 858) lần phát hiện xe đang chạy |
| 17/12 | Sửa `annotate()` trong `vision/pipeline.py`: hộp được đếm màu đỏ, hộp ngoài mọi ROI màu xám mảnh. Thêm test `test_annotation_greys_out_boxes_outside_every_roi` | Bộ test mock lúc đó: **97 đạt, 1 bỏ qua** |
| 17/12 | **Kiểm thử phân quyền toàn diện** `backend/tests/test_permissions.py` (chi tiết ở mục 7.6) | Không có lỗ hổng phân quyền ở các route hiện có |
| 17/12 | **Sửa lỗi lộ tài khoản camera**: `redact_credentials()` trong `backend/app/api/cameras.py` | Người không phải admin thấy `rtsp://***@host:554/path`; test `test_camera_login_in_the_link_is_only_shown_to_admins` đạt |
| 17/12 | **Tải video lên từ giao diện** (`POST /api/cameras/videos` + form ở trang Camera). Thử bằng trình duyệt thật: tải một clip 20 s, 1280×720 | Camera được tạo; xem trước nhận diện khoảng 16 xe/khung. Test: `backend/tests/test_camera_uploads.py` |
| 17/12 | **Link camera mạng**: nguồn `rtsp` nhận `rtsp://`, `rtsps://`, `http://`, `https://`; link khác (ví dụ `file://`) trả 400 `CAMERA_URI_INVALID` | Kiểm bằng test; **chưa thử với camera IP thật** (không có thiết bị) |
| 17/12 | Thêm `vision/setup_gpu.ps1`; cấu hình camera bỏ `device: cpu` (tự dùng GPU) | Chưa chạy trên máy RTX 5060 Ti |
| 17/12 | Sinh lại contract (`contracts/openapi.json`, `frontend/src/api/schema.d.ts`), chỉ thêm, không đổi trường cũ | `export_openapi` khớp |
| 17/12 | Chạy lại toàn bộ kiểm tra | Bộ mock đầy đủ `pytest -m "not sumo and not llm"`: **152 đạt, 1 bỏ qua** (chạy lại sau khi thêm test che tài khoản camera). Frontend: lint sạch, **17/17** Vitest đạt, build thành công. `ruff` sạch |

Ghi chú về các thay đổi trên:

- **Toàn bộ thay đổi ngày 16–17/12** (pipeline, test, phân quyền, tải video, che tài khoản, script GPU, contract sinh lại) đang nằm trong cây làm việc, **chưa commit** tại thời điểm viết báo cáo.
- Bộ mock đầy đủ đã được chạy lại sau khi thêm test che tài khoản camera: 152 đạt, 1 bỏ qua (17/12/2026).
- Cấu hình camera (ROI, `detector_options`) lưu trong `smartlight.db`. Ảnh tham chiếu và video nằm trong `data/videos/`. Cả DB và `data/videos/` đều nằm trong `.gitignore`, nên máy khác muốn tái tạo camera demo phải chép các file này hoặc cấu hình lại.
- Handoff A2 ngày 12/12 ghi ảnh tham chiếu `data/videos/street_9472_ref.jpg` là khung 1500; phiên ngày 16/12 chuyển sang khung 390. Báo cáo này không kiểm tra được file `.jpg` hiện có trên đĩa là khung nào; nhóm cần thống nhất và ghi lại trong handoff A2.

### 7.6 Kiểm thử phân quyền toàn diện (`backend/tests/test_permissions.py`, 17/12/2026)

Test đọc một bảng `PERMISSIONS` khai báo quyền cho từng thao tác, rồi đối chiếu bảng này với schema OpenAPI do ứng dụng sinh ra. Nếu một route mới không có dòng khai báo quyền thì test **thất bại**, nên mọi endpoint thêm sau này đều buộc phải được kiểm tra quyền. Hiện bảng phủ cả **43 thao tác REST**, kể cả `POST /cameras/videos`.

Các nội dung được kiểm:

| Nhóm | Kiểm tra |
|---|---|
| Thiếu hoặc sai xác thực | Mọi route (trừ 2 route công khai) trả 401 khi không có token, khi token sai, và khi dùng `Basic` auth thay cho `Bearer` |
| Sai vai trò | Mọi vai trò không được phép nhận 403; vai trò được phép **không bao giờ** nhận 401 hay 403 |
| Token giả mạo | Token ký bằng secret khác, token hết hạn và token `alg: none` đều bị từ chối |
| Vai trò đọc từ DB | Token tự ghi `role: admin` cho tài khoản viewer vẫn bị 403; hạ vai trò có hiệu lực ngay với token đã cấp |
| Tài khoản bị khóa | 401 khi gọi API bằng token cũ; 403 `USER_DISABLED` khi đăng nhập |
| Lộ dữ liệu | `password_hash` không bao giờ có trong phản hồi; tài khoản trong link camera chỉ hiện với admin (`test_camera_login_in_the_link_is_only_shown_to_admins`) |
| WebSocket | Đóng kết nối mã 4401 khi không có token hoặc token sai |

**Kết quả: không có lỗ hổng phân quyền ở các route hiện có.** Lỗi lộ tài khoản camera (lộ dữ liệu, không phải lỗi kiểm tra vai trò) đã được sửa (mục 5.5).

### 7.7 Chưa kiểm thử

- Bộ điều khiển LLM với **API thật** (`-m llm`, task T46): chưa có kết quả. Logic mới chỉ được kiểm bằng `FakeLLM`.
- Luồng **camera thật → LLM thật** ở `SIM_MODE=real`: có test với LLM giả (`test_camera_mode_mp_and_llm_snapshot`), chưa chạy với LLM thật.
- Link camera mạng (RTSP/HTTP/HLS) với **camera IP thật**: chỉ kiểm bằng test, vì nhóm không có thiết bị. `sumo_screenshot` với SUMO-GUI thật: chưa thử.
- `vision/setup_gpu.ps1` và tốc độ trên RTX 5060 Ti: chưa chạy trên máy đó; số liệu 17 ms/khung là số đo cũ của nhóm.
- Docker image: chưa build thử.
- Bộ test SUMO (`-m sumo`): không chạy lại trong phiên 15–17/12.
- Bộ mock đầy đủ sau khi thêm test che tài khoản camera: mới chạy lại phần backend.

---

## 8. Quản lý dự án

### 8.1 Vai trò các agent

Dự án tổ chức theo mô hình "đa agent": mỗi vai trò có thể là một AI agent hoặc một thành viên, một người có thể giữ nhiều vai. `README_DOAN.md` là nguồn sự thật duy nhất; `AGENTS.md` yêu cầu mọi agent đọc nó trước khi làm việc.

| Agent | Sở hữu | Trách nhiệm |
|---|---|---|
| **A0** Lead / Integrator | `README_DOAN*.md`, `AGENTS.md`, `contracts/`, Docker, `.env.example`, `.github/`, `.gitignore`, `pytest.ini`, `ruff.toml` | Contract, CI, review và merge, xử lý xung đột, kiểm thử tích hợp |
| **A1** Core / Simulation | `la_light/**`, `scenarios/**` (không sửa `run_*.py`, `analyze_tsc_results.py`) | Session, bộ điều khiển, mock, camera cho LLM; không đổi hành vi `la_light/env`, `la_light/llm` |
| **A2** Vision | `vision/**` | Nguồn hình, bộ nhận diện, ROI, pipeline, gắn model của nhóm (T30) |
| **A3** Backend | `backend/**` | API, DB, xác thực, `RunManager`, `CameraService`, báo cáo |
| **A4** Frontend | `frontend/**` | Giao diện; kiểu REST **sinh** từ OpenAPI |
| **A5** QA / Docs | `project_docs/**` (trừ handoff của agent khác), e2e | SRS, UML, kế hoạch kiểm thử, hướng dẫn sử dụng |

### 8.2 Bảng task

| ID | Owner | Task | Trạng thái |
|---|---|---|---|
| T01–T03 | A0 | Contracts, khung repo + Docker, CI | Xong |
| T04 | A5 | SRS, sơ đồ use case | Xong |
| T10, T20, T22 | A1 | `MockSession`; `SimulationSession` + bộ điều khiển; pause/resume/stop/override an toàn luồng | Xong |
| T11–T13, T23, T24 | A3 | FastAPI + DB; JWT 3 vai trò; `RunManager`, `/runs`, WebSocket; `SIM_MODE=real`; cấu hình LLM và API kịch bản | Xong |
| T14, T15, T25, T26 | A4 | Khung frontend; trang Giám sát; Lần chạy, Chi tiết, LLM, Người dùng, Kịch bản; ép pha và cảnh báo | Xong |
| T16, T31, T32 | A2 | Camera giả lập + `LaneCounter`; nguồn video/RTSP/SUMO; `occupancy_est` | Xong |
| T21 | A1 | Viết lại `run_*.py` dùng session | **Không làm**, để giữ nguyên CLI nghiên cứu (NFR-06) |
| T30 | A2 (nhóm) | Gắn model nhận diện đã train vào `vision/custom_detector.py` | Xong (08/12; model V5 ngày 12/12) |
| T33 | A1 | Đưa camera vào LLM (`camera`, `fused`, tool mới) | Xong |
| T34, T35 | A3, A4 | `/cameras`, ROI, xem trước, MJPEG; trang Camera vẽ ROI | Xong |
| T36 | A2 | Đếm qua vạch, chống rung, model V5 (commit `91e1343`) | Xong (chưa có trong bảng task của `README_DOAN.md`) |
| T40, T41 | A3, A4 | So sánh, xuất CSV/JSON; trang So sánh | Xong |
| T42 | A5 | UML (lớp, tuần tự, ERD, thành phần) | Xong (file `.puml`; còn xuất PNG) |
| T43, T44 | A5 | Kế hoạch kiểm thử; hướng dẫn sử dụng | Xong (còn chèn ảnh chụp màn hình) |
| T45 | A0 | Kiểm thử tích hợp cuối | Xong (Docker chưa build thử) |
| T46 | A1 | Thực nghiệm LLM thật so với MP và FixTime | **Còn lại**, tùy chọn; cần API key |
| T47 | A3, A4 | Bản đồ giao thông: `/locations`, trang Bản đồ | Xong |
| (mới) | A3, A4 | Tải video lên và thêm link camera mạng từ giao diện | Xong 17/12 (chưa commit; chưa thử với camera IP thật) |
| (mới) | A3/A5 | Test phân quyền toàn diện `test_permissions.py`, sửa lỗi lộ tài khoản camera | Xong 17/12 (chưa commit) |
| (mới) | A2 | Script cài GPU `vision/setup_gpu.ps1` | Xong 17/12 (chưa commit; chưa chạy trên RTX 5060 Ti) |

### 8.3 Quy trình làm việc

1. **Trước task:** `git pull` nhánh `main`; đọc các mục liên quan của `README_DOAN.md`, `contracts/` và handoff của các agent mình phụ thuộc; ghi `In progress: Txx` vào handoff của mình.
2. **Git:** mỗi task một nhánh `agent/<AGENT_ID>/<TASK_ID>-<slug>`; commit dạng `[T30] Plug trained detector into CustomDetector`; PR nhỏ, mỗi PR một task; rebase lên `main` trước khi mở PR; **không force-push lên `main`**; A0 merge khi CI xanh.
3. **Handoff:** mỗi agent chỉ ghi vào `project_docs/handoff/<AGENT_ID>.md`, gồm các mục `Done`, `In progress`, `Blocked`, `Requests to others`, `Notes for consumers`.
4. **Quy tắc bắt buộc:** chỉ sửa trong vùng sở hữu; không sửa `README.md`, `run_*.py`, `la_light/env`, `la_light/llm`, `contracts/openapi.json`, `schema.d.ts` bằng tay; không commit `.env`, API key, DB, video lớn; tính năng mới phải chạy được ở mock và có test.
5. **Definition of Done:** đạt mục tiêu và có test, CI xanh; chạy được ở mock; khớp contract; không có bí mật hay file lớn trong commit; đã cập nhật handoff.

### 8.4 Quy trình thay đổi contract

1. Agent ghi yêu cầu vào handoff, gửi `@A0`, kèm lý do và đề xuất cụ thể.
2. A0 sửa trong **một PR riêng**:
   - REST: sửa `backend/app/schemas.py` → `python -m backend.scripts.export_openapi` → `cd frontend && npm run gen:api`.
   - WebSocket: sửa `contracts/ws_messages.schema.json`, `frontend/src/api/types.ts` và `README_DOAN.md` mục 5.
3. Ưu tiên **thêm trường tùy chọn**; không đổi tên hay xóa trường đang dùng.

Ví dụ đã áp dụng: endpoint tải video lên (17/12) đi qua bước 2, gồm xuất lại `openapi.json` và sinh lại `schema.d.ts`, với thay đổi chỉ thêm. Ví dụ đang chờ: A2 yêu cầu thêm `line_count`, `line_classes`, `flow_per_min` vào schema WebSocket.

### 8.5 Đánh giá việc tuân thủ quy trình

Phần này ghi trung thực để giảng viên đánh giá:

- Lịch sử git thực tế có 8 commit của nhóm, phần lớn đẩy thẳng lên `main` và có kích thước lớn. Ví dụ `1bc802f` thay đổi 123 file, thêm 22 232 dòng. Như vậy quy tắc "mỗi task một nhánh, PR nhỏ" chưa được áp dụng đầy đủ trên GitHub.
- Nhánh `main` trên GitHub đã bị force-push (phiên 15/12 phải kéo lại; repo có các nhánh sao lưu `backup/local-main-2026-12-15`, `backup/old-main`), trái với quy tắc ở mục 8.3.
- Các commit `[T31]`, `[T36]` theo đúng quy ước đặt tên. File handoff được cập nhật đều, đặc biệt A2 và A3 ghi rõ quyết định và yêu cầu chéo.

---

## 9. Kết quả, hạn chế và hướng phát triển

### 9.1 Kết quả đạt được

- Ứng dụng web hoàn chỉnh: **43 thao tác REST** + 1 WebSocket, **11 trang** giao diện tiếng Việt, responsive, 4 vai trò phân quyền ở cả backend và frontend.
- **Phân quyền đã được kiểm chứng toàn diện** (17/12): `test_permissions.py` phủ cả 43 thao tác và tự thất bại khi có route chưa khai báo quyền. Không có lỗ hổng phân quyền; lỗi lộ tài khoản trong link camera đã được sửa.
- **Admin thêm được nguồn camera thật từ máy client:** tải file video từ máy mình lên máy chủ (đã thử bằng trình duyệt: clip 20 s 1280×720, nhận diện khoảng 16 xe/khung), hoặc nhập link camera mạng `rtsp://`, `rtsps://`, `http://`, `https://`. Số xe đếm được từ các nguồn này đi vào lần chạy qua `camera_provider.py`; ở `SIM_MODE=real` có cấu hình LLM thì được gửi tới LLM thật để phân tích.
- Có script `vision/setup_gpu.ps1` tự chọn bản PyTorch CUDA theo driver (cu128/cu130) cho GPU RTX 50xx.
- Lõi nghiên cứu LA-Light được giữ nguyên. Lớp `la_light/service` biến vòng lặp CLI thành phiên điều khiển được (tạm dừng, dừng, ép pha an toàn luồng) với 4 bộ điều khiển và cơ chế dự phòng Max-Pressure.
- Pipeline camera chạy được với model YOLO của nhóm (5 lớp, có lớp `emergency`), có chống rung cho camera cầm tay, đếm theo ROI và đếm qua vạch, phân biệt trực quan xe được đếm và xe bị bỏ qua.
- Camera được đưa vào LLM qua tool `get_camera_observation` và hai chế độ `camera`/`fused`.
- Contract-first: OpenAPI sinh từ code, kiểu TypeScript sinh từ OpenAPI, message WebSocket được test với JSON Schema, CI kiểm tra không lệch.
- Kiểm thử: lần đo chính thức 06/12 đạt 63/63 (mock), 4/4 (SUMO), 8/8 (frontend), độ phủ 91%. Ngày 17/12: bộ mock đầy đủ **152 đạt, 1 bỏ qua**; frontend 17/17 Vitest, lint và build sạch; `ruff` sạch.
- Bộ tài liệu CNPM: SRS, kiến trúc, 7 sơ đồ PlantUML, kế hoạch và báo cáo kiểm thử, hướng dẫn sử dụng, handoff.

### 9.2 Hạn chế

1. **LLM trong mock là giả lập.** Ở `SIM_MODE=mock`, quyết định "LLM" là luật (`mock_session.py`); số xe từ camera chỉ đến LLM thật ở `SIM_MODE=real` có cấu hình LLM. Chưa có kết quả thực nghiệm LLM thật (T46).
2. **Chỉ số ở mock là số giả** (`"mock": true`), không dùng để so sánh hiệu quả các bộ điều khiển.
3. **Camera ngoài đời và nút giao SUMO là hai thế giới khác nhau.** Xe trong video IMG_9472 không phải xe trong mạng SUMO `4way`. Ở chế độ `camera`, LLM và Max-Pressure quyết định dựa trên mật độ của video nhưng đèn được áp lên SUMO. Vì vậy chế độ này chỉ minh họa pipeline; khi demo nên dùng `fused` (`README_DOAN.md` mục 12). Hệ thống không điều khiển đèn thật.
4. **Hiệu năng trên CPU thấp** (khoảng 1–1,5 fps), không đủ cho đếm qua vạch (cần ≥ 10 fps). Muốn chạy thực tế cần GPU NVIDIA với PyTorch CUDA 12.8+. Script `vision/setup_gpu.ps1` chưa được chạy trên RTX 5060 Ti.
5. **Camera cầm tay cần chống rung và ROI vẽ trên ảnh tham chiếu.** ROI phải chỉ phủ làn xe chạy, nếu không xe đỗ ở lề sẽ bị đếm (trường hợp SUV trắng). Không lọc xe đứng yên, có chủ ý.
6. **Model:** lỗi chính là nhầm loại xe lớn (truck → car/bus); số lượng và độ chiếm dụng thì tin được hơn. Model phổ thông không nhận ra xe ưu tiên tin cậy, nên xe ưu tiên lấy từ mô phỏng (giả định có V2X).
7. **Triển khai:** chỉ HTTP, token trong URL và `localStorage`, chưa có rate limit đăng nhập; mật khẩu camera lưu dạng rõ trong DB (đã được che khi trả cho người không phải admin) (mục 5.6). Docker chưa build thử, image chưa hỗ trợ GPU.
8. **Một lần chạy tại một thời điểm**, một nút giao mỗi lần chạy (giới hạn của TraCI và phạm vi đồ án).
9. **Tài liệu chưa đồng bộ:** `test_plan.md` vẫn ghi kết quả 06/12 (63 ca); bảng task trong `README_DOAN.md` chưa có T36 và các việc ngày 17/12; schema WebSocket chưa có 3 trường đếm vạch; `.env.example` chưa có `VIDEOS_DIR`, `MAX_UPLOAD_MB`; `user_manual.md` chưa có ảnh chụp màn hình và chưa hướng dẫn tải video lên; sơ đồ chưa xuất PNG.
10. **Tái lập demo camera** phụ thuộc file không nằm trong git (`smartlight.db`, `data/videos/`).
11. **Chưa commit.** Mọi thay đổi ngày 16–17/12 (phân quyền, tải video, che tài khoản, script GPU, contract sinh lại, sửa ảnh chú thích) mới nằm trong cây làm việc. Cần commit, cho CI chạy, rồi mới coi là đã bàn giao.
12. **Camera mạng chưa thử với thiết bị thật.** Link RTSP/HTTP/HLS chỉ được kiểm bằng test; độ trễ và khả năng tự kết nối lại với camera IP thật chưa được đo. Video tải lên chưa có chức năng xóa từ giao diện.
13. **Chưa có test đọc trực tiếp trạng thái đèn.** Hai ràng buộc "không hai hướng xung đột cùng xanh" và "đổi pha có 3 s vàng" được bảo đảm bằng thiết kế (bộ điều khiển chỉ chọn chỉ số pha; TransSimHub chèn pha vàng), chưa có test đọc `getRedYellowGreenState` mỗi bước (test_plan TC-SAFE-05, TC-SAFE-06).
14. **Chế độ `camera` khi camera offline:** đã xử lý ngày 22/12/2026. Trước đó mọi hướng về 0 nên Max-Pressure luôn chọn cùng một pha; nay bộ điều khiển LLM và Max-Pressure luân phiên pha 20 giây mỗi pha cho tới khi camera có hình lại. Chế độ `fused` chuyển sang cảm biến. Không có chế độ FAILSAFE riêng (nháy vàng) vì phần mềm không điều khiển tủ đèn thật.
15. **Không tính chu kỳ theo Webster.** Hệ thống chọn pha theo từng bước (LLM / Max-Pressure), không tính độ dài chu kỳ và thời gian xanh tối ưu theo lưu lượng. Đây là một hướng phát triển (mục 9.4).

### 9.3 Việc đã hoàn thành ngày 17/12/2026 (trước đây ghi là đang làm)

- **Tải video và thêm link camera mạng từ giao diện:** xong cả backend (`POST /api/cameras/videos`, kiểm tra lược đồ link), contract sinh lại, form trên trang Camera có thanh tiến độ, test `backend/tests/test_camera_uploads.py`, thử bằng trình duyệt thật (mục 4.2, 7.5).
- **Kiểm thử phân quyền toàn diện** `backend/tests/test_permissions.py`: không có lỗ hổng (mục 7.6).
- **Sửa lỗi lộ tài khoản camera** cho người không phải admin (mục 5.5).
- **Script GPU** `vision/setup_gpu.ps1`; cấu hình camera tự dùng GPU (mục 6.3).

### 9.4 Hướng phát triển

1. Commit các thay đổi ngày 16–17/12; cập nhật `test_plan.md`, `user_manual.md`, `.env.example` và bảng task trong `README_DOAN.md`.
2. Chạy T46: LLM thật so với Max-Pressure và FixTime, có và không có camera, nhiều lần chạy rồi lấy trung bình (vì TSHub chạy SUMO với `--random`).
3. Chạy `vision/setup_gpu.ps1` trên máy RTX 5060 Ti và đo lại FPS; thử với một camera IP thật.
4. Bảo mật: HTTPS qua reverse proxy; cookie HttpOnly thay cho `?token=`; giới hạn số lần đăng nhập sai; mã hóa tài khoản camera trong DB giống API key LLM.
5. Đưa `count_lines`, `stabilize` thành trường riêng của camera và cho vẽ vạch đếm, chọn ảnh tham chiếu trên trang Camera (yêu cầu `@A3`, `@A4` trong handoff A2); đưa `flow_per_min` vào snapshot rút gọn cho LLM (`@A1`).
6. Docker hỗ trợ GPU NVIDIA (base image CUDA, `--gpus all`) và build thử trong CI.
7. Dựng mạng SUMO mô phỏng đúng nút giao trong video để camera và mô phỏng cùng một nút giao.
8. Áp dụng đúng quy trình nhánh và PR trên GitHub, bật bảo vệ nhánh `main` để chặn force-push.
9. Thêm chức năng xóa video đã tải lên và hạn mức dung lượng cho thư mục `data/videos/uploads`.
10. Viết test an toàn trên SUMO thật: mỗi bước đọc `getRedYellowGreenState`, đối chiếu ma trận xung đột từ mạng SUMO, kiểm tra có pha vàng 3 s khi đổi pha (TC-SAFE-05, TC-SAFE-06).
11. Chế độ camera offline: giữ pha theo vòng cố định thay vì Max-Pressure trên số liệu 0, hoặc tự chuyển sang `fused`.
12. Thêm bộ điều khiển tính chu kỳ theo Webster từ lưu lượng `flow_per_min` mà camera đếm được, làm phương án so sánh với LLM và Max-Pressure.

---

## 10. Phụ lục

### 10.1 Lệnh thường dùng

```powershell
# Cài và chạy (mock)
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 8000            # chỉ máy này
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000   # cho cả LAN

# Giao diện (dev)
cd frontend; npm install; npm run dev          # http://localhost:5173
npm run build                                  # cập nhật frontend/dist

# Model nhận diện (GPU RTX 50xx)
.\.venv\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
.\.venv\Scripts\python.exe -m pip install -r vision\requirements-model.txt
.\.venv\Scripts\python.exe -m vision.check_detector anh.jpg --out ket_qua.jpg

# SUMO thật
.\.venv\Scripts\python.exe -m pip install -r requirements-sim.txt
.\.venv\Scripts\python.exe -c "import sumo; print(sumo.SUMO_HOME)"   # đặt vào SUMO_HOME, SIM_MODE=real

# Kiểm tra chất lượng
ruff check la_light/service vision backend; ruff format --check la_light/service vision backend
python -m backend.scripts.export_openapi --check
pytest -m "not sumo and not llm"
pytest -m sumo
cd frontend; npm run lint; npm test; npm run build

# Sinh lại contract sau khi sửa schemas.py
python -m backend.scripts.export_openapi; cd frontend; npm run gen:api

# Docker
docker compose up --build

# CLI nghiên cứu gốc (vẫn chạy như cũ)
python run_maxpressure.py --scenario 4way --event-config scenarios/4way/events/special_vehicles_accident.yaml --num-seconds 300
python run_llm_tsc.py --scenario 4way --event-config scenarios/4way/events/special_vehicles_accident.yaml
```

### 10.2 Biến môi trường (`.env.example`)

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `SIM_MODE` | `mock` | `mock` hoặc `real` |
| `MOCK_STEP_SECONDS` | `0.5` | Số giây thực cho mỗi bước ở mock |
| `DATABASE_URL` | `sqlite:///./smartlight.db` | Chuỗi kết nối DB |
| `RESULTS_DIR` | `./results` | Thư mục `tripinfo` |
| `JWT_SECRET` | `change-me` | **Phải đổi** |
| `JWT_EXPIRE_MINUTES` | `720` | Thời hạn token |
| `FERNET_KEY` | trống (suy ra từ `JWT_SECRET`) | Khóa mã hóa API key; nên đặt riêng |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD` | `admin`, `admin123` | Admin đầu tiên khi DB trống; **phải đổi** |
| `VISION_DETECTOR` | `mock` | Bộ nhận diện mặc định cho camera mới |
| `VISION_DETECTOR_CLASS`, `VISION_MODEL_PATH` | (chú thích) | Lớp và trọng số của model nhóm |
| `CORS_ORIGINS` | `http://localhost:5173` | Chỉ cần cho Vite dev server |
| `SUMO_HOME` | (chú thích) | Bắt buộc khi `SIM_MODE=real` |
| `VIDEOS_DIR`, `MAX_UPLOAD_MB` | `data/videos`, `2048` | Thư mục lưu video tải lên (`VIDEOS_DIR/uploads`) và giới hạn dung lượng mỗi file (MB). Có trong `backend/app/config.py`, chưa có trong `.env.example` |

### 10.3 Thuật ngữ

| Thuật ngữ | Nghĩa |
|---|---|
| Pha (phase) | Tổ hợp đèn xanh cho các hướng di chuyển không xung đột; `phase_id` là số nguyên từ 0 |
| Hướng di chuyển (movement) | Cặp làn vào → làn ra, ký hiệu `<edge>--<l|s|r>` (trái, thẳng, phải), ví dụ `E0--s` |
| Độ chiếm dụng (occupancy) | % làn có xe, 0–100; `null` = không có dữ liệu, khác với 0 |
| Max-Pressure (MP) | Chọn pha có tổng độ chiếm dụng lớn nhất; vừa là "lời khuyên chuyên gia" cho LLM, vừa là phương án dự phòng |
| ROI | Region of Interest: đa giác trên ảnh camera gắn với một hướng di chuyển |
| Điểm neo (anchor) | Điểm của hộp xe dùng để quyết định xe thuộc ROI nào (`bottom_center` hoặc `center`) |
| Ảnh tham chiếu | Khung hình dùng để vẽ ROI và vạch; mọi khung khác được chiếu về ảnh này khi bật chống rung |
| Homography | Phép biến đổi phối cảnh giữa hai mặt phẳng ảnh, dùng để bù rung, lia và zoom |
| ByteTrack | Thuật toán theo vết đa đối tượng, gán `track_id` cho xe qua nhiều khung |
| Lần chạy (run) | Một phiên mô phỏng từ lúc bắt đầu đến khi kết thúc hoặc bị dừng |
| Chế độ mock | Chạy không cần SUMO, LLM, GPU; dữ liệu giả lập theo đúng cấu trúc thật |
| Fallback | Chuyển sang Max-Pressure khi LLM lỗi hoặc trả kết quả sai (`traditional_fallback`) |
| Ép pha (override) | Operator buộc dùng một pha trong N bước (`manual_override`) |
| ReAct | Kiểu agent LLM xen kẽ suy luận và gọi công cụ |
| SUMO, TraCI, libsumo | Trình mô phỏng giao thông và giao diện điều khiển nó từ Python |
| TransSimHub (TSHub) | Thư viện bọc SUMO mà LA-Light dùng |
| RTSP | Giao thức truyền luồng video của camera IP |
| MJPEG | Luồng ảnh JPEG liên tiếp qua HTTP, hiển thị bằng thẻ `<img>` |
| JWT | JSON Web Token, token đăng nhập có chữ ký |
| Fernet | Mã hóa đối xứng (thư viện `cryptography`) dùng cho API key |
| WAL | Write-Ahead Logging của SQLite, cho phép đọc trong lúc ghi |
| Handoff | File bàn giao của mỗi agent trong `project_docs/handoff/` |

### 10.4 Danh mục tài liệu của dự án

| Tài liệu | File |
|---|---|
| Nguồn sự thật của đồ án | `README_DOAN.md`, `README_DOAN.en.md` |
| Hướng dẫn cho agent | `AGENTS.md` |
| Đặc tả yêu cầu | `project_docs/SRS.md` |
| Kiến trúc | `project_docs/architecture.md` |
| Sơ đồ UML | `project_docs/diagrams/*.puml` (use case, thành phần, lớp, ERD, tuần tự UC06/UC08/UC09) |
| Kế hoạch và báo cáo kiểm thử | `project_docs/test_plan.md` |
| Hướng dẫn sử dụng | `project_docs/user_manual.md` |
| Bàn giao | `project_docs/handoff/A0.md` … `A5.md` |
| Contract | `contracts/openapi.json` (sinh), `contracts/ws_messages.schema.json` (viết tay); Swagger UI tại `http://localhost:8000/docs` |
| Báo cáo này | `project_docs/bao_cao_du_an.md` |
