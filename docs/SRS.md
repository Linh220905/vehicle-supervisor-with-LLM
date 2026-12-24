# Đặc tả yêu cầu phần mềm (SRS)

**Sản phẩm:** SmartLight Control Center — Phần mềm điều khiển giao thông tích hợp camera và LLM
**Phiên bản tài liệu:** 2.0 · 22/12/2026 (1.0 · 06/12/2026)
**Tài liệu liên quan:** [architecture.md](architecture.md) · [test_plan.md](test_plan.md) · [user_manual.md](user_manual.md) · [docs/README_DOAN.md](README_DOAN.md)

**Thay đổi so với bản 1.0:**
- Thêm vai trò **Supervisor** (giám sát viên). Vai trò này đã có trong code từ 17/12/2026.
- Đổi mã yêu cầu sang dạng `FR-xx`, `NFR-xx`.
- Thêm FR-14 (đếm xe bằng YOLO), FR-15 (Max-Pressure), FR-16 (ràng buộc an toàn khi chuyển pha), FR-17 (bản đồ địa điểm) và use case UC12.
- Viết lại NFR thành chỉ tiêu đo được.
- Thêm đặc tả UC02, UC04, UC07.
- Sửa mô tả nguồn quan sát `fused`: hệ thống ưu tiên camera, hướng nào camera không có số liệu thì dùng cảm biến.

**Cập nhật 22/12/2026 (sau rà soát chương [Đặc tả yêu cầu](dac_ta_yeu_cau.md), mục 8.4):**
- NFR-12 ghi rõ ngoại lệ của đèn cố định: mọi pha xanh ≥ 5 giây, riêng đèn cố định ≥ **4 giây** (giới hạn của TransSimHub: thời gian xanh phải lớn hơn 3 giây vàng; giống CLI gốc `research/run_fixtime.py`).
- Không sửa được camera đang được lần chạy hoạt động dùng (`CAMERA_IN_USE`). Trước đây chỉ chặn xóa camera và tắt xem trước.
- Chế độ `camera`, camera mất tín hiệu: bộ điều khiển LLM và Max-Pressure **luân phiên pha** (mỗi pha xanh 20 giây) thay vì dừng ở pha đầu tiên.
- Thêm test cho luồng LLM trả pha không hợp lệ: nhắc lại 1 lần rồi dùng Max-Pressure (TC-SAFE-01b).

---

## 1. Giới thiệu

### 1.1 Mục đích
Tài liệu này mô tả yêu cầu chức năng và phi chức năng của SmartLight Control Center. Đây là ứng dụng web giúp trung tâm điều hành giao thông giám sát và điều khiển đèn tín hiệu tại một nút giao. Camera cùng mô hình YOLO của nhóm đếm xe theo từng hướng. Mô hình ngôn ngữ lớn (LLM) chọn pha đèn và giải thích lý do. Khi LLM lỗi, thuật toán Max-Pressure chọn pha thay.

### 1.2 Phạm vi
- Mỗi lần chạy điều khiển **một nút giao** trên mô phỏng SUMO (kịch bản `3way`, `4way` của LA-Light).
- Có bốn bộ điều khiển: **LLM (LA-Light)**, **Max-Pressure**, **đèn cố định**, **thủ công**.
- Có ba nguồn quan sát: **cảm biến vòng từ** (detector E2 của SUMO), **camera**, **kết hợp** (ưu tiên camera).
- Camera lấy hình từ file video, luồng RTSP/HTTP, ảnh chụp SUMO-GUI hoặc camera giả lập.
- Bộ nhận diện xe là plugin. Mặc định là model **YOLO12m** của nhóm (`models/yolo12m_street_v5.pt`, 5 lớp `car, motorcycle, bus, truck, emergency`), được gắn vào `vision/custom_detector.py`.
- Ngoài phạm vi:
  - Điều phối nhiều nút giao.
  - Kết nối tủ điều khiển đèn thật.
  - Huấn luyện model bên trong phần mềm. Nhóm huấn luyện ở dự án riêng `camera-perception`.
  - Tính chu kỳ đèn theo công thức Webster.

### 1.3 Thuật ngữ

