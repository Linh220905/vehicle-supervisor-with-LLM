# Chương: Đặc tả yêu cầu

**Sản phẩm:** SmartLight Control Center, phần mềm điều khiển đèn giao thông tích hợp camera và LLM
**Ngày đối chiếu với mã nguồn:** 22/12/2026
**Tài liệu liên quan:** [SRS.md](SRS.md) (bản 2.0, 22/12/2026) · [test_plan.md](test_plan.md) · [architecture.md](architecture.md) · [bao_cao_du_an.md](bao_cao_du_an.md) · [diagrams/](diagrams)

Chương này đặc tả yêu cầu của SmartLight Control Center theo cách tiếp cận của Sommerville. Yêu cầu được trình bày ở hai mức:
- **Yêu cầu người dùng** (mục 2): viết bằng ngôn ngữ tự nhiên, cho người không chuyên đọc.
- **Yêu cầu hệ thống** (mục 3 và 4): gồm yêu cầu chức năng và phi chức năng, đủ chi tiết để thiết kế và kiểm thử.

Mỗi yêu cầu hệ thống được truy vết tới use case và tiêu chí chấp nhận (mục 7).

**Quan hệ với SRS 2.0.** SRS 2.0 có các yêu cầu tổng hợp FR-01 đến FR-17 và NFR-01 đến NFR-12. Nhiều yêu cầu trong đó gộp nhiều ý. Chương này giữ nguyên các mã đó làm *mã nhóm*, rồi tách mỗi nhóm thành các yêu cầu con chỉ nêu một ý, đánh số `FR-xx.y` và `NFR-xx.y`. Ví dụ, FR-14 (đếm xe bằng YOLO) được tách thành FR-14.1 đến FR-14.10. Nhờ vậy, mỗi mã trong chương đều trỏ ngược được về SRS. Mã use case UC01 đến UC12 giữ nguyên như SRS 2.0. Các mã mới (FR-06.6, FR-18, FR-19, NFR-13 đến NFR-16, UC13 đến UC17) là phần chương này bổ sung và được liệt kê ở mục 8.

**Quy ước:**
- **[CẦN BỔ SUNG]**: thông tin chưa có, nhóm cần cung cấp.
- **[ĐỀ XUẤT]**: số liệu hoặc chức năng do người viết đề xuất, chưa có trong hệ thống hiện tại.
- Tên kỹ thuật (mã lỗi, trường dữ liệu, mã vai trò) đặt trong dấu `...`.
- Yêu cầu không gắn nhãn đều đã được đối chiếu với mã nguồn tại ngày ghi ở trên.
- Độ ưu tiên theo MoSCoW:
  - **Must**: thiếu thì hệ thống không đạt mục tiêu.
  - **Should**: quan trọng nhưng có cách làm thay.
  - **Could**: nên có.

---

## 1. Tác nhân

### 1.1 Danh sách tác nhân

Hệ thống có bốn tác nhân người dùng, ứng với bốn vai trò trong mã nguồn, và ba tác nhân hệ thống ngoài. Trong toàn chương, tác nhân người dùng được gọi bằng tên tiếng Anh như SRS 2.0 và sơ đồ use case: **Admin**, **Operator**, **Supervisor**, **Viewer**.

| Tác nhân | Loại | Mô tả | Quyền hạn |
|---|---|---|---|
| **Admin** (quản trị viên, `admin`) | Người dùng | Người chịu trách nhiệm cấu hình hạ tầng phần mềm: tài khoản, kết nối LLM, camera, địa điểm trên bản đồ | Toàn bộ quyền của Operator, cộng thêm:<br>- quản lý người dùng (tạo, đổi vai trò, đặt lại mật khẩu, khóa);<br>- tạo, sửa, xóa và kiểm tra kết nối cấu hình LLM;<br>- tạo, sửa, xóa camera, vẽ ROI và vạch đếm, tải video lên máy chủ;<br>- tạo, sửa, xóa địa điểm;<br>- xem trang Tổng quan;<br>- xem đầy đủ link camera, kể cả thông tin đăng nhập trong link |
| **Operator** (người vận hành, `operator`) | Người dùng | Người trực tiếp chạy và điều khiển nút giao trong trung tâm điều hành | Toàn bộ quyền của Supervisor, cộng thêm: tạo và bắt đầu lần chạy; ép pha thủ công; tạo file kịch bản sự kiện; bật và tắt xem trước camera |
| **Supervisor** (giám sát viên, `supervisor`) | Người dùng | Người trực ca, theo dõi lần chạy và có quyền ngắt khi thấy bất thường, nhưng không chủ động đổi đèn | Toàn bộ quyền của Viewer, cộng thêm: tạm dừng, tiếp tục, dừng lần chạy; hủy lệnh ép pha đang có hiệu lực; xem trang camera; xem danh sách cấu hình LLM (không thấy API key) |
| **Viewer** (người xem, `viewer`) | Người dùng | Người chỉ cần theo dõi và lấy báo cáo, ví dụ lãnh đạo, giảng viên, khách tham quan | Đăng nhập, đăng xuất; xem giám sát trực tiếp, bản đồ, hình camera đang chạy; xem lịch sử, phát lại từng bước, so sánh lần chạy; xuất báo cáo CSV/JSON |
| **Dịch vụ LLM** | Hệ thống ngoài | Dịch vụ mô hình ngôn ngữ lớn có API tương thích OpenAI (GPT, DeepSeek, Gemini, Ollama...). Ở mỗi bước quyết định, dịch vụ nhận trạng thái nút giao và khuyến nghị Max-Pressure, có thể yêu cầu gọi công cụ quan sát, rồi trả về một pha kèm lời giải thích | Không có tài khoản và không gọi được API của hệ thống. Chỉ trả lời yêu cầu do hệ thống gửi. Các công cụ được cấp đều là công cụ đọc dữ liệu. Câu trả lời chỉ được thi hành khi là một pha hợp lệ. Không điều khiển được đèn vàng, thời lượng pha hay lệnh ép pha |
| **SUMO** | Hệ thống ngoài | Trình mô phỏng giao thông, được điều khiển qua TransSimHub (TraCI/libsumo). Cung cấp trạng thái nút giao (độ chiếm dụng, xe ưu tiên, sự cố) và thi hành pha được chọn. Đóng vai "tủ điều khiển đèn": tự chèn đèn vàng khi đổi pha | Không có tài khoản. Chỉ được gọi từ luồng của lần chạy đang hoạt động |
| **Camera** | Hệ thống ngoài | Nguồn hình ảnh: file video trên máy chủ, camera mạng (RTSP/HTTP), ảnh chụp SUMO-GUI hoặc camera giả lập | Không có tài khoản. Chỉ cung cấp khung hình; hệ thống không gửi lệnh điều khiển ngược lại camera (xoay, zoom...) |

### 1.2 Quan hệ kế thừa giữa các vai trò

Bốn vai trò người dùng có quan hệ tổng quát hóa. Mỗi vai trò có toàn bộ quyền của vai trò đứng sau nó:

**Admin ⊃ Operator ⊃ Supervisor ⊃ Viewer**

Ranh giới giữa Supervisor và Operator là có chủ đích:
- Supervisor được **ngắt hoặc hủy** một hành động: tạm dừng, dừng lần chạy, hủy ép pha.
- Supervisor không được **khởi tạo** hành động làm thay đổi pha đèn: tạo lần chạy, ép pha.

Như vậy, mọi lệnh làm đổi pha đều do Operator trở lên thực hiện, còn quyền ngắt khẩn cấp được mở rộng cho người trực ca.

### 1.3 Ma trận quyền theo nhóm chức năng

Ký hiệu: ✓ được phép; ✗ bị từ chối (HTTP 403). Mọi chức năng đều yêu cầu đăng nhập, trừ đăng nhập và kiểm tra tình trạng máy chủ. Thiếu hoặc sai token thì hệ thống trả HTTP 401.

| Nhóm chức năng | Viewer | Supervisor | Operator | Admin |
|---|:-:|:-:|:-:|:-:|
| Đăng nhập, xem thông tin tài khoản của mình | ✓ | ✓ | ✓ | ✓ |
| Giám sát trực tiếp (WebSocket) | ✓ | ✓ | ✓ | ✓ |
| Xem lần chạy, các bước, nhật ký ép pha; so sánh; xuất CSV/JSON | ✓ | ✓ | ✓ | ✓ |
| Xem camera, số đếm xe, ảnh chụp, luồng MJPEG | ✓ | ✓ | ✓ | ✓ |
| Xem địa điểm, kịch bản, file sự kiện | ✓ | ✓ | ✓ | ✓ |
| Tạm dừng, tiếp tục, dừng lần chạy | ✗ | ✓ | ✓ | ✓ |
| Hủy lệnh ép pha | ✗ | ✓ | ✓ | ✓ |
| Xem danh sách cấu hình LLM (không có API key) | ✗ | ✓ | ✓ | ✓ |
| Tạo và bắt đầu lần chạy | ✗ | ✗ | ✓ | ✓ |
| Ép pha thủ công | ✗ | ✗ | ✓ | ✓ |
| Tạo file kịch bản sự kiện | ✗ | ✗ | ✓ | ✓ |
| Bật, tắt xem trước camera | ✗ | ✗ | ✓ | ✓ |
| Tạo, sửa, xóa camera và ROI; tải video lên | ✗ | ✗ | ✗ | ✓ |
| Tạo, sửa, xóa địa điểm | ✗ | ✗ | ✗ | ✓ |
| Tạo, sửa, xóa, kiểm tra kết nối cấu hình LLM | ✗ | ✗ | ✗ | ✓ |
| Quản lý người dùng | ✗ | ✗ | ✗ | ✓ |

Ghi chú:
1. Ma trận trên là quyền do backend kiểm tra (`backend/tests/test_permissions.py`). Giao diện ẩn bớt một số trang cho gọn: Viewer không thấy trang Camera và trang Kịch bản trong menu, nhưng vẫn xem được hình camera trên trang Giám sát và Bản đồ.
2. Không vai trò nào nhận được API key của LLM ở dạng rõ.
3. Người dùng không phải Admin chỉ thấy link camera đã che thông tin đăng nhập.
4. Vai trò được đọc lại từ cơ sở dữ liệu ở mỗi yêu cầu.

### 1.4 Ghi chú về tên gọi

- Giao diện hiển thị `operator` là "Điều hành viên". SRS 2.0 và sơ đồ use case dùng "Người vận hành". Chương này dùng tên tác nhân **Operator** để tránh lệch giữa hai cách gọi.
- SRS 1.0 chỉ có ba vai trò. Vai trò Supervisor có trong mã nguồn từ 17/12/2026 và được đưa vào SRS 2.0.

---

## 2. Yêu cầu người dùng

Các phát biểu dưới đây mô tả hệ thống cần làm gì, theo cách người dùng nói về công việc của họ. Mỗi phát biểu được chi tiết hóa thành yêu cầu hệ thống ở mục 3 và 4.

| Mã | Yêu cầu người dùng | Chi tiết hóa ở |
|---|---|---|
| UR-01 | Mỗi người dùng đăng nhập bằng tài khoản được cấp, và chỉ thấy, chỉ làm được những việc đúng với vai trò của mình. | FR-01 |
| UR-02 | Admin quản lý được tài khoản của cả nhóm: thêm người, đổi vai trò, đặt lại mật khẩu, khóa người đã nghỉ. | FR-01 |
| UR-03 | Admin khai báo được dịch vụ LLM sẽ dùng. Khóa bí mật của dịch vụ được giữ kín, kể cả với người trong nhóm. Admin thử được kết nối trước khi dùng thật. | FR-02 |
| UR-04 | Admin khai báo được camera, bằng video tải lên hoặc link camera mạng, rồi khoanh vùng làn đường của từng hướng xe đi để hệ thống biết đếm xe ở đâu. | FR-03, FR-14 |
| UR-05 | Admin đánh dấu được các nút giao trên bản đồ thành phố và gắn camera cho từng nút. | FR-17 |
| UR-06 | Operator soạn được các tình huống giả định (xe cứu thương, tai nạn chặn làn, cảm biến hỏng) ngay trên giao diện, không phải sửa file bằng tay. | FR-04 |
| UR-07 | Operator chọn được cách điều khiển đèn (LLM, Max-Pressure, đèn cố định, thủ công) và nguồn số liệu (cảm biến, camera, kết hợp), rồi bắt đầu một lần chạy. | FR-05, FR-06, FR-19 |
| UR-08 | Hệ thống tự đếm xe theo từng hướng từ hình camera, kể cả khi camera hơi rung. | FR-14 |
| UR-09 | Khi LLM điều khiển, mỗi quyết định phải kèm lời giải thích, và người dùng thấy được LLM đã xem những thông tin gì. | FR-05, FR-08 |
| UR-10 | LLM không bao giờ được đưa đèn vào trạng thái nguy hiểm. Khi LLM trục trặc, hệ thống tự chuyển sang thuật toán dự phòng và báo cho người trực. | FR-10, FR-16, NFR-12 |
| UR-11 | Operator giành được quyền chọn pha đèn trong một khoảng ngắn khi cần. Mọi lần can thiệp đều được ghi lại: ai làm, lúc nào. | FR-09 |
| UR-12 | Supervisor tạm dừng hoặc dừng hẳn được lần chạy và hủy được can thiệp khi thấy bất thường, nhưng không tự đổi đèn. | FR-18, FR-09 |
| UR-13 | Mọi người dùng xem được tình hình nút giao gần như tức thời: đèn đang xanh hướng nào, mật độ xe, hình camera, cảnh báo. | FR-07, FR-08 |
| UR-14 | Hệ thống báo ngay khi có xe ưu tiên tới gần, có tai nạn, cảm biến hỏng, mất camera hoặc LLM lỗi. | FR-13, FR-10 |
| UR-15 | Người dùng xem lại được một lần chạy cũ từng bước một, như tua video. | FR-11 |
| UR-16 | Người dùng so sánh được hiệu quả của các cách điều khiển và tải số liệu về để đưa vào báo cáo. | FR-12 |
| UR-17 | Nhóm phát triển chạy được toàn bộ hệ thống trên máy tính thông thường, không cần cài trình mô phỏng, không cần khóa LLM và không cần card đồ họa. | NFR-01 |

---

## 3. Yêu cầu chức năng

Các bảng dưới đây được nhóm theo sáu phân hệ. Trong mỗi phân hệ, yêu cầu được xếp theo mã nhóm của SRS 2.0. Cột "Tác nhân" ghi vai trò thấp nhất được phép thực hiện; các vai trò cao hơn có cùng quyền theo mục 1.2. Use case tương ứng của từng yêu cầu nằm ở bảng truy vết (mục 7).

### 3.1 Phân hệ Xác thực và phân quyền

**FR-01. Xác thực JWT và phân quyền theo vai trò**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-01.1 | Đăng nhập | Hệ thống phải cấp một token JWT khi người dùng nhập đúng tên đăng nhập và mật khẩu của một tài khoản đang hoạt động. | Viewer | Tên đăng nhập, mật khẩu | Token JWT, thông tin tài khoản (mã, tên, vai trò) | Must |
| FR-01.2 | Từ chối sai mật khẩu | Hệ thống phải từ chối đăng nhập với mã `INVALID_CREDENTIALS` (401) khi tên đăng nhập hoặc mật khẩu sai. | Viewer | Tên đăng nhập, mật khẩu sai | Lỗi 401 | Must |
| FR-01.3 | Chặn tài khoản bị khóa | Hệ thống phải từ chối đăng nhập (`USER_DISABLED`, 403) và từ chối mọi yêu cầu dùng token cũ (401) của tài khoản bị khóa. | Viewer | Tài khoản có `is_active = false` | Lỗi 403 khi đăng nhập, 401 khi gọi API | Must |
| FR-01.4 | Hết hạn token | Hệ thống phải từ chối token đã quá thời hạn `JWT_EXPIRE_MINUTES` (mặc định 720 phút) hoặc được ký bằng khóa khác. | Viewer | Token hết hạn hoặc sai chữ ký | Lỗi 401 | Must |
| FR-01.5 | Đăng xuất | Hệ thống phải xóa token khỏi trình duyệt và chuyển về trang đăng nhập khi người dùng đăng xuất hoặc khi API trả 401. | Viewer | Thao tác đăng xuất hoặc phản hồi 401 | Trang đăng nhập | Should |
| FR-01.6 | Kiểm tra quyền | Hệ thống phải từ chối với mã `FORBIDDEN` (403) mọi yêu cầu REST của vai trò không có quyền theo ma trận ở mục 1.3. | Viewer | Token, đường dẫn API | Kết quả hoặc lỗi 403 | Must |
| FR-01.7 | Vai trò lấy từ cơ sở dữ liệu | Hệ thống phải xác định vai trò bằng bản ghi tài khoản trong cơ sở dữ liệu ở mỗi yêu cầu, không dùng trường vai trò trong token. | Viewer | Token | Vai trò hiện hành | Must |
| FR-01.8 | Tạo người dùng | Hệ thống phải cho Admin tạo tài khoản với tên đăng nhập 3–64 ký tự `[A-Za-z0-9_.-]`, mật khẩu 6–128 ký tự và một trong bốn vai trò; tên trùng thì trả `USERNAME_TAKEN` (409). | Admin | Tên đăng nhập, mật khẩu, vai trò | Tài khoản mới hoặc lỗi | Must |
| FR-01.9 | Sửa người dùng | Hệ thống phải cho Admin đổi vai trò, đặt lại mật khẩu và khóa hoặc mở khóa một tài khoản. | Admin | Mã tài khoản, trường cần đổi | Tài khoản đã cập nhật | Must |
| FR-01.10 | Xóa người dùng | Hệ thống phải thực hiện thao tác xóa tài khoản bằng cách khóa tài khoản đó, giữ nguyên dữ liệu lịch sử liên quan. | Admin | Mã tài khoản | Tài khoản có `is_active = false` | Should |
| FR-01.11 | Chống tự khóa | Hệ thống phải từ chối khi Admin tự khóa (`CANNOT_DISABLE_SELF`) hoặc tự hạ vai trò (`CANNOT_DEMOTE_SELF`) của chính mình. | Admin | Mã tài khoản của chính Admin | Lỗi 400 | Must |
| FR-01.12 | Thống kê người dùng | Hệ thống phải hiển thị trên trang Tổng quan số tài khoản đang hoạt động theo từng vai trò. | Admin | Không có | Bảng đếm theo vai trò | Could |
| FR-01.13 | Menu theo vai trò | Hệ thống phải chỉ hiển thị trong menu những trang mà vai trò hiện tại được phép mở. | Viewer | Vai trò | Menu đã lọc | Should |

