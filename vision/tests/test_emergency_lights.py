"""Unit tests and controlled evaluation for EmergencyLightDetector.

Two synthetic clip sets (15 fps, 15 frames = 1 second each):
- Normal ambulance (label=False): plain roof, slow lighting drift, static red stripe,
  solid brake/beacon color, single glare spike.
- Active flashing ambulance (label=True): alternating red/blue strobe, red-only strobe,
  blue-only strobe, low-contrast daytime strobe, fast strobe with sensor noise.
"""

from __future__ import annotations

import numpy as np

from vision.emergency_lights import EmergencyLightDetector
from vision.types import Detection


def _make_frame(
    rng: np.random.Generator,
    base_rgb: tuple[int, int, int] = (235, 235, 235),
    noise: int = 6,
    red_bar: bool = False,
    blue_bar: bool = False,
    bar_strength: float = 1.0,
) -> np.ndarray:
    """Create a 100x80 BGR frame containing a mock ambulance bounding box at (10,10,70,90)."""
    frame = np.full((100, 80, 3), base_rgb[::-1], dtype=np.int16)
    if noise:
        frame += rng.integers(-noise, noise + 1, size=frame.shape, dtype=np.int16)
    frame = np.clip(frame, 0, 255).astype(np.uint8)
    # Lightbar sits inside the top 35% of the ambulance box (y: 12..24)
    if red_bar:
        color = (
            int(20 * (1 - bar_strength)),
            int(20 * (1 - bar_strength)),
            int(250 * bar_strength + 180 * (1 - bar_strength)),
        )
        frame[12:24, 18:36] = np.clip(
            frame[12:24, 18:36].astype(np.int16) * (1 - bar_strength) + np.array(color) * bar_strength, 0, 255
        ).astype(np.uint8)
    if blue_bar:
        color = (
            int(250 * bar_strength + 180 * (1 - bar_strength)),
            int(40 * (1 - bar_strength)),
            int(20 * (1 - bar_strength)),
        )
        frame[12:24, 44:62] = np.clip(
            frame[12:24, 44:62].astype(np.int16) * (1 - bar_strength) + np.array(color) * bar_strength, 0, 255
        ).astype(np.uint8)
    return frame


def _run_clip(frames: list[np.ndarray], track_id: int) -> bool:
    det = Detection(10, 10, 70, 90, label="emergency", confidence=0.9, track_id=track_id)
    detector = EmergencyLightDetector(window_size=15, min_frames=6)
    status = None
    for frame in frames:
        out = detector.update(frame, [det])
        status = out[0]
    assert status is not None
    return status.is_flashing


def build_benchmark_clips(seed: int = 42) -> list[tuple[str, bool, list[np.ndarray]]]:
    rng = np.random.default_rng(seed)
    n = 15
    return [
        # ---- Negative set: normal ambulance (lights OFF) ----
        ("normal_plain_white", False, [_make_frame(rng, noise=8) for _ in range(n)]),
        (
            "normal_sunlight_drift",
            False,
            [_make_frame(rng, base_rgb=(210 + i * 2, 210 + i * 2, 210 + i * 2), noise=6) for i in range(n)],
        ),
        (
            "normal_static_red_stripe",
            False,
            [_make_frame(rng, red_bar=True, bar_strength=0.9, noise=6) for _ in range(n)],
        ),
        (
            "normal_static_red_and_blue",
            False,
            [_make_frame(rng, red_bar=True, blue_bar=True, bar_strength=0.85, noise=6) for _ in range(n)],
        ),
        (
            "normal_single_glare_spike",
            False,
            [_make_frame(rng, red_bar=(i == 7), noise=6) for i in range(n)],
        ),
        # ---- Positive set: active emergency ambulance (lights ON) ----
        (
            "active_alternating_red_blue",
            True,
            [_make_frame(rng, red_bar=((i // 3) % 2 == 0), blue_bar=((i // 3) % 2 == 1), noise=6) for i in range(n)],
        ),
        (
            "active_red_only_strobe",
            True,
            [_make_frame(rng, red_bar=((i // 2) % 2 == 0), noise=6) for i in range(n)],
        ),
        (
            "active_blue_only_strobe",
            True,
            [_make_frame(rng, blue_bar=((i // 2) % 2 == 0), noise=6) for i in range(n)],
        ),
        (
            "active_daylight_low_contrast",
            True,
            [
                _make_frame(
                    rng,
                    base_rgb=(245, 245, 245),
                    red_bar=((i // 3) % 2 == 0),
                    blue_bar=((i // 3) % 2 == 1),
                    bar_strength=0.65,
                    noise=10,
                )
                for i in range(n)
            ],
        ),
        (
            "active_fast_strobe_noisy",
            True,
            [_make_frame(rng, red_bar=(i % 2 == 0), blue_bar=(i % 2 == 1), noise=14) for i in range(n)],
        ),
    ]


def test_emergency_light_benchmark_accuracy():
    clips = build_benchmark_clips()
    tp = fp = tn = fn = 0
    for idx, (name, expected, frames) in enumerate(clips):
        pred = _run_clip(frames, track_id=idx + 1)
        assert pred == expected, f"{name}: expected {expected}, got {pred}"
        if expected and pred:
            tp += 1
        elif expected and not pred:
            fn += 1
        elif not expected and pred:
            fp += 1
        else:
            tn += 1
    assert (tp, fp, tn, fn) == (5, 0, 5, 0)


def test_pipeline_reports_emergency_flashing_count():
    from vision.pipeline import CameraPipeline
    from vision.types import CameraConfig, RoiConfig

    class _StubDetector:
        def detect(self, frame):
            return [Detection(10, 10, 70, 90, label="emergency", confidence=0.9, track_id=99)]

    cfg = CameraConfig(
        camera_id="cam_test",
        source_type="mock",
        rois=[RoiConfig("E0--s", [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])],
    )
    pipe = CameraPipeline(cfg, detector=_StubDetector())
    rng = np.random.default_rng(7)
    obs = None
    for i in range(12):
        frame = _make_frame(rng, red_bar=((i // 2) % 2 == 0), blue_bar=((i // 2) % 2 == 1), noise=6)
        obs = pipe.process(frame)
    assert obs is not None
    assert obs["movements"]["E0--s"]["emergency_flashing_count"] == 1