| Thuật ngữ | Nghĩa |
|---|---|
| Pha (phase) | Một tổ hợp đèn xanh cho các hướng di chuyển không xung đột với nhau |
| Hướng di chuyển (movement) | Một cặp làn vào → làn ra, ký hiệu `<edge>--<l\|s\|r>` (rẽ trái / đi thẳng / rẽ phải), ví dụ `E0--s` |
| Bước quyết định (step) | Một lần chọn pha. Mặc định cách nhau 5 giây mô phỏng (`delta_time`) |
| Pha vàng | Khoảng chuyển tiếp 3 giây (vàng + đỏ) mà SUMO/TransSimHub tự chèn mỗi khi đổi pha |
| Độ chiếm dụng (occupancy) | % thời gian hoặc diện tích làn có xe; `null` = không có dữ liệu |
| Max-Pressure (MP) | Thuật toán chọn pha có tổng độ chiếm dụng lớn nhất trên các hướng mà pha đó cho đi. Được dùng làm bộ điều khiển, làm "lời khuyên chuyên gia" cho LLM và làm phương án dự phòng |
| Dự phòng (fallback) | LLM lỗi hoặc trả kết quả sai thì hệ thống dùng pha của Max-Pressure trong cùng bước đó |
| ROI | Vùng đa giác trên ảnh camera, gắn với một hướng di chuyển |
| Vạch đếm (line) | Đoạn thẳng trên ảnh. Xe được theo vết (ByteTrack) cắt qua vạch thì được đếm một lần, dùng để tính lưu lượng xe/phút |
| Lần chạy (run) | Một phiên mô phỏng từ lúc bắt đầu đến khi kết thúc hoặc bị dừng |
| Chế độ mock | Chạy không cần SUMO, LLM hay GPU; dữ liệu giả lập có cùng cấu trúc với dữ liệu thật |

---

## 2. Mô tả tổng quan

### 2.1 Bối cảnh
Đèn cố định và các thuật toán cổ điển xử lý kém những tình huống như xe cứu thương, tai nạn chặn làn hay cảm biến hỏng. Lõi LA-Light (đã có trong repo) cho phép LLM đóng vai cảnh sát giao thông: LLM gọi công cụ để quan sát rồi chọn pha kèm lời giải thích. SmartLight bổ sung những gì một phần mềm vận hành cần: giao diện, phân quyền người dùng, camera và đếm xe bằng YOLO, lưu trữ, giám sát trực tiếp, can thiệp thủ công và báo cáo.

### 2.2 Tác nhân

Tác nhân người dùng, sắp từ quyền thấp đến quyền cao:

| Tác nhân | Mã vai trò | Mô tả | Quyền |
|---|---|---|---|
| Viewer (người xem) | `viewer` | Lãnh đạo, khách tham quan, người cần xem báo cáo | Xem giám sát, bản đồ, lịch sử, so sánh; xuất CSV/JSON |
| Supervisor (giám sát viên) | `supervisor` | Người trực ca, theo dõi và ngắt hệ thống khi có vấn đề | Quyền của Viewer, cộng thêm: **tạm dừng, tiếp tục, dừng** lần chạy, **hủy** can thiệp, xem trang camera và cấu hình LLM (chỉ đọc). Không được tạo lần chạy, không được ép pha |
| Operator (người vận hành) | `operator` | Người điều khiển nút giao | Quyền của Supervisor, cộng thêm: tạo lần chạy, **ép pha**, tạo file sự kiện, bật/tắt xem trước camera |
| Admin (quản trị) | `admin` | Quản trị hệ thống | Toàn quyền: người dùng, cấu hình LLM, camera và ROI, địa điểm, cùng mọi quyền của Operator |

Tác nhân hệ thống:

| Tác nhân | Mô tả |
|---|---|
| Camera | Nguồn hình ảnh: file video, camera IP (RTSP/HTTP), ảnh chụp SUMO-GUI, camera giả lập |
| Dịch vụ LLM | API tương thích OpenAI (OpenAI, DeepSeek, Gemini, Ollama...) |
| SUMO | Trình mô phỏng giao thông, gọi qua TransSimHub và TraCI/libsumo; đóng vai "tủ điều khiển đèn" |

