"""A run with a camera waits for its first frame before the simulation starts (run_manager.wait_for_camera)."""

from backend.app.services.run_manager import wait_for_camera


class Clock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t

    def sleep(self, s: float) -> None:
        self.t += s


def test_waits_until_the_camera_reports_a_frame():
    # Arrange: offline while the detector loads (3 polls), then frames arrive
    clock = Clock()
    replies = iter([{"status": "offline"}] * 3 + [{"status": "ok"}])

    # Act
    ready = wait_for_camera(lambda: next(replies), timeout_s=30, poll_s=0.5, clock=clock, sleep=clock.sleep)

    # Assert
    assert ready is True
    assert clock.t == 1.5


def test_degraded_counts_as_ready():
    clock = Clock()
    assert wait_for_camera(lambda: {"status": "degraded"}, timeout_s=30, clock=clock, sleep=clock.sleep) is True
    assert clock.t == 0.0


def test_gives_up_after_the_timeout_and_lets_the_run_handle_offline():
    clock = Clock()
    ready = wait_for_camera(lambda: {"status": "offline"}, timeout_s=5, poll_s=0.5, clock=clock, sleep=clock.sleep)
    assert ready is False
    assert 5.0 <= clock.t <= 5.5


def test_a_provider_error_is_not_fatal():
    clock = Clock()

    def broken():
        raise RuntimeError("camera thread died")

    assert wait_for_camera(broken, timeout_s=1, poll_s=0.5, clock=clock, sleep=clock.sleep) is False