### 3.2 Phân hệ Quản trị cấu hình

**FR-02. Cấu hình LLM**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-02.1 | Quản lý cấu hình LLM | Hệ thống phải cho Admin tạo, sửa, xóa cấu hình LLM gồm tên, model, `base_url`, API key, `temperature` (0–2), `max_iterations` (1–20), `max_tool_rounds` (0–10). | Admin | Các trường cấu hình | Cấu hình đã lưu | Must |
| FR-02.2 | Mã hóa API key | Hệ thống phải mã hóa API key bằng Fernet trước khi lưu vào cơ sở dữ liệu. | Admin | API key | Bản mã trong cơ sở dữ liệu | Must |
| FR-02.3 | Che API key | Hệ thống phải chỉ trả về 4 ký tự cuối của API key (`api_key_hint`) trong mọi phản hồi. | Supervisor | Yêu cầu xem cấu hình | Cấu hình kèm `api_key_hint` | Must |
| FR-02.4 | Kiểm tra kết nối LLM | Hệ thống phải gửi một yêu cầu thử tới dịch vụ LLM theo cấu hình đã chọn và trả về kết quả thành công hay không, độ trễ (ms) và thông báo. | Admin | Mã cấu hình | `ok`, `latency_ms`, `message` | Should |
| FR-02.5 | Xem danh sách cấu hình | Hệ thống phải cho Supervisor và Operator xem danh sách cấu hình LLM ở chế độ chỉ đọc. | Supervisor | Không có | Danh sách cấu hình (không có key) | Should |

**FR-03. Camera và ROI**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-03.1 | Quản lý camera | Hệ thống phải cho Admin tạo, sửa, xóa camera với loại nguồn `video_file`, `rtsp`, `sumo_screenshot` hoặc `mock`, gắn với kịch bản `3way` hoặc `4way`. | Admin | Tên, loại nguồn, link, kịch bản, bộ nhận diện, FPS mục tiêu (0–30), ngưỡng tin cậy (0–1) | Camera đã lưu | Must |
| FR-03.2 | Vẽ ROI | Hệ thống phải lưu ROI là đa giác 3–50 đỉnh, tọa độ chuẩn hóa trong [0, 1], gắn với `movement_id` dạng `<edge>--<l\|s\|r>`; dữ liệu sai thì trả 422. | Admin | Danh sách đỉnh, `movement_id` | ROI đã lưu hoặc lỗi 422 | Must |
| FR-03.3 | Vạch đếm | Hệ thống phải lưu cho mỗi hướng một vạch đếm gồm 2 điểm chuẩn hóa. | Admin | Hai điểm cho mỗi `movement_id` | Vạch đếm đã lưu | Should |
| FR-03.4 | Tải video lên | Hệ thống phải nhận file video có đuôi được phép, dung lượng ≤ `MAX_UPLOAD_MB` (mặc định 2048 MB) và OpenCV đọc được; vi phạm thì trả `VIDEO_TYPE_NOT_ALLOWED`, `VIDEO_TOO_LARGE`, `VIDEO_EMPTY` hoặc `VIDEO_UNREADABLE`. | Admin | File video | `uri` trên máy chủ, kích thước khung, FPS, thời lượng | Should |
| FR-03.5 | Kiểm tra link camera mạng | Hệ thống phải chỉ chấp nhận link camera bắt đầu bằng `rtsp://`, `rtsps://`, `http://` hoặc `https://`; thiếu link thì trả `CAMERA_URI_REQUIRED`, sai dạng thì trả `CAMERA_URI_INVALID`. | Admin | Link camera | Camera đã lưu hoặc lỗi 400 | Must |
| FR-03.6 | Che thông tin đăng nhập trong link | Hệ thống phải thay thông tin đăng nhập trong link camera bằng `***` khi trả về cho người dùng không phải Admin. | Viewer | Yêu cầu xem camera | Link đã che | Must |
| FR-03.7 | Bảo vệ camera đang dùng | Hệ thống phải từ chối sửa, xóa và tắt xem trước camera đang được lần chạy hoạt động sử dụng (`CAMERA_IN_USE`, 409). | Operator | Mã camera | Lỗi 409 | Should |
| FR-03.8 | Xem trước camera | Hệ thống phải cho Operator bật và tắt xem trước camera; khi bật, hệ thống phải cung cấp ảnh chụp JPEG và luồng MJPEG có khung nhận diện. | Operator | Mã camera | Ảnh JPEG, luồng MJPEG, số đếm theo hướng | Must |
| FR-03.9 | Giới hạn camera SUMO-GUI | Hệ thống phải từ chối xem trước camera `sumo_screenshot` ngoài lần chạy có GUI (`PREVIEW_UNAVAILABLE`). | Operator | Mã camera `sumo_screenshot` | Lỗi 400 | Could |
| FR-03.10 | Vòng đời camera theo lần chạy | Hệ thống phải tắt camera do lần chạy bật khi lần chạy kết thúc, và giữ nguyên camera đã được bật xem trước từ trước lần chạy. | Operator | Lần chạy có camera | Trạng thái camera sau lần chạy | Should |

**FR-04. Kịch bản sự kiện**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-04.1 | Tạo file sự kiện | Hệ thống phải cho Operator tạo file sự kiện YAML qua biểu mẫu, gồm: xe ưu tiên (loại `ambulance`/`rescue`/`police`/`fire`, thời điểm xuất phát, tuyến ≥ 2 đoạn đường, mức ưu tiên 1–5); tai nạn (đoạn đường, làn, vị trí, loại, thời lượng); hỏng cảm biến (mã cảm biến, thời lượng). | Operator | Tên file (1–64 ký tự `[A-Za-z0-9_-]`), danh sách sự kiện | File YAML trong `scenarios/<kịch bản>/events/` | Must |
| FR-04.2 | Kiểm tra file sự kiện | Hệ thống phải đối chiếu tên đoạn đường và mã cảm biến với mạng SUMO của kịch bản; sai thì trả `INVALID_EVENT_CONFIG` (400) kèm danh sách từng lỗi. | Operator | Nội dung file sự kiện | Lỗi 400 với danh sách lỗi | Must |
| FR-04.3 | Chống trùng tên | Hệ thống phải từ chối tạo file sự kiện trùng tên với file đã có (`EVENT_CONFIG_EXISTS`, 409). | Operator | Tên file | Lỗi 409 | Must |
| FR-04.4 | Xem kịch bản | Hệ thống phải hiển thị cho mọi người dùng danh sách hướng di chuyển, pha, đoạn đường và file sự kiện của mỗi kịch bản. | Viewer | Tên kịch bản | Cấu trúc kịch bản, nội dung YAML | Should |

**FR-17. Địa điểm trên bản đồ**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-17.1 | Quản lý địa điểm | Hệ thống phải cho Admin tạo, sửa, xóa địa điểm gồm tên (1–100 ký tự), địa chỉ, mô tả, vĩ độ [-90, 90], kinh độ [-180, 180], kịch bản và camera gắn kèm. | Admin | Các trường địa điểm | Địa điểm đã lưu hoặc lỗi 422 | Should |
| FR-17.2 | Kiểm tra camera của địa điểm | Hệ thống phải từ chối gắn camera thuộc kịch bản khác với kịch bản của địa điểm (`CAMERA_SCENARIO_MISMATCH`). | Admin | Mã camera, kịch bản | Lỗi 400 | Should |
| FR-17.3 | Gỡ liên kết khi xóa camera | Hệ thống phải gỡ liên kết camera khỏi mọi địa điểm khi camera đó bị xóa. | Admin | Mã camera bị xóa | Địa điểm không còn camera | Should |
| FR-17.4 | Hiển thị bản đồ | Hệ thống phải hiển thị các địa điểm trên bản đồ OpenStreetMap, kèm trạng thái camera (đang chạy hay không) và lần chạy đang hoạt động tại địa điểm. | Viewer | Không có | Bản đồ có đánh dấu và trạng thái | Should |
| FR-17.5 | Tạo lần chạy từ địa điểm | Hệ thống phải mở biểu mẫu tạo lần chạy đã điền sẵn kịch bản và camera của địa điểm khi Operator chọn "Tạo lần chạy tại đây". | Operator | Địa điểm | Biểu mẫu tạo lần chạy đã điền sẵn | Could |

### 3.3 Phân hệ Nhận diện và đếm xe

**FR-14. Đếm xe bằng YOLO**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-14.1 | Chọn bộ nhận diện | Hệ thống phải cho mỗi camera chọn bộ nhận diện `mock` hoặc `custom` (model của nhóm), kèm tùy chọn riêng (`model_path`, `imgsz`, `device`...). | Admin | Loại bộ nhận diện, `detector_options` | Bộ nhận diện được nạp cho camera | Must |
| FR-14.2 | Nhận diện 5 lớp xe | Hệ thống phải phát hiện xe trên mỗi khung hình bằng model YOLO của nhóm với 5 lớp `car`, `motorcycle`, `bus`, `truck`, `emergency`, và chuẩn hóa nhãn tương đương (`motorbike` → `motorcycle`; `ambulance`, `fire truck`, `police car` → `emergency`). | Camera | Khung hình BGR | Danh sách khung xe (tọa độ, nhãn, độ tin cậy) | Must |
| FR-14.3 | Gán xe vào hướng | Hệ thống phải gán mỗi xe vào hướng có ROI chứa điểm neo của xe (`bottom_center` hoặc `center`) và đếm số xe theo từng hướng. | Camera | Khung xe, ROI | `vehicle_count` theo `movement_id` | Must |
| FR-14.4 | Ước lượng độ chiếm dụng | Hệ thống phải tính độ chiếm dụng ước lượng của mỗi hướng bằng diện tích (hợp các khung xe ∩ ROI) / diện tích ROI × 100. | Camera | Khung xe, ROI | `occupancy_est` (0–100 %) | Must |
| FR-14.5 | Đếm qua vạch | Hệ thống phải đếm mỗi xe được theo vết đúng một lần khi điểm chân của xe cắt qua vạch đếm và nằm trong ROI của hướng đó. | Camera | Khung xe có `track_id`, vạch đếm, ROI | `line_count` theo hướng | Should |
| FR-14.6 | Bầu loại xe theo vết | Hệ thống phải xác định loại xe được đếm qua vạch bằng cách bầu trên toàn bộ vết, mỗi khung có trọng số bằng độ tin cậy. | Camera | Lịch sử nhãn của vết | `line_classes` theo hướng | Should |
| FR-14.7 | Lưu lượng | Hệ thống phải tính lưu lượng xe/phút của mỗi hướng từ số xe qua vạch trong 60 giây gần nhất. | Camera | Thời điểm các lần qua vạch | `flow_per_min` | Should |
| FR-14.8 | Chống rung | Hệ thống phải căn mỗi khung về ảnh tham chiếu bằng homography trước khi áp ROI và vạch đếm, và giữ homography gần nhất khi việc khớp ảnh thất bại. | Camera | Khung hình, ảnh tham chiếu | ROI và vạch theo tọa độ đã căn | Should |
| FR-14.9 | Trạng thái camera | Hệ thống phải báo trạng thái camera là `offline` khi không có khung mới quá `stale_seconds` (mặc định 3 giây), `degraded` khi FPS thấp, và `ok` trong các trường hợp còn lại. | Camera | Thời điểm khung gần nhất, FPS | `status` của observation | Must |
| FR-14.10 | Nhận diện đèn ưu tiên **[ĐỀ XUẤT]** | Hệ thống phải nhận biết xe lớp `emergency` đang bật đèn nháy đỏ/xanh bằng bộ phát hiện theo thời gian (`vision/emergency_lights.py`). Module đã có code và test riêng nhưng **chưa được tích hợp** vào pipeline camera. | Camera | Chuỗi khung của xe `emergency` có `track_id` | Trạng thái đèn nháy của từng xe | Could |

### 3.4 Phân hệ Điều khiển lần chạy và ra quyết định pha

**FR-19. Tạo và khởi động lần chạy** *(bổ sung so với SRS 2.0)*

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-19.1 | Tạo lần chạy | Hệ thống phải tạo lần chạy từ các tham số: kịch bản, file sự kiện, bộ điều khiển, nguồn quan sát, cấu hình LLM, camera, giới hạn thời gian (1–36 000 giây mô phỏng), thời gian xanh của đèn cố định (4–3 599 giây) và tùy chọn GUI. | Operator | Các tham số lần chạy | Lần chạy ở trạng thái `queued` rồi `running` | Must |
| FR-19.2 | Một lần chạy hoạt động | Hệ thống phải từ chối tạo lần chạy mới với mã `RUN_ALREADY_ACTIVE` (409) khi đang có lần chạy hoạt động, kể cả khi hai yêu cầu tạo được gửi đồng thời. | Operator | Yêu cầu tạo lần chạy | Lỗi 409 kèm `active_run_id` | Must |
| FR-19.3 | Kiểm tra cấu hình lần chạy | Hệ thống phải từ chối cấu hình sai với mã lỗi tương ứng: `EVENT_CONFIG_NOT_FOUND`, `CAMERA_REQUIRED`, `CAMERA_SCENARIO_MISMATCH`, `LLM_PROFILE_REQUIRED` (chế độ `real`), `DETECTOR_NOT_IMPLEMENTED`, `INVALID_RUN_CONFIG`. | Operator | Các tham số lần chạy | Lỗi 400 | Must |
| FR-19.4 | Ghi nhận lỗi mô phỏng | Hệ thống phải chuyển lần chạy sang `failed` kèm thông báo lỗi khi mô phỏng gặp lỗi. | SUMO | Ngoại lệ từ mô phỏng | Lần chạy `failed`, trường `error` | Must |
| FR-19.5 | Chống treo trạng thái | Hệ thống phải chuyển lần chạy sang `failed` khi luồng mô phỏng kết thúc mà không gửi bảng kết quả. | SUMO | Luồng kết thúc không có kết quả | Lần chạy `failed` | Should |
| FR-19.6 | Dọn camera khi không khởi động được | Hệ thống phải tắt camera đã bật cho lần chạy khi lần chạy không khởi động được. | Operator | Lần chạy lỗi khi khởi động | Camera đã tắt | Should |