### 2.3 Ràng buộc
- Python ≥ 3.10, Node.js ≥ 20, SQLite. Chạy được trên Windows và Linux.
- Mỗi thời điểm chỉ có **một** lần chạy hoạt động, vì thư viện TraCI/libsumo không an toàn khi gọi từ nhiều luồng.
- Mỗi quyết định của LLM mất 1–10 giây, nên khi dùng LLM, mô phỏng không chạy theo thời gian thực.
- Model YOLO thật cần GPU NVIDIA để đạt tốc độ ở NFR-09. Không có GPU thì dùng `MockDetector`.

### 2.4 Giả định
- Camera đặt cố định. ROI và vạch đếm được vẽ một lần cho mỗi camera. Camera rung nhẹ thì bộ ổn định ảnh bù lại.
- Thông tin xe ưu tiên trong mô phỏng lấy từ SUMO (giả định có thiết bị V2X). Trên video thật, model có lớp `emergency`. Bộ phát hiện đèn nháy (`vision/emergency_lights.py`) đã viết và có test riêng, nhưng chưa gắn vào pipeline.
- Các pha của mỗi nút giao được định nghĩa sẵn trong mạng SUMO (`scenarios/<kịch bản>/env/*.net.xml`). Mỗi pha chỉ gồm các hướng không xung đột.

### 2.5 Cơ chế an toàn và chế độ suy giảm
Phần mềm không điều khiển tủ đèn thật, nên không có chế độ FAILSAFE kiểu nháy vàng ở cấp phần cứng. An toàn được bảo đảm bằng các lớp dưới đây. Mỗi lớp có yêu cầu và ca kiểm thử riêng.

| Lớp | Cơ chế | Yêu cầu |
|---|---|---|
| 1. Pha hợp lệ | Bộ điều khiển chỉ chọn **chỉ số pha** trong khoảng `0..phase_num-1`, không bật từng đèn riêng lẻ. Mỗi pha là tổ hợp không xung đột lấy từ mạng SUMO, nên hai hướng xung đột không thể cùng xanh | FR-16 |
| 2. Kiểm tra đầu ra | Pha do LLM trả về nằm ngoài khoảng hợp lệ thì hệ thống nhắc lại 1 lần, vẫn sai thì dùng Max-Pressure. Pha ép không tồn tại thì trả lỗi `INVALID_PHASE` | FR-10, FR-16 |
| 3. Chuyển pha | Mỗi lần đổi pha, hệ thống luôn chèn 3 giây vàng + đỏ. Mỗi pha xanh kéo dài ít nhất một bước (5 giây); riêng đèn cố định cho thời gian xanh từ 4 giây | NFR-12 |
| 4. Suy giảm khi mất camera | Camera không có khung hình mới quá 3 giây thì chuyển `offline` và phát cảnh báo `CAMERA_OFFLINE`. Ở chế độ `fused`, hệ thống chuyển sang cảm biến SUMO cho mọi hướng. Mô phỏng không dừng. Ở chế độ `camera` (không có cảm biến), mọi hướng mất số liệu, nên bộ điều khiển LLM và Max-Pressure chuyển sang **luân phiên pha**, mỗi pha xanh 20 giây (nguồn quyết định `fixtime`), cho tới khi camera có hình lại. Nhờ vậy không hướng nào phải chờ mãi | FR-06, FR-13, NFR-07 |
| 5. Suy giảm khi mất LLM | Hết thời gian chờ (10 giây) hoặc lỗi API thì dùng Max-Pressure ngay trong bước đó và phát cảnh báo `LLM_FALLBACK` | FR-10, NFR-07 |
| 6. Con người can thiệp | Operator ép pha trong N bước. Supervisor/Operator tạm dừng hoặc dừng lần chạy | FR-09, UC07 |

---

## 3. Use case

Sơ đồ: [diagrams/use_case.puml](diagrams/use_case.puml) (tổng quát) · [diagrams/use_case_run_control.puml](diagrams/use_case_run_control.puml) (phân hệ Điều khiển lần chạy).

Sơ đồ còn có các use case UC13 *Ra quyết định pha tự động*, UC14 *Xem trước camera*, UC15 *Kiểm tra kết nối LLM*, UC16 *Xem cấu hình LLM* và UC17 *Hủy ép pha*. Sơ đồ phân hệ có thêm UC18 *Kiểm tra pha hợp lệ* («include») và UC19 *Dự phòng Max-Pressure* («extend»). Đặc tả và truy vết của các use case này nằm ở [dac_ta_yeu_cau.md](dac_ta_yeu_cau.md), mục 5.

