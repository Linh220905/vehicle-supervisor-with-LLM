# models/

YOLO weights are not stored in git. Download them from the GitHub Release
[models-v1](https://github.com/Linh220905/vehicle-supervisor-with-LLM-/releases/tag/models-v1):

```bash
python -m vision.download_models          # yolo12m_street_v6.pt (default detector)
python -m vision.download_models --all    # + yolo12m_street_v5.pt, traffic_best.pt
```

Each file is checked against its SHA-256 (`vision/download_models.py`). The detector picks the first file found
in the order v6 → v5 → traffic_best, or the one set by `VISION_MODEL_PATH`.