**FR-05. Bộ điều khiển**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-05.1 | Chọn bộ điều khiển | Hệ thống phải cho chọn một trong bốn bộ điều khiển `llm`, `maxpressure`, `fixtime`, `manual` khi tạo lần chạy. | Operator | Loại bộ điều khiển | Lần chạy dùng bộ điều khiển đã chọn | Must |
| FR-05.2 | Đèn cố định | Hệ thống phải luân phiên các pha theo thứ tự 0, 1, …, n−1 với thời gian xanh mỗi pha bằng giá trị cấu hình (mặc định 20 giây). | SUMO | Số pha, thời gian xanh | Pha kế tiếp, nguồn `fixtime` | Must |
| FR-05.3 | Thủ công | Hệ thống phải giữ nguyên pha hiện tại ở mỗi bước khi bộ điều khiển là `manual`, cho tới khi Operator ép pha. | SUMO | Pha hiện tại | Pha giữ nguyên, nguồn `manual` | Should |
| FR-05.4 | Bộ điều khiển LLM | Hệ thống phải gửi cho Dịch vụ LLM trạng thái nút giao và khuyến nghị Max-Pressure, cho phép LLM gọi công cụ quan sát, và nhận về một pha kèm lời giải thích. | Dịch vụ LLM | Snapshot trạng thái, khuyến nghị MP | Pha, giải thích, danh sách tool đã gọi, độ trễ | Must |

**FR-06. Nguồn quan sát**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-06.1 | Chọn nguồn quan sát | Hệ thống phải cho chọn nguồn quan sát `detector` (cảm biến SUMO), `camera` hoặc `fused` khi tạo lần chạy. | Operator | Nguồn quan sát | Lần chạy dùng nguồn đã chọn | Must |
| FR-06.2 | Chế độ camera | Hệ thống phải lấy độ chiếm dụng và tính Max-Pressure từ camera khi nguồn quan sát là `camera`. | Camera | Observation của camera | Độ chiếm dụng theo hướng | Must |
| FR-06.3 | Chế độ kết hợp | Hệ thống phải dùng số liệu camera cho hướng có số liệu camera và số liệu cảm biến cho các hướng còn lại khi nguồn là `fused`; khi camera `offline`, hệ thống phải dùng cảm biến cho mọi hướng. | Camera | Observation camera, số liệu cảm biến | Độ chiếm dụng đã kết hợp | Must |
| FR-06.4 | Công cụ camera cho LLM | Hệ thống phải cung cấp cho LLM công cụ `get_camera_observation` trả về số xe, độ chiếm dụng ước lượng, số xe qua vạch và lưu lượng của từng hướng khi lần chạy có camera. | Dịch vụ LLM | Lời gọi công cụ | Observation rút gọn | Should |
| FR-06.5 | Ghi nguồn số liệu | Hệ thống phải ghi cho từng hướng nguồn số liệu đã dùng (`camera` hoặc `sumo`) để giao diện hiển thị. | Camera | Kết quả kết hợp | Bảng nguồn theo hướng | Should |
| FR-06.6 | Luân phiên pha khi mất camera | Hệ thống phải chọn pha luân phiên theo thứ tự, mỗi pha xanh 20 giây, với nguồn quyết định `fixtime` và không gọi LLM, khi nguồn quan sát là `camera`, camera `offline` và bộ điều khiển là `llm` hoặc `maxpressure`; khi camera có hình lại, bộ điều khiển quyết định tiếp. | Camera | Trạng thái camera, pha hiện tại, thời gian mô phỏng | Pha luân phiên, lời giải thích "Camera offline…" | Must |

**FR-15. Max-Pressure**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-15.1 | Chọn pha Max-Pressure | Hệ thống phải chọn pha có tổng độ chiếm dụng lớn nhất trên tập hướng mà pha đó cho đi; hướng không có số liệu (`null`) được tính bằng 0. | SUMO | Độ chiếm dụng theo hướng, bảng pha–hướng | Pha MP, điểm áp lực của từng pha | Must |
| FR-15.2 | Ghi khuyến nghị MP | Hệ thống phải ghi pha Max-Pressure (`mp_phase_id`) ở mọi bước, kể cả khi bộ điều khiển không phải Max-Pressure. | SUMO | Độ chiếm dụng | `mp_phase_id` trong bản ghi bước | Should |
| FR-15.3 | Max-Pressure từ camera | Hệ thống phải tính Max-Pressure từ độ chiếm dụng ước lượng của camera khi nguồn quan sát là `camera`. | Camera | `occupancy_est` | Pha MP | Must |

**FR-16. Ràng buộc an toàn khi chuyển pha**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-16.1 | Chỉ chọn chỉ số pha | Hệ thống phải biểu diễn mọi quyết định (LLM, Max-Pressure, đèn cố định, thủ công, ép pha) là một chỉ số pha; không bộ điều khiển nào được đặt trạng thái từng bóng đèn. | SUMO | Quyết định của bộ điều khiển | Chỉ số pha gửi tới SUMO | Must |
| FR-16.2 | Chặn pha ngoài khoảng | Hệ thống phải không bao giờ gửi tới SUMO một chỉ số pha nằm ngoài khoảng `0..phase_num−1`, bất kể nguồn quyết định. | SUMO | Chỉ số pha | Pha hợp lệ được thi hành | Must |
| FR-16.3 | Từ chối ép pha không tồn tại | Hệ thống phải từ chối ép pha có chỉ số không tồn tại với mã `INVALID_PHASE` (400) và giữ nguyên pha hiện tại. | Operator | `phase_id` | Lỗi 400 | Must |
| FR-16.4 | Công cụ LLM chỉ đọc | Hệ thống phải chỉ cấp cho LLM các công cụ đọc dữ liệu (quan sát, khuyến nghị); không công cụ nào cho phép đổi thời lượng pha, đèn vàng, lệnh ép pha hoặc cơ chế dự phòng. | Dịch vụ LLM | Danh sách công cụ | Bộ công cụ chỉ đọc | Must |

**FR-10. Dự phòng khi LLM lỗi**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-10.1 | Dự phòng khi lỗi API | Hệ thống phải dùng pha Max-Pressure ngay trong bước đó, với nguồn quyết định `traditional_fallback`, khi lời gọi LLM lỗi API hoặc quá 10 giây. | Dịch vụ LLM | Lỗi API hoặc hết thời gian chờ | Pha MP | Must |
| FR-10.2 | Nhắc lại khi sai định dạng | Hệ thống phải gửi lại cho LLM một lời nhắc sửa định dạng (không cho gọi công cụ) khi câu trả lời không có pha hợp lệ, và dùng Max-Pressure nếu câu trả lời thứ hai vẫn không hợp lệ. | Dịch vụ LLM | Câu trả lời không hợp lệ | Pha LLM hợp lệ hoặc pha MP | Must |
| FR-10.3 | Cảnh báo dự phòng | Hệ thống phải phát cảnh báo `LLM_FALLBACK` ở mỗi bước dùng dự phòng. | Dịch vụ LLM | Bước dùng dự phòng | Cảnh báo mức `warning` | Must |
| FR-10.4 | Đếm số lần dự phòng | Hệ thống phải ghi số bước dùng dự phòng (`fallbacks`) vào kết quả lần chạy. | SUMO | Các bước của lần chạy | Trường `fallbacks` | Should |

**FR-09. Can thiệp thủ công**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-09.1 | Ép pha | Hệ thống phải nhận lệnh ép pha gồm `phase_id` và số bước giữ `hold_steps` (1–100, mặc định 3) khi lần chạy ở trạng thái `running` hoặc `paused`. | Operator | `phase_id`, `hold_steps` | Lệnh ép pha có hiệu lực | Must |
| FR-09.2 | Ưu tiên lệnh ép pha | Hệ thống phải thi hành pha ép thay cho quyết định của bộ điều khiển trong đúng `hold_steps` bước kế tiếp, với nguồn quyết định `manual_override`. | Operator | Lệnh ép pha | Các bước có nguồn `manual_override` | Must |
| FR-09.3 | Nhật ký can thiệp | Hệ thống phải ghi vào `override_logs` người thực hiện, pha, số bước giữ và thời điểm của mỗi lệnh ép pha và mỗi lệnh hủy. | Operator | Lệnh ép hoặc hủy | Bản ghi nhật ký | Must |
| FR-09.4 | Cảnh báo ép pha | Hệ thống phải phát cảnh báo `OVERRIDE` tới mọi người đang giám sát khi có lệnh ép pha. | Operator | Lệnh ép pha | Cảnh báo qua WebSocket | Should |
| FR-09.5 | Hủy ép pha | Hệ thống phải cho Supervisor hủy lệnh ép pha đang có hiệu lực; bộ điều khiển quyết định lại từ bước kế tiếp. | Supervisor | Mã lần chạy | Lệnh ép pha bị hủy | Must |
| FR-09.6 | Từ chối khi lần chạy không hoạt động | Hệ thống phải từ chối ép pha và hủy ép pha với mã `RUN_NOT_ACTIVE` (409) khi lần chạy đã kết thúc. | Supervisor | Mã lần chạy đã kết thúc | Lỗi 409 | Must |

**FR-18. Tạm dừng, tiếp tục, dừng lần chạy** *(bổ sung so với SRS 2.0)*

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-18.1 | Tạm dừng | Hệ thống phải dừng vòng lặp trước bước quyết định kế tiếp và chuyển lần chạy sang `paused` khi nhận lệnh tạm dừng. | Supervisor | Mã lần chạy | Trạng thái `paused` | Must |
| FR-18.2 | Tiếp tục | Hệ thống phải tiếp tục lần chạy từ đúng bước đã dừng và chuyển về `running` khi nhận lệnh tiếp tục. | Supervisor | Mã lần chạy | Trạng thái `running` | Must |
| FR-18.3 | Dừng | Hệ thống phải kết thúc bước đang làm, đóng mô phỏng, chuyển lần chạy sang `stopped` và vẫn tính bảng kết quả khi nhận lệnh dừng. | Supervisor | Mã lần chạy | Trạng thái `stopping` rồi `stopped`, bảng kết quả | Must |
| FR-18.4 | Từ chối khi đã kết thúc | Hệ thống phải từ chối tạm dừng, tiếp tục, dừng với mã `RUN_NOT_ACTIVE` (409) khi lần chạy đã kết thúc. | Supervisor | Mã lần chạy đã kết thúc | Lỗi 409 | Must |

### 3.5 Phân hệ Giám sát trực tiếp và cảnh báo

**FR-07. Đẩy trạng thái qua WebSocket**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-07.1 | Đẩy trạng thái mỗi bước | Hệ thống phải gửi tới mọi client đang kết nối `/ws/runs/{id}` một message trạng thái ngay sau khi mỗi bước kết thúc; mọi message phải khớp `contracts/ws_messages.schema.json`. | Viewer | Bước vừa xong | Message trạng thái và quyết định | Must |
| FR-07.2 | Đồng bộ client vào muộn | Hệ thống phải gửi ngay cho client vừa kết nối trạng thái lần chạy, cấu trúc nút giao và bước gần nhất. | Viewer | Kết nối WebSocket mới | Message trạng thái hiện tại | Must |
| FR-07.3 | Từ chối kết nối sai | Hệ thống phải đóng kết nối WebSocket với mã 4401 khi token sai và mã 4404 khi lần chạy không tồn tại. | Viewer | Token, mã lần chạy | Kết nối bị đóng | Must |

**FR-08. Hiển thị giám sát**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-08.1 | Sơ đồ nút giao | Hệ thống phải vẽ sơ đồ nút giao thể hiện pha đang xanh, màu từng làn theo độ chiếm dụng, làn có xe ưu tiên, làn có sự cố và cảm biến hỏng. | Viewer | Message trạng thái | Sơ đồ nút giao | Must |
| FR-08.2 | Bảng quyết định | Hệ thống phải hiển thị cho mỗi bước: pha được chọn, nguồn quyết định, lời giải thích, các công cụ LLM đã gọi, độ trễ, và quyết định có trùng Max-Pressure hay không. | Viewer | Message quyết định | Bảng quyết định | Must |
| FR-08.3 | Hình camera có chú thích | Hệ thống phải hiển thị hình camera có khung nhận diện, trong đó xe nằm trong ROI được vẽ khung đỏ và xe ngoài mọi ROI được vẽ khung xám. | Viewer | Khung hình, khung xe, ROI | Ảnh có chú thích | Should |
| FR-08.4 | Biểu đồ áp lực | Hệ thống phải hiển thị tổng độ chiếm dụng của từng pha ở mỗi bước. | Viewer | Độ chiếm dụng, bảng pha–hướng | Biểu đồ áp lực theo pha | Should |
| FR-08.5 | Bảng kết quả | Hệ thống phải hiển thị bảng kết quả khi lần chạy kết thúc. | Viewer | Message kết thúc | Bảng kết quả | Must |
| FR-08.6 | Chọn lần chạy mặc định | Hệ thống phải mở trang giám sát với lần chạy đang hoạt động; nếu không có thì với lần chạy gần nhất. | Viewer | Không có | Lần chạy được hiển thị | Should |

**FR-13. Cảnh báo**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-13.1 | Cảnh báo xe ưu tiên | Hệ thống phải phát cảnh báo `EMERGENCY_APPROACHING` khi một xe ưu tiên mới xuất hiện trên các làn vào nút giao. | SUMO | Danh sách xe ưu tiên | Cảnh báo | Must |
| FR-13.2 | Cảnh báo tai nạn | Hệ thống phải phát cảnh báo `ACCIDENT` khi một tai nạn bắt đầu chặn làn. | SUMO | Danh sách sự cố | Cảnh báo | Must |
| FR-13.3 | Cảnh báo hỏng cảm biến | Hệ thống phải phát cảnh báo `SENSOR_FAILURE` khi một cảm biến chuyển sang hỏng. | SUMO | Trạng thái cảm biến | Cảnh báo | Must |
| FR-13.4 | Cảnh báo mất camera | Hệ thống phải phát cảnh báo `CAMERA_OFFLINE` khi camera của lần chạy chuyển sang `offline`. | Camera | Trạng thái camera | Cảnh báo | Must |
| FR-13.5 | Không lặp cảnh báo | Hệ thống phải phát mỗi cảnh báo đúng một lần cho mỗi lần chuyển trạng thái, không lặp lại ở các bước sau khi trạng thái không đổi. | SUMO | Chuỗi trạng thái | Mỗi chuyển trạng thái một cảnh báo | Must |

### 3.6 Phân hệ Lịch sử, phát lại và báo cáo

**FR-11. Lưu và phát lại**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-11.1 | Lưu từng bước | Hệ thống phải lưu mỗi bước gồm số bước, thời gian mô phỏng, pha, nguồn quyết định, lời giải thích, pha MP, trạng thái và chi tiết quyết định. | SUMO | Bước vừa xong | Bản ghi `run_steps` | Must |
| FR-11.2 | Danh sách và chi tiết | Hệ thống phải hiển thị danh sách lần chạy và chi tiết từng lần chạy (cấu hình, trạng thái, thời điểm, kết quả). | Viewer | Bộ lọc trạng thái | Danh sách và trang chi tiết | Must |
| FR-11.3 | Phát lại | Hệ thống phải cho người dùng kéo thanh trượt để xem trạng thái và quyết định của từng bước đã lưu. | Viewer | Vị trí thanh trượt | Trạng thái của bước được chọn | Must |
| FR-11.4 | Xem nhật ký can thiệp | Hệ thống phải hiển thị nhật ký ép pha và hủy ép pha của một lần chạy. | Viewer | Mã lần chạy | Danh sách bản ghi `override_logs` | Should |

**FR-12. So sánh và xuất báo cáo**

| Mã | Tên | Mô tả | Tác nhân | Đầu vào | Đầu ra | Ưu tiên |
|---|---|---|---|---|---|---|
| FR-12.1 | Chọn lần chạy để so sánh | Hệ thống phải cho so sánh từ 1 đến 10 lần chạy đã kết thúc; ngoài khoảng đó thì trả `BAD_COMPARE` (400). | Viewer | Danh sách mã lần chạy | Bảng so sánh hoặc lỗi 400 | Must |
| FR-12.2 | Chỉ số so sánh | Hệ thống phải tính cho mỗi lần chạy: số xe, tỉ lệ hoàn thành, thời gian di chuyển và thời gian chờ trung bình của xe thường và của xe ưu tiên (tách riêng), số quyết định LLM, số lần dự phòng, số lần ép pha, tỉ lệ quyết định LLM trùng Max-Pressure. | Viewer | Kết quả các lần chạy | Bảng và biểu đồ cột | Must |
| FR-12.3 | Xuất CSV | Hệ thống phải xuất các bước của một lần chạy thành file CSV có dòng tiêu đề, mỗi bước một dòng. | Viewer | Mã lần chạy | File CSV | Must |
| FR-12.4 | Xuất JSON | Hệ thống phải xuất một lần chạy thành file JSON gồm thông tin lần chạy (`run`) và danh sách bước (`steps`). | Viewer | Mã lần chạy | File JSON | Must |

---

## 4. Yêu cầu phi chức năng

Mỗi yêu cầu có chỉ số đo được, cách kiểm chứng và kết quả đo gần nhất. Kết quả lấy từ [test_plan.md](test_plan.md) và handoff của nhóm; yêu cầu chưa đo được ghi rõ. NFR-01 đến NFR-12 tách từ SRS 2.0; NFR-13 đến NFR-16 là phần bổ sung.