| ID | Use case | Tác nhân chính |
|---|---|---|
| UC01 | Đăng nhập / đăng xuất | Tất cả |
| UC02 | Quản lý người dùng & phân quyền | Admin |
| UC03 | Quản lý cấu hình LLM (+ kiểm tra kết nối) | Admin (Supervisor, Operator: chỉ xem) |
| UC04 | Quản lý camera & vẽ ROI (+ xem trước) | Admin (xem trước: Operator) |
| UC05 | Quản lý kịch bản sự kiện | Operator |
| UC06 | Tạo & bắt đầu lần chạy | Operator |
| UC07 | Tạm dừng / tiếp tục / dừng lần chạy | Supervisor |
| UC08 | Giám sát trực tiếp | Viewer |
| UC09 | Can thiệp thủ công (ép pha / hủy ép pha) | Operator (hủy: Supervisor) |
| UC10 | Xem lịch sử & phát lại từng bước | Viewer |
| UC11 | So sánh lần chạy & xuất báo cáo | Viewer |
| UC12 | Quản lý địa điểm trên bản đồ | Admin (xem: tất cả) |

Vai trò cao hơn kế thừa use case của vai trò thấp hơn: Admin → Operator → Supervisor → Viewer.

### 3.1 UC02 — Quản lý người dùng & phân quyền
- **Tác nhân:** Admin.
- **Tiền điều kiện:** đã đăng nhập với vai trò Admin.
- **Luồng chính:**
  1. Admin mở trang *Người dùng*. Hệ thống hiển thị danh sách tài khoản, vai trò và trạng thái.
  2. Admin bấm *Thêm người dùng*, nhập tên đăng nhập (3–64 ký tự `[A-Za-z0-9_.-]`), mật khẩu (≥ 6 ký tự) và vai trò (`admin`/`operator`/`supervisor`/`viewer`).
  3. Hệ thống băm mật khẩu bằng bcrypt rồi lưu tài khoản.
  4. Admin có thể đổi vai trò, đặt lại mật khẩu hoặc khóa một tài khoản. Thay đổi có hiệu lực ngay ở request tiếp theo của người đó, vì vai trò được đọc lại từ DB ở mỗi request.
- **Ngoại lệ:**
  - 2a. Tên đăng nhập đã tồn tại → `USERNAME_TAKEN` (409).
  - 2b. Dữ liệu sai định dạng → 422.
  - 4a. Admin tự hạ quyền của mình → `CANNOT_DEMOTE_SELF`. Admin tự khóa tài khoản của mình → `CANNOT_DISABLE_SELF`.
  - 4b. Tài khoản không tồn tại → `USER_NOT_FOUND` (404).
- **Hậu điều kiện:** tài khoản bị khóa không đăng nhập được, token cũ của tài khoản đó trả 401.

### 3.2 UC04 — Quản lý camera & vẽ ROI
- **Tác nhân:** Admin (xem trước: Operator).
- **Luồng chính:**
  1. Admin mở trang *Camera & ROI* → *Thêm camera*. Chọn kịch bản, loại nguồn (`video_file`/`rtsp`/`sumo_screenshot`/`mock`), rồi tải video lên hoặc nhập link camera mạng.
  2. Hệ thống kiểm tra nguồn: đọc thử được video, link đúng dạng.
  3. Admin mở tab *Vẽ vùng ROI*, vẽ đa giác trên ảnh cho từng hướng di chuyển, và vạch đếm nếu cần. Tọa độ được lưu dạng chuẩn hóa 0..1.
  4. Operator hoặc Admin bấm *Xem trước*. Hệ thống chạy pipeline camera → YOLO → bộ đếm và hiện ảnh có khung nhận diện cùng số xe theo hướng.
