"""Render the web demo videos: YOLO boxes + track id + class + km/h, lane ROI, density, emergency alert.

    python -m vision.render_demo data/calibration/ai_demo.json

Per video (config entry: name, title, roi pixel polygon, background image):
- detections + ByteTrack ids from <cache>/<name>_dets.pkl, or the detector is run and the cache written;
- a track is an emergency vehicle when it has >= 5 boxes "emergency" with confidence >= 0.7
  (the per-box threshold of models/yolo12m_street_v6.pt, see vision/custom_detector.py on the A2 branch);
- overlapping boxes of one vehicle (IoU > 0.6) are drawn once;
- speed: automatic calibration (vision/autocalib.py, method M3: road VP from tracks, vertical VP,
  motorcycle width 0.74 m), SpeedEstimator on the vehicles inside the ROI;
- count and occupancy inside the ROI: vision/counter.py.
Writes data/videos/precomputed/<name>_yolo.mp4 (H.264) and <name>_yolo.json (calibration + per-second stats).
"""

from __future__ import annotations

import argparse
import json
import pickle
import statistics
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from vision.autocalib import Camera, scale_from_widths, track_vanishing_point, vertical_vanishing_point
from vision.counter import LaneCounter
from vision.speed import GroundPlane, SpeedEstimator
from vision.types import Detection, RoiConfig

REPO_ROOT = Path(__file__).resolve().parents[1]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MOTO_WIDTH_M = 0.74
EMERGENCY_CONF, EMERGENCY_MIN_BOXES = 0.7, 5
NAMES = {"car": "Ô tô", "motorcycle": "Xe máy", "bus": "Xe buýt", "truck": "Xe tải", "emergency": "XE ƯU TIÊN"}
COLORS = {
    "car": (0, 160, 255),
    "motorcycle": (0, 210, 90),
    "bus": (255, 165, 0),
    "truck": (220, 0, 220),
    "emergency": (255, 30, 30),
}


def detect_video(video: Path, model: str, imgsz: int) -> dict:
    from vision.custom_detector import CustomDetector

    det = CustomDetector(model, confidence=0.25, imgsz=imgsz, track=True)
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frames, i = [], 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if i % 2 == 0:
            frames.append(
                (i / fps, [(d.x1, d.y1, d.x2, d.y2, d.label, d.confidence, d.track_id) for d in det.detect(frame)])
            )
        i += 1
    return {"fps": fps, "frames": frames}


def track_labels(frames) -> tuple[dict[int, str], set[int]]:
    votes: dict[int, Counter] = defaultdict(Counter)
    strong: Counter = Counter()
    for _, dets in frames:
        for *_, lab, c, tid in dets:
            votes[tid][lab] += c
            if lab == "emergency" and c >= EMERGENCY_CONF:
                strong[tid] += 1
    emergency = {t for t, n in strong.items() if n >= EMERGENCY_MIN_BOXES}
    labels = {}
    for tid, v in votes.items():
        if tid in emergency:
            labels[tid] = "emergency"
        else:
            rest = Counter({k: s for k, s in v.items() if k != "emergency"})
            labels[tid] = rest.most_common(1)[0][0] if rest else "truck"  # weak emergency only: a van/truck
    return labels, emergency


def iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def dedupe(dets, emergency: set[int]):
    """One box per vehicle: emergency tracks first, then by confidence."""
    order = sorted(dets, key=lambda d: (d[6] not in emergency, -d[5]))
    kept = []
    for d in order:
        if all(iou(d, k) <= 0.6 for k in kept):
            kept.append(d)
    return kept


def calibrate(
    frames, roi_poly: np.ndarray, background: np.ndarray, size, vp_override: list | None = None
) -> tuple[GroundPlane, dict]:
    tracks: dict[int, list] = defaultdict(list)
    moto = []
    for _, dets in frames:
        for x1, y1, x2, y2, lab, c, tid in dets:
            if tid is None:
                continue
            tracks[tid].append(((x1 + x2) / 2, y2))
            inside = cv2.pointPolygonTest(roi_poly, ((x1 + x2) / 2, y2), False) >= 0
            if lab == "motorcycle" and c >= 0.5 and inside:
                moto.append((x1, y1, x2, y2))
    roi_tracks = {t: [p for p in pts if cv2.pointPolygonTest(roi_poly, p, False) >= 0] for t, pts in tracks.items()}
    # approach lanes only: turning vehicles leave the ROI. vp_override: scenes whose tracks give no
    # consistent road direction (AI-generated video with inconsistent perspective)
    vp = tuple(vp_override) if vp_override else track_vanishing_point(roi_tracks)
    v3 = vertical_vanishing_point(background, vp)
    cam = Camera.from_vps(vp, size, vp_vertical=v3)
    cam = cam.with_scale(scale_from_widths(cam, moto, MOTO_WIDTH_M))
    config = cam.ground_plane_config({t: p for t, p in roi_tracks.items() if p})
    info = {
        "method": "M3 (road VP from tracks + vertical VP + motorcycle width 0.74 m)",
        "vp_road": [round(v, 1) for v in vp],
        "vp_road_from": "config (manual)" if vp_override else "vehicle tracks",
        "vp_vertical": [round(v, 1) for v in v3] if v3 is not None else None,
        "focal_px": round(cam.focal, 1),
        "focal_from": cam.f_source,
        "camera_height_m": round(cam.scale, 2),
        "motorcycle_boxes": len(moto),
        "speed_calibration": config,
    }
    return GroundPlane.from_config(config), info


