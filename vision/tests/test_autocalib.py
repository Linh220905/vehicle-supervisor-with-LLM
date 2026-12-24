"""Automatic speed calibration (vision/autocalib.py) on a synthetic pinhole camera with a known answer."""

import math

import numpy as np
import pytest

from vision.autocalib import (
    Camera,
    fit_line,
    focal_from_vps,
    scale_from_widths,
    track_vanishing_point,
    vanishing_point,
)
from vision.speed import GroundPlane, SpeedEstimator

W, H = 1280, 720


def synthetic_camera(f=1000.0, height=7.0, tilt_deg=20.0, yaw_deg=8.0):
    """World: X right, Y along the road (away from the camera), Z up. Camera at (0, 0, height)."""
    t, y = math.radians(tilt_deg), math.radians(yaw_deg)
    fwd = np.array([math.sin(y) * math.cos(t), math.cos(y) * math.cos(t), -math.sin(t)])  # optical axis
    right = np.array([math.cos(y), -math.sin(y), 0.0])
    down = np.cross(fwd, right)
    R = np.stack([right, down, fwd])  # world -> camera rows
    K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1.0]])
    C = np.array([0, 0, height])

    def project(P):
        c = R @ (np.asarray(P, float) - C)
        p = K @ c
        return p[0] / p[2], p[1] / p[2]

    return project, K, R


def test_fit_line_and_vanishing_point_of_converging_lines():
    lines = [fit_line([(0, 100 + 10 * k), (100, 90 + 10 * k)]) for k in range(1)]
    lines += [fit_line([(640 + dx, 360), (640 + 2 * dx, 720)]) for dx in (-100, -50, 50, 100)]
    # all of the last 4 pass through (640, 0)
    x, y = vanishing_point(lines[1:])
    assert (x, y) == pytest.approx((640, 0), abs=1e-6)


def test_road_vanishing_point_from_tracks():
    project, K, R = synthetic_camera()
    tracks = {i: [project((x, yy, 0)) for yy in np.linspace(8, 40, 12)] for i, x in enumerate((-5, -2, 1, 4, 7))}
    vp = track_vanishing_point(tracks)
    road_dir = K @ (R @ np.array([0, 1.0, 0]))
    assert vp == pytest.approx((road_dir[0] / road_dir[2], road_dir[1] / road_dir[2]), abs=1.0)


def test_focal_from_road_and_vertical_vanishing_points():
    project, K, R = synthetic_camera(f=900.0)
    v1 = K @ (R @ np.array([0, 1.0, 0]))
    v3 = K @ (R @ np.array([0, 0, 1.0]))
    f = focal_from_vps((v1[0] / v1[2], v1[1] / v1[2]), (v3[0] / v3[2], v3[1] / v3[2]), (W / 2, H / 2))
    assert f == pytest.approx(900.0, rel=1e-6)


@pytest.mark.parametrize("use_vertical", [False, True])
def test_camera_model_measures_true_speed(use_vertical):
    # Arrange: yaw 0 so the roll-free assumption holds exactly when no vertical VP is given
    project, K, R = synthetic_camera(f=1000.0, yaw_deg=0.0)
    tracks = {i: [project((x, yy, 0)) for yy in np.linspace(8, 40, 12)] for i, x in enumerate((-5, -2, 1, 4))}
    vp = track_vanishing_point(tracks)
    v3 = K @ (R @ np.array([0, 0, 1.0]))
    cam = Camera.from_vps(
        vp,
        (W, H),
        f=None if use_vertical else 1000.0,
        vp_vertical=(v3[0] / v3[2], v3[1] / v3[2]) if use_vertical else None,
    )
    # cars 1.8 m wide at several distances: bottom edge from x-0.9 to x+0.9
    boxes = []
    for yy in (10, 15, 20, 30):
        (xa, ya), (xb, _) = project((-0.9, yy, 0)), project((0.9, yy, 0))
        boxes.append((xa, ya - 40, xb, ya))
    cam = cam.with_scale(scale_from_widths(cam, boxes, 1.8))
    plane = GroundPlane.from_config(cam.ground_plane_config(tracks))
    est = SpeedEstimator(plane)

    # Act: a vehicle driving 10 m/s (36 km/h) towards the camera at x = 1 m
    for k in range(25):
        x, y = project((1.0, 40 - 1.0 * k, 0))
        est.update([(1, "E0--s", (x, y))], 0.1 * k, W, H)

    # Assert
    assert est.track_speeds()[1] == pytest.approx(36.0, rel=0.02)


def test_implausible_vertical_vp_falls_back_to_default_fov():
    # vertical VP so close to the road VP that f would be ~100 px (field of view > 160 degrees)
    cam = Camera.from_vps((640, 300), (W, H), vp_vertical=(640, 380), default_hfov_deg=60)
    assert cam.f_source.startswith("default")
    assert cam.focal == pytest.approx((W / 2) / math.tan(math.radians(30)))
