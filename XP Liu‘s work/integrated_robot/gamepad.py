"""Gamepad input and differential steering for the v0.4 leader."""

import argparse
import math
from dataclasses import dataclass


DEFAULT_FULL_THROTTLE_DIFF = 50


def steering_difference(value):
    difference = float(value)
    if not 0 <= difference <= 200:
        raise argparse.ArgumentTypeError("Wheel difference must be between 0 and 200 percentage points.")
    return difference


@dataclass(frozen=True)
class DriveInput:
    throttle: float
    steering: float
    neutral: bool
    x: int  # Half the requested left-minus-right wheel difference.
    y: int  # Mean of the requested wheel commands.

    @property
    def active(self):
        return bool(self.x or self.y)


def drive_input(lt, rt, left_x, full_throttle_diff=DEFAULT_FULL_THROTTLE_DIFF):
    """Triggers use 0..1 travel, stick uses -1..1, positive X turns right."""
    if not all(math.isfinite(value) for value in (lt, rt, left_x)):
        raise ValueError("Invalid controller axis reading")

    def trigger(travel):
        return max(0.0, (min(1.0, travel) - 0.03) / 0.97)

    lt, rt = trigger(lt), trigger(rt)
    throttle = 100 * (rt - lt)
    steering = 0.0 if abs(left_x) < 0.05 else 100 * max(-1.0, min(1.0, left_x))

    # The 1102v2 allows a 200-point wheel difference at rest and 50 at full
    # throttle. Shift the mean equally on both wheels to preserve that turn.
    allowance = 200 + (full_throttle_diff - 200) * abs(throttle) / 100
    x = round(steering / 100 * allowance / 2)
    mean_limit = 100 - abs(x)
    y = max(-mean_limit, min(mean_limit, round(throttle)))
    return DriveInput(throttle, steering, lt == rt == steering == 0, x, y)


class Gamepad:
    def __init__(self, pygame, joystick, pad, full_throttle_diff=DEFAULT_FULL_THROTTLE_DIFF):
        self.pygame = pygame
        self.joystick = joystick
        self.pad = pad
        self.instance_id = joystick.get_instance_id()
        self.name = joystick.get_name()
        self.full_throttle_diff = full_throttle_diff

    def inputs(self):
        if self.pad is not None:
            pg = self.pygame
            lt = self.pad.get_axis(pg.CONTROLLER_AXIS_TRIGGERLEFT) / 32767
            rt = self.pad.get_axis(pg.CONTROLLER_AXIS_TRIGGERRIGHT) / 32767
            left_x = self.pad.get_axis(pg.CONTROLLER_AXIS_LEFTX) / 32767
        else:
            # Raw joystick axes on the 1102v2 pad run from -1 to +1.
            lt = (self.joystick.get_axis(4) + 1) / 2
            rt = (self.joystick.get_axis(5) + 1) / 2
            left_x = self.joystick.get_axis(0)
        return drive_input(lt, rt, left_x, self.full_throttle_diff)

    def attached(self):
        # Raw-device unplug is signaled by JOYDEVICEREMOVED in the event loop.
        return self.pad.attached() if self.pad is not None else self.joystick.get_init()


def open_gamepad(pygame, index=None, raw_axes=False, full_throttle_diff=DEFAULT_FULL_THROTTLE_DIFF):
    pygame.joystick.init()
    count = pygame.joystick.get_count()
    if not count:
        raise ValueError("Connect a controller and run again.")
    if index is not None and not 0 <= index < count:
        raise ValueError(f"Found {count} controller(s). Check --controller {index}.")
    candidates = range(count) if index is None else [index]
    if not raw_axes:
        try:
            from pygame._sdl2 import controller
        except ImportError:
            pass  # Pygame builds without the SDL controller wrapper can use raw axes.
        else:
            controller.init()
            for i in candidates:
                if controller.is_controller(i):
                    pad = controller.Controller(i)
                    return Gamepad(pygame, pad.as_joystick(), pad, full_throttle_diff)
    for i in candidates:
        joystick = pygame.joystick.Joystick(i)
        if joystick.get_numaxes() >= 6:
            return Gamepad(pygame, joystick, None, full_throttle_diff)
    raise ValueError("Use an SDL-mapped gamepad or a raw joystick with LT/RT on axes 4/5.")
