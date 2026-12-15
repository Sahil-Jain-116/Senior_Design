"""Drive the Group55 leader and AprilTag camera follower on a shared LAN."""
import argparse
import http.client
import ipaddress
import json
import math
import os
import re
import time
from urllib.parse import urlencode

os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1")
LINK_ERRORS = (OSError, http.client.HTTPException, ValueError, RuntimeError)


class Robot:
    def __init__(self, name, address):
        self.name = name
        self.host = address
        self.prefix = "" if name == "Leader" else "/manual"
        self.token = None

    def request(self, path, fields=None):
        conn = http.client.HTTPConnection(self.host, timeout=0.30)
        headers = {"Connection": "close"}
        method, body = "GET", None
        if fields is not None:
            method = "POST"
            headers["X-Car-Control"] = "1"
            data = urlencode(fields)
            if self.prefix:
                if data:
                    path += "?" + data
            else:
                headers["Content-Type"] = "application/x-www-form-urlencoded"
                body = data
        try:
            conn.request(method, path, body=body, headers=headers)
            response = conn.getresponse()
            payload = response.read(8193)
            if len(payload) > 8192:
                raise ValueError("unexpectedly large robot response")
            text = payload.decode().strip()
            if response.status != 200:
                raise RuntimeError(f"{self.name} HTTP {response.status}: {text[:120]}")
            return text
        finally:
            conn.close()

    def arm(self):
        status = json.loads(self.request("/status"))
        if not isinstance(status, dict):
            raise ValueError(f"Unexpected status from {self.host}")
        if self.prefix:
            if status.get("manual_api") != 1:
                raise ValueError("Follower needs the included manual-drive camera firmware")
        elif not {"driver_ok", "encoders", "tof", "pwm"} <= status.keys():
            raise ValueError("Leader address did not return the joystick dashboard status")
        token = self.request(self.prefix + "/arm", {})
        if not re.fullmatch("[0-9a-fA-F]{8}", token):
            raise ValueError("Invalid arm acknowledgement")
        self.token = token

    def drive(self, x, y):
        reply = self.request(self.prefix + "/drive", {"token": self.token, "x": x, "y": y})
        if reply != "OK":
            raise ValueError("Drive unconfirmed")

    def stop(self):
        if self.token is None:
            return
        reply = self.request(self.prefix + "/stop", {"token": self.token})
        if reply not in ("Stopped", "OK"):
            raise ValueError("Stop unconfirmed")
        # A camera HTTP handler accepts the stop; its motor task applies it.
        # Read actual wheel commands before handing off to another robot.
        deadline = time.monotonic() + 0.75
        while True:
            s = json.loads(self.request("/status"))
            if self.prefix:
                idle = (s.get("armed") is False and s.get("left") == 0 and
                        s.get("right") == 0 and s.get("state") != "MANUAL")
            else:
                idle = s.get("run") == 0 and s.get("pwm") == [0, 0]
            if idle:
                self.token = None
                return
            if time.monotonic() >= deadline:
                raise RuntimeError("Robot has not confirmed zero motor output")
            time.sleep(0.025)


def stick_axes(raw_x, raw_y):
    x, y = raw_x / 32768, -raw_y / 32768
    radius = math.hypot(x, y)
    if radius <= 0.12:
        return 0, 0
    scale = 100 * min(1, (radius - 0.12) / 0.88) / radius
    return round(x * scale), round(y * scale)


class Selector:
    def __init__(self, robots):
        self.robots = robots
        self.selected = 0
        self.held_before = True
        self.driving = False
        self.next_send = 0.0
        self.stop_pending = False

    @property
    def robot(self):
        return self.robots[self.selected]

    def stop(self):
        self.driving = False
        self.held_before = True
        self.stop_pending = self.robot.token is not None
        self.robot.stop()
        self.stop_pending = False

    def select(self, target):
        self.stop()
        self.selected = target
        print(f"Selected {self.robot.name} ({self.robot.host}). Center stick, release R1, then hold R1.")

    def input(self, r1, x, y):
        pressed = r1 and not self.held_before
        self.held_before = r1
        if self.stop_pending:
            return  # A D-pad selection explicitly retries a failed stop.
        if not r1:
            if self.driving:
                self.stop()
                self.held_before = False
        elif pressed:
            if x or y:
                print("Center the stick and press R1 again.")
                return
            self.robot.arm()
            self.driving = True
            self.next_send = 0
            print(f"Driving {self.robot.name}.")
        elif self.driving and time.monotonic() >= self.next_send:
            self.robot.drive(x, y)
            self.next_send = time.monotonic() + 0.075


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--leader", required=True, type=ipaddress.IPv4Address)
    parser.add_argument("--follower", required=True, type=ipaddress.IPv4Address)
    parser.add_argument("--controller", type=int, default=None, help="SDL controller index")
    args = parser.parse_args()
    if args.leader == args.follower:
        parser.error("Each robot needs its own router IP")
    import pygame
    from pygame._sdl2 import controller
    switch = Selector([Robot("Leader", str(args.leader)), Robot("Follower", str(args.follower))])
    pygame.display.init()
    controller.init()
    try:
        supported = [i for i in range(controller.get_count()) if controller.is_controller(i)]
        index = args.controller if args.controller is not None else next(iter(supported), None)
        if index not in supported:
            raise SystemExit("Connect the controller to the laptop and restart.")
        pad = controller.Controller(index)
        joy = pad.as_joystick()
        instance_id = joy.get_instance_id()
        print(f"{controller.name_forindex(index)} | D-pad Left = Leader, Right = Follower. Ctrl+C exits.")
        switch.select(0)
        dpad = {pygame.CONTROLLER_BUTTON_DPAD_LEFT: 0, pygame.CONTROLLER_BUTTON_DPAD_RIGHT: 1}
        previous_dpad = {button: bool(pad.get_button(button)) for button in dpad}
        while True:
            try:
                selection = None
                released = False
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        return
                    if getattr(event, "instance_id", getattr(event, "which", None)) != instance_id:
                        continue
                    if event.type == pygame.CONTROLLERBUTTONDOWN and event.button in dpad:
                        selection = dpad[event.button]
                    if event.type == pygame.CONTROLLERBUTTONUP and event.button == pygame.CONTROLLER_BUTTON_RIGHTSHOULDER:
                        released = True
                if not pad.attached():
                    print("Controller disconnected.")
                    return
                for button, target in dpad.items():
                    down = bool(pad.get_button(button))
                    if down and not previous_dpad[button]:
                        selection = target
                    previous_dpad[button] = down
                if selection is not None:
                    switch.select(selection)
                elif released and switch.driving:
                    switch.stop()
                else:
                    x, y = stick_axes(pad.get_axis(pygame.CONTROLLER_AXIS_LEFTX),
                                      pad.get_axis(pygame.CONTROLLER_AXIS_LEFTY))
                    switch.input(pad.get_button(pygame.CONTROLLER_BUTTON_RIGHTSHOULDER), x, y)
            except LINK_ERRORS as error:
                print(f"{switch.robot.name}: {error}")
                try:
                    switch.stop()
                except LINK_ERRORS as stop_error:
                    print(f"Handoff paused: {stop_error}. Restore the link and press a D-pad selector to retry.")
            time.sleep(0.01)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            switch.stop()
        except LINK_ERRORS as error:
            print(f"Final stop unconfirmed: {error}. Command renewal has ended.")
        pygame.quit()


if __name__ == "__main__":
    main()
