import argparse
import math
import os
import time

# Keep reading the controller when the sensor dashboard is in the foreground.
os.environ["SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"] = "1"

import pygame
import requests
from pygame._sdl2 import controller


def read_stick(pad):
    x = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / 32768
    y = -pad.get_axis(pygame.CONTROLLER_AXIS_LEFTY) / 32768
    radius = math.hypot(x, y)

    # Match the web joystick's 12% center dead zone and circular travel.
    if radius <= 0.12:
        return 0, 0
    speed = min(1.0, (radius - 0.12) / 0.88)
    return round(100 * speed * x / radius), round(100 * speed * y / radius)


def drive_robot(address):
    base = address.rstrip("/")
    if not base.startswith("http://"):
        base = "http://" + base

    pygame.display.init()
    controller.init()
    token = None

    with requests.Session() as http:
        http.trust_env = False
        http.headers["X-Car-Control"] = "1"

        def post(path, **fields):
            response = http.post(base + path, data=fields, timeout=0.30)
            response.raise_for_status()
            return response.text.strip()

        def stop():
            nonlocal token
            if token is None:
                return
            old_token, token = token, None
            try:
                post("/stop", token=old_token)
            except requests.RequestException:
                print("Stop was unconfirmed. The robot has a 450 ms command timeout.")

        try:
            index = next(
                (i for i in range(controller.get_count()) if controller.is_controller(i)),
                None,
            )
            if index is None:
                raise SystemExit("No mapped controller found. Connect it and run again.")

            pad = controller.Controller(index)
            print(f"Controller: {controller.name_forindex(index)}")
            print(f"Robot: {base}")
            print("Center the left stick, then hold R1 to drive. Ctrl+C exits.")

            # Require a fresh R1 press, including after a rejected command.
            previous_r1 = True
            next_send = 0.0

            while True:
                pygame.event.get()
                if not pad.attached():
                    print("Controller disconnected.")
                    break

                r1 = bool(pad.get_button(pygame.CONTROLLER_BUTTON_RIGHTSHOULDER))
                pressed = r1 and not previous_r1
                previous_r1 = r1
                x, y = read_stick(pad)

                try:
                    if not r1:
                        stop()
                    elif pressed:
                        if (x, y) == (0, 0):
                            token = post("/arm")
                            next_send = 0.0
                            print("Drive enabled.")
                        else:
                            print("Release R1, center the stick, then press R1 again.")
                    elif token and time.monotonic() >= next_send:
                        post("/drive", token=token, x=x, y=y)
                        next_send = time.monotonic() + 0.08
                except requests.RequestException as error:
                    stop()
                    print(f"Drive unavailable: {error}. Release R1 before retrying.")

                time.sleep(0.01)
        except KeyboardInterrupt:
            pass
        finally:
            stop()
            pygame.quit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("robot", help="IP address shown in the robot's Serial Monitor")
    drive_robot(parser.parse_args().robot)