| Mã | Loại | Mô tả | Chỉ số đo được | Cách kiểm chứng | Kết quả gần nhất |
|---|---|---|---|---|---|
| NFR-01 | Khả năng kiểm thử | Hệ thống phải chạy được mọi use case ở chế độ `SIM_MODE=mock` trên máy không cài SUMO, không có API key LLM, không có GPU. | 100 % use case UC01–UC17 thực hiện được ở chế độ mock | Chạy `pytest -m "not sumo and not llm and not model"`, `npm test` và demo mock trên máy không có SUMO/GPU | 169/169 test Python và 26/26 test frontend đạt (22/12/2026) |
| NFR-02.1 | Triển khai | Hệ thống phải khởi động được bằng một lệnh trên máy có Docker. | 1 lệnh `docker compose up --build` | Làm theo README trên máy sạch có Docker | Chưa build thử (máy nhóm không có Docker) |
| NFR-02.2 | Triển khai | Hệ thống phải cài và chạy được bằng các lệnh pip/npm trong README_DOAN mục 9 trên máy không có Docker. | Số bước không nằm trong README = 0 | Làm theo README trên máy sạch | Đạt |
| NFR-03.1 | Bảo mật | Hệ thống phải không lưu API key dạng rõ trong mã nguồn và cơ sở dữ liệu. | 0 API key dạng rõ | `test_api_key_encrypted_at_rest`; tìm chuỗi key trong repo | Đạt |
| NFR-03.2 | Bảo mật | Hệ thống phải không trả về quá 4 ký tự cuối của API key qua API. | ≤ 4 ký tự | `test_llm_profile_crud_hides_key` | Đạt |
| NFR-03.3 | Bảo mật | Hệ thống phải băm mật khẩu bằng bcrypt và không trả giá trị băm qua API. | 0 phản hồi chứa mật khẩu hoặc giá trị băm | `test_password_hash_is_never_returned` | Đạt |
| NFR-03.4 | Bảo mật | Hệ thống phải giới hạn thời hạn token. | Thời hạn ≤ 720 phút (mặc định) | `test_token_signed_with_another_secret_or_expired_is_rejected` | Đạt |
| NFR-03.5 | Bảo mật | Hệ thống phải áp dụng thay đổi vai trò hoặc khóa tài khoản ngay ở yêu cầu kế tiếp của người đó. | Độ trễ hiệu lực = 1 yêu cầu | `test_role_comes_from_the_database_not_the_token`, `test_locked_user_loses_access_immediately` | Đạt |
| NFR-03.6 | Bảo mật | Mọi route REST phải được khai báo quyền trong bảng phân quyền kiểm thử. | 100 % route có khai báo; route mới không khai báo làm test thất bại | `test_every_route_has_a_permission`, `test_roles_on_every_route` | Đạt |
| NFR-04 | Bảo trì | Mã backend phải được kiểm thử tự động đủ rộng. | Độ phủ test backend ≥ 70 % | `pytest --cov` | 91 % (06/12/2026) |
| NFR-05.1 | Dễ sử dụng | Giao diện phải dùng tiếng Việt. | 100 % nhãn, nút, thông báo hiển thị bằng tiếng Việt | Rà soát từng trang trong E2E | Đạt |
| NFR-05.2 | Dễ sử dụng | Giao diện phải dùng được trên màn hình máy tính và điện thoại. | 0 thanh cuộn ngang ở độ rộng 1280 px và 390 px | E2E Playwright ở 1500 px và 390 px | Đạt, 0 lỗi console |
| NFR-05.3 | Dễ sử dụng **[ĐỀ XUẤT]** | Operator mới phải tự tạo được lần chạy đầu tiên khi chỉ có hướng dẫn sử dụng. | ≥ 80 % người thử hoàn thành trong ≤ 5 phút **[ĐỀ XUẤT]** | Thử nghiệm với ≥ 3 người chưa dùng hệ thống, chỉ đưa [user_manual.md](user_manual.md) **[ĐỀ XUẤT]** | Chưa đo |
| NFR-06 | Tương thích | Các CLI nghiên cứu gốc `research/run_*.py` phải chạy như trước khi có SmartLight. | Chạy hết kịch bản, 0 lỗi, định dạng nhật ký không đổi | `test_cli_still_runs` | Đạt |
| NFR-07.1 | Độ tin cậy | Hệ thống phải phát hiện camera mất tín hiệu. | Không có khung mới quá 3 giây → `offline`; cảnh báo `CAMERA_OFFLINE` ở bước quyết định kế tiếp | `test_pipeline_runs_and_goes_offline_when_stale`, `test_camera_offline_alert` | Đạt |
| NFR-07.2 | Độ tin cậy | Hệ thống phải chuyển sang cảm biến khi camera mất ở chế độ `fused`. | Chuyển trong cùng bước phát hiện `offline`, cho 100 % hướng | `test_fuse_occupancy_offline_camera_uses_all_sumo` | Đạt |
| NFR-07.3 | Độ tin cậy | Hệ thống phải giới hạn thời gian chờ LLM và dự phòng trong cùng bước. | Chờ ≤ 10 giây mỗi lời gọi; nhắc lại ≤ 1 lần; dự phòng trong cùng bước | `test_llm_api_error_falls_back_to_mp`, `test_llm_invalid_phase_is_retried_once_without_tools`, `test_llm_invalid_phase_twice_falls_back_to_mp` | Đạt |
| NFR-07.4 | Độ tin cậy | Camera RTSP mất kết nối phải tự kết nối lại. | Thử lại mỗi 5 giây | **[CẦN BỔ SUNG]** test tự động; hiện kiểm bằng tay | Theo SRS 2.0: đạt |
| NFR-07.5 | Độ tin cậy | Lỗi camera hoặc LLM phải không làm lần chạy thất bại. | 0 lần chạy chuyển `failed` vì camera hoặc LLM | `test_camera_offline_alert`, `test_llm_api_error_falls_back_to_mp` (lần chạy vẫn `finished`) | Đạt |
| NFR-07.6 | Độ tin cậy | Mọi lần chạy phải có trạng thái cuối. | 0 lần chạy ở `running` sau khi luồng mô phỏng kết thúc | `test_final_status_is_written_together_with_summary`, `test_run_without_summary_is_marked_failed` | Đạt |
| NFR-08.1 | Bảo trì | Contract REST phải khớp mã nguồn. | 0 khác biệt giữa `contracts/openapi.json` và code | `export_openapi --check`, `test_openapi_contract_is_current` | Đạt |
| NFR-08.2 | Bảo trì | Message WebSocket phải khớp JSON Schema. | 100 % message khớp `ws_messages.schema.json` | `test_ws_streams_contract_messages` | Đạt |
| NFR-09 | Hiệu năng | Bộ nhận diện YOLO phải đủ nhanh cho camera thời gian thực. | ≤ 50 ms/khung 1080p (ảnh 960 px) trên RTX 5060 Ti, tương đương ≥ 20 khung/giây | Đo trên video IMG_9472 | ~17 ms/khung |
| NFR-10 | Độ chính xác | Model nhận diện phải đạt độ chính xác tối thiểu trên dữ liệu chưa dùng để huấn luyện. | F1 ≥ 0,75 và mAP50 ≥ 0,80 trên video IMG_9472 (nhãn kiểm tay) | Script đánh giá `eval_street_test.py` của dự án `camera-perception` | F1 0,813; mAP50 0,866 (lớp yếu nhất: truck, F1 ~0,66) |
| NFR-11 | Dễ sử dụng | Giao diện giám sát phải tự kết nối lại khi mất WebSocket. | Độ trễ giữa hai lần thử tăng dần từ 0,5 giây, tối đa 10 giây; không kết nối lại khi mã đóng là 4401/4404 hoặc lần chạy đã kết thúc | Đọc mã `useRunSocket.ts`; ngắt mạng thủ công | Đạt |
| NFR-12.1 | An toàn | Mỗi lần đổi pha phải có khoảng chuyển tiếp vàng + đỏ. | Đúng 3 giây mỗi lần đổi pha | Cấu hình TransSimHub (`yellow_time=3`); TC-SAFE-06 | Do lõi mô phỏng bảo đảm; chưa có test tự động |
| NFR-12.2 | An toàn | Mỗi pha xanh phải kéo dài tối thiểu một bước. | ≥ 5 giây (`delta_time=5`) với bộ điều khiển LLM, Max-Pressure, thủ công; đèn cố định theo NFR-12.3 | Cấu hình `delta_time`; đọc nhật ký bước | Đạt |
| NFR-12.3 | An toàn | Thời gian xanh của đèn cố định phải nằm trong khoảng cho phép. | 4–3 599 giây (TransSimHub yêu cầu thời gian xanh lớn hơn 3 giây vàng) | `RunConfig.validate()` và API: `test_fixtime_green_respects_minimum_green`, `test_fixtime_green_below_minimum_is_rejected` (TC-SAFE-09) | Đạt |
| NFR-13 | Hiệu năng | Pipeline camera đầy đủ (nhận diện, chống rung, vẽ chú thích, nén JPEG) phải đủ nhanh để đếm qua vạch. | ≥ 10 khung/giây trên RTX 5060 Ti **[ĐỀ XUẤT]** | Đo thời gian mỗi khung trên IMG_9472 với `CameraPipeline` | ~76 ms/khung, ~10 khung/giây thực tế. Lưu ý: ở 10 khung/giây, hướng `-E1--s` mất ~8 % xe máy; nhóm đặt `target_fps` 15 nhưng máy chưa đạt |
| NFR-14 | Hiệu năng **[ĐỀ XUẤT]** | Message trạng thái phải tới client nhanh sau khi bước kết thúc. | ≤ 1 giây từ lúc bước kết thúc tới lúc client nhận message, với bộ điều khiển không phải LLM **[ĐỀ XUẤT]** | Ghi thời điểm ở server và client trong E2E **[ĐỀ XUẤT]** | Chưa đo |
| NFR-15 | Độ tin cậy | Hệ thống phải giữ ràng buộc một lần chạy khi có yêu cầu đồng thời. | 2 yêu cầu tạo đồng thời → đúng 1 lần chạy được tạo | `test_concurrent_starts_create_only_one_run` | Đạt |
| NFR-16 | An toàn | Hai hướng xung đột phải không bao giờ cùng xanh. | 0 bước có cặp hướng xung đột cùng xanh trong toàn bộ lần chạy SUMO thật 3way và 4way | TC-SAFE-05: đọc `getRedYellowGreenState` ở mỗi bước **[CẦN BỔ SUNG]** test | Chưa kiểm chứng trực tiếp; bảo đảm bằng thiết kế (FR-16.1) |

---

## 5. Use case

### 5.1 Danh sách use case

UC01 đến UC12 giữ nguyên như SRS 2.0. UC13 đến UC19 là phần bổ sung:
- UC13 mô tả vòng ra quyết định ở mỗi bước. SRS 2.0 chưa có use case nào chứa vòng này.
- UC14 đến UC17 là các use case con không đánh số trên sơ đồ của SRS 2.0, nay được đánh số để truy vết.
- UC18 và UC19 là use case dùng chung và mở rộng, chỉ xuất hiện trong sơ đồ phân hệ.

| Mã | Use case | Tác nhân chính | Tác nhân phụ | FR liên quan |
|---|---|---|---|---|
| UC01 | Đăng nhập / đăng xuất | Viewer (mọi vai trò) | Không có | FR-01.1–01.6, FR-01.13 |
| UC02 | Quản lý người dùng và phân quyền | Admin | Không có | FR-01.3, FR-01.7–01.12 |
| UC03 | Quản lý cấu hình LLM | Admin | Không có | FR-02.1–02.3 |
| UC04 | Quản lý camera và vẽ ROI | Admin | Không có | FR-03.1–03.7, FR-14.1, FR-14.8, FR-17.3 |
| UC05 | Quản lý kịch bản sự kiện | Operator | Không có | FR-04.1–04.4 |
| UC06 | Tạo và bắt đầu lần chạy | Operator | SUMO, Camera | FR-03.10, FR-05.1, FR-06.1, FR-17.5, FR-19.1–19.6 |
| UC07 | Tạm dừng / tiếp tục / dừng lần chạy | Supervisor | SUMO | FR-18.1–18.4 |
| UC08 | Giám sát trực tiếp | Viewer | Camera | FR-06.5, FR-07.1–07.3, FR-08.1–08.6, FR-13.1–13.5, FR-14.9 |
| UC09 | Ép pha thủ công | Operator | Không có | FR-09.1–09.4, FR-09.6, FR-16.3 |
| UC10 | Xem lịch sử và phát lại | Viewer | Không có | FR-11.1–11.4 |
| UC11 | So sánh lần chạy và xuất báo cáo | Viewer | Không có | FR-10.4, FR-12.1–12.4 |
| UC12 | Quản lý địa điểm trên bản đồ | Admin (xem bản đồ: Viewer) | Không có | FR-17.1–17.5 |
| UC13 | Ra quyết định pha tự động | SUMO (kết thúc một bước mô phỏng) | Dịch vụ LLM, Camera | FR-05.2–05.4, FR-06.2–06.4, FR-06.6, FR-09.2, FR-14.2–14.4, FR-14.10, FR-15.1–15.3, FR-16.4, FR-19.4 |
| UC14 | Xem trước camera | Operator | Camera | FR-03.7–03.9, FR-08.3, FR-14.2, FR-14.3, FR-14.5–14.9 |
| UC15 | Kiểm tra kết nối LLM | Admin | Dịch vụ LLM | FR-02.4 |
| UC16 | Xem cấu hình LLM | Supervisor | Không có | FR-02.3, FR-02.5 |
| UC17 | Hủy ép pha | Supervisor | Không có | FR-09.3, FR-09.5, FR-09.6 |
| UC18 | Kiểm tra pha hợp lệ (dùng chung) | Không có (được UC09, UC13 gọi) | Không có | FR-16.1–16.3 |
| UC19 | Dự phòng Max-Pressure (mở rộng UC13) | Không có (kích hoạt khi LLM lỗi) | Dịch vụ LLM | FR-10.1–10.3 |

### 5.2 Sơ đồ use case

#### 5.2.1 Sơ đồ tổng quát

Quan hệ trong sơ đồ được chọn theo ngữ nghĩa UML như sau:
- **Tổng quát hóa giữa tác nhân:** Admin → Operator → Supervisor → Viewer. Vì vậy mỗi use case chỉ cần nối với vai trò thấp nhất được phép.
- **UC15 «extend» UC03:** kiểm tra kết nối là hành vi tùy chọn, chèn vào lúc Admin lưu cấu hình (điểm mở rộng "Lưu cấu hình"). UC03 vẫn trọn vẹn khi không kiểm tra.
- **UC14 «extend» UC04:** khi vẽ ROI, Admin có thể bật xem trước để kiểm tra ROI có phủ đúng làn không (điểm mở rộng "Kiểm tra ROI"). UC14 cũng được Operator dùng độc lập, nên có liên kết riêng với Operator.
- **Không dùng «include» tới UC01.** Đăng nhập là tiền điều kiện của mọi use case, không phải một phần hành vi của chúng.
- **Bỏ ba quan hệ trong sơ đồ của SRS 2.0** vì sai ngữ nghĩa:
  - "UC06 «include» UC08": tạo lần chạy không chứa hành vi giám sát; hệ thống chỉ chuyển trang. Một lần chạy cũng có thể được tạo qua API mà không ai giám sát.
  - "UC09 «extend» UC08": ép pha là mục tiêu độc lập của Operator, có tiền điều kiện, luồng và hậu điều kiện riêng. Việc nút ép pha nằm trên trang giám sát là chi tiết giao diện, không phải quan hệ hành vi.
  - "Hủy ép pha «extend» UC09": Supervisor hủy ép pha nhưng không được thực hiện UC09, và việc hủy xảy ra ở một lần tương tác khác, sau khi UC09 đã kết thúc. Vì vậy UC17 là use case độc lập.
- **Bỏ liên kết UC06 – Dịch vụ LLM:** tạo lần chạy không gọi LLM; LLM chỉ tham gia ở UC13.