- **Ngoại lệ:**
  - 2a. Thiếu link → `CAMERA_URI_REQUIRED`. Link sai dạng → `CAMERA_URI_INVALID`. Video không giải mã được → `VIDEO_UNREADABLE`. File sai loại → `VIDEO_TYPE_NOT_ALLOWED`. File quá lớn → `VIDEO_TOO_LARGE` (413).
  - 3a. ROI ngoài khoảng 0..1, ít hơn 3 điểm, hoặc `movement_id` sai dạng → 422.
  - 4a. Chưa cài model → `DETECTOR_NOT_IMPLEMENTED`. Camera không khởi động được → `CAMERA_START_FAILED`. Camera `sumo_screenshot` ngoài lần chạy GUI → `PREVIEW_UNAVAILABLE`.
  - Sửa, xóa hoặc tắt xem trước camera đang được lần chạy hiện tại dùng → `CAMERA_IN_USE` (409). Lưu camera sẽ khởi động lại pipeline, nên nếu cho sửa giữa lần chạy, hình sẽ mất vài giây và ROI bị đổi giữa thí nghiệm.

### 3.3 UC06 — Tạo & bắt đầu lần chạy
- **Tiền điều kiện:** đã đăng nhập với vai trò Operator hoặc Admin; không có lần chạy nào đang hoạt động.
- **Luồng chính:**
  1. Operator mở trang *Lần chạy* → *Tạo lần chạy* (hoặc bấm "Tạo lần chạy tại đây" trên bản đồ).
  2. Chọn kịch bản (3way/4way), file sự kiện, bộ điều khiển, cấu hình LLM (nếu là LLM), nguồn quan sát, camera và giới hạn thời gian.
  3. Bấm *Bắt đầu chạy*.
  4. Hệ thống kiểm tra dữ liệu, bật camera nếu cần, tạo bản ghi lần chạy (`queued`) và khởi động mô phỏng trong luồng riêng.
  5. Hệ thống chuyển sang trang *Giám sát trực tiếp* (UC08).
- **Luồng thay thế / ngoại lệ:**
  - 4a. Đang có lần chạy khác → lỗi `RUN_ALREADY_ACTIVE` (409).
  - 4b. File sự kiện không tồn tại hoặc nằm ngoài `scenarios/<kịch bản>/events` → `EVENT_CONFIG_NOT_FOUND`.
  - 4c. Nguồn quan sát `camera`/`fused` mà không chọn camera → `CAMERA_REQUIRED`. Camera thuộc kịch bản khác → `CAMERA_SCENARIO_MISMATCH`.
  - 4d. Bộ nhận diện `custom` chưa được cài → `DETECTOR_NOT_IMPLEMENTED`.
  - 4e. Ở chế độ `real`, chọn bộ điều khiển LLM mà không có cấu hình LLM → `LLM_PROFILE_REQUIRED`.
  - 4f. SUMO lỗi khi đang chạy → lần chạy chuyển `failed`, kèm thông báo lỗi.
- **Hậu điều kiện:** lần chạy ở trạng thái `running`; mỗi bước được lưu vào `run_steps`.

### 3.4 UC07 — Tạm dừng / tiếp tục / dừng lần chạy
- **Tác nhân:** Supervisor, Operator, Admin.
- **Tiền điều kiện:** lần chạy ở trạng thái `running` hoặc `paused`.
- **Luồng chính:**
  1. Người dùng bấm *Tạm dừng* trên trang giám sát. Hệ thống dừng vòng lặp trước bước quyết định kế tiếp, lần chạy chuyển `paused` và WebSocket phát `run.status`.
  2. Người dùng bấm *Tiếp tục*. Lần chạy về `running` và tiếp tục từ đúng bước đã dừng.
  3. Người dùng bấm *Dừng*. Lần chạy chuyển `stopping`, kết thúc bước đang làm, đóng SUMO rồi chuyển `stopped` (lý do `stopped_by_user`). Hệ thống vẫn tính bảng kết quả từ `tripinfo`.
- **Ngoại lệ:** lần chạy đã kết thúc → `RUN_NOT_ACTIVE`. Viewer gọi API → 403.
- **Sơ đồ trạng thái:** [diagrams/state_run.puml](diagrams/state_run.puml).