class Painter:
    def __init__(self, width: int) -> None:
        k = width / 1280
        self.small = ImageFont.truetype(FONT_BOLD, max(11, int(14 * k)))
        self.panel = ImageFont.truetype(FONT, max(12, int(17 * k)))
        self.title = ImageFont.truetype(FONT_BOLD, max(13, int(19 * k)))
        self.banner = ImageFont.truetype(FONT_BOLD, max(16, int(26 * k)))

    def label(self, draw: ImageDraw.ImageDraw, x: float, y: float, text: str, color) -> None:
        left, t, r, b = draw.textbbox((0, 0), text, font=self.small)
        x, y = int(x), int(max(0, y - (b - t) - 6))
        draw.rectangle([x, y, x + (r - left) + 6, y + (b - t) + 6], fill=color)
        draw.text((x + 3, y + 2 - t), text, font=self.small, fill=(255, 255, 255))


def render_one(entry: dict, cache: Path, out_dir: Path, model: str, imgsz: int) -> dict:
    name = entry["name"]
    video = REPO_ROOT / "data/videos/ai_demo" / f"{name}.mp4"
    pkl = cache / f"{name}_dets.pkl"
    if pkl.exists():
        data = pickle.load(open(pkl, "rb"))
    else:
        data = detect_video(video, model, imgsz)
        pickle.dump(data, open(pkl, "wb"))
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    roi_px = np.array(entry["roi"], np.float32)
    background = cv2.imread(str(cache / entry["background"]))
    plane, calib = calibrate(data["frames"], roi_px, background, (w, h), entry.get("vp_road"))
    labels, emergency = track_labels(data["frames"])
    counter = LaneCounter([RoiConfig("roi", [(x / w, y / h) for x, y in entry["roi"]])])
    speed = SpeedEstimator(plane, window_s=1e9)
    by_index = {round(t * fps): dets for t, dets in data["frames"]}
    painter = Painter(w)

    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = out_dir / f".{name}.tmp.avi"  # next to the output, not in /tmp (the system disk can be full)
    writer = cv2.VideoWriter(str(tmp), cv2.VideoWriter_fourcc(*"MJPG"), fps, (w, h))
    dets, stats, index = [], [], 0
    emergency_seen: set[int] = set()
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = index / fps
        if index in by_index:
            dets = dedupe([d for d in by_index[index] if d[6] is not None], emergency)
            inside = [d for d in dets if cv2.pointPolygonTest(roi_px, ((d[0] + d[2]) / 2, d[3]), False) >= 0]
            speed.update([(d[6], "roi", ((d[0] + d[2]) / 2, d[3])) for d in inside], t, w, h)
            obs = counter.count(
                [Detection(d[0], d[1], d[2], d[3], frame_label(d, labels, emergency), d[5], d[6]) for d in dets],
                w,
                h,
                name,
                fps,
                "ok",
            )["movements"].get("roi", {"vehicle_count": 0, "occupancy_est": 0.0, "classes": {}})
            speeds = speed.track_speeds()
            in_ids = {d[6] for d in inside}
            live = [speeds[i] for i in in_ids if i in speeds]
            emergency_now = [d for d in inside if d[6] in emergency]
            emergency_seen |= {d[6] for d in emergency_now}
            stats.append(
                {
                    "t": round(t, 2),
                    "vehicle_count": obs["vehicle_count"],
                    "occupancy_est": obs["occupancy_est"],
                    "classes": obs.get("classes", {}),
                    "avg_speed_kmh": round(statistics.median(live), 1) if live else None,
                    "emergency_in_roi": len(emergency_now),
                }
            )
        frame = draw_frame(
            frame, entry, roi_px, dets, labels, emergency, speed.track_speeds(), stats[-1] if stats else None, painter
        )
        writer.write(frame)
        index += 1
    writer.release()
    mp4 = out_dir / f"{name}_yolo.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-c:v", "libx264", "-crf", "24", "-preset", "veryfast",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4)],
        check=True,
    )  # fmt: skip
    tmp.unlink(missing_ok=True)
    per_track = speed.track_speeds()
    summary = {
        "video": str(video.relative_to(REPO_ROOT)),
        "output": str(mp4.relative_to(REPO_ROOT)),
        "model": "models/yolo12m_street_v6.pt",
        "roi_px": entry["roi"],
        "calibration": calib,
        "emergency_tracks": sorted(emergency),
        "emergency_in_roi": sorted(emergency_seen),
        "vehicles_with_speed": len(per_track),
        "median_speed_kmh": round(statistics.median(per_track.values()), 1) if per_track else None,
        "samples": stats[:: max(1, round(fps / 2))],  # one per second (detections every 2nd frame)
    }
    (out_dir / f"{name}_yolo.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    return summary


def frame_label(det, labels: dict[int, str], emergency: set[int]) -> str:
    """Emergency is decided per track (stable); otherwise the class of this frame's box, which stays right
    when the tracker hands an id over to another vehicle. A weak emergency box falls back to the track vote."""
    *_, lab, _, tid = det
    if tid in emergency:
        return "emergency"
    return labels[tid] if lab == "emergency" else lab


def draw_frame(frame, entry, roi_px, dets, labels, emergency, speeds, stat, painter: Painter) -> np.ndarray:
    overlay = frame.copy()
    cv2.fillPoly(overlay, [roi_px.astype(np.int32)], (0, 220, 255))
    frame = cv2.addWeighted(overlay, 0.18, frame, 0.82, 0)
    cv2.polylines(frame, [roi_px.astype(np.int32)], True, (0, 220, 255), 2, cv2.LINE_AA)
    inside = [cv2.pointPolygonTest(roi_px, ((d[0] + d[2]) / 2, d[3]), False) >= 0 for d in dets]
    for d, ins in zip(dets, inside, strict=True):
        x1, y1, x2, y2, *_, tid = d
        rgb = COLORS[frame_label(d, labels, emergency)]
        thickness = 4 if tid in emergency else (2 if ins else 1)
        cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), rgb[::-1], thickness)
    img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img)
    for d, ins in zip(dets, inside, strict=True):
        x1, y1, *_, tid = d
        if not ins and tid not in emergency:  # outside the lane ROI: box only, keeps the picture readable
            continue
        lab = frame_label(d, labels, emergency)
        kmh = speeds.get(tid)
        text = f"#{tid} {NAMES[lab]}" + (f" {kmh:.0f} km/h" if kmh is not None else "")
        painter.label(draw, x1, y1, text, COLORS[lab])
    rows = [entry["title"]]
    if stat:
        rows.append(f"Trong ROI: {stat['vehicle_count']} xe   Mật độ: {stat['occupancy_est']:.0f}%")
        rows.append(
            "Vận tốc TB: " + (f"{stat['avg_speed_kmh']:.0f} km/h" if stat["avg_speed_kmh"] is not None else "–")
        )
        cls = stat["classes"]
        rows.append("  ".join(f"{NAMES.get(k, k)}: {v}" for k, v in sorted(cls.items(), key=lambda x: -x[1])) or " ")
    y0 = 8
    width = max(draw.textbbox((0, 0), r, font=painter.panel)[2] for r in rows) + 20
    height = 10 + 26 * len(rows)
    if stat and stat["emergency_in_roi"]:
        y0 = 52
        draw.rectangle([0, 0, img.width, 44], fill=(200, 0, 0))
        draw.text(
            (14, 8), "⚠ PHÁT HIỆN XE ƯU TIÊN TRONG LÀN – ƯU TIÊN PHA XANH", font=painter.banner, fill=(255, 255, 255)
        )
    draw.rectangle([8, y0, 8 + width, y0 + height], fill=(0, 0, 0))
    for i, r in enumerate(rows):
        draw.text((18, y0 + 6 + 26 * i), r, font=painter.title if i == 0 else painter.panel, fill=(255, 255, 255))
    return cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", type=Path)
    ap.add_argument("--cache", type=Path, default=REPO_ROOT / "data/videos/ai_demo/cache")
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "data/videos/precomputed")
    ap.add_argument("--model", default="models/yolo12m_street_v6.pt")
    ap.add_argument("--imgsz", type=int, default=960)
    ap.add_argument("--only", nargs="*", help="names to render (default: all)")
    a = ap.parse_args()
    for entry in json.loads(a.config.read_text(encoding="utf-8"))["videos"]:
        if a.only and entry["name"] not in a.only:
            continue
        s = render_one(entry, a.cache, a.out, a.model, a.imgsz)
        c = s["calibration"]
        print(
            f"{entry['name']}: f={c['focal_px']} ({c['focal_from']}), cam height {c['camera_height_m']} m, "
            f"{s['vehicles_with_speed']} xe co van toc, trung vi {s['median_speed_kmh']} km/h, "
            f"xe uu tien {s['emergency_in_roi']}"
        )


if __name__ == "__main__":
    main()