```plantuml
@startuml uc_tong_quat
title SmartLight Control Center - Sơ đồ use case tổng quát
left to right direction
skinparam packageStyle rectangle
skinparam actorStyle awesome

actor "Viewer\n(người xem)" as Viewer
actor "Supervisor\n(giám sát viên)" as Supervisor
actor "Operator\n(người vận hành)" as Operator
actor "Admin\n(quản trị viên)" as Admin
actor "Camera" as Cam <<system>>
actor "Dịch vụ LLM" as LLM <<system>>
actor "SUMO" as SUMO <<system>>

Supervisor --|> Viewer
Operator --|> Supervisor
Admin --|> Operator

rectangle "SmartLight Control Center" {
  usecase "UC01 Đăng nhập / đăng xuất" as UC01
  usecase "UC02 Quản lý người dùng\nvà phân quyền" as UC02
  usecase UC03 as "UC03 Quản lý cấu hình LLM
--
extension points
Lưu cấu hình"
  usecase UC04 as "UC04 Quản lý camera và vẽ ROI
--
extension points
Kiểm tra ROI"
  usecase "UC05 Quản lý kịch bản sự kiện" as UC05
  usecase "UC06 Tạo và bắt đầu lần chạy" as UC06
  usecase "UC07 Tạm dừng / tiếp tục / dừng" as UC07
  usecase "UC08 Giám sát trực tiếp" as UC08
  usecase "UC09 Ép pha thủ công" as UC09
  usecase "UC10 Xem lịch sử và phát lại" as UC10
  usecase "UC11 So sánh và xuất báo cáo" as UC11
  usecase "UC12 Quản lý địa điểm\ntrên bản đồ" as UC12
  usecase "UC13 Ra quyết định pha tự động" as UC13
  usecase "UC14 Xem trước camera" as UC14
  usecase "UC15 Kiểm tra kết nối LLM" as UC15
  usecase "UC16 Xem cấu hình LLM" as UC16
  usecase "UC17 Hủy ép pha" as UC17
}

Viewer --> UC01
Viewer --> UC08
Viewer --> UC10
Viewer --> UC11
Viewer --> UC12
Supervisor --> UC07
Supervisor --> UC16
Supervisor --> UC17
Operator --> UC05
Operator --> UC06
Operator --> UC09
Operator --> UC14
Admin --> UC02
Admin --> UC03
Admin --> UC04

UC15 .> UC03 : <<extend>>\n[Admin chọn Kiểm tra]
UC14 .> UC04 : <<extend>>\n[Admin bật xem trước]

SUMO --> UC13
UC13 -- LLM
UC13 -- Cam
UC06 -- SUMO
UC06 -- Cam
UC07 -- SUMO
UC08 -- Cam
UC14 -- Cam
UC15 -- LLM

note right of Viewer
  Viewer chỉ xem bản đồ ở UC12;
  tạo, sửa, xóa địa điểm là quyền Admin.
end note
note bottom of UC13
  Khởi phát mỗi khi SUMO kết thúc một bước
  (mặc định 5 giây mô phỏng).
end note
@enduml
```

#### 5.2.2 Sơ đồ phân hệ Điều khiển lần chạy

Sơ đồ này làm rõ phân hệ quan trọng nhất về an toàn: vòng đời lần chạy và vòng ra quyết định pha.
- **UC09 «include» UC18** và **UC13 «include» UC18:** mọi pha, dù do người ép hay do bộ điều khiển chọn, *luôn* phải qua kiểm tra hợp lệ trước khi tới SUMO. Đây là hành vi bắt buộc và dùng chung, đúng ngữ nghĩa «include».
- **UC19 «extend» UC13:** dự phòng Max-Pressure chỉ chạy khi có điều kiện (LLM lỗi, quá 10 giây hoặc vẫn trả pha không hợp lệ sau khi nhắc lại), tại điểm mở rộng "Nhận pha từ LLM". UC13 vẫn trọn vẹn khi LLM trả lời đúng, nên đây là «extend».

```plantuml
@startuml uc_dieu_khien_lan_chay
title Phân hệ Điều khiển lần chạy - Sơ đồ use case
left to right direction
skinparam packageStyle rectangle
skinparam actorStyle awesome

actor "Viewer" as Viewer
actor "Supervisor" as Supervisor
actor "Operator" as Operator
actor "SUMO" as SUMO <<system>>
actor "Dịch vụ LLM" as LLM <<system>>
actor "Camera" as Cam <<system>>

Supervisor --|> Viewer
Operator --|> Supervisor

rectangle "Phân hệ Điều khiển lần chạy" {
  usecase "UC06 Tạo và bắt đầu lần chạy" as UC06
  usecase "UC07 Tạm dừng / tiếp tục / dừng" as UC07
  usecase "UC08 Giám sát trực tiếp" as UC08
  usecase "UC09 Ép pha thủ công" as UC09
  usecase "UC17 Hủy ép pha" as UC17
  usecase UC13 as "UC13 Ra quyết định pha tự động
--
extension points
Nhận pha từ LLM"
  usecase "UC18 Kiểm tra pha hợp lệ" as UC18
  usecase "UC19 Dự phòng Max-Pressure" as UC19
}

Viewer --> UC08
Supervisor --> UC07
Supervisor --> UC17
Operator --> UC06
Operator --> UC09

SUMO --> UC13
UC13 -- LLM
UC13 -- Cam
UC06 -- SUMO
UC06 -- Cam
UC07 -- SUMO
UC08 -- Cam

UC09 ..> UC18 : <<include>>
UC13 ..> UC18 : <<include>>
UC19 .> UC13 : <<extend>>\n[LLM lỗi / quá 10 s /\nvẫn sai sau 1 lần nhắc]

note bottom of UC18
  Chỉ số pha phải thuộc 0..phase_num-1.
  SUMO tự chèn 3 giây vàng + đỏ khi đổi pha.
end note
note right of Supervisor
  Không tạo lần chạy, không ép pha
  (API trả 403).
end note
@enduml
```

### 5.3 Đặc tả chi tiết use case

Đặc tả chi tiết năm use case chính theo yêu cầu: UC06, UC08, UC09, UC04, UC11. Ngoài ra có đặc tả UC13, vì đây là use case mới và chứa các ràng buộc an toàn. UC02 và UC07 đã được đặc tả trong SRS 2.0 (mục 3.1, 3.4).

#### UC06 — Tạo và bắt đầu lần chạy

| Mục | Nội dung |
|---|---|
| **Mục tiêu** | Operator khởi động một lần chạy mô phỏng nút giao với bộ điều khiển và nguồn quan sát đã chọn. |
| **Tác nhân** | Chính: Operator. Phụ: SUMO, Camera. |
| **Tiền điều kiện** | 1. Người dùng đã đăng nhập với vai trò Operator hoặc Admin.<br>2. Không có lần chạy nào đang hoạt động.<br>3. Có ít nhất một file sự kiện cho kịch bản sẽ chọn. |
| **Luồng chính** | 1. Operator mở trang *Lần chạy* và chọn *Tạo lần chạy*.<br>2. Hệ thống hiển thị biểu mẫu gồm: kịch bản, file sự kiện của kịch bản, bộ điều khiển, nguồn quan sát, cấu hình LLM, camera cùng kịch bản, giới hạn thời gian.<br>3. Operator điền biểu mẫu và bấm *Bắt đầu chạy*.<br>4. Hệ thống kiểm tra cấu hình (FR-19.3) và kiểm tra không có lần chạy khác đang hoạt động (FR-19.2).<br>5. Nếu nguồn quan sát là `camera` hoặc `fused`, hệ thống bật camera đã chọn.<br>6. Hệ thống tạo bản ghi lần chạy ở trạng thái `queued`, khởi động SUMO trong một luồng riêng và chuyển lần chạy sang `running`.<br>7. Hệ thống chuyển giao diện sang trang *Giám sát trực tiếp* của lần chạy vừa tạo.<br>8. Từ đây, UC13 được thực hiện ở mỗi bước cho tới khi lần chạy kết thúc. |
| **Luồng thay thế** | 1a. Operator bắt đầu từ trang *Bản đồ*: chọn một địa điểm rồi bấm *Tạo lần chạy tại đây*. Hệ thống mở biểu mẫu đã điền sẵn kịch bản và camera của địa điểm (FR-17.5). Tiếp tục từ bước 3.<br>3a. Operator chọn bộ điều khiển `fixtime`: biểu mẫu yêu cầu thêm thời gian xanh mỗi pha (4–3 599 giây, mặc định 20).<br>3b. Ở chế độ `mock`, Operator chọn bộ điều khiển `llm` nhưng không chọn cấu hình LLM: hệ thống dùng LLM giả lập và tiếp tục.<br>5a. Camera đã được bật xem trước từ trước: hệ thống dùng lại pipeline đang chạy và giữ nó sau khi lần chạy kết thúc (FR-03.10). |
| **Luồng ngoại lệ** | 4a. Đang có lần chạy khác: hệ thống trả `RUN_ALREADY_ACTIVE` (409) kèm mã lần chạy đang hoạt động. Use case kết thúc.<br>4b. File sự kiện không tồn tại hoặc nằm ngoài `scenarios/<kịch bản>/events`: hệ thống trả `EVENT_CONFIG_NOT_FOUND`.<br>4c. Nguồn `camera`/`fused` mà không chọn camera: `CAMERA_REQUIRED`. Camera thuộc kịch bản khác: `CAMERA_SCENARIO_MISMATCH`.<br>4d. Chế độ `real`, bộ điều khiển `llm`, không có cấu hình LLM: `LLM_PROFILE_REQUIRED`.<br>4e. Tham số khác không hợp lệ (ví dụ thời gian xanh ngoài khoảng): `INVALID_RUN_CONFIG`.<br>5b. Bộ nhận diện `custom` chưa được cài: `DETECTOR_NOT_IMPLEMENTED`. Camera không khởi động được: `CAMERA_START_FAILED`. Hệ thống tắt camera đã bật cho lần chạy (FR-19.6).<br>6a. SUMO lỗi khi đang chạy: lần chạy chuyển `failed` kèm thông báo lỗi (FR-19.4). |
| **Hậu điều kiện** | *Thành công:* lần chạy ở trạng thái `running`; mỗi bước được lưu vào `run_steps` và phát qua WebSocket.<br>*Thất bại:* không có lần chạy mới ở trạng thái hoạt động; camera do lần chạy bật đã được tắt. |

#### UC08 — Giám sát trực tiếp

| Mục | Nội dung |
|---|---|
| **Mục tiêu** | Người dùng theo dõi gần như tức thời trạng thái nút giao, quyết định của bộ điều khiển, hình camera và cảnh báo của một lần chạy. |
| **Tác nhân** | Chính: Viewer (và mọi vai trò cao hơn). Phụ: Camera. |
| **Tiền điều kiện** | 1. Người dùng đã đăng nhập.<br>2. Có ít nhất một lần chạy trong hệ thống. |
| **Luồng chính** | 1. Người dùng mở trang *Giám sát trực tiếp*.<br>2. Hệ thống chọn lần chạy đang hoạt động; nếu không có thì chọn lần chạy gần nhất (FR-08.6).<br>3. Trình duyệt mở kết nối WebSocket `/ws/runs/{id}` kèm token.<br>4. Hệ thống gửi ngay trạng thái lần chạy, cấu trúc nút giao và bước gần nhất (FR-07.2).<br>5. Sau mỗi bước, hệ thống gửi message trạng thái (FR-07.1). Giao diện cập nhật:<br>  - sơ đồ nút giao (FR-08.1);<br>  - thanh độ chiếm dụng kèm số xe từ camera và nguồn số liệu CAM/SUMO (FR-06.5);<br>  - hình camera có chú thích (FR-08.3);<br>  - bảng quyết định (FR-08.2);<br>  - biểu đồ áp lực theo pha (FR-08.4).<br>6. Khi có sự kiện, hệ thống hiển thị cảnh báo tương ứng (FR-13).<br>7. Khi lần chạy kết thúc, hệ thống hiển thị bảng kết quả (FR-08.5). |
| **Luồng thay thế** | 2a. Người dùng mở trang từ một liên kết có mã lần chạy cụ thể: hệ thống hiển thị lần chạy đó thay cho lựa chọn mặc định.<br>5a. Bộ điều khiển LLM lỗi ở một bước: bảng quyết định hiển thị nguồn `traditional_fallback`, lời giải thích nêu lý do, và hệ thống phát cảnh báo `LLM_FALLBACK` (UC19).<br>5b. Camera chuyển `offline`: hình camera ngừng cập nhật, hệ thống phát cảnh báo `CAMERA_OFFLINE`. Ở chế độ `fused`, huy hiệu nguồn của mọi hướng chuyển sang SUMO. Ở chế độ `camera`, bảng quyết định hiển thị nguồn `fixtime` với lời giải thích "Camera offline…" (FR-06.6).<br>5c. Người dùng có vai trò Supervisor trở lên: trang hiển thị thêm nút tạm dừng, tiếp tục, dừng (UC07) và hủy ép pha (UC17). Với Operator trở lên còn có nút ép pha (UC09). |
| **Luồng ngoại lệ** | 3a. Token sai hoặc hết hạn: hệ thống đóng kết nối với mã 4401; giao diện không kết nối lại và chuyển về trang đăng nhập.<br>3b. Lần chạy không tồn tại: hệ thống đóng kết nối với mã 4404.<br>5d. Mất kết nối mạng khi lần chạy chưa kết thúc: giao diện tự kết nối lại với độ trễ tăng dần, tối đa 10 giây (NFR-11). Khi nối lại, hệ thống gửi lại trạng thái hiện tại theo bước 4. |
| **Hậu điều kiện** | Giao diện hiển thị trạng thái của bước mới nhất đã nhận. Use case không làm thay đổi dữ liệu của hệ thống. |

#### UC09 — Ép pha thủ công

| Mục | Nội dung |
|---|---|
| **Mục tiêu** | Operator buộc nút giao chạy một pha xác định trong một số bước, thay cho quyết định của bộ điều khiển. Ví dụ: nhường đường cho đoàn xe ưu tiên mà mô phỏng không nhận ra. |
| **Tác nhân** | Chính: Operator. |
| **Tiền điều kiện** | 1. Người dùng đã đăng nhập với vai trò Operator hoặc Admin.<br>2. Lần chạy ở trạng thái `running` hoặc `paused`. |
| **Luồng chính** | 1. Operator chọn pha và số bước giữ (1–100, mặc định 3) trên trang giám sát, rồi bấm *Ép pha*.<br>2. Hệ thống kiểm tra pha hợp lệ (UC18).<br>3. Hệ thống ghi một bản ghi vào `override_logs` gồm người thực hiện, pha, số bước và thời điểm (FR-09.3).<br>4. Hệ thống phát cảnh báo `OVERRIDE` tới mọi người đang giám sát (FR-09.4).<br>5. Trong đúng N bước kế tiếp, hệ thống thi hành pha ép thay cho quyết định của bộ điều khiển, với nguồn quyết định `manual_override` (FR-09.2). Nếu pha ép khác pha hiện tại, SUMO vẫn chèn 3 giây vàng + đỏ (NFR-12.1).<br>6. Hết N bước, bộ điều khiển tiếp tục quyết định như bình thường. |
| **Luồng thay thế** | 1a. Lần chạy đang `paused`: lệnh ép được ghi nhận ngay và có hiệu lực từ bước đầu tiên sau khi tiếp tục.<br>5a. Trong N bước, Operator hoặc Supervisor hủy ép pha (UC17): hệ thống ghi nhật ký hủy và bộ điều khiển quyết định lại từ bước kế tiếp.<br>5b. Operator gửi lệnh ép mới khi lệnh cũ còn hiệu lực: **[CẦN BỔ SUNG]** quy tắc (thay thế lệnh cũ hay từ chối). |
| **Luồng ngoại lệ** | 1b. Người gửi là Supervisor hoặc Viewer: hệ thống trả 403.<br>1c. Lần chạy đã kết thúc: hệ thống trả `RUN_NOT_ACTIVE` (409).<br>2a. Pha không tồn tại: hệ thống trả `INVALID_PHASE` (400) và giữ nguyên pha hiện tại.<br>2b. Số bước ngoài khoảng 1–100: hệ thống trả 422. |
| **Hậu điều kiện** | *Thành công:* có bản ghi ép pha trong `override_logs`; các bước ép có nguồn `manual_override` trong `run_steps`.<br>*Thất bại:* pha và lịch trình của lần chạy không đổi. |

#### UC04 — Quản lý camera và vẽ ROI

