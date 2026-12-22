"""Deterministic SafetyGuard (interlock) for traffic signal decisions.

Every phase choice — whether from the LLM, Max-Pressure, FixTime, or a manual
override — passes through `SafetyGuard.enforce()` before being applied to SUMO:
- rejects out-of-range phase indices,
- enforces minimum green time (blocks rapid thrashing) and maximum green time
  (prevents starving perpendicular movements),
- checks a conservative movement conflict matrix across phase definitions,
- activates deterministic round-robin failsafe when all observation inputs fail.
"""

from __future__ import annotations

from dataclasses import dataclass, field


class SafetyViolation(ValueError):
    """Raised when a signal plan violates a hard conflict-matrix invariant."""


@dataclass(frozen=True)
class SafetyConstraints:
    min_green_s: float = 5.0
    max_green_s: float = 90.0
    yellow_s: float = 3.0
    all_red_s: float = 2.0
    failsafe_offline_s: float = 30.0

    def sanitized(self) -> SafetyConstraints:
        return SafetyConstraints(
            min_green_s=max(0.0, float(self.min_green_s)),
            max_green_s=max(10.0, float(self.max_green_s)),
            yellow_s=max(3.0, float(self.yellow_s)),
            all_red_s=max(2.0, float(self.all_red_s)),
            failsafe_offline_s=max(5.0, float(self.failsafe_offline_s)),
        )


@dataclass(frozen=True)
class SafetyDecision:
    phase_id: int
    modified: bool
    reason: str
    transition_yellow_s: float = 0.0
    transition_all_red_s: float = 0.0
    failsafe: bool = False
    warnings: list[str] = field(default_factory=list)


def _edge(movement_id: str) -> str:
    return movement_id.split("--", 1)[0]


def _turn(movement_id: str) -> str:
    return movement_id.split("--", 1)[1] if "--" in movement_id else "s"


def _axis_of(edge: str) -> str:
    """Group opposite approaches of standard 3way/4way networks into EW vs NS axes."""
    if edge in ("E0", "-E1"):
        return "EW"
    if edge in ("E2", "-E3"):
        return "NS"
    return edge


def movements_conflict(a: str, b: str) -> bool:
    """Return True when two protected movements conflict inside the junction box."""
    if a == b:
        return False
    ea, eb = _edge(a), _edge(b)
    ta, tb = _turn(a), _turn(b)
    if ea == eb:
        return False
    # Right-turns are non-conflicting in the default intersection layouts.
    if ta == "r" or tb == "r":
        return False
    if _axis_of(ea) != _axis_of(eb):
        return True
    # Opposite approaches on the same axis: left-turn conflicts with opposing through.
    return (ta == "l" and tb == "s") or (ta == "s" and tb == "l")


def find_phase_conflicts(phase_movements: dict[str, list[str]]) -> list[tuple[str, str, str]]:
    """Return all (phase_id, movement_a, movement_b) conflicts inside the phase plan."""
    conflicts: list[tuple[str, str, str]] = []
    for phase_id, movements in phase_movements.items():
        for i, ma in enumerate(movements):
            for mb in movements[i + 1 :]:
                if movements_conflict(ma, mb):
                    conflicts.append((str(phase_id), ma, mb))
    return conflicts


class SafetyGuard:
    """Stateful interlock tracking green duration and observation-loss failsafe."""

    def __init__(self, phase_num: int, constraints: SafetyConstraints | None = None) -> None:
        if phase_num < 1:
            raise ValueError("phase_num must be >= 1")
        self.phase_num = int(phase_num)
        self.constraints = (constraints or SafetyConstraints()).sanitized()
        self._green_started_at: float | None = None
        self._current_phase: int = 0
        self._offline_since: float | None = None

    def validate_plan(self, phase_movements: dict[str, list[str]]) -> None:
        conflicts = find_phase_conflicts(phase_movements)
        if conflicts:
            phase_id, ma, mb = conflicts[0]
            raise SafetyViolation(f"Phase {phase_id} serves conflicting movements {ma} and {mb}")

    def _update_offline_timer(self, sim_time: float, all_inputs_lost: bool) -> float:
        if not all_inputs_lost:
            self._offline_since = None
            return 0.0
        if self._offline_since is None:
            self._offline_since = sim_time
        return max(0.0, sim_time - self._offline_since)

    def enforce(
        self,
        requested_phase_id: int,
        current_phase_id: int,
        sim_time: float,
        *,
        all_inputs_lost: bool = False,
        is_override: bool = False,
    ) -> SafetyDecision:
        warnings: list[str] = []
        first_decision = self._green_started_at is None
        if first_decision or current_phase_id != self._current_phase:
            self._current_phase = current_phase_id % self.phase_num
            self._green_started_at = sim_time
        elapsed = max(0.0, sim_time - self._green_started_at)

        phase_id = requested_phase_id % self.phase_num
        if phase_id != requested_phase_id:
            warnings.append(f"Clamped out-of-range phase {requested_phase_id} -> {phase_id}")

        offline_s = self._update_offline_timer(sim_time, all_inputs_lost)
        c = self.constraints
        failsafe = offline_s >= c.failsafe_offline_s
        modified = phase_id != requested_phase_id
        reason = "ok"

        if failsafe and not is_override:
            if elapsed >= max(c.min_green_s, 15.0):
                phase_id = (self._current_phase + 1) % self.phase_num
                reason = "failsafe_fixed_cycle"
            else:
                phase_id = self._current_phase
                reason = "failsafe_hold"
            modified = phase_id != requested_phase_id
            warnings.append(f"Failsafe active (inputs offline for {offline_s:.0f}s)")
        elif not first_decision and phase_id != self._current_phase and elapsed < c.min_green_s:
            phase_id = self._current_phase
            modified = True
            reason = "min_green_hold"
            warnings.append(f"Held phase {phase_id} (min_green {c.min_green_s:.0f}s, elapsed {elapsed:.1f}s)")
        elif phase_id == self._current_phase and elapsed >= c.max_green_s and self.phase_num > 1:
            phase_id = (self._current_phase + 1) % self.phase_num
            modified = True
            reason = "max_green_forced_switch"
            warnings.append(f"Rotated phase {self._current_phase} -> {phase_id} (max_green {c.max_green_s:.0f}s)")

        switching = phase_id != self._current_phase
        if switching:
            self._current_phase = phase_id
            self._green_started_at = sim_time

        return SafetyDecision(
            phase_id=phase_id,
            modified=modified,
            reason=reason,
            transition_yellow_s=c.yellow_s if switching else 0.0,
            transition_all_red_s=c.all_red_s if switching else 0.0,
            failsafe=failsafe,
            warnings=warnings,
        )