### 3.5 UC08 — Giám sát trực tiếp
- **Luồng chính:**
  1. Người dùng mở *Giám sát trực tiếp*. Mặc định trang hiển thị lần chạy đang hoạt động; nếu không có thì hiển thị lần chạy gần nhất.
  2. Trình duyệt kết nối WebSocket `/ws/runs/{id}`. Hệ thống gửi ngay trạng thái, cấu trúc nút giao và bước gần nhất.
  3. Sau mỗi bước, giao diện cập nhật:
     - Sơ đồ nút giao: màu làn theo độ chiếm dụng, đèn xanh/đỏ, 🚑, ⚠️.
     - Thanh độ chiếm dụng, kèm số xe từ camera và nguồn số liệu (camera/cảm biến).
     - Hình camera có khung nhận diện.
     - Quyết định kèm giải thích, các tool LLM đã gọi, và quyết định có trùng Max-Pressure hay không.
     - Cảnh báo và biểu đồ áp lực theo pha.
  4. Khi lần chạy kết thúc, trang hiển thị bảng kết quả.
- **Ngoại lệ:** mất kết nối thì tự kết nối lại với độ trễ tăng dần (tối đa 10 giây). Token sai thì hệ thống đóng kết nối với mã 4401.

### 3.6 UC09 — Can thiệp thủ công
- **Tiền điều kiện:** lần chạy ở trạng thái `running` hoặc `paused`.
- **Luồng chính:**
  1. Operator chọn pha và số bước giữ (1–100), bấm *Ép pha*.
  2. Hệ thống kiểm tra pha, ghi `override_logs` và phát cảnh báo `OVERRIDE`.
  3. Trong N bước tiếp theo, pha được ép thay cho quyết định của bộ điều khiển (nguồn quyết định `manual_override`). Chuyển sang pha ép vẫn qua 3 giây vàng như mọi lần đổi pha khác.
  4. Operator hoặc Supervisor bấm *Hủy can thiệp*. Bộ điều khiển quyết định lại từ bước sau.
- **Ngoại lệ:** pha không tồn tại → `INVALID_PHASE`. Lần chạy không hoạt động → `RUN_NOT_ACTIVE`. Supervisor bấm *Ép pha* → 403.

---

## 4. Yêu cầu chức năng