| Mục | Nội dung |
|---|---|
| **Mục tiêu** | Admin khai báo một camera và khoanh vùng làn đường cho từng hướng di chuyển, để hệ thống đếm xe đúng hướng. |
| **Tác nhân** | Chính: Admin. |
| **Tiền điều kiện** | Người dùng đã đăng nhập với vai trò Admin. |
| **Luồng chính** | 1. Admin mở trang *Camera & ROI* và chọn *Thêm camera*.<br>2. Admin nhập tên, chọn kịch bản, loại nguồn, bộ nhận diện (`mock` hoặc `custom`), FPS mục tiêu và ngưỡng tin cậy, rồi nhập link camera mạng.<br>3. Hệ thống kiểm tra link (FR-03.5) và lưu camera.<br>4. Admin mở tab *Vẽ vùng ROI*. Hệ thống hiển thị một khung hình của camera.<br>5. Với mỗi hướng di chuyển, Admin vẽ một đa giác bám theo làn xe chạy.<br>6. Admin lưu. Hệ thống kiểm tra ROI (FR-03.2) và lưu tọa độ chuẩn hóa. |
| **Luồng thay thế** | 2a. Nguồn là file video có sẵn trên máy của Admin: Admin tải video lên máy chủ (FR-03.4). Hệ thống trả về đường dẫn trên máy chủ và điền vào trường link. Tiếp tục từ bước 3.<br>2b. Nguồn là `mock`: không cần link. Nếu Admin không gửi ROI, hệ thống tạo ROI mặc định cho camera giả lập.<br>5a. Admin vẽ thêm vạch đếm cho một hướng (FR-03.3) và chọn ảnh tham chiếu để chống rung (FR-14.8).<br>6a. Admin muốn kiểm tra ROI: Admin bật xem trước (UC14). Hệ thống hiển thị ảnh có khung xe; xe ngoài ROI có khung xám. Admin chỉnh ROI rồi quay lại bước 6.<br>6b. Admin sửa camera đã có: thực hiện từ bước 2 với dữ liệu cũ.<br>6c. Admin xóa camera: hệ thống xóa camera và gỡ liên kết khỏi mọi địa điểm (FR-17.3). |
| **Luồng ngoại lệ** | 3a. Thiếu link: `CAMERA_URI_REQUIRED`. Link sai dạng: `CAMERA_URI_INVALID`.<br>2c. Video sai loại: `VIDEO_TYPE_NOT_ALLOWED`. File rỗng: `VIDEO_EMPTY`. Quá dung lượng: `VIDEO_TOO_LARGE` (413). Không giải mã được: `VIDEO_UNREADABLE`.<br>6d. ROI có ít hơn 3 đỉnh, tọa độ ngoài [0, 1] hoặc `movement_id` sai dạng: hệ thống trả 422 và không lưu.<br>6e. Sửa hoặc xóa camera đang được lần chạy hoạt động sử dụng: `CAMERA_IN_USE` (409). |
| **Hậu điều kiện** | Camera và ROI được lưu. Camera dùng được cho lần chạy cùng kịch bản (UC06) và cho xem trước (UC14). |

#### UC11 — So sánh lần chạy và xuất báo cáo

| Mục | Nội dung |
|---|---|
| **Mục tiêu** | Người dùng so sánh hiệu quả của các lần chạy (thường là cùng kịch bản, khác bộ điều khiển) và tải số liệu về để làm báo cáo. |
| **Tác nhân** | Chính: Viewer (và mọi vai trò cao hơn). |
| **Tiền điều kiện** | 1. Người dùng đã đăng nhập.<br>2. Có ít nhất một lần chạy ở trạng thái `finished` hoặc `stopped`. |
| **Luồng chính** | 1. Người dùng mở trang *So sánh*. Hệ thống liệt kê các lần chạy đã kết thúc.<br>2. Người dùng chọn từ 1 đến 10 lần chạy.<br>3. Hệ thống tính và hiển thị bảng chỉ số của từng lần chạy (FR-12.2), kèm biểu đồ cột.<br>4. Người dùng mở trang chi tiết của một lần chạy và bấm *Tải CSV* hoặc *Tải JSON*.<br>5. Hệ thống trả file tương ứng (FR-12.3, FR-12.4). |
| **Luồng thay thế** | 2a. Người dùng đã chọn 10 lần chạy và chọn thêm: giao diện không nhận lựa chọn thứ 11.<br>3a. Một lần chạy không có số liệu `tripinfo` (ví dụ dừng quá sớm): các ô chỉ số tương ứng hiển thị "–".<br>3b. Lần chạy không dùng LLM: các cột số quyết định LLM và tỉ lệ trùng Max-Pressure để trống. |
| **Luồng ngoại lệ** | 2b. Gọi API so sánh với 0 hoặc hơn 10 lần chạy: hệ thống trả `BAD_COMPARE` (400).<br>4a. Lần chạy không tồn tại: hệ thống trả `RUN_NOT_FOUND` (404). |
| **Hậu điều kiện** | Use case không thay đổi dữ liệu. Người dùng có bảng so sánh trên màn hình và file CSV/JSON đã tải về. |

#### UC13 — Ra quyết định pha tự động *(bổ sung)*

| Mục | Nội dung |
|---|---|
| **Mục tiêu** | Ở mỗi bước, hệ thống chọn pha đèn kế tiếp cho nút giao một cách an toàn, ghi lại quyết định và thông báo cho người giám sát. |
| **Tác nhân** | Chính: SUMO (kết thúc một bước mô phỏng, mặc định 5 giây). Phụ: Dịch vụ LLM, Camera. |
| **Tiền điều kiện** | Lần chạy ở trạng thái `running`. |
| **Luồng chính** | 1. SUMO kết thúc một bước mô phỏng.<br>2. Hệ thống đọc trạng thái nút giao theo nguồn quan sát (FR-06.2, FR-06.3): độ chiếm dụng theo hướng, xe ưu tiên, sự cố, cảm biến hỏng.<br>3. Hệ thống tính pha Max-Pressure (FR-15.1) và ghi `mp_phase_id` (FR-15.2).<br>4. Hệ thống không thấy lệnh ép pha nào còn hiệu lực, nên yêu cầu bộ điều khiển quyết định.<br>5. Bộ điều khiển là `llm`: hệ thống gửi snapshot và khuyến nghị Max-Pressure tới Dịch vụ LLM (FR-05.4).<br>6. Dịch vụ LLM gọi một số công cụ chỉ đọc (FR-16.4), trong đó có `get_camera_observation` nếu lần chạy có camera (FR-06.4), rồi trả về một pha kèm lời giải thích. *(Điểm mở rộng: Nhận pha từ LLM.)*<br>7. Hệ thống kiểm tra pha hợp lệ (UC18).<br>8. Hệ thống gửi pha tới SUMO. Nếu pha khác pha hiện tại, SUMO chèn 3 giây vàng + đỏ rồi mới bật xanh (NFR-12.1).<br>9. Hệ thống lưu bước (FR-11.1), phát message qua WebSocket (FR-07.1) và phát cảnh báo cho các trạng thái mới (FR-13). |
| **Luồng thay thế** | 4a. Có lệnh ép pha còn hiệu lực: hệ thống dùng pha ép với nguồn `manual_override` và bỏ qua bước 5–6 (FR-09.2). Tiếp tục từ bước 7.<br>5a. Bộ điều khiển là `maxpressure`: dùng pha của bước 3. Tiếp tục từ bước 7.<br>5b. Bộ điều khiển là `fixtime`: dùng pha kế tiếp trong chu kỳ (FR-05.2).<br>5c. Bộ điều khiển là `manual`: giữ pha hiện tại (FR-05.3).<br>6a. LLM trả lời không có pha hợp lệ: hệ thống nhắc lại một lần, không cho gọi công cụ (FR-10.2). Nếu câu trả lời thứ hai hợp lệ thì tiếp tục từ bước 7.<br>6b. LLM lỗi API, quá 10 giây, hoặc vẫn sai sau khi nhắc: UC19 thực hiện. Hệ thống dùng pha Max-Pressure với nguồn `traditional_fallback` và phát `LLM_FALLBACK` (FR-10.1, FR-10.3). Tiếp tục từ bước 7.<br>2a. Camera `offline` ở chế độ `fused`: dùng cảm biến cho mọi hướng (FR-06.3).<br>4b. Camera `offline` ở chế độ `camera`, bộ điều khiển `llm` hoặc `maxpressure`: hệ thống luân phiên pha, mỗi pha xanh 20 giây, nguồn `fixtime`, không gọi LLM, và bỏ qua bước 5–6 (FR-06.6). Khi camera có hình lại, use case quay về bước 4. Tiếp tục từ bước 7. |
| **Luồng ngoại lệ** | 1a. SUMO báo lỗi: lần chạy chuyển `failed` kèm thông báo lỗi (FR-19.4); use case dừng.<br>1b. Có lệnh tạm dừng: hệ thống dừng trước bước 2 cho tới khi có lệnh tiếp tục (UC07).<br>1c. Có lệnh dừng: hệ thống kết thúc bước đang làm, đóng SUMO và chuyển lần chạy sang `stopped` (UC07). |
| **Hậu điều kiện** | Một pha hợp lệ được thi hành; bước được lưu với nguồn quyết định (`llm`, `traditional_fallback`, `maxpressure`, `fixtime`, `manual` hoặc `manual_override`); mọi client đang giám sát nhận được message của bước. |

---

## 6. Ràng buộc và giả định

### 6.1 Ràng buộc

| Mã | Ràng buộc | Lý do |
|---|---|---|
| C-01 | Hệ thống chạy trên Python ≥ 3.10, Node.js ≥ 20, cơ sở dữ liệu SQLite (chế độ WAL), trên Windows và Linux. | Môi trường của nhóm và của lõi LA-Light |
| C-02 | Mỗi thời điểm chỉ có một lần chạy hoạt động. | Thư viện TraCI/libsumo không an toàn khi gọi từ nhiều luồng |
| C-03 | Chỉ luồng của lần chạy được gọi TraCI. Lệnh từ giao diện (tạm dừng, ép pha...) đi qua một kênh điều khiển dùng khóa và sự kiện. | Cùng lý do với C-02 |
| C-04 | Không sửa lõi nghiên cứu: `la_light/env`, `la_light/llm`, `research/run_*.py`, `README.md`. | Giữ nguyên hành vi và khả năng tái lập của LA-Light (giấy phép Apache 2.0) |
| C-05 | Dịch vụ LLM phải có API tương thích OpenAI. Mỗi quyết định mất 1–10 giây, nên khi dùng LLM, mô phỏng không chạy theo thời gian thực. | Thiết kế của agent LA-Light |
| C-06 | Model YOLO thật cần GPU NVIDIA để đạt NFR-09. Thư viện model (`ultralytics`, PyTorch) được cài riêng, không bắt buộc với CI và image Docker mặc định. | Giữ CI nhẹ, đáp ứng NFR-01 |
| C-07 | Contract REST được sinh từ `backend/app/schemas.py`. Contract WebSocket là JSON Schema viết tay, có test đối chiếu. | NFR-08 |
| C-08 | Mỗi lần chạy điều khiển một nút giao, kịch bản `3way` hoặc `4way`. | Phạm vi đồ án |
| C-09 | Khi triển khai, phải đặt `ADMIN_PASSWORD`, `JWT_SECRET` và khóa mã hóa qua file `.env`. Mật khẩu mặc định `admin123` chỉ dùng cho demo. | NFR-03 |
| C-10 | Giao diện đã được kiểm thử trên Chromium. Danh sách trình duyệt khác được hỗ trợ: **[CẦN BỔ SUNG]**. | Chỉ có E2E Playwright trên Chromium |
| C-11 | Mọi thay đổi phải chạy được ở chế độ mock và có kiểm thử kèm theo. | Quy trình nhóm (AGENTS.md) |

**Ngoài phạm vi:**
- điều phối nhiều nút giao;
- kết nối tủ điều khiển đèn thật;
- lắp đặt camera thực địa;
- nhiều lần chạy song song;
- huấn luyện model trong phần mềm (nhóm huấn luyện ở dự án riêng `camera-perception`);
- tính chu kỳ đèn theo công thức Webster.

### 6.2 Giả định

| Mã | Giả định | Yêu cầu phụ thuộc |
|---|---|---|
| A-01 | Camera đặt cố định. ROI và vạch đếm được vẽ một lần cho mỗi camera; rung nhẹ được bộ chống rung bù lại. | FR-03.2, FR-14.8 |
| A-02 | Thông tin xe ưu tiên trong mô phỏng lấy từ SUMO, với giả định thực tế có thiết bị V2X. | FR-13.1 |
| A-03 | Các pha của mỗi nút giao được định nghĩa sẵn trong mạng SUMO (`scenarios/<kịch bản>/env/*.net.xml`), và mỗi pha chỉ gồm các hướng không xung đột. An toàn của FR-16 dựa trên giả định này. | FR-16.1, NFR-16 |
| A-04 | SUMO đóng vai tủ điều khiển và tự chèn 3 giây vàng + đỏ khi đổi pha. Nếu sau này nối tủ thật, tủ phải tự bảo đảm khoảng chuyển tiếp và khóa liên động xung đột. | NFR-12.1 |
| A-05 | Dịch vụ LLM có thể chậm hoặc lỗi bất kỳ lúc nào; hệ thống không giả định LLM luôn sẵn sàng. | FR-10, NFR-07.3 |
| A-06 | Kết nối mạng giữa trình duyệt và máy chủ có thể gián đoạn ngắn. | NFR-11 |
| A-07 | Độ chính xác của model được đo trên một video (IMG_9472); trên camera ở góc quay khác, kết quả có thể thấp hơn. | NFR-10 |
| A-08 | `sim_time` tính bằng giây mô phỏng; thời gian thực dùng chuẩn ISO 8601 UTC. | FR-09.3, FR-11.1 |

---

## 7. Bảng truy vết

Mỗi dòng nối một yêu cầu chức năng với use case chứa nó, tiêu chí chấp nhận dạng Given/When/Then và ca kiểm thử tự động hiện có (`file::tên test`, hoặc tên ca trong file test frontend). "[CẦN BỔ SUNG]" nghĩa là chưa có test tự động.

