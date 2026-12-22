"""Unit tests for average speed and lane clearance rate in LineCounter."""

from vision.line_counter import LineCounter
from vision.types import Detection, RoiConfig


def test_line_counter_computes_avg_speed_and_clearance_rate():
    now = 100.0

    def clock() -> float:
        return now

    rois = [RoiConfig("E0--s", [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])]
    lc = LineCounter(
        {"E0--s": [(0.0, 0.5), (1.0, 0.5)]},
        rois,
        anchor="bottom_center",
        meters_per_pixel=0.1,  # 10 px = 1 m
        clock=clock,
    )
    # Move track 1 down by 50 px every 0.5 s => 100 px/s => 10 m/s => 36.0 km/h
    lc.update([Detection(45, 20, 55, 40, label="car", confidence=0.9, track_id=1)], 100, 100)
    now += 0.5
    lc.update([Detection(45, 70, 55, 90, label="car", confidence=0.9, track_id=1)], 100, 100)
    now += 1.5
    summary = lc.summary()["E0--s"]
    assert summary["line_count"] == 1
    assert summary["clearance_rate_per_min"] == summary["flow_per_min"] > 0
    assert summary["avg_speed_px_s"] == 100.0
    assert summary["avg_speed_kmh"] == 36.0
