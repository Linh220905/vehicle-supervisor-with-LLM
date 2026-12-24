# Kế hoạch & báo cáo kiểm thử

## 1. Chiến lược

| Mức | Công cụ | Phạm vi | Chạy ở CI |
|---|---|---|---|
| Unit | pytest, Vitest | Bộ đếm ROI, detector, controller, reducer WebSocket, tiện ích giao diện | ✅ |
| Tích hợp (service) | pytest + `FakeEnv` + `FakeLLM` | `SimulationSession` với môi trường giả: pause/stop/override, cảnh báo, LLM lỗi, chế độ camera | ✅ |
| Tích hợp (API) | pytest + FastAPI `TestClient` | Mọi endpoint, phân quyền, WebSocket, lưu DB, camera xem trước | ✅ |
| Hợp đồng (contract) | jsonschema, `export_openapi --check`, `openapi-typescript` | Mọi message WS khớp `ws_messages.schema.json`; `openapi.json` và `schema.d.ts` khớp code | ✅ |
| Hệ thống (SUMO thật) | pytest `-m sumo` | Phiên Max-Pressure trên SUMO thật (3way, 4way), API ở `SIM_MODE=real` có camera, CLI cũ vẫn chạy | ✅ (không chặn merge) |
| End-to-end giao diện | Playwright (chạy tay) | Đăng nhập → tạo lần chạy → giám sát → ép pha → camera/ROI → chi tiết → so sánh → điện thoại | ❌ |

Môi trường: Windows 11, Python 3.11, Node 20, SUMO 1.29 (wheel `eclipse-sumo`), TransSimHub (GitHub).

## 2. Lệnh chạy

```bash
pytest -m "not sumo and not llm"                    # nhanh, không cần SUMO
pytest -m sumo                                       # cần SUMO + TransSimHub + SUMO_HOME
pytest --cov=backend/app --cov=la_light/service --cov=vision
python -m backend.scripts.export_openapi --check
cd frontend && npm run lint && npm test && npm run build
```

## 3. Ca kiểm thử theo yêu cầu