| FR | UC | Tiêu chí chấp nhận (Given / When / Then) | Ca kiểm thử hiện có |
|---|---|---|---|
| FR-01.1 | UC01 | **Given** tài khoản `bob` đang hoạt động / **When** đăng nhập đúng mật khẩu / **Then** nhận token và vai trò của `bob` | `test_auth_users.py::test_login_and_me` |
| FR-01.2 | UC01 | **Given** tài khoản `bob` / **When** đăng nhập sai mật khẩu / **Then** nhận 401 `INVALID_CREDENTIALS` | `test_auth_users.py::test_login_wrong_password` |
| FR-01.3 | UC01, UC02 | **Given** Admin vừa khóa `bob` / **When** `bob` đăng nhập hoặc gọi API bằng token cũ / **Then** nhận 403 khi đăng nhập và 401 khi gọi API | `test_permissions.py::test_locked_user_loses_access_immediately`, `test_auth_users.py::test_user_crud` |
| FR-01.4 | UC01 | **Given** token đã hết hạn hoặc ký bằng khóa khác / **When** gọi API / **Then** nhận 401 | `test_permissions.py::test_token_signed_with_another_secret_or_expired_is_rejected` |
| FR-01.5 | UC01 | **Given** người dùng đang đăng nhập / **When** bấm Đăng xuất / **Then** token bị xóa khỏi trình duyệt và trang đăng nhập hiện ra | [CẦN BỔ SUNG] |
| FR-01.6 | UC01 (mọi UC) | **Given** người dùng Viewer / **When** gọi `POST /api/runs` / **Then** nhận 403 `FORBIDDEN` | `test_permissions.py::test_roles_on_every_route`, `test_supervisor_role.py::test_supervisor_permissions` |
| FR-01.7 | UC02 | **Given** token mang vai trò `admin` nhưng tài khoản trong DB là `viewer` / **When** gọi API quản trị / **Then** nhận 403 | `test_permissions.py::test_role_comes_from_the_database_not_the_token` |
| FR-01.8 | UC02 | **Given** đã có `bob` / **When** Admin tạo thêm `bob` / **Then** nhận 409 `USERNAME_TAKEN` | `test_auth_users.py::test_user_crud` |
| FR-01.9 | UC02 | **Given** `bob` là Operator / **When** Admin đổi vai trò sang Viewer và đặt lại mật khẩu / **Then** `bob` đăng nhập bằng mật khẩu mới với vai trò Viewer | `test_auth_users.py::test_user_crud` |
| FR-01.10 | UC02 | **Given** `bob` đang hoạt động / **When** Admin xóa `bob` / **Then** `is_active = false` và `bob` không đăng nhập được | `test_auth_users.py::test_user_crud` |
| FR-01.11 | UC02 | **Given** Admin đang đăng nhập / **When** tự khóa hoặc tự hạ vai trò của mình / **Then** nhận 400 | `test_auth_users.py::test_admin_cannot_lock_self` |
| FR-01.12 | UC02 | **Given** có 1 Admin và 2 Viewer đang hoạt động / **When** Admin mở trang Tổng quan / **Then** thấy số 1 ở Admin và 2 ở Viewer | `roles.test.tsx` "counts active users per role" |
| FR-01.13 | UC01 | **Given** người dùng Viewer / **When** mở giao diện / **Then** menu không có Người dùng, Kịch bản, Cấu hình LLM | `roles.test.tsx` "only lists pages the role may open" |
| FR-02.1 | UC03 | **Given** Admin / **When** tạo cấu hình với `temperature = 3` / **Then** nhận 422; với giá trị hợp lệ thì cấu hình được lưu | `test_resources.py::test_llm_profile_crud_hides_key` |
| FR-02.2 | UC03 | **Given** Admin vừa lưu API key `sk-abc…` / **When** đọc trực tiếp bảng cấu hình trong DB / **Then** không tìm thấy chuỗi key dạng rõ | `test_resources.py::test_api_key_encrypted_at_rest` |
| FR-02.3 | UC03, UC16 | **Given** cấu hình có key kết thúc bằng `wxyz` / **When** bất kỳ vai trò nào xem cấu hình / **Then** chỉ thấy `api_key_hint` gồm `wxyz` | `test_resources.py::test_llm_profile_crud_hides_key` |
| FR-02.4 | UC15 | **Given** cấu hình LLM đã lưu / **When** Admin bấm Kiểm tra / **Then** nhận `ok`, `latency_ms`, `message` | `test_resources.py::test_llm_profile_test_endpoint` |
| FR-02.5 | UC16 | **Given** người dùng Supervisor / **When** mở danh sách cấu hình LLM / **Then** thấy danh sách; khi sửa thì nhận 403 | `test_permissions.py::test_roles_on_every_route` |
| FR-03.1 | UC04 | **Given** Admin / **When** tạo camera `rtsp` có link hợp lệ / **Then** camera được lưu với loại nguồn và kịch bản đã chọn | `test_resources.py::test_camera_crud_and_default_rois` |
| FR-03.2 | UC04 | **Given** Admin / **When** lưu ROI có đỉnh `(1.2, 0.5)` / **Then** nhận 422 | `test_vision.py::test_roi_validation`, `test_resources.py::test_camera_crud_and_default_rois` |
| FR-03.3 | UC04 | **Given** camera có ROI / **When** lưu vạch đếm chỉ có 1 điểm / **Then** bị từ chối; với 2 điểm thì được lưu | `test_line_counting.py::test_validate_lines` |
| FR-03.4 | UC04 | **Given** Admin / **When** tải lên file `.txt` hoặc file vượt `MAX_UPLOAD_MB` / **Then** nhận `VIDEO_TYPE_NOT_ALLOWED` hoặc `VIDEO_TOO_LARGE`; video hợp lệ thì nhận `uri` | `test_camera_uploads.py::test_upload_video_then_use_it_as_a_camera`, `::test_upload_rejects_other_file_types_and_undecodable_videos`, `::test_upload_size_limit` |
| FR-03.5 | UC04 | **Given** Admin / **When** tạo camera mạng với link `ftp://cam` / **Then** nhận 400 `CAMERA_URI_INVALID` | `test_camera_uploads.py::test_network_camera_links` |
| FR-03.6 | UC04 | **Given** camera có link `rtsp://user:pass@host/s` / **When** Operator xem camera / **Then** thấy `rtsp://***@host/s` | `test_permissions.py::test_camera_login_in_the_link_is_only_shown_to_admins` |
| FR-03.7 | UC04, UC14 | **Given** lần chạy đang dùng camera C / **When** Admin sửa hoặc xóa C, hoặc Operator tắt xem trước C / **Then** nhận 409 `CAMERA_IN_USE`; sau khi lần chạy kết thúc thì sửa được | `test_run_lifecycle.py::test_camera_used_by_the_active_run_cannot_be_changed` |
| FR-03.8 | UC14 | **Given** camera `mock` / **When** Operator bật xem trước / **Then** nhận ảnh JPEG hợp lệ và observation có số xe theo hướng | `test_resources.py::test_camera_preview_snapshot_and_observation` |
| FR-03.9 | UC14 | **Given** camera `sumo_screenshot` và không có lần chạy GUI / **When** bật xem trước / **Then** nhận 400 `PREVIEW_UNAVAILABLE` | [CẦN BỔ SUNG] |
| FR-03.10 | UC06 | **Given** camera chưa bật trước lần chạy / **When** lần chạy kết thúc / **Then** camera đã tắt; camera đã bật xem trước thì vẫn chạy | `test_run_lifecycle.py::test_camera_started_by_run_is_stopped_after_it`, `::test_preview_left_running_survives_the_run` |
| FR-04.1 | UC05 | **Given** Operator / **When** tạo file sự kiện có 1 xe cứu thương trên tuyến hợp lệ / **Then** file YAML mới xuất hiện trong danh sách sự kiện của kịch bản | `test_resources.py::test_scenarios_and_event_configs` |
| FR-04.2 | UC05 | **Given** biểu mẫu có 2 tên đường sai / **When** lưu / **Then** nhận 400 với danh sách đúng 2 lỗi | `test_resources.py::test_scenarios_and_event_configs` |
| FR-04.3 | UC05 | **Given** đã có file `demo` / **When** tạo file `demo` lần nữa / **Then** nhận 409 | `test_resources.py::test_scenarios_and_event_configs` |
| FR-04.4 | UC05 | **Given** người dùng Viewer / **When** xem kịch bản `4way` / **Then** thấy danh sách hướng, pha, đường và file sự kiện | `test_resources.py::test_scenarios_and_event_configs` |
| FR-05.1 | UC06 | **Given** Operator / **When** tạo lần chạy với từng bộ điều khiển `llm`, `maxpressure`, `fixtime`, `manual` / **Then** nguồn quyết định ở các bước tương ứng với bộ điều khiển đã chọn | `test_session.py::test_maxpressure_session_emits_valid_messages`, `::test_fixtime_cycles_phases`, `::test_llm_controller_uses_tools_and_explains` |
| FR-05.2 | UC13 | **Given** nút giao 4 pha, bộ điều khiển `fixtime` / **When** chạy 5 bước / **Then** chuỗi pha là 0, 1, 2, 3, 0 | `test_session.py::test_fixtime_cycles_phases` |
| FR-05.3 | UC13 | **Given** bộ điều khiển `manual`, pha hiện tại 2 / **When** chạy 3 bước không ép pha / **Then** cả 3 bước đều là pha 2, nguồn `manual` | [CẦN BỔ SUNG] |
| FR-05.4 | UC13 | **Given** LLM giả lập gọi một công cụ rồi trả pha 1 / **When** chạy một bước / **Then** bước có pha 1, nguồn `llm`, có lời giải thích và danh sách tool | `test_session.py::test_llm_controller_uses_tools_and_explains` |
| FR-06.1 | UC06 | **Given** camera cùng kịch bản / **When** tạo lần chạy với nguồn `camera` / **Then** các bước có số liệu camera | `test_resources.py::test_run_with_camera_observation` |
| FR-06.2 | UC13 | **Given** nguồn `camera` / **When** chạy một bước / **Then** độ chiếm dụng và pha MP tính từ camera | `test_session.py::test_camera_mode_mp_and_llm_snapshot` |
| FR-06.3 | UC13 | **Given** nguồn `fused`, camera có số liệu cho `E0--s` nhưng không có cho `-E1--s` / **When** kết hợp / **Then** `E0--s` lấy camera, `-E1--s` lấy cảm biến; camera `offline` thì mọi hướng lấy cảm biến | `test_fused_camera_first.py::test_fuse_occupancy_prefers_camera_and_falls_back_to_sumo`, `::test_fuse_occupancy_offline_camera_uses_all_sumo` |
| FR-06.4 | UC13 | **Given** lần chạy LLM có camera / **When** LLM gọi `get_camera_observation` / **Then** nhận số xe và độ chiếm dụng ước lượng theo hướng | `test_session.py::test_camera_mode_mp_and_llm_snapshot` |
| FR-06.5 | UC08 | **Given** nguồn `fused` / **When** kết hợp số liệu / **Then** mỗi hướng có nhãn nguồn `camera` hoặc `sumo`, và giao diện hiện huy hiệu CAM/SUMO | `test_fused_camera_first.py::test_fuse_occupancy_prefers_camera_and_falls_back_to_sumo` (phần nhãn nguồn); phần hiển thị: [CẦN BỔ SUNG] |
| FR-06.6 | UC13 | **Given** nguồn `camera`, camera `offline`, bước quyết định 5 giây / **When** chạy 10 bước bằng Max-Pressure / **Then** chuỗi pha là 0,0,0,0,1,1,1,1,2,2, nguồn `fixtime`; với bộ điều khiển LLM thì không có lời gọi LLM nào cho tới khi camera có hình lại | `test_session.py::test_camera_mode_cycles_phases_while_camera_offline`, `::test_camera_offline_rotation_skips_the_llm_and_ends_when_the_camera_returns`, `::test_camera_offline_rotation_only_applies_to_camera_mode`, `::test_mock_session_cycles_phases_while_camera_offline` (TC-SAFE-08) |
| FR-07.1 | UC08 | **Given** client đang kết nối / **When** lần chạy hoàn tất mỗi bước / **Then** client nhận message khớp JSON Schema | `test_ws.py::test_ws_streams_contract_messages` |
| FR-07.2 | UC08 | **Given** lần chạy đã qua vài bước / **When** client mới kết nối / **Then** nhận ngay trạng thái và bước gần nhất | `test_ws.py::test_ws_late_join_gets_snapshot` |
| FR-07.3 | UC08 | **Given** token sai / **When** kết nối WebSocket / **Then** kết nối bị đóng với mã 4401 | `test_ws.py::test_ws_rejects_bad_token_and_unknown_run`, `test_permissions.py::test_websocket_requires_a_valid_token` |
| FR-08.1 | UC08 | **Given** message có xe cứu thương ở `E0--l` và cảm biến hỏng / **When** vẽ sơ đồ / **Then** làn `E0--l` được đánh dấu và cảm biến hỏng hiện ra | `frontend.test.tsx` "renders the phase and marks the ambulance lane without icons", "shows broken detectors and served movements" |
| FR-08.2 | UC08 | **Given** message quyết định nguồn `llm` có 2 tool / **When** hiển thị / **Then** bảng có pha, nguồn, giải thích, 2 tool, độ trễ và dấu trùng/không trùng MP | `frontend.test.tsx` "tracks status, state, decisions, alerts and summary"; E2E (chạy tay) |
| FR-08.3 | UC08, UC14 | **Given** một xe trong ROI và một xe đỗ ngoài ROI / **When** vẽ chú thích / **Then** xe trong ROI có khung đỏ, xe ngoài có khung xám | `test_vision.py::test_annotation_greys_out_boxes_outside_every_roi` |
| FR-08.4 | UC08 | **Given** độ chiếm dụng có một hướng `null` / **When** tính áp lực theo pha / **Then** hướng `null` được tính bằng 0 | `frontend.test.tsx` "sums occupancy per phase, unknown readings as 0" |
| FR-08.5 | UC08 | **Given** lần chạy vừa kết thúc / **When** nhận message kết quả / **Then** bảng kết quả hiện ra | `frontend.test.tsx` "tracks status, state, decisions, alerts and summary" |
| FR-08.6 | UC08 | **Given** có lần chạy đang hoạt động / **When** mở trang giám sát không kèm mã / **Then** lần chạy đang hoạt động được hiển thị | [CẦN BỔ SUNG] |
| FR-09.1 | UC09 | **Given** lần chạy `running` / **When** Operator ép pha 2 với `hold_steps = 3` / **Then** lệnh được nhận | `test_runs.py::test_override_applies_to_decisions` |
| FR-09.2 | UC09, UC13 | **Given** lệnh ép pha 2 trong 3 bước / **When** chạy tiếp / **Then** đúng 3 bước kế tiếp có pha 2, nguồn `manual_override` | `test_runs.py::test_override_applies_to_decisions` |
| FR-09.3 | UC09, UC17 | **Given** Operator ép rồi hủy / **When** xem nhật ký / **Then** có 2 bản ghi kèm người thực hiện và thời điểm | `test_runs.py::test_pause_resume_override_stop` |
| FR-09.4 | UC09 | **Given** có người đang giám sát / **When** Operator ép pha / **Then** client nhận cảnh báo `OVERRIDE` | [CẦN BỔ SUNG] |
| FR-09.5 | UC17 | **Given** lệnh ép còn hiệu lực / **When** Supervisor hủy / **Then** bước kế tiếp do bộ điều khiển quyết định | `test_runs.py::test_pause_resume_override_stop`, `test_supervisor_role.py::test_supervisor_permissions` |
| FR-09.6 | UC09, UC17 | **Given** lần chạy đã `finished` / **When** ép hoặc hủy ép pha / **Then** nhận 409 `RUN_NOT_ACTIVE` | `test_runs.py` (kiểm `RUN_NOT_ACTIVE`) |
| FR-10.1 | UC19 | **Given** LLM giả lập ném lỗi API / **When** chạy một bước / **Then** pha bằng pha MP, nguồn `traditional_fallback` | `test_session.py::test_llm_api_error_falls_back_to_mp` |
| FR-10.2 | UC19 | **Given** LLM trả pha 9 trên nút 4 pha ở lần đầu và pha 1 ở lần nhắc / **When** chạy một bước / **Then** bước có pha 1, nguồn `llm`, lời nhắc không kèm tool; nếu lần nhắc vẫn sai thì dùng pha MP | `test_session.py::test_llm_invalid_phase_is_retried_once_without_tools`, `::test_llm_invalid_phase_twice_falls_back_to_mp` (TC-SAFE-01b) |
| FR-10.3 | UC19 | **Given** một bước dùng dự phòng / **When** bước kết thúc / **Then** có cảnh báo `LLM_FALLBACK` | `test_session.py::test_llm_api_error_falls_back_to_mp` |
| FR-10.4 | UC11 | **Given** lần chạy có 3 bước dự phòng / **When** xem bảng so sánh / **Then** cột `fallbacks` bằng 3 | [CẦN BỔ SUNG] |
| FR-11.1 | UC10 | **Given** lần chạy kết thúc sau N bước / **When** đọc `run_steps` / **Then** có đúng N bản ghi | `test_runs.py::test_create_run_and_finish` |
| FR-11.2 | UC10 | **Given** có lần chạy đã kết thúc / **When** mở danh sách và chi tiết / **Then** thấy cấu hình, trạng thái và kết quả | `test_runs.py::test_create_run_and_finish` |
| FR-11.3 | UC10 | **Given** lần chạy có 40 bước / **When** kéo thanh trượt tới bước 10 / **Then** sơ đồ và quyết định hiển thị bước 10 | E2E Playwright (chạy tay) |
| FR-11.4 | UC10 | **Given** lần chạy có 1 lần ép và 1 lần hủy / **When** mở nhật ký can thiệp / **Then** thấy 2 bản ghi | `test_runs.py::test_pause_resume_override_stop` |
| FR-12.1 | UC11 | **Given** 11 mã lần chạy / **When** gọi API so sánh / **Then** nhận 400 `BAD_COMPARE` | `test_runs.py::test_compare_and_export` (kiểm trường hợp 0 lần chạy); trường hợp 11 lần chạy: [CẦN BỔ SUNG] |
| FR-12.2 | UC11 | **Given** 2 lần chạy đã kết thúc / **When** so sánh / **Then** mỗi dòng có đủ các chỉ số, xe thường và xe ưu tiên tách riêng | `test_runs.py::test_compare_and_export` |
| FR-12.3 | UC11 | **Given** lần chạy đã kết thúc / **When** tải CSV / **Then** file có dòng tiêu đề và mỗi bước một dòng | `test_runs.py::test_compare_and_export` |
| FR-12.4 | UC11 | **Given** lần chạy đã kết thúc / **When** tải JSON / **Then** file có khóa `run` và `steps` | `test_runs.py::test_compare_and_export` |
| FR-13.1 | UC08 | **Given** xe cứu thương mới xuất hiện / **When** bước kết thúc / **Then** có 1 cảnh báo `EMERGENCY_APPROACHING` | `test_session.py::test_alerts_fire_once_per_transition` |
| FR-13.2 | UC08 | **Given** tai nạn bắt đầu / **When** bước kết thúc / **Then** có 1 cảnh báo `ACCIDENT` | `test_session.py::test_alerts_fire_once_per_transition` |
| FR-13.3 | UC08 | **Given** cảm biến chuyển sang hỏng / **When** bước kết thúc / **Then** có 1 cảnh báo `SENSOR_FAILURE` | `test_session.py::test_alerts_fire_once_per_transition` |
| FR-13.4 | UC08 | **Given** camera của lần chạy ngừng cấp khung / **When** quá 3 giây / **Then** có cảnh báo `CAMERA_OFFLINE` | `test_session.py::test_camera_offline_alert` |
| FR-13.5 | UC08 | **Given** xe cứu thương vẫn còn ở bước kế tiếp / **When** bước kết thúc / **Then** không phát lại `EMERGENCY_APPROACHING` | `test_session.py::test_alerts_fire_once_per_transition` |
| FR-14.1 | UC04 | **Given** camera đặt `detector = custom` và `model_path` / **When** khởi động pipeline / **Then** bộ nhận diện của nhóm được nạp với tùy chọn đó | `test_vision.py::test_load_detector_custom_template_and_class_path`, `test_custom_detector.py::test_load_detector_passes_camera_options` |
| FR-14.2 | UC13, UC14 | **Given** ảnh mẫu giao thông Việt Nam / **When** chạy model / **Then** có khung xe với nhãn thuộc 5 lớp; nhãn `motorbike` được đổi thành `motorcycle` | `test_custom_detector.py::test_paths_and_labels`, `::test_real_model_counts_vehicles_on_sample` (cần model) |
| FR-14.3 | UC13, UC14 | **Given** xe có điểm neo nằm trong ROI của `E0--s` / **When** đếm / **Then** `vehicle_count` của `E0--s` tăng 1 | `test_vision.py::test_counter_assigns_by_anchor_and_estimates_occupancy`, `::test_counter_merges_multiple_rois_of_one_movement` |
| FR-14.4 | UC13 | **Given** hai khung xe chồng nhau trong ROI / **When** tính độ chiếm dụng / **Then** phần chồng chỉ được tính một lần | `test_vision.py::test_counter_overlapping_boxes_counted_once_in_area` |
| FR-14.5 | UC14 | **Given** một xe được theo vết cắt vạch hai lần / **When** đếm / **Then** `line_count` chỉ tăng 1; xe cắt vạch ngoài ROI không được đếm | `test_line_counting.py::test_counts_each_track_once_inside_the_lane`, `::test_ignores_vehicles_outside_the_lane_roi` |
| FR-14.6 | UC14 | **Given** một vết có nhãn `truck` ở đa số khung, `bus` ở khung cắt vạch / **When** đếm / **Then** xe được tính là `truck` | `test_line_counting.py::test_class_is_voted_over_the_whole_track` |
| FR-14.7 | UC14 | **Given** 5 xe qua vạch trong 60 giây gần nhất / **When** đọc observation / **Then** `flow_per_min = 5` | `test_line_counting.py::test_flow_per_minute` |
| FR-14.8 | UC04, UC14 | **Given** camera bị dịch 50 px so với ảnh tham chiếu / **When** xử lý khung / **Then** ROI vẫn bám đúng làn; khớp thất bại thì giữ homography cũ | `test_line_counting.py::test_stabilizer_recovers_a_camera_shift`, `::test_stabilizer_keeps_last_homography_when_matching_fails` |
| FR-14.9 | UC08, UC14 | **Given** nguồn ngừng cấp khung / **When** quá 3 giây / **Then** `status = offline` | `test_vision.py::test_pipeline_runs_and_goes_offline_when_stale` |
| FR-14.10 | UC13 | **Given** chuỗi khung xe `emergency` có đèn nháy đỏ/xanh / **When** phân tích / **Then** xe được đánh dấu đang bật đèn ưu tiên | `test_emergency_lights.py` (chỉ kiểm module; **[ĐỀ XUẤT]** tích hợp pipeline) |
| FR-15.1 | UC13 | **Given** pha 0 có tổng độ chiếm dụng 40, pha 1 có 70 / **When** tính MP / **Then** chọn pha 1 | `test_session.py::test_maxpressure_session_emits_valid_messages`, `test_session_sumo.py::test_session_maxpressure_real_sumo` |
| FR-15.2 | UC13 | **Given** bộ điều khiển `llm` / **When** bước kết thúc / **Then** bản ghi bước có `mp_phase_id` khác `null` | [CẦN BỔ SUNG] |
| FR-15.3 | UC13 | **Given** nguồn `camera` / **When** tính MP / **Then** dùng `occupancy_est` của camera | `test_session.py::test_camera_mode_mp_and_llm_snapshot` |
| FR-16.1 | UC18 | **Given** lần chạy SUMO thật 3way hoặc 4way / **When** đọc trạng thái đèn ở mọi bước / **Then** không có hai hướng xung đột cùng xanh | [CẦN BỔ SUNG] (TC-SAFE-05) |
| FR-16.2 | UC18 | **Given** LLM trả pha ngoài khoảng ở cả lần đầu và lần nhắc / **When** bước kết thúc / **Then** pha gửi tới SUMO nằm trong `0..phase_num−1` | `test_session.py::test_llm_invalid_phase_twice_falls_back_to_mp`, `::test_llm_api_error_falls_back_to_mp` |
| FR-16.3 | UC09, UC18 | **Given** nút giao 4 pha / **When** ép pha 9 / **Then** nhận 400 `INVALID_PHASE` và pha hiện tại không đổi | `test_runs.py::test_pause_resume_override_stop` (TC-SAFE-02) |
| FR-16.4 | UC13 | **Given** bộ điều khiển LLM / **When** liệt kê công cụ cấp cho LLM / **Then** mọi công cụ chỉ đọc; không công cụ nào đổi pha, đèn vàng, ép pha hay dự phòng | [CẦN BỔ SUNG] |
| FR-17.1 | UC12 | **Given** Admin / **When** tạo địa điểm vĩ độ 95 / **Then** nhận 422; tọa độ hợp lệ thì được lưu | `test_locations.py::test_location_crud_and_roles`, `::test_location_validates_coordinates_and_camera` |
| FR-17.2 | UC12 | **Given** camera thuộc `3way` / **When** gắn vào địa điểm `4way` / **Then** nhận `CAMERA_SCENARIO_MISMATCH` | `test_locations.py::test_location_validates_coordinates_and_camera` |
| FR-17.3 | UC04, UC12 | **Given** địa điểm gắn camera C / **When** Admin xóa C / **Then** địa điểm không còn camera | `test_locations.py::test_deleting_camera_unlinks_location` |
| FR-17.4 | UC12 | **Given** lần chạy đang dùng camera của địa điểm / **When** mở bản đồ / **Then** địa điểm hiện trạng thái camera đang chạy và mã lần chạy | `test_locations.py::test_location_shows_active_run_and_camera`, `map.test.tsx` |
| FR-17.5 | UC06, UC12 | **Given** địa điểm `4way` có camera `cam_1` / **When** Operator chọn Tạo lần chạy tại đây / **Then** biểu mẫu có sẵn `4way` và `cam_1` | `map.test.tsx` "links to a pre-filled new run and reads it back" |
| FR-18.1 | UC07 | **Given** lần chạy `running` / **When** Supervisor tạm dừng / **Then** trạng thái `paused` và số bước không tăng | `test_session.py::test_pause_and_resume`, `test_runs.py::test_pause_resume_override_stop` |
| FR-18.2 | UC07 | **Given** lần chạy `paused` ở bước k / **When** tiếp tục / **Then** trạng thái `running` và bước kế tiếp là k+1 | `test_session.py::test_pause_and_resume` |
| FR-18.3 | UC07 | **Given** lần chạy `running` / **When** Supervisor dừng / **Then** trạng thái cuối `stopped` và có bảng kết quả | `test_runs.py::test_pause_resume_override_stop` |
| FR-18.4 | UC07 | **Given** lần chạy `finished` / **When** tạm dừng / **Then** nhận 409 `RUN_NOT_ACTIVE` | `test_runs.py` (kiểm `RUN_NOT_ACTIVE`) |
| FR-19.1 | UC06 | **Given** cấu hình hợp lệ ở chế độ mock / **When** Operator tạo lần chạy / **Then** lần chạy chuyển `running` rồi `finished` | `test_runs.py::test_create_run_and_finish` |
| FR-19.2 | UC06 | **Given** một lần chạy đang hoạt động / **When** gửi đồng thời 2 yêu cầu tạo mới / **Then** không yêu cầu nào tạo thêm lần chạy; nhận 409 `RUN_ALREADY_ACTIVE` | `test_runs.py::test_only_one_active_run`, `test_run_lifecycle.py::test_concurrent_starts_create_only_one_run` |
| FR-19.3 | UC06 | **Given** nguồn `camera` không chọn camera / **When** tạo lần chạy / **Then** nhận `CAMERA_REQUIRED` | `test_runs.py::test_invalid_runs`; `LLM_PROFILE_REQUIRED`, `DETECTOR_NOT_IMPLEMENTED`: [CẦN BỔ SUNG] |
| FR-19.4 | UC06, UC13 | **Given** môi trường mô phỏng ném lỗi / **When** lần chạy đang chạy / **Then** trạng thái `failed`, trường `error` có thông báo | `test_runs.py::test_failed_session_is_recorded`, `test_session.py::test_env_failure_reports_failed_status` |
| FR-19.5 | UC06 | **Given** luồng mô phỏng kết thúc không gửi kết quả / **When** hệ thống kiểm tra / **Then** lần chạy `failed` | `test_run_lifecycle.py::test_run_without_summary_is_marked_failed` |
| FR-19.6 | UC06 | **Given** camera được bật cho lần chạy / **When** lần chạy không khởi động được / **Then** camera đã tắt | `test_run_lifecycle.py::test_camera_is_stopped_when_the_run_cannot_start` |

