"""Axis 5 forward / axis 4 reverse -> ESP32 over Wi-Fi HTTP.

Install: py -m pip install pygame
Connect the PC to the configured test network (password: YOUR_WIFI_PASSWORD).
Run:     py controller_wifi.py
The ESP32 must run robot_wifi_control.ino. No COM port is used.
"""

import argparse
import http.client
import math
import os
import time
import textwrap

REVERSE_AXIS = 4
FORWARD_AXIS = 5
TRIGGER_DEADZONE = 0.03
SEND_HZ = 20
HTTP_TIMEOUT_SECONDS = 0.20


def trigger_value(raw):
    """Convert -1 released / +1 pressed into 0..1 with a small dead zone."""
    if not math.isfinite(raw):
        raise ValueError("Non-finite controller reading")
    value = max(0.0, min(1.0, (raw + 1.0) / 2.0))
    return max(0.0, (value - TRIGGER_DEADZONE) / (1.0 - TRIGGER_DEADZONE))


def throttle_percent(reverse_raw, forward_raw):
    """Signed desired throttle: RT minus LT; no speed accumulation."""
    return 100.0 * (trigger_value(forward_raw) - trigger_value(reverse_raw))


def encode_command(percent):
    if not math.isfinite(percent) or not -100 <= percent <= 100:
        raise ValueError("Throttle must be finite and between -100 and 100")
    return f"T:{percent:.2f}\n".encode("ascii")


class RobotWiFi:
    """One request at a time, with no retries of a moving command."""

    def __init__(self, host, port=80, timeout=HTTP_TIMEOUT_SECONDS):
        self.host = host
        self.port = port
        self.timeout = timeout

    def send(self, percent):
        packet = encode_command(percent)
        connection = http.client.HTTPConnection(
            self.host, self.port, timeout=self.timeout
        )
        try:
            connection.request(
                "POST", "/command", body=packet,
                headers={"Content-Type": "text/plain", "Connection": "close"},
            )
            response = connection.getresponse()
            payload = response.read(513)
            if len(payload) > 512:
                raise RuntimeError("Unexpected oversized response from ESP32.")
            if response.status != 200:
                raise RuntimeError(
                    f"ESP32 HTTP {response.status}: "
                    f"{payload.decode('utf-8', errors='replace').strip()}"
                )
            if not payload.startswith(b"OK\n"):
                raise RuntimeError("ESP32 did not acknowledge the throttle command.")
            return payload[3:].decode("utf-8", errors="replace").strip()
        finally:
            connection.close()

    def stop(self):
        # Best effort only. ESP32 independently stops when commands expire.
        for _ in range(3):
            try:
                self.send(0.0)
                return
            except (OSError, http.client.HTTPException, RuntimeError):
                time.sleep(0.02)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="192.168.4.1", help="ESP32 IP (default 192.168.4.1)")
    parser.add_argument("--http-port", type=int, default=80, help="HTTP port (default 80)")
    parser.add_argument("--controller", type=int, default=0, help="Controller index (default 0)")
    args = parser.parse_args()
    if not 1 <= args.http_port <= 65535:
        parser.error("--http-port must be between 1 and 65535")

    # Continue receiving controller updates when another PC window has focus.
    os.environ["SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"] = "1"
    try:
        import pygame
    except ImportError as exc:
        raise SystemExit("Install dependencies: py -m pip install pygame") from exc

    link = None
    pygame.init()
    try:
        count = pygame.joystick.get_count()
        if not 0 <= args.controller < count:
            raise RuntimeError(f"Found {count} controller(s); connect one and check --controller.")
        pad = pygame.joystick.Joystick(args.controller)
        if pad.get_numaxes() <= max(REVERSE_AXIS, FORWARD_AXIS):
            raise RuntimeError("Selected controller does not have axes 4 and 5.")
        print(f"Controller: {pad.get_name()}")

        screen = pygame.display.set_mode((940, 390))
        pygame.display.set_caption("Robot Wi-Fi: RT forward, LT reverse, Esc stops")
        font = pygame.font.Font(None, 30)
        small_font = pygame.font.Font(None, 23)
        clock = pygame.time.Clock()

        link = RobotWiFi(args.host, args.http_port)
        latest_status = link.send(0.0)  # Confirm the link, starting with STOP.
        print(f"Connected to ESP32 at http://{args.host}:{args.http_port}.")
        print("Release both triggers to enable control.")

        armed = False
        start_time = time.monotonic()
        next_send = start_time
        last_status_time = start_time
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    running = False
                elif event.type == pygame.JOYDEVICEREMOVED and event.instance_id == pad.get_instance_id():
                    raise RuntimeError("Controller disconnected; stopping.")
            if not running:
                break

            reverse_raw = pad.get_axis(REVERSE_AXIS)
            forward_raw = pad.get_axis(FORWARD_AXIS)
            reverse = trigger_value(reverse_raw)
            forward = trigger_value(forward_raw)
            now = time.monotonic()

            # Same startup delay and trigger-release requirement as serial.
            if not armed and now - start_time >= 2.0 and reverse == 0 and forward == 0:
                armed = True
            requested = throttle_percent(reverse_raw, forward_raw) if armed else 0.0

            if now >= next_send:
                latest_status = link.send(requested)
                last_status_time = time.monotonic()
                # Target 20 Hz. Slow requests never create a backlog of commands.
                next_send = max(now + 1.0 / SEND_HZ, last_status_time)

            screen.fill((22, 25, 32))
            rows = [
                f"Controller: {pad.get_name()}",
                "ENABLED" if armed else "Release BOTH triggers; startup delay is 2 seconds",
                f"LT / axis 4: {reverse_raw:+.3f}   Reverse: {reverse * 100:5.1f}%",
                f"RT / axis 5: {forward_raw:+.3f}   Forward: {forward * 100:5.1f}%",
                f"Requested throttle: {requested:+6.1f}% of configured maximum duty",
                f"Wi-Fi: {args.host} | Esc or close this window to stop and exit.",
            ]
            for i, row in enumerate(rows):
                screen.blit(font.render(row, True, (230, 235, 242)), (18, 18 + i * 38))
            status_age = time.monotonic() - last_status_time
            label = "ESP32 status:" if status_age < 1 else "ESP32 status (no recent telemetry):"
            screen.blit(small_font.render(label, True, (130, 195, 255)), (18, 265))
            for i, row in enumerate(textwrap.wrap(latest_status, width=95)[:3]):
                screen.blit(small_font.render(row, True, (180, 210, 225)), (18, 292 + i * 25))
            pygame.display.flip()
            clock.tick(60)

    except KeyboardInterrupt:
        print("Stopping.")
    except (RuntimeError, ValueError, pygame.error, http.client.HTTPException, OSError) as exc:
        print(f"Stopped: {exc}")
        print("Check that the PC is on the configured test network and the ESP32 is powered.")
        print("Reconnect Wi-Fi if needed, then run this script again with both triggers released.")
        return 1
    finally:
        if link is not None:
            link.stop()
        pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
