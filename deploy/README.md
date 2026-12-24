# Deploy lên VPS

VPS dùng chung với các dịch vụ khác (Ubuntu 24.04, 2 CPU, RAM 3,8 GB). Có 3 nguyên tắc:

1. **Không build trên VPS.** Image được build ở GitHub Actions (đẩy lên ghcr.io), hoặc build ở máy cá nhân
   rồi gửi lên bằng `docker save | docker load`. VPS chỉ kéo image về và chạy.
2. **Chỉ động vào container `smartlight`.** Mọi lệnh đều dùng `docker compose -f deploy/docker-compose.prod.yml ...
   smartlight`. Không dùng `docker system prune` hay `docker builder prune` vì các lệnh đó xoá dữ liệu
   chung của mọi dịch vụ.
3. **Giới hạn 1 CPU / 1 GB RAM.** Image không có PyTorch/YOLO (`INSTALL_MODEL=false`). Web phát các
   video YOLO đã dựng sẵn (`CAMERA_STREAM_MODE=static`).

## Bố cục trên VPS (`azureuser`)

```
~/smartlight/                 git checkout của repo (CD sẽ `git reset --hard origin/main`)
~/smartlight/.env             biến môi trường production; KHÔNG có trong git, CD không động tới
~/smartlight-data/            dữ liệu, nằm NGOÀI checkout
    smartlight.db             SQLite (-> /data/smartlight.db trong container)
    results/<run_id>/         tripinfo.xml của các run
    videos/precomputed/       video YOLO dựng sẵn (*_yolo.mp4/json) mà web phát
    videos/ai_demo/           video nguồn của các camera video AI
    videos/uploads/           video tải lên qua trang Camera
```

Container `smartlight` nghe ở `127.0.0.1:8010`. Nginx ([nginx/smartlight.tanlinh.dev.conf](nginx/smartlight.tanlinh.dev.conf), trên VPS là `/etc/nginx/sites-available/smartlight.tanlinh.dev.conf`)
chuyển tên miền công khai vào đó, có hỗ trợ WebSocket và luồng MJPEG.

## `.env` production

Tạo từ `.env` của máy dev, với các thay đổi:

- **Giữ nguyên `JWT_SECRET` và `FERNET_KEY`.** Nếu đổi, các API key LLM đã mã hoá trong DB sẽ không giải mã
  được nữa, và mọi phiên đăng nhập bị huỷ.
- **Bỏ** `DATABASE_URL`, `RESULTS_DIR`, `SUMO_HOME`. Image tự đặt `/data/...`. Nếu giữ giá trị của máy dev,
  DB sẽ nằm trong container và mất sạch khi deploy lại.
- Đặt `SIM_MODE=real`, `CAMERA_STREAM_MODE=static`, và thêm tên miền vào `CORS_ORIGINS`.

## Deploy lần đầu (đã làm ngày 24/12/2026)

```bash
# máy dev
docker build --build-arg INSTALL_SUMO=true --build-arg INSTALL_MODEL=false -t smartlight:latest .
docker save smartlight:latest | gzip -1 > smartlight-image.tar.gz        # ~514 MB
rsync -a smartlight-image.tar.gz vps:
rsync -a data/videos/precomputed data/videos/ai_demo vps:smartlight-data/videos/
rsync -a results/ vps:smartlight-data/results/
# DB: chép bằng sqlite3 .backup (an toàn cả khi backend đang chạy) rồi rsync vào vps:smartlight-data/

# VPS
git clone https://github.com/Linh220905/vehicle-supervisor-with-LLM-.git ~/smartlight
nice -n 19 ionice -c3 sh -c 'gunzip -c ~/smartlight-image.tar.gz | docker load'
cd ~/smartlight && docker compose -f deploy/docker-compose.prod.yml up -d --no-build smartlight
curl http://127.0.0.1:8010/api/health
```

## CD (`.github/workflows/deploy.yml`)

File compose production: [docker-compose.prod.yml](docker-compose.prod.yml) (tên project cố định `smartlight`).

Chạy sau khi CI pass trên `main`, hoặc bấm tay ("Run workflow"):

1. **build** (máy GitHub): build image rồi đẩy lên `ghcr.io/linh220905/smartlight:{latest,<sha>}`.
2. **deploy** (SSH vào VPS): `git reset --hard origin/main` → `docker compose pull` → `up -d --no-build
   smartlight` → chờ `/api/health`. Sau đó chỉ xoá các image smartlight cũ, giữ lại 3 bản mới nhất.

Cần làm một lần:

- **Bật Actions cho repo fork:** tab *Actions* → "I understand my workflows, go ahead and enable them".
- **Secrets** (*Settings → Secrets and variables → Actions*):
  - `VPS_HOST` = `70.153.8.214`
  - `VPS_USER` = `azureuser`
  - `VPS_SSH_KEY` = nội dung file `~/.ssh/smartlight_deploy` trên máy dev. Đây là key riêng cho deploy;
    public key của nó đã được thêm vào `~/.ssh/authorized_keys` của VPS. Muốn thu hồi thì xoá dòng
    `github-actions-deploy smartlight` trong file đó.
- **Token push** (máy dev): để push được file trong `.github/workflows/`, token GitHub phải có scope `workflow`.

## Tên miền và HTTPS

1. DNS: thêm bản ghi **A `smartlight.tanlinh.dev` → `70.153.8.214`**.
2. Trên VPS: `sudo nginx -t && sudo systemctl reload nginx`. Reload là nhẹ nhàng: các kết nối đang có của
   những site khác không bị ngắt.
3. `sudo certbot --nginx -d smartlight.tanlinh.dev` để lấy chứng chỉ Let's Encrypt và bật HTTPS, giống các
   site khác trên VPS.

## Giới hạn trên VPS

- Không có YOLO nên **run dùng nguồn quan sát "camera" hoặc "fused" sẽ báo lỗi** `CAMERA_START_FAILED`. Trên
  VPS hãy dùng nguồn "detector" (cảm biến SUMO). Run có camera thì chạy ở máy dev.
- Không có SUMO-GUI (VPS không có màn hình), nên phải để `use_gui=false`.