| ID | Yêu cầu | UC | Kiểm thử |
|---|---|---|---|
| FR-01 | Xác thực JWT; 4 vai trò `admin`/`operator`/`supervisor`/`viewer`; tài khoản bị khóa không đăng nhập được | UC01–02 | `test_auth_users.py`, `test_supervisor_role.py`, `test_permissions.py`, `roles.test.tsx` |
| FR-02 | Lưu cấu hình LLM; API key mã hóa (Fernet), API chỉ trả về 4 ký tự cuối; có nút kiểm tra kết nối | UC03 | `test_llm_profile_*`, `test_api_key_encrypted_at_rest` |
| FR-03 | Camera với nguồn `video_file`/`rtsp`/`sumo_screenshot`/`mock`; ROI là đa giác chuẩn hóa 0..1 gắn `movement_id`; xem trước, ảnh chụp, luồng MJPEG; tải video lên máy chủ; không sửa, xóa, tắt camera đang được lần chạy dùng | UC04 | `test_camera_*`, `test_camera_uploads.py`, `test_camera_used_by_the_active_run_cannot_be_changed`, `vision/tests` |
| FR-04 | Tạo file sự kiện qua form; kiểm tra tên đường, cảm biến, mã trùng bằng đúng bộ phân tích của lõi | UC05 | `test_scenarios_and_event_configs` |
| FR-05 | Chọn bộ điều khiển `llm`/`maxpressure`/`fixtime`/`manual` | UC06 | `test_session.py` |
| FR-06 | Chọn nguồn quan sát `detector`/`camera`/`fused`. Với `fused`, hướng nào camera có số liệu thì dùng camera, hướng còn lại dùng cảm biến. LLM có thêm tool `get_camera_observation`. Với `camera`, khi camera `offline`, LLM và Max-Pressure luân phiên pha (mỗi pha xanh 20 giây) cho tới khi camera có hình lại | UC06 | `test_camera_mode_mp_and_llm_snapshot`, `test_run_with_camera_observation`, `test_fused_camera_first.py`, `test_camera_mode_cycles_phases_while_camera_offline`, `test_mock_session_cycles_phases_while_camera_offline` |
| FR-07 | Đẩy trạng thái mỗi bước qua WebSocket ngay sau khi bước xong; message đúng JSON Schema | UC08 | `test_ws.py` |
| FR-08 | Hiển thị giải thích, tool đã gọi, độ trễ, so sánh với Max-Pressure | UC08 | `frontend.test.tsx`, e2e |
| FR-09 | Ép pha có ghi nhật ký người thực hiện và thời điểm; hủy ép pha | UC09 | `test_pause_resume_override_stop`, `test_override_applies_to_decisions` |
| FR-10 | LLM lỗi hoặc trả kết quả sai thì dùng Max-Pressure và phát cảnh báo `LLM_FALLBACK`. Kết quả sai được nhắc lại 1 lần (không cho gọi tool) trước khi dự phòng | UC08 | `test_llm_api_error_falls_back_to_mp`, `test_llm_invalid_phase_is_retried_once_without_tools`, `test_llm_invalid_phase_twice_falls_back_to_mp` |
| FR-11 | Lưu mọi bước (trạng thái + quyết định); phát lại theo thanh trượt | UC10 | `test_create_run_and_finish` |
| FR-12 | So sánh thời gian di chuyển và thời gian chờ, tách xe thường và xe ưu tiên; xuất CSV/JSON | UC11 | `test_compare_and_export` |
| FR-13 | Cảnh báo khi trạng thái chuyển: xe ưu tiên, tai nạn, hỏng cảm biến, mất camera | UC08 | `test_alerts_fire_once_per_transition`, `test_camera_offline_alert` |
| FR-14 | **Đếm xe bằng YOLO:** nhận diện 5 lớp xe trên mỗi khung hình. Xe được gán vào ROI theo điểm neo. Hệ thống ước lượng độ chiếm dụng theo từng hướng; tùy chọn đếm qua vạch bằng ByteTrack để ra lưu lượng xe/phút; ổn định ảnh khi camera rung | UC04, UC08 | `test_real_model_counts_vehicles_on_sample`, `test_counter_assigns_by_anchor_and_estimates_occupancy`, `test_counts_each_track_once_inside_the_lane`, `test_flow_per_minute`, `test_stabilizer_recovers_a_camera_shift` |
| FR-15 | **Max-Pressure:** chọn pha có tổng độ chiếm dụng lớn nhất trên tập hướng mà pha đó cho đi (`phase2movements` của lõi). Dùng làm bộ điều khiển, lời khuyên cho LLM và phương án dự phòng; tính được từ cảm biến hoặc từ camera | UC06, UC08 | `test_maxpressure_session_emits_valid_messages`, `test_session_maxpressure_real_sumo`, `test_camera_mode_mp_and_llm_snapshot` |
| FR-16 | **Ràng buộc an toàn khi chuyển pha:** mọi quyết định (LLM, MP, đèn cố định, ép pha) chỉ là chỉ số pha trong `0..phase_num-1`. Pha nằm ngoài khoảng này không bao giờ được gửi tới SUMO | UC06, UC09 | `test_llm_api_error_falls_back_to_mp`, `test_llm_invalid_phase_twice_falls_back_to_mp`, `test_runs.py` (`INVALID_PHASE`) |
| FR-17 | Quản lý địa điểm nút giao trên bản đồ (Leaflet + OpenStreetMap); tạo lần chạy từ một địa điểm | UC12 | `test_locations.py`, `map.test.tsx` |

## 5. Yêu cầu phi chức năng

Mỗi yêu cầu có chỉ tiêu, cách đo và kết quả đo gần nhất.

