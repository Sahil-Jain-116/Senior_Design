"""Xbox control, video and AprilTag navigation for the two-board robot."""
from __future__ import annotations

import argparse
from dataclasses import fields
from ipaddress import IPv4Address
import os
from pathlib import Path
import time

from front_tof import qualified_range, sensor_pair
from navigation import SCAN_STOPS


def arguments(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bot", required=True, type=IPv4Address, help="mainboard address")
    p.add_argument("--camera", required=True, type=IPv4Address, help="ESP32-CAM address")
    p.add_argument("--check", action="store_true", help="identify both addresses and check motor telemetry, then exit")
    p.add_argument("--stream-port", type=int, default=81)
    p.add_argument("--camera-port", type=int, default=80)
    p.add_argument("--controller", type=int)
    p.add_argument("--raw-axes", action="store_true", help="use raw LT/RT/X axes 4/5/0")
    p.add_argument("--a-button", type=int, default=0, help="A button index for raw gamepads")
    p.add_argument("--full-throttle-diff", type=float, default=50, help="manual steering, 0..200 points")
    p.add_argument("--tag-id", type=int, default=4)
    p.add_argument("--tag-size", type=float, default=.080, help="outer black tag width in metres")
    p.add_argument("--calibration", type=Path)
    orientation = p.add_mutually_exclusive_group()
    orientation.add_argument("--rotate180", action="store_true", help="rotate the original camera image by 180 degrees")
    orientation.add_argument("--native-video", action="store_true", help="use the original image without the default vertical flip")
    p.add_argument("--decimate", type=float, default=1.)
    p.add_argument("--subpix", action="store_true")
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--max-bit-errors", type=int, choices=(0, 1, 2), default=2)
    p.add_argument("--min-side", type=float, default=10.)
    p.add_argument("--max-reprojection", type=float, default=8.)
    p.add_argument("--wheel-diameter-mm", type=float, default=65.)
    p.add_argument("--track-mm", type=float, default=140., help="effective wheel centre spacing")
    p.add_argument("--counts-per-rev", type=float, default=3840.)
    p.add_argument("--camera-forward-mm", type=float, default=0.)
    p.add_argument("--camera-right-mm", type=float, default=0.)
    p.add_argument("--camera-bearing-sign", type=int, choices=(-1, 1), default=-1,
                   help="map image bearing to encoder yaw (-1 matches the r6.2 robot, +1 uses the image sign)")
    a = p.parse_args(argv)
    if a.bot == a.camera:
        p.error("Give the two boards distinct addresses")
    if not (1 <= a.camera_port <= 65535 and 1 <= a.stream_port <= 65535 and
            0 <= a.full_throttle_diff <= 200 and a.a_button >= 0 and 0 <= a.tag_id < 587 and
            0 < a.tag_size < 5 and 1 <= a.decimate <= 8 and 8 <= a.min_side < 10000 and
            0 < a.max_reprojection <= 10 and a.threads > 0):
        p.error("Invalid port, controller, or detector option")
    return a


class Console:
    def __init__(self, root, args, board, camera, pygame):
        import tkinter as tk
        from tkinter import ttk
        from PIL import Image, ImageTk
        from control import Intent
        self.tk, self.ttk = tk, ttk
        self.Image, self.ImageTk, self.Intent = Image, ImageTk, Intent
        self.root, self.args, self.board, self.camera, self.pg = root, args, board, camera, pygame
        self.pad = None
        self.pad_name = "Waiting for controller"
        self.next_open = 0.
        self.started = self.previous_a = False
        self.mode = "Manual"
        self.epoch = 0
        self.resume_seq = 0
        self.last_frame = None
        self.last_draw = 0.
        self.closed = False
        self.dialogs = {}
        self.readouts = {}
        root.title("AprilTag drive station")
        root.configure(bg="#101921")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10))
        style.configure("TButton", padding=(10, 6))
        self.header = tk.Label(root, text="Manual", font=("Segoe UI", 19, "bold"), anchor="w",
                               fg="#90e0c8", bg="#101921")
        self.header.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 4))
        self.status = tk.Label(root, text="Connecting", anchor="w", justify="left", wraplength=900, fg="#f1caa2", bg="#101921")
        self.status.grid(row=1, column=0, columnspan=2, sticky="ew", padx=16)
        self.video = tk.Canvas(root, width=640, height=480, bg="#060c10", highlightthickness=0)
        self.video.grid(row=2, column=0, padx=(16, 6), pady=10)
        self.video_item = self.video.create_image(320, 240)
        self.video_notice = self.video.create_text(320, 240, text="Waiting for camera",
                                                    fill="white", font=("Segoe UI", 13))
        panel = tk.Frame(root, bg="#1c2b36")
        panel.grid(row=2, column=1, sticky="nsew", padx=(6, 16), pady=10)
        for row, key in enumerate(("Target", "Camera position", "Image bearing / face yaw", "Navigation",
                                   "Odometry", "Last target", "Encoders  L / R", "ToF  L / R",
                                   "Motors", "Battery / drivers", "Last board stop", "Video")):
            tk.Label(panel, text=key, bg="#1c2b36", fg="#9bb7c1", anchor="w",
                     font=("Segoe UI", 9)).grid(row=2*row, column=0, sticky="ew", padx=12, pady=(3, 0))
            self.readouts[key] = tk.StringVar(value="—")
            tk.Label(panel, textvariable=self.readouts[key], bg="#1c2b36", fg="#f1f5f5", anchor="w",
                     width=43, font=("Segoe UI", 10)).grid(row=2*row+1, column=0, sticky="ew", padx=12)
        bar = tk.Frame(root, bg="#101921")
        bar.grid(row=3, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 8))
        for label, command in (("Stop", self.stop), ("Resume manual", lambda: self.change("Manual")),
                               ("Video settings…", self.video_settings), ("Motion tuning…", self.motion_settings),
                               ("Save calibration frame…", self.save_frame)):
            ttk.Button(bar, text=label, command=command).pack(side="left", padx=(0, 7))
        self.footer = tk.StringVar(value="A switches Manual / Auto   ·   Esc stops and exits")
        tk.Label(root, textvariable=self.footer, anchor="w", fg="#b7c6ca", bg="#101921").grid(
            row=4, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 10))
        root.bind_all("<Escape>", lambda event: self.close())
        root.protocol("WM_DELETE_WINDOW", self.close)

    def change(self, mode):
        self.mode = mode
        self.epoch += 1
        if mode in ("Manual", "Auto"):
            self.resume_seq += 1
        else:
            self.board.intent = self.Intent(self.epoch, "Stopped", time.monotonic(), resume_seq=self.resume_seq)

    def stop(self):
        self.change("Stopped")

    def close(self):
        self.stop()
        self.closed = True
        self.board.closed.set()
        self.root.quit()

    def tick(self):
        if self.closed:
            return
        from gamepad import open_gamepad
        now, pg = time.monotonic(), self.pg
        try:
            events = pg.event.get()
            if self.pad and (not self.pad.attached() or any(
                    e.type == pg.JOYDEVICEREMOVED and e.instance_id == self.pad.instance_id for e in events)):
                self.pad = None
                self.epoch += 1
                self.pad_name = "Controller disconnected"
            if self.pad is None and now >= self.next_open:
                self.next_open = now + .8
                self.pad = open_gamepad(pg, self.args.controller, self.args.raw_axes, self.args.full_throttle_diff)
                self.pad_name = self.pad.name
                self.previous_a = self.a_down()
            if self.pad:
                inputs = self.pad.inputs()
                a = self.a_down()
                if not self.started and inputs.neutral:
                    self.started = True
                if a and not self.previous_a and self.started:
                    self.change("Manual" if self.mode == "Auto" else "Auto")
                self.previous_a = a
                mode = self.mode if self.started else "Stopped"
                self.board.intent = self.Intent(self.epoch, mode, now, inputs.x, inputs.y, self.resume_seq)
            else:
                self.board.intent = self.Intent(self.epoch, "Stopped", now, resume_seq=self.resume_seq)
        except (ValueError, pg.error) as exc:
            if self.pad is not None:
                self.epoch += 1
            self.pad = None
            self.pad_name = str(exc)
            self.board.intent = self.Intent(self.epoch, "Stopped", now, resume_seq=self.resume_seq)
        if now-self.last_draw >= .10:
            self.draw(now)
            self.last_draw = now
        self.root.after(15, self.tick)

    def a_down(self):
        if self.pad.pad is not None:
            return bool(self.pad.pad.get_button(self.pg.CONTROLLER_BUTTON_A))
        return bool(self.pad.joystick.get_button(self.args.a_button))

    def draw(self, now):
        report = self.board.report
        data = report.data if now-report.sampled < .75 else {}
        picture = self.camera.picture
        live = picture is not None and now-picture.received < .75
        self.header.config(text=self.mode)
        prompt = report.message
        if self.pad and not self.started and data:
            prompt = "Release both triggers and center the stick once at startup"
        self.status.config(text=prompt)
        if live and picture.key != self.last_frame:
            self.photo = self.ImageTk.PhotoImage(self.Image.fromarray(picture.preview))
            self.video.itemconfigure(self.video_item, image=self.photo, state="normal")
            self.last_frame = picture.key
        self.video.itemconfigure(self.video_notice, text="" if live else self.camera.error or "Waiting for a fresh frame")
        if not live:
            self.video.itemconfigure(self.video_item, state="hidden")
            self.last_frame = None
        pose = picture.pose if live else None
        tag = f"ID {self.args.tag_id}  ·  {pose.range_m:.3f} m" if pose else (picture.reason if live else "—")
        xyz = pose.tvec.reshape(3) if pose else ()
        ranges = [qualified_range(sample, now - report.sampled)[1] for sample in sensor_pair(data.get("tof"))]
        raw = data.get("encoders", [])
        pwm = data.get("pwm")
        stop_detail = data.get("last_stop", "—")
        if data.get("safety_reason") == "driver fault":
            side = {1: "left", 2: "right", 3: "both"}.get(data.get("last_fault_mask"), "unknown side")
            stop_detail += f"  ·  last driver trip: {side}"
        target = report.target
        age = now-picture.observation.captured_at if live and picture.observation else None
        navigation = report.nav_state
        if report.step and not navigation.startswith(("SCAN_LOOK ", "SCAN_TURN ")):
            navigation += f"   ·   scan {report.step}/{SCAN_STOPS}"
        values = {
            "Target": tag, "Camera position": ("X %.3f   Y %.3f   Z %.3f m" % tuple(xyz)) if pose else "—",
            "Image bearing / face yaw": (f"{pose.bearing_deg:+.1f}°  /  {pose.yaw_deg:+.1f}°"
                                  + ("" if pose.yaw_reliable else " (yaw uncertain)")) if pose else "—",
            "Navigation": navigation if self.mode == "Auto" else self.mode,
            "Odometry": ("X %.3f   Y %.3f m   %+.1f°" % report.pose) if data else "—",
            "Last target": ("X %.3f   Y %.3f m" % target) if target else "—",
            "Encoders  L / R": "  /  ".join("—" if n is None else str(n) for n in raw) or "—",
            "ToF  L / R": "  /  ".join(ranges) if data else "—",
            "Motors": f"Sent {report.wheels[0]:+d}/{report.wheels[1]:+d}%  ·  PWM {pwm}" if data else "—",
            "Battery / drivers": (f"{data['battery_mv']/1000:.2f} V  ·  " +
                                  ("healthy" if data['driver_ok'] else "FAULT")) if data else "—",
            "Last board stop": stop_detail,
            "Video": (f"{picture.raw.shape[1]}×{picture.raw.shape[0]}  ·  {picture.fps:.1f} fps  ·  "
                      + (f"{1000*age:.0f} ms old" if age is not None else "syncing clock")) if live else "—",
        }
        for key, value in values.items():
            self.readouts[key].set(value)
        self.footer.set(f"{self.pad_name}   ·   A toggles Manual / Auto   ·   Esc stops and exits   ·   {self.camera.settings.message}")

    def dialog(self, title):
        existing = self.dialogs.get(title)
        if existing and existing.winfo_exists():
            existing.lift()
            return None
        window = self.tk.Toplevel(self.root)
        window.title(title)
        self.dialogs[title] = window
        return window

    def video_settings(self):
        w = self.dialog("Video settings")
        if w is None:
            return
        settings = self.camera.settings
        widgets = {}
        note = self.tk.StringVar()
        from camera import RESOLUTIONS
        options = (("resolution", "Resolution", tuple(RESOLUTIONS)), ("target_fps", "Target FPS (5–30)", ()),
                   ("gain", "Gain (auto or 0–30)", ()), ("exposure", "Exposure (auto or 0–1200)", ()),
                   ("ae", "AE level (−2 to 2)", ()), ("brightness", "Brightness (−2 to 2)", ()),
                   ("contrast", "Contrast (−2 to 2)", ()))
        def apply(name):
            val = widgets[name].get().strip().lower()
            if name == "resolution" and val != settings.data.get(name) and self.mode == "Auto":
                self.stop()
            if not settings.submit(name, val):
                note.set("Wait for camera settings to connect or finish applying.")
        for row, (key, label, choices) in enumerate(options):
            self.ttk.Label(w, text=label).grid(row=row, column=0, sticky="w", padx=10, pady=5)
            var = self.tk.StringVar()
            widgets[key] = var
            box = (self.ttk.Combobox(w, textvariable=var, values=choices, state="readonly", width=13)
                   if choices else self.ttk.Entry(w, textvariable=var, width=16))
            box.grid(row=row, column=1, padx=6)
            self.ttk.Button(w, text="Apply", command=lambda k=key: apply(k)).grid(row=row, column=2, padx=6)
        self.ttk.Label(w, textvariable=note, wraplength=410).grid(row=len(options), columnspan=3, padx=10, pady=8)
        previous = None
        def refresh():
            nonlocal previous
            if not w.winfo_exists():
                return
            data = settings.data
            confirmed = tuple(("auto" if k == "gain" and data.get("agc") or k == "exposure" and data.get("aec")
                               else str(data.get(k, ""))) for k in widgets)
            if confirmed != previous:
                for (key, var), value in zip(widgets.items(), confirmed):
                    var.set(value)
                previous = confirmed
            note.set(settings.message + ("  ·  applying…" if settings.busy else ""))
            w.after(300, refresh)
        refresh()

    def motion_settings(self):
        from navigation import Tuning
        w = self.dialog("Motion tuning")
        if w is None:
            return
        values = {}
        for i, field in enumerate(fields(self.board.tuning)):
            row, col = i % 11, 2*(i//11)
            self.ttk.Label(w, text=field.name.replace("_", " ")).grid(row=row, column=col, sticky="w", padx=6)
            value = getattr(self.board.tuning, field.name)
            var = self.tk.StringVar(value=str(int(value) if type(value) is bool else value))
            values[field.name] = var
            self.ttk.Entry(w, width=9, textvariable=var).grid(row=row, column=col+1, pady=3, padx=4)
        note = self.tk.StringVar(value="Applying motion settings stops the current maneuver.")
        def apply():
            try:
                new = {key: float(var.get()) for key, var in values.items()}
                if new["search_enable"] not in (0, 1):
                    raise ValueError("search enable must be 0 or 1")
                new["search_enable"] = bool(new["search_enable"])
                self.board.tuning = Tuning(**new)
                self.stop()
                note.set("Applied. Use A for Auto or Resume manual.")
            except ValueError as exc:
                note.set(str(exc))
        self.ttk.Button(w, text="Apply", command=apply).grid(row=12, column=0, pady=6)
        self.ttk.Label(w, textvariable=note, wraplength=340).grid(row=12, column=1, columnspan=3)

    def save_frame(self):
        from tkinter import filedialog
        import cv2
        self.stop()
        picture = self.camera.picture
        if picture is not None:
            path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG image", "*.png")])
            if path and not cv2.imwrite(path, picture.raw):
                self.camera.settings.message = "Could not save calibration frame"


def main(argv=None):
    args = arguments(argv)
    from boards import check_boards, resolve_boards
    pair = resolve_boards(str(args.bot), str(args.camera), args.camera_port)
    if pair.swapped:
        print("The two boards identified themselves at the opposite addresses. Using the verified assignments.", flush=True)
    print(f"--bot {pair.bot}   {pair.motor_probe.detail}", flush=True)
    print(f"--camera {pair.camera}   {pair.camera_probe.detail}", flush=True)
    if args.check:
        return 0 if check_boards(pair) else 1
    os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1")
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    import tkinter as tk
    import pygame
    import cv2
    from camera import Camera
    from control import DriveStation
    from navigation import Geometry, Tuning
    from vision import PoseEstimator, Intrinsics
    cv2.setNumThreads(args.threads)
    geometry = Geometry(args.wheel_diameter_mm/1000, args.track_mm/1000, args.counts_per_rev,
                        args.camera_forward_mm/1000, args.camera_right_mm/1000,
                        camera_bearing_sign=args.camera_bearing_sign)
    detector = PoseEstimator(Intrinsics.load(args.calibration), args.tag_size, args.tag_id, args.decimate,
                             args.subpix, args.min_side, args.max_reprojection, args.max_bit_errors)
    camera = Camera(f"{pair.camera}:{args.camera_port}", args.stream_port, detector,
                    rotate=args.rotate180, flip_vertical=not args.native_video)
    board = DriveStation(pair.bot, camera, geometry, Tuning())
    pygame.display.init()
    root = tk.Tk()
    app = Console(root, args, board, camera, pygame)
    try:
        camera.start()
        board.start()
        root.after(0, app.tick)
        root.mainloop()
    finally:
        board.closed.set()
        camera.close()
        board.join(timeout=1.5)
        pygame.quit()
        root.destroy()


if __name__ == "__main__":
    raise SystemExit(main())
