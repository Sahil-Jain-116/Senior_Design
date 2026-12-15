"""Limit signed wheel requests immediately before sending them to the motor PCB."""
from __future__ import annotations


MAX_PERCENT = 90
BREAKAWAY_PERCENT = 30
SECONDS_PER_100_POINTS = 0.4
RATE = 100.0 / SECONDS_PER_100_POINTS
# A stalled control thread must not send all its missed increments in one packet.
MAX_STEP_SECONDS = 0.10


def _sign(value):
    return (value > 0) - (value < 0)


class _WheelRamp:
    def __init__(self):
        self.applied = self.planned = self.target = 0
        self.pin_sign = self.trend = 0
        self.anchor = self.fraction = self.next_fraction = 0.0

    def plan(self, target, now):
        if 0 < abs(target) < BREAKAWAY_PERCENT:
            target = _sign(target) * BREAKAWAY_PERCENT
        self.target = target
        trend = _sign(target - self.applied)
        if trend != self.trend:
            # A changing wheel can begin braking as soon as the previous
            # acknowledged step permits it. Time at a steady duty earns no credit.
            if self.trend == 0:
                self.anchor = now
            self.trend = trend
            self.fraction = 0.0
        if target and self.applied == 0:
            # Start at breakaway. Time on the ramp above it starts at its acknowledgement.
            self.planned = _sign(target) * BREAKAWAY_PERCENT
            self.next_fraction = 0.0
            return self.planned
        elapsed = min(MAX_STEP_SECONDS, max(0.0, now - self.anchor))
        budget = elapsed * RATE + self.fraction
        steps = min(abs(target - self.applied), int(budget + 1e-9))
        self.planned = self.applied + trend * steps
        if target == 0 and abs(self.planned) <= BREAKAWAY_PERCENT:
            self.planned = 0
        self.next_fraction = max(0.0, budget - steps) if self.planned != target else 0.0
        return self.planned

    def acknowledge(self, now):
        if self.planned != self.applied or self.planned == self.target:
            self.anchor, self.fraction = now, self.next_fraction
        if self.planned == self.target:
            self.trend = 0  # A steady command cannot save up ramp time.
        self.applied = self.planned
        if self.applied:
            self.pin_sign = _sign(self.applied)  # The board retains DIR at zero duty.


class MotorOutput:
    """One outstanding /drive request. Times are PC monotonic seconds.

    Call next immediately before sending. After a successful reply call
    acknowledge. Reset after a lost session, uncertain reply, or immediate stop.
    The first packet of a new session always establishes a zero baseline.
    """
    def __init__(self):
        self.reset()

    def reset(self):
        self._sides = (_WheelRamp(), _WheelRamp())
        self._first = True
        self._pending = False

    @property
    def wheels(self):
        return self._sides[0].applied, self._sides[1].applied

    def next(self, target: tuple[int, int], now: float) -> tuple[int, int]:
        if self._pending:
            raise RuntimeError("Previous wheel request still needs acknowledgement or reset")
        peak = max(abs(target[0]), abs(target[1]))
        if peak > MAX_PERCENT:
            target = tuple(_sign(v) * ((abs(v) * MAX_PERCENT + peak // 2) // peak) for v in target)
        # On this PCB changing either DIR pin disables the common RUN and zeros
        # both outputs. Reach a confirmed joint zero before such a transition.
        if any(self.wheels) and any(v and _sign(v) != side.pin_sign for v, side in zip(target, self._sides)):
            target = (0, 0)
        if self._first:
            target = (0, 0)
        self._pending = True
        return self._sides[0].plan(target[0], now), self._sides[1].plan(target[1], now)

    def acknowledge(self, now: float):
        if not self._pending:
            raise RuntimeError("No wheel request to acknowledge")
        # Use the reply as the latest possible time a changed command reached
        # the board. Identical keepalives leave a pending fractional step intact.
        for side in self._sides:
            side.acknowledge(now)
        self._pending = self._first = False
