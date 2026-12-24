# Cơ sở dữ liệu

SQLite qua SQLAlchemy 2 (đổi sang Postgres bằng `DATABASE_URL`). Bảng được tạo khi backend khởi động.
Sinh tự động: `python -m backend.scripts.render_erd` (đọc `backend/app/models.py`).

![Lược đồ cơ sở dữ liệu](assets/erd.png)

`PK` khoá chính · `FK` khoá ngoại · `?` cho phép NULL.

## Quan hệ

| Bảng | Cột | Tham chiếu | Khi xoá bản ghi cha |
|---|---|---|---|
| `audit_logs` | `user_id` | `users.id` | đặt NULL |
| `camera_rois` | `camera_id` | `cameras.id` | xoá theo |
| `llm_profiles` | `created_by` | `users.id` | chặn xoá |
| `locations` | `camera_id` | `cameras.id` | đặt NULL |
| `runs` | `llm_profile_id` | `llm_profiles.id` | đặt NULL |
| `runs` | `camera_id` | `cameras.id` | đặt NULL |
| `runs` | `created_by` | `users.id` | chặn xoá |
| `override_logs` | `run_id` | `runs.id` | xoá theo |
| `override_logs` | `user_id` | `users.id` | chặn xoá |
| `run_steps` | `run_id` | `runs.id` | xoá theo |

## Các bảng

### `cameras`

Nguồn camera (RTSP, file video, ảnh SUMO) và cấu hình detector, hiệu chuẩn vận tốc.

| Cột | Kiểu | Ràng buộc |
|---|---|---|
| `id` | varchar(32) | PK |
| `name` | varchar(100) |  |
| `source_type` | varchar(32) |  |
| `uri` | varchar(500) |  |
| `scenario` | varchar(8) |  |
| `detector` | varchar(16) |  |
| `detector_options` | json |  |
| `target_fps` | float |  |
| `confidence` | float |  |
| `anchor` | varchar(16) |  |
| `created_at` | timestamp |  |

### `users`

Tài khoản đăng nhập; mật khẩu băm bcrypt; token_version tăng khi thu hồi phiên.

| Cột | Kiểu | Ràng buộc |
|---|---|---|
| `id` | varchar(32) | PK |
| `username` | varchar(64) | unique, index |
| `password_hash` | varchar(255) |  |
| `role` | varchar(16) |  |
| `is_active` | bool |  |
| `token_version` | int |  |
| `created_at` | timestamp |  |

### `audit_logs`

Nhật ký hệ thống: ai làm gì, trên tài nguyên nào, từ IP nào.

| Cột | Kiểu | Ràng buộc |
|---|---|---|
| `id` | int | PK |
| `user_id` | varchar(32) | FK → `users.id`, index, NULL |
| `username` | varchar(64) |  |
| `action` | varchar(64) | index |
| `resource_type` | varchar(32) | index |
| `resource_id` | varchar(64) | NULL |
| `ip_address` | varchar(64) |  |
| `details` | json |  |
| `created_at` | timestamp | index |

### `camera_rois`

Vùng ROI (đa giác 0..1) của từng hướng di chuyển trên một camera.

| Cột | Kiểu | Ràng buộc |
|---|---|---|
| `id` | int | PK |
| `camera_id` | varchar(32) | FK → `cameras.id`, index |
| `movement_id` | varchar(32) |  |
| `polygon` | json |  |

### `llm_profiles`

Cấu hình LLM (model, base_url); API key mã hoá Fernet, chỉ lưu 4 ký tự gợi ý.

| Cột | Kiểu | Ràng buộc |
|---|---|---|
| `id` | varchar(32) | PK |
| `name` | varchar(100) |  |
| `model` | varchar(100) |  |
| `base_url` | varchar(255) |  |
| `api_key_encrypted` | text |  |
| `api_key_hint` | varchar(16) |  |
| `temperature` | float |  |
| `max_iterations` | int |  |
| `max_tool_rounds` | int |  |
| `extra_body` | json |  |
| `created_by` | varchar(32) | FK → `users.id`, NULL |
| `created_at` | timestamp |  |

### `locations`

Nút giao trên bản đồ Đà Nẵng, gắn với một camera và kịch bản SUMO.

| Cột | Kiểu | Ràng buộc |
|---|---|---|
| `id` | varchar(32) | PK |
| `name` | varchar(100) |  |
| `address` | varchar(255) |  |
| `description` | text |  |
| `latitude` | float |  |
| `longitude` | float |  |
| `scenario` | varchar(8) |  |
| `camera_id` | varchar(32) | FK → `cameras.id`, NULL |
| `created_at` | timestamp |  |

### `runs`

Một lần chạy mô phỏng: bộ điều khiển, nguồn quan sát, trạng thái, tổng kết chỉ số.

| Cột | Kiểu | Ràng buộc |
|---|---|---|
| `id` | varchar(32) | PK |
| `scenario` | varchar(8) |  |
| `event_config` | varchar(255) |  |
| `controller` | varchar(16) |  |
| `observation_source` | varchar(16) |  |
| `llm_profile_id` | varchar(32) | FK → `llm_profiles.id`, NULL |
| `camera_id` | varchar(32) | FK → `cameras.id`, NULL |
| `num_seconds` | int | NULL |
| `use_gui` | bool |  |
| `sim_mode` | varchar(8) |  |
| `status` | varchar(16) | index |
| `created_by` | varchar(32) | FK → `users.id`, NULL |
| `created_at` | timestamp |  |
| `started_at` | timestamp | NULL |
| `finished_at` | timestamp | NULL |
| `final_sim_time` | float | NULL |
| `steps` | int |  |
| `static_info` | json | NULL |
| `summary` | json | NULL |
| `error` | text | NULL |

### `override_logs`

Lần điều hành viên ép pha thủ công trong một run.

| Cột | Kiểu | Ràng buộc |
|---|---|---|
| `id` | int | PK |
| `run_id` | varchar(32) | FK → `runs.id`, index |
| `user_id` | varchar(32) | FK → `users.id` |
| `phase_id` | int | NULL |
| `hold_steps` | int |  |
| `created_at` | timestamp |  |

### `run_steps`

Từng bước quyết định của một run: pha, nguồn quyết định, giải thích, trạng thái nút giao.

| Cột | Kiểu | Ràng buộc |
|---|---|---|
| `id` | int | PK |
| `run_id` | varchar(32) | FK → `runs.id`, index |
| `step` | int |  |
| `sim_time` | float |  |
| `phase_id` | int |  |
| `source` | varchar(32) |  |
| `explanation` | text |  |
| `mp_phase_id` | int | NULL |
| `state` | json | NULL |
| `decision` | json |  |