| Yêu cầu | Ca kiểm thử (file::test) | Kỳ vọng |
|---|---|---|
| FR-01 | `backend/tests/test_auth_users.py::test_login_and_me`, `test_login_wrong_password`, `test_requires_token`, `test_roles`, `test_user_crud`, `test_admin_cannot_lock_self` | Sai mật khẩu → 401; viewer gọi API quản trị → 403; tài khoản bị khóa → 403 khi đăng nhập |
| FR-02 | `test_resources.py::test_llm_profile_crud_hides_key`, `test_llm_profile_test_endpoint`, `test_api_key_encrypted_at_rest` | Không trả `api_key`; DB không chứa key dạng rõ |
| FR-03 | `test_resources.py::test_camera_crud_and_default_rois`, `test_camera_preview_snapshot_and_observation`, `test_custom_detector_not_implemented_is_reported`; `test_run_lifecycle.py::test_camera_used_by_the_active_run_cannot_be_changed`; `vision/tests/test_vision.py` (10 ca) | ROI ngoài 0..1 → 422; ảnh JPEG hợp lệ; ước lượng chiếm dụng đúng công thức; sửa, xóa, tắt camera của lần chạy đang hoạt động → 409 `CAMERA_IN_USE`, sửa được sau khi lần chạy kết thúc |
| FR-04 | `test_resources.py::test_scenarios_and_event_configs` | Tên đường/cảm biến sai → 400 kèm danh sách lỗi; file mới dùng được cho lần chạy |
| FR-05 | `la_light/service/tests/test_session.py::test_maxpressure_session_emits_valid_messages`, `test_fixtime_cycles_phases`, `test_override_and_stop_from_other_thread`, `test_llm_controller_uses_tools_and_explains` | Chọn pha đúng theo từng bộ điều khiển |
| FR-06 | `test_session.py::test_camera_mode_mp_and_llm_snapshot`, `test_camera_mode_cycles_phases_while_camera_offline`, `test_camera_offline_rotation_skips_the_llm_and_ends_when_the_camera_returns`, `test_camera_offline_rotation_only_applies_to_camera_mode`, `test_mock_session_cycles_phases_while_camera_offline`; `test_resources.py::test_run_with_camera_observation` | Prompt có "Camera mode"; occupancy lấy từ camera; MP tính từ camera; camera `offline` ở chế độ `camera` → luân phiên pha 20 giây, không gọi LLM |
| FR-07 | `backend/tests/test_ws.py` (3 ca) | Mọi message khớp schema; client vào muộn vẫn nhận snapshot; token sai → 4401 |
| FR-08 | `frontend/src/test/frontend.test.tsx` (8 ca) + e2e | Hiển thị pha, xe cứu thương, cảm biến hỏng |
| FR-09 | `test_runs.py::test_pause_resume_override_stop`, `test_override_applies_to_decisions` | Đúng N bước `manual_override`; nhật ký có 2 dòng (ép + hủy) |
| FR-10 | `test_session.py::test_llm_api_error_falls_back_to_mp`, `test_llm_invalid_phase_is_retried_once_without_tools`, `test_llm_invalid_phase_twice_falls_back_to_mp` | Mọi bước `traditional_fallback` = pha MP; có cảnh báo `LLM_FALLBACK`; trả lời sai được nhắc lại đúng 1 lần, không kèm tool |
| FR-11 | `test_runs.py::test_create_run_and_finish` | Số bước trong DB = số bước của lần chạy |
| FR-12 | `test_runs.py::test_compare_and_export` | CSV có tiêu đề; JSON có `run` và `steps` |
| FR-13 | `test_session.py::test_alerts_fire_once_per_transition`, `test_camera_offline_alert` | Mỗi sự kiện chỉ cảnh báo một lần |
| FR-14 | `vision/tests/test_custom_detector.py::test_real_model_counts_vehicles_on_sample`, `test_real_model_feeds_lane_counter`; `test_vision.py::test_counter_assigns_by_anchor_and_estimates_occupancy`, `test_counter_overlapping_boxes_counted_once_in_area`; `test_line_counting.py::test_counts_each_track_once_inside_the_lane`, `test_flow_per_minute`, `test_stabilizer_recovers_a_camera_shift` | YOLO đếm được xe trên ảnh mẫu; mỗi xe chỉ tính một lần; xe ngoài ROI bị bỏ qua; lưu lượng xe/phút đúng |
| FR-15 | `test_session.py::test_maxpressure_session_emits_valid_messages`, `test_camera_mode_mp_and_llm_snapshot`; `test_session_sumo.py::test_session_maxpressure_real_sumo` | Pha chọn = pha có tổng chiếm dụng lớn nhất, cả từ cảm biến và từ camera |
| FR-16 | `test_session.py::test_llm_api_error_falls_back_to_mp`; `backend/tests/test_runs.py::test_pause_resume_override_stop` (ép pha 9 → `INVALID_PHASE`) | Không có quyết định nào ngoài `0..phase_num-1` tới SUMO |
| FR-17 | `backend/tests/test_locations.py`, `frontend/src/test/map.test.tsx` | CRUD địa điểm chỉ Admin; tạo lần chạy từ địa điểm điền sẵn kịch bản và camera |
| NFR-06 | `test_session_sumo.py::test_cli_still_runs` | `research/run_fixtime.py` chạy và ghi nhật ký quyết định |
| SUMO thật | `test_session_sumo.py::test_session_maxpressure_real_sumo[3way,4way]`, `backend/tests/test_real_sumo.py` | Quyết định = Max-Pressure ở mọi bước; có cảnh báo xe ưu tiên và tai nạn; có chỉ số tripinfo |

### 3.1 Ca kiểm thử an toàn

