"""Unit tests for the deterministic SafetyGuard interlock."""

import pytest

from la_light.service.mock_session import MOCK_LAYOUTS
from la_light.service.safety import (
    SafetyConstraints,
    SafetyGuard,
    SafetyViolation,
    find_phase_conflicts,
    movements_conflict,
)


def test_real_layouts_have_no_phase_conflicts():
    for name in ("3way", "4way"):
        assert find_phase_conflicts(MOCK_LAYOUTS[name]["phase_movements"]) == []


def test_detects_conflicting_movements_and_plans():
    assert movements_conflict("E0--s", "E2--s") is True
    assert movements_conflict("E0--l", "-E1--s") is True
    assert movements_conflict("E0--s", "-E1--s") is False
    assert movements_conflict("E0--r", "E2--s") is False

    guard = SafetyGuard(phase_num=4)
    with pytest.raises(SafetyViolation):
        guard.validate_plan({"0": ["E0--s", "E2--s"]})


def test_enforces_min_green_and_max_green_and_clearance():
    guard = SafetyGuard(phase_num=4, constraints=SafetyConstraints(min_green_s=10.0, max_green_s=30.0))
    # First decision establishes initial phase 0 at t=0.0
    start = guard.enforce(requested_phase_id=0, current_phase_id=0, sim_time=0.0)
    assert start.phase_id == 0 and start.modified is False

    # Too early to switch away from phase 0
    hold = guard.enforce(requested_phase_id=2, current_phase_id=0, sim_time=4.0)
    assert hold.phase_id == 0 and hold.modified is True and hold.reason == "min_green_hold"
    assert hold.transition_yellow_s == 0.0 and hold.transition_all_red_s == 0.0

    # After min_green passes, switching includes yellow + all-red clearance
    switch = guard.enforce(requested_phase_id=2, current_phase_id=0, sim_time=12.0)
    assert switch.phase_id == 2 and switch.modified is False
    assert switch.transition_yellow_s >= 3.0 and switch.transition_all_red_s >= 2.0

    # Holding past max_green forces rotation to prevent starvation
    rotate = guard.enforce(requested_phase_id=2, current_phase_id=2, sim_time=45.0)
    assert rotate.phase_id == 3 and rotate.modified is True and rotate.reason == "max_green_forced_switch"


def test_failsafe_triggers_after_prolonged_input_loss():
    guard = SafetyGuard(phase_num=4, constraints=SafetyConstraints(min_green_s=5.0, failsafe_offline_s=20.0))
    first = guard.enforce(0, 0, sim_time=0.0, all_inputs_lost=True)
    assert first.failsafe is False

    triggered = guard.enforce(0, 0, sim_time=25.0, all_inputs_lost=True)
    assert triggered.failsafe is True
    assert triggered.phase_id == 1 and triggered.reason == "failsafe_fixed_cycle"

    recovered = guard.enforce(2, 1, sim_time=35.0, all_inputs_lost=False)
    assert recovered.failsafe is False and recovered.phase_id == 2
