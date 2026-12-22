"""StallDetector: standing still, stalled vehicles (suspected incidents) and queues."""

from __future__ import annotations

import pytest

from vision.motion import StallDetector
from vision.types import Detection

W, H = 1000, 1000


class Clock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def box(x: float, y: float, tid: int, h: float = 40.0, label: str = "car") -> Detection:
    return Detection(x - 20, y - h, x + 20, y, label=label, confidence=0.9, track_id=tid)


def run(detector: StallDetector, clock: Clock, frames: list[list[Detection]], movement: str = "E0--s", fps=5.0):
    for dets in frames:
        detector.update(dets, [movement] * len(dets), W, H)
        clock.t += 1.0 / fps


def test_moving_and_stopped_tracks():
    clock = Clock()
    sd = StallDetector(clock=clock)
    frames = [[box(100, 200 + 20 * i, 1), box(500, 600 + (i % 2), 2)] for i in range(15)]  # 2: jitters 1 px
    run(sd, clock, frames)
    assert not sd.is_stopped(1) and sd.is_stopped(2)
    assert not sd.is_stopped(None) and not sd.is_stopped(99)


def test_young_track_is_not_judged():
    clock = Clock()
    sd = StallDetector(clock=clock)
    run(sd, clock, [[box(500, 600, 1)]] * 3)  # 0.4 s < half the 2 s window
    assert not sd.is_stopped(1)


def test_stall_needs_time_and_flowing_traffic():
    clock = Clock()
    sd = StallDetector(stall_after_s=10.0, clock=clock)
    frames = []
    for i in range(80):  # 16 s at 5 fps: car 1 stands still, cars 2 and 3 keep driving past
        frames.append(
            [box(500, 600, 1), box(300, (100 + 30 * i) % 900 + 50, 2), box(700, (400 + 30 * i) % 900 + 50, 3)]
        )
    run(sd, clock, frames)
    (incident,) = sd.incidents()
    assert incident["track_id"] == 1 and incident["movement_id"] == "E0--s"
    assert incident["stopped_s"] >= 10.0 and incident["others_moving"] >= 0.5
    assert all(0.0 <= v <= 1.0 for v in incident["box"])


def test_red_light_queue_is_not_an_incident():
    clock = Clock()
    sd = StallDetector(stall_after_s=10.0, clock=clock)
    run(sd, clock, [[box(500, 300 + 60 * k, k) for k in range(1, 6)] for _ in range(80)])  # everybody waits
    assert sd.incidents() == []
    q = sd.queues()["E0--s"]
    assert q["stopped_count"] == 5 and q["queue_count"] == 5 and q["queue_length_m"] is None  # no calib


def test_queue_length_in_metres_with_calibration():
    clock = Clock()
    # distance ~ f / (y - vp_y): y 0.7 -> 4 m, 0.6 -> 5 m, 0.5 -> 6.7 m; 0.3 -> 20 m is > 12 m behind the queue
    sd = StallDetector(calib={"vp_y": 0.2, "f": 2.0}, clock=clock)
    run(sd, clock, [[box(500, 500, 1), box(500, 600, 2), box(500, 700, 3), box(500, 300, 4)] for _ in range(15)])
    q = sd.queues()["E0--s"]
    assert q["stopped_count"] == 4 and q["queue_count"] == 3
    assert q["queue_length_m"] == pytest.approx(2.0 / 0.3 - 2.0 / 0.5 + 5.0, abs=0.1)  # 6.7 m - 4 m + one car length


def test_lost_stopped_vehicle_keeps_its_stop_time():
    clock = Clock()
    sd = StallDetector(stall_after_s=5.0, forget_after_s=1.0, clock=clock)
    moving = lambda i: box(300, (100 + 30 * i) % 900 + 50, 2)  # noqa: E731
    run(sd, clock, [[box(500, 600, 1), moving(i)] for i in range(20)])  # stopped ~ 3 s
    run(sd, clock, [[moving(i)] for i in range(20, 30)])  # id 1 lost for 2 s (forgotten after 1 s)
    run(sd, clock, [[box(501, 600, 7), moving(i)] for i in range(30, 45)])  # found again as id 7
    assert [i["track_id"] for i in sd.incidents()] == [7]


def test_calib_must_have_both_keys():
    with pytest.raises(ValueError, match="calib"):
        StallDetector(calib={"vp_y": 0.3})