---

## 8. Tự rà soát

### 8.1 FR chưa có UC
Không có. Mọi yêu cầu FR-01.1 đến FR-19.6 đều có ít nhất một use case ở bảng 5.1 và mục 7. Riêng FR-01.6 (kiểm tra quyền) áp dụng cho mọi use case; bảng truy vết chỉ ghi UC01.

### 8.2 UC chưa có FR
Không có. UC01 đến UC19 đều có ít nhất một FR. UC18 và UC19 không có tác nhân người dùng nhưng có FR-16.1–16.3 và FR-10.1–10.3.

### 8.3 Yêu cầu chưa đo được hoặc chưa kiểm chứng

**Yêu cầu phi chức năng chưa đo:**
- NFR-02.1: Docker chưa build thử.
- NFR-05.3 và NFR-14: chỉ tiêu do người viết đề xuất, chưa đo.
- NFR-16: không có hai hướng xung đột cùng xanh; chưa kiểm chứng trực tiếp (TC-SAFE-05).
- NFR-12.1 (3 giây vàng + đỏ) và NFR-07.4 (RTSP thử lại mỗi 5 giây): chưa có test tự động.
- NFR-13: chỉ đạt sát ngưỡng ~10 khung/giây; chưa đạt mức 15 khung/giây nhóm đặt cho camera có vạch đếm.
- Bộ test trên SUMO thật (`pytest -m sumo`) chưa chạy lại sau thay đổi ngày 22/12/2026, vì máy chạy kiểm thử không có SUMO (4 test bị bỏ qua).

**FR chưa có test tự động:**
- Hoàn toàn chưa có: FR-01.5, FR-03.9, FR-05.3, FR-08.6, FR-09.4, FR-10.4, FR-15.2, FR-16.1, FR-16.4.
- Thiếu một phần: FR-06.5 (phần hiển thị), FR-12.1 (trường hợp hơn 10 lần chạy), FR-19.3 (`LLM_PROFILE_REQUIRED`, `DETECTOR_NOT_IMPLEMENTED`).
- Chỉ kiểm bằng E2E chạy tay: FR-11.3.
- Chưa tích hợp: FR-14.10 (đề xuất).

**Luồng chưa xác định:** UC09 luồng 5b (ép pha mới khi lệnh cũ còn hiệu lực).

### 8.4 Mâu thuẫn và điểm lệch

Năm điểm đầu đã được nhóm quyết định và xử lý ngày 22/12/2026. Bộ test chế độ mock sau khi sửa: 169/169 test Python và 26/26 test frontend đạt; `ruff`, ESLint và kiểm tra contract đều sạch.

| # | Mô tả | Vị trí | Xử lý |
|---|---|---|---|
| 1 | NFR-12.2 yêu cầu mỗi pha xanh ≥ 5 giây, nhưng đèn cố định từng chấp nhận thời gian xanh 4 giây. | NFR-12.2, NFR-12.3, FR-19.1 | **Đã xử lý bằng cách sửa NFR.** Nhóm giữ mức tối thiểu 4 giây cho đèn cố định, giống CLI gốc `research/run_fixtime.py` và giới hạn của TransSimHub (thời gian xanh phải lớn hơn 3 giây vàng). NFR-12.2 nay chỉ áp dụng cho LLM, Max-Pressure, thủ công; đèn cố định theo NFR-12.3 (4–3 599 giây). Test: TC-SAFE-09 (3 giây bị từ chối, 4 giây được nhận) |
| 2 | SRS 2.0 ghi "sửa hoặc xóa camera đang được lần chạy dùng → `CAMERA_IN_USE`", nhưng code chỉ chặn xóa và tắt xem trước. Sửa camera giữa lần chạy làm khởi động lại pipeline: mất hình vài giây và ROI bị đổi giữa thí nghiệm. | FR-03.7, `backend/app/api/cameras.py` | **Đã xử lý.** API sửa camera trả 409 `CAMERA_IN_USE` khi lần chạy hoạt động đang dùng camera đó. Test: `test_camera_used_by_the_active_run_cannot_be_changed` |
| 3 | Sơ đồ use case của SRS 2.0 có ba quan hệ sai ngữ nghĩa ("UC06 «include» UC08", "UC09 «extend» UC08", "Hủy ép pha «extend» UC09") và liên kết UC06 – Dịch vụ LLM không đúng hành vi. | `diagrams/use_case.puml` | **Đã xử lý.** `use_case.puml` thay bằng sơ đồ ở mục 5.2.1; thêm `use_case_run_control.puml` (mục 5.2.2). Chưa dựng thử bằng PlantUML vì máy không có Java |
| 4 | TC-SAFE-01 ghi là kiểm cả trường hợp "pha ngoài khoảng", nhưng test chỉ giả lập lỗi API; FR-10.2 chưa có test. | test_plan.md mục 3.1 | **Đã xử lý.** Tách thành TC-SAFE-01a (lỗi API) và TC-SAFE-01b (pha ngoài khoảng hoặc không có JSON). Thêm 2 test, mỗi test 2 biến thể |
| 5 | Ở chế độ `camera`, khi camera `offline`, Max-Pressure luôn chọn pha 0 và các hướng khác chờ vô hạn, đi ngược tinh thần UR-10. | UC13; SRS 2.0 mục 2.5 | **Đã xử lý.** Thêm FR-06.6: luân phiên pha 20 giây mỗi pha, nguồn `fixtime` (không đổi contract WebSocket), không gọi LLM, áp dụng cho cả lần chạy thật và MockSession. Test: TC-SAFE-08 |
| 6 | Yêu cầu ban đầu của nhóm ghi "LLM chỉ đóng vai trò tư vấn", nhưng code cho LLM chọn pha và pha đó được thi hành. Nhóm đã chọn mô tả đúng code. LLM bị giới hạn bởi FR-16 (chỉ chỉ số pha hợp lệ, công cụ chỉ đọc), FR-10 (dự phòng), FR-09.2 (ép pha được ưu tiên) và NFR-12 (đèn vàng do SUMO). | Mục 1.1, FR-05.4 | Không cần sửa; trình bày rõ điểm này khi bảo vệ |
| 7 | Giao diện gọi `operator` là "Điều hành viên", còn SRS 2.0 và sơ đồ gọi là "Người vận hành". | `frontend/src/roles.ts`, SRS 2.0 | Chưa xử lý: nhóm thống nhất một tên trong giao diện và tài liệu |

### 8.5 Phần bổ sung so với SRS 2.0
- Tách FR-01 đến FR-17 thành yêu cầu con một ý (FR-xx.y). Tách NFR-02, 03, 05, 07, 08, 12 thành NFR-xx.y.
- Thêm **FR-06.6** (luân phiên pha khi mất camera ở chế độ `camera`), **FR-18** (tạm dừng, tiếp tục, dừng) và **FR-19** (tạo và khởi động lần chạy). FR-06.6 là hành vi mới, thêm vào code ngày 22/12/2026. FR-18 và FR-19 là hành vi đã có trong code và có use case (UC07, UC06), nhưng SRS 2.0 chưa có FR tương ứng.
- Thêm **NFR-05.3**, **NFR-07.6**, **NFR-13** đến **NFR-16**.
- Thêm **UC13** đến **UC19**. Thêm sơ đồ phân hệ Điều khiển lần chạy (mục 5.2.2).
- Thêm đặc tả chi tiết UC04, UC11 và UC13. Mở rộng đặc tả UC06, UC08, UC09 với luồng thay thế tách riêng khỏi luồng ngoại lệ.