| ID | Loại | Yêu cầu (chỉ tiêu đo được) | Cách đo | Kết quả |
|---|---|---|---|---|
| NFR-01 | Khả năng kiểm thử | 100% use case UC01–UC12 chạy được ở `SIM_MODE=mock` trên máy **không** cài SUMO, không có API key LLM, không có GPU | Chạy `pytest -m "not sumo and not llm"` và demo mock | 63/63 test đạt (06/12/2026) |
| NFR-02 | Cài đặt | Máy có Docker: chạy được bằng **1 lệnh** `docker compose up --build`. Không có Docker: chạy được bằng các lệnh pip/npm ở README_DOAN mục 9 | Làm theo README trên máy sạch | Lệnh pip/npm: đạt. Docker: chưa build thử |
| NFR-03 | Bảo mật | 0 API key dạng rõ trong mã nguồn và trong DB; mật khẩu admin đặt qua biến `ADMIN_PASSWORD` trong `.env` (giá trị mặc định `admin123` chỉ dùng cho demo, phải đổi khi triển khai). API trả tối đa 4 ký tự cuối của key. Mật khẩu băm bcrypt. Token hết hạn sau 720 phút. Đổi vai trò hoặc khóa tài khoản có hiệu lực ở **request kế tiếp** | `test_api_key_encrypted_at_rest`, `test_permissions.py` | Đạt |
| NFR-04 | Chất lượng mã | Độ phủ test backend ≥ 70% | `pytest --cov` | 91% |
| NFR-05 | Khả dụng | 100% nhãn giao diện bằng tiếng Việt. Không có thanh cuộn ngang ở độ rộng 1280px và 390px (điện thoại) | E2E Playwright ở 1500px và 390px | Đạt, 0 lỗi console |
| NFR-06 | Tương thích | CLI gốc `research/run_*.py` chạy hết kịch bản, không lỗi, kết quả giữ nguyên định dạng | `test_cli_still_runs` | Đạt |
| NFR-07 | Chịu lỗi | (a) Camera không có khung hình mới quá **3 giây** thì chuyển `offline`, và cảnh báo `CAMERA_OFFLINE` phát ở bước quyết định kế tiếp. Với `fused`, cùng bước đó dùng cảm biến cho mọi hướng. (b) Mỗi lời gọi LLM chờ tối đa **10 giây**. Lỗi hoặc sai định dạng thì nhắc lại tối đa **1 lần**, rồi dùng Max-Pressure **trong cùng bước**. (c) Camera RTSP mất kết nối thì thử lại mỗi **5 giây**. (d) Lỗi camera hoặc LLM làm **0** lần chạy chuyển `failed` | `test_pipeline_runs_and_goes_offline_when_stale`, `test_camera_offline_alert`, `test_fuse_occupancy_offline_camera_uses_all_sumo`, `test_llm_api_error_falls_back_to_mp` | Đạt |
| NFR-08 | Bảo trì | `contracts/openapi.json` có 0 khác biệt so với code. 100% message WebSocket khớp `ws_messages.schema.json` | `export_openapi --check`, `test_ws.py` | Đạt |
| NFR-09 | Hiệu năng | Bộ nhận diện YOLO xử lý một khung 1080p trong ≤ **50 ms** trên GPU RTX 5060 Ti (≥ 20 khung/giây) | Đo trên video IMG_9472, ảnh 960px | ~17 ms/khung |
| NFR-10 | Độ chính xác | Trên video kiểm thử IMG_9472 (không dùng để huấn luyện, nhãn kiểm tay): **F1 ≥ 0.75** và **mAP50 ≥ 0.80** | `camera-perception/scripts/eval_street_test.py` | F1 0.813, mAP50 0.866 (lớp yếu nhất: truck, F1 ~0.66) |
| NFR-11 | Khả dụng | Mất kết nối WebSocket thì giao diện tự kết nối lại. Độ trễ tăng dần 0,5 s → 1 s → 2 s..., tối đa **10 giây** giữa hai lần thử | Mã `useRunSocket.ts`, ngắt mạng thủ công | Đạt |
| NFR-12 | An toàn | Mỗi lần đổi pha có đúng **3 giây** vàng + đỏ. Mỗi pha xanh kéo dài **≥ 5 giây** (một bước) với LLM, Max-Pressure, thủ công; riêng đèn cố định: thời gian xanh mỗi pha **4–3599 giây** (TransSimHub yêu cầu lớn hơn 3 giây vàng) | Cấu hình TransSimHub `choose_next_phase` (`yellow_time=3`, `delta_time=5`); `RunConfig.validate()` và API kiểm tra thời gian xanh của đèn cố định (`test_fixtime_green_respects_minimum_green`, `test_fixtime_green_below_minimum_is_rejected`); ca TC-SAFE ở [test_plan.md](test_plan.md) | Đạt, do lõi mô phỏng bảo đảm |