| Mã | Yêu cầu | Đầu vào | Kết quả mong đợi | Kiểm thử | Trạng thái |
|---|---|---|---|---|---|
| TC-SAFE-01a | FR-10 | LLM lỗi API ở mọi bước | Dùng pha Max-Pressure, nguồn `traditional_fallback`, cảnh báo `LLM_FALLBACK` ở mỗi bước | `test_llm_api_error_falls_back_to_mp` | Tự động, đạt |
| TC-SAFE-01b | FR-10, FR-16 | LLM trả pha 9 trên nút 4 pha (hoặc không có JSON). (i) Lần nhắc trả pha 1. (ii) Lần nhắc vẫn sai | (i) Dùng pha 1, nguồn `llm`; lời nhắc không kèm tool. (ii) Dùng pha MP, nguồn `traditional_fallback`, 1 cảnh báo `LLM_FALLBACK`; không bước nào gửi pha ngoài `0..3` tới SUMO | `test_llm_invalid_phase_is_retried_once_without_tools`, `test_llm_invalid_phase_twice_falls_back_to_mp` (mỗi test 2 biến thể) | Tự động, đạt |
| TC-SAFE-02 | FR-16 | Ép pha `phase_id = 9` trên nút 4 pha | 400 `INVALID_PHASE`, pha hiện tại giữ nguyên | `test_pause_resume_override_stop` | Tự động, đạt |
| TC-SAFE-03 | NFR-07a | Camera không có khung mới > 3 giây | `status = offline`, cảnh báo `CAMERA_OFFLINE` một lần, mô phỏng tiếp tục | `test_pipeline_runs_and_goes_offline_when_stale`, `test_camera_offline_alert` | Tự động, đạt |
| TC-SAFE-04 | NFR-07a | Nguồn `fused`, camera offline | Mọi hướng lấy số liệu cảm biến SUMO | `test_fuse_occupancy_offline_camera_uses_all_sumo` | Tự động, đạt |
| TC-SAFE-05 | FR-16 | Chạy SUMO thật 3way/4way; mỗi bước đọc `getRedYellowGreenState` | Không có hai hướng xung đột cùng xanh | Chưa có test tự động. Bảo đảm bằng thiết kế: bộ điều khiển chỉ chọn chỉ số pha, pha lấy từ mạng SUMO | Chưa kiểm thử trực tiếp |
| TC-SAFE-06 | NFR-12 | Quyết định đổi từ pha k sang pha j ≠ k | SUMO chạy 3 giây vàng + đỏ rồi mới xanh pha j | Chưa có test tự động. Bảo đảm bởi TransSimHub `choose_next_phase` (`yellow_time=3`) | Chưa kiểm thử trực tiếp |
| TC-SAFE-07 | UC09 | Supervisor gọi ép pha | 403; Supervisor vẫn hủy được ép pha | `test_supervisor_permissions` | Tự động, đạt |
| TC-SAFE-08 | FR-06, NFR-07 | Nguồn `camera`, camera `offline`, bộ điều khiển Max-Pressure hoặc LLM | Luân phiên pha 0 → 1 → 2…, mỗi pha xanh 20 giây, nguồn `fixtime`; không gọi LLM; camera có hình lại thì bộ điều khiển quyết định tiếp. `fused`, `manual` không bị ảnh hưởng | `test_camera_mode_cycles_phases_while_camera_offline`, `test_camera_offline_rotation_skips_the_llm_and_ends_when_the_camera_returns`, `test_camera_offline_rotation_only_applies_to_camera_mode`, `test_mock_session_cycles_phases_while_camera_offline` | Tự động, đạt |
| TC-SAFE-09 | NFR-12 | Tạo lần chạy đèn cố định với thời gian xanh 3 giây | `RunConfig` từ chối; API trả 422, không tạo lần chạy. 4 và 3599 giây được chấp nhận | `test_fixtime_green_respects_minimum_green`, `test_fixtime_green_below_minimum_is_rejected` | Tự động, đạt |

## 4. Kết quả (06/12/2026)

| Bộ | Kết quả |
|---|---|
| Python, chế độ mock (`-m "not sumo and not llm"`) | **63/63 đạt** |
| Python, SUMO thật (`-m sumo`) | **4/4 đạt** |
| Frontend Vitest | **8/8 đạt** |
| `ruff check` + `ruff format --check` | sạch |
| ESLint + `tsc --noEmit` | sạch |
| `export_openapi --check` | khớp |
| E2E Playwright (Chromium headless, 1500px và 390px) | đủ luồng, **0 lỗi console** |

Độ phủ (mock): **91%** tổng; `backend/app/api` 82–100%, `backend/app/services` 90–96%, `la_light/service` 86–99%, `vision` 76–100%. NFR-04 (≥ 70%) đạt.

## 5. Lỗi phát hiện trong quá trình kiểm thử

| # | Mô tả | Nguyên nhân | Xử lý |
|---|---|---|---|
| B1 | So sánh chuỗi pha giữa CLI và session không khớp | TSHub chạy SUMO với `--random`, nên hai lần chạy bất kỳ đều khác nhau | Đổi sang kiểm tra bất biến: quyết định = MP ở mỗi bước |
| B2 | MP chế độ camera khác MP của lõi ở 3way | Lõi dùng `phase2movements` (không tính rẽ phải nhường đường) | Dùng cùng tập hướng với lõi (`mp_phase_movements`) |
| B3 | Tai nạn ở `-E1_1` hiện ⚠️ trên cả 3 hướng của `-E1` (mock) | Mã làn giả lập bị trùng | Đánh số làn giống mạng thật (r→s→l) + test |
| B4 | `SIM_MODE=real`: "DLL load failed while importing _libsumo" | `sqlite3.dll` của Python cũ hơn bản SUMO cần, và được nạp trước | Nạp `libsumo` trước khi mở DB + test hồi quy `test_real_sumo.py` |

## 6. Chưa kiểm thử / hạn chế
- Bộ điều khiển LLM với **API thật** (`-m llm`): cần API key của nhóm. Logic đã được kiểm bằng LLM giả.
- Bộ nhận diện **model thật của nhóm**: chờ tích hợp vào `vision/custom_detector.py` (xem handoff A2).
- Camera `rtsp` và `sumo_screenshot`: đã có code, chưa thử với thiết bị hay SUMO-GUI thật.
- Docker image: chưa build thử trên máy này vì máy không có Docker.
