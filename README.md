# 🚦 SmartLight: Điều khiển đèn giao thông bằng camera và LLM

[![CI](https://github.com/Linh220905/vehicle-supervisor-with-LLM-/actions/workflows/ci.yml/badge.svg)](https://github.com/Linh220905/vehicle-supervisor-with-LLM-/actions/workflows/ci.yml)
[![Deploy](https://github.com/Linh220905/vehicle-supervisor-with-LLM-/actions/workflows/deploy.yml/badge.svg)](https://github.com/Linh220905/vehicle-supervisor-with-LLM-/actions/workflows/deploy.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

Đồ án môn **Công nghệ Phần mềm**. SmartLight là trung tâm điều khiển đèn tín hiệu tại nút giao, trong đó
**camera** (YOLO + ByteTrack) đo mật độ, vận tốc và thời gian thoát làn, còn **LLM** dựa trên các số liệu đó
để chọn pha xanh. Hệ thống có ưu tiên xe cứu thương, chạy trên mô phỏng **SUMO** và được kiểm soát bởi
một lớp an toàn (SafetyGuard).

**Demo:** https://smartlight.tanlinh.dev (tài khoản xem thử: `viewer` / `viewer123`)

![Nhận diện, đếm, đo vận tốc và phát hiện xe ưu tiên](docs/assets/demo_detection.jpg)
<sub>Trái: video thật (cầu vượt AEON Mall, Đà Nẵng), có ROI làn tới, km/h từng xe và thời gian thoát làn.
Phải: xe cứu thương 115 được nhận diện, kèm cảnh báo ưu tiên pha xanh.</sub>

## Tính năng chính

| Nhóm | Chức năng |
|---|---|
| Thị giác máy tính | YOLO12m (model của nhóm, 5 lớp gồm `emergency`) + ByteTrack. Đếm xe và đo mật độ theo ROI làn đường. Chống rung cho camera cầm tay |
| Đo lường | **Vận tốc km/h tự hiệu chuẩn** (không cần đo tay). **Thời gian thoát làn** và tốc độ xả hàng chờ cho LLM |
| Điều khiển | 4 bộ điều khiển: LLM (LA-Light), Max-Pressure, chu kỳ cố định, thủ công. SafetyGuard (xanh tối thiểu/tối đa, chế độ an toàn khi mất dữ liệu) |
| Xe ưu tiên | Phát hiện xe cứu thương qua camera và SUMO, ưu tiên pha xanh cho làn có xe |
| Web | Giám sát trực tiếp qua WebSocket, bản đồ Đà Nẵng, phát lại và so sánh các lần chạy, vẽ ROI, nhật ký hệ thống |
| Bảo mật | JWT có thu hồi token, phân quyền 4 vai trò (admin / supervisor / operator / viewer), khoá khi đăng nhập sai nhiều lần, audit log, mã hoá API key |
| DevOps | Docker, CI (GitHub Actions), CD tự động lên VPS qua ghcr.io, HTTPS |

## Kiến trúc

```mermaid
flowchart LR
    subgraph Browser["Trình duyệt (React + Vite)"]
        UI["Giám sát · Bản đồ · Camera/ROI<br/>Lần chạy · So sánh · Nhật ký"]
    end
    subgraph Backend["Backend (FastAPI)"]
        API["REST API + WebSocket<br/>JWT · RBAC · audit"]
        RM["RunManager<br/>1 run / lúc"]
        CS["CameraService"]
    end
    subgraph Vision["vision/"]
        YOLO["YOLO12m + ByteTrack"] --> M["ROI · mật độ · vận tốc<br/>thời gian thoát làn · xe ưu tiên"]
    end
    subgraph Sim["la_light/"]
        S["SimulationSession"] --> C["Bộ điều khiển<br/>LLM · Max-Pressure · Fixed"]
        C --> G["SafetyGuard"]
        G --> SUMO["SUMO<br/>(TransSimHub)"]
    end
    UI <-->|HTTPS / WS| API
    API --> RM --> S
    API --> CS --> YOLO
    M -->|observation| C
    C <-->|tool calls| LLM["LLM API<br/>(OpenAI-compatible)"]
    API --- DB[("SQLite<br/>(đổi được sang Postgres)")]
```

| Tầng | Công nghệ |
|---|---|
| Frontend | React 18, TypeScript, Vite, TanStack Query, Tailwind CSS, Leaflet, Framer Motion |
| Backend | Python 3.11, FastAPI, SQLAlchemy 2, Pydantic 2, JWT (python-jose), Fernet |
| Thị giác | Ultralytics YOLO12m, ByteTrack, OpenCV, homography |
| Mô phỏng và điều khiển | SUMO 1.29, TransSimHub, OpenAI SDK (agent LLM gọi công cụ, API tương thích OpenAI) |
| Hạ tầng | Docker, GitHub Actions, ghcr.io, Nginx, Let's Encrypt |

Chi tiết: [kiến trúc](docs/architecture.md) · [đặc tả yêu cầu (SRS)](docs/SRS.md) · [hợp đồng API](contracts/).

## Kết quả đánh giá

### 1. Bộ điều khiển (SUMO, nút giao 4 nhánh, 2 tai nạn + 2 xe cứu thương, 320 s, 233 xe)

| Bộ điều khiển | Chờ TB (s) ↓ | Thời gian đi TB (s) ↓ | **Xe cứu thương chờ (s)** ↓ | Xe hoàn thành ↑ |
|---|---:|---:|---:|---:|
| Chu kỳ cố định | 33,5 | 63,5 | 32,0 | 177 |
| Max-Pressure | **12,0** | **40,5** | 22,0 | **193** |
| **LLM (LA-Light)** | 16,8 | 46,4 | **0,0** | 182 |

Max-Pressure tối ưu dòng xe trung bình tốt nhất. LLM **ưu tiên xe cứu thương hoàn toàn** (chờ 0 s,
thời gian đi giảm từ 50 s xuống 26 s), đổi lại thời gian chờ trung bình của các xe khác cao hơn một chút.

### 2. Model nhận diện

| Model | Kiến trúc · ảnh | F1 | mAP50 | Xe cứu thương (10 ảnh giữ riêng) | Tốc độ CPU* |
|---|---|---:|---:|---:|---:|
| `traffic_best` | YOLO11s · 640 · 4 lớp | – | 0,764† | không có lớp này | 118 ms |
| `street_v5` | YOLO12m · 960 · 5 lớp | 0,813 | 0,863 | 8/10 | 840 ms |
| **`street_v6`** (mặc định) | YOLO12m · 960 · 5 lớp | **0,822** | **0,880** | **10/10** | 743 ms |
| `street_v6` @1280 | | 0,859 | 0,895 | | |

Đo trên video IMG_9472 (nhãn kiểm tay). *Trung vị 20 khung, CPU 16 luồng, không GPU. †Đo trên tập khác
(cảnh chưa thấy), không so sánh trực tiếp được. v6 = v5 fine-tune thêm ảnh xe cứu thương Việt Nam.
Hộp `emergency` có độ tin cậy dưới 0,7 không được tính là xe ưu tiên.

### 3. Đo vận tốc tự động (không đo tay)

Nhãn chuẩn lấy từ vạch kẻ đường (QCVN 41: vạch 1 m + trống 3 m), 92 xe mỗi video:

| Phương pháp | MAE IMG_9468 | MAE IMG_9472 |
|---|---:|---:|
| Hệ số m/px cố định (cách thường gặp) | 14,8 km/h | 20,3 km/h |
| **Tự hiệu chuẩn** (điểm tụ quỹ đạo xe + điểm tụ thẳng đứng + thước xe máy 0,74 m) | **3,2 km/h** | **1,9 km/h** |

Phương pháp, công thức và giới hạn: [speed_calibration.md](docs/speed_calibration.md).

## Giao diện

![Giám sát trực tiếp](docs/assets/screenshot_monitor.jpg)

## Chạy thử

**Docker** (mock mode, không cần SUMO):

```bash
cp .env.example .env
docker compose up --build            # http://localhost:8000  (admin / admin123)
```

**Phát triển** (Python 3.11+, Node 20, SUMO tuỳ chọn):

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r backend/requirements.txt -r requirements-sim.txt
python -m vision.download_models     # tải trọng số YOLO từ GitHub Release vào models/
uvicorn backend.app.main:app --reload            # API :8000
cd frontend && npm ci && npm run dev             # UI  :5173
```

Kiểm thử: `pytest` (backend + vision + service), `cd frontend && npm test`. Deploy lên VPS:
[deploy/README.md](deploy/README.md).

## Cấu trúc thư mục

```
backend/     FastAPI: REST, WebSocket, auth, RunManager, CameraService
frontend/    React + Vite
vision/      YOLO, tracking, ROI, vận tốc, thời gian thoát làn, render demo
la_light/    lõi LA-Light (env, llm) + service mô phỏng (SafetyGuard, controllers)
scenarios/   mạng SUMO và kịch bản sự kiện
contracts/   OpenAPI + schema WebSocket
research/    các CLI nghiên cứu gốc của LA-Light
deploy/      docker-compose.prod.yml, cấu hình nginx, hướng dẫn deploy
docs/        tài liệu đồ án: SRS, kiến trúc, báo cáo, kiểm thử, sơ đồ UML
data/calibration/   hiệu chuẩn camera
```
