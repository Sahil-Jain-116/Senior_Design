# Two-car convoy station

For a fresh laptop, start with [the December 2 demo handoff](DEMO_HANDOFF.md). It covers the router setup, measured calibration, trial outcomes and the outstanding camera-latency issue. Leave the leader address blank in the launcher when only the follower is powered.

Double-click **Start-Convoy.cmd** and enter the addresses of the A motor board, B motor board, and B forward camera in that order. The local dashboard opens with both controls idle. Drive A with the embedded board joystick. Press **Start B following** to enable automatic tracking, and **Stop B** to stop the follower. The A joystick has its own Stop. Keep the dashboard visible. After a browser heartbeat gap over 250 ms, press Start again. The board motor-command watchdog remains independent at 450 ms.

B uses the integrated API 2 firmware and the ESP32-CAM stream with per-frame capture timestamps. For a read-only compatibility check, substitute the actual addresses below. To use a measured camera calibration, add `--calibration camera.json` or pass `-Calibration` to the PowerShell launcher.

~~~powershell
.\.venv\Scripts\python.exe convoy_web.py --leader <A-IP> --bot <B-IP> --camera <B-camera-IP> --check
~~~

### Four tags, waypoint tracking and parking

M12 uses 65 mm black squares in tag36h11. From A's perspective ID 0 is on the right, 1 on the left, 3 at rear right and 4 at rear left. Mount the cards upright in their CAD positions. A joint fit uses the known corners of visible tags to estimate one rear midpoint and heading. The mounted follower camera uses a 180-degree rotation before both detection and display. --native-video uses sensor orientation and --flip-vertical selects the original station's reflected preview. The default camera intrinsics are approximate. Calibrate B's camera at its chosen resolution and preview orientation for metric distances.

B's encoder pose at exposure corrects the measured target for its own motion. The visibility graph from the neighboring simulator/planning.py chooses a waypoint around A's footprint when the direct route is obstructed. The plot shows the next waypoint in B's frame, forward up and right to the right. During a short gap in tag detection, B tracks the last waypoint in the odometry frame. This requires fresh video and encoders, an initial footprint clearance above 25 cm and two qualified ToF readings above 21 cm. Travel ends at the waypoint or at the first limit of 0.75 s from exposure, 6 cm displacement or 20 degrees of rotation. Fresh detections update the waypoint.

Inside 23 cm, both rear tags and matching dual ToF can establish the stationary leader's rear plane. A single remaining rear tag checks this position without renewing it. If tags or video frames disappear, B uses fresh encoders and two independently qualified ToF ranges to approach and straighten. Forward permission runs from the confirmed gap to the target gap, capped at 14 cm and 7 seconds. Missing ToF readings pause motion within this window. Inconsistent geometry, a powered leader or stale encoders cancel the reference. The dashboard displays the remaining permitted advance during handoff. Stopping the session clears the reference.

Moving clearance is at least 270 mm. B selects the 100 mm bumper gap when A appears stationary over a window and available leader PWM indicates no power. In the near approach, two fresh, qualified ToF returns consistent with the observed rear plate refine the gap and heading. An unexpected return within 150 mm stops the follower. Missing trusted returns hold the final close approach. B holds the target for at least one second before reporting PARKED. If testing vision alone, use **--gap-mm 200** for a longer stand-off. UWB ranges and packet ages are displayed; control uses the camera, encoders and qualified ToF.

### Physical settings to check

| Setting | Local starting value | How to check |
| --- | --- | --- |
| Effective wheel diameter, effective track, encoder scale | 65.868 mm, 140 mm, 3,840 counts/rev, right count inverted | One powered run measured 149 mm over 2,770 left and 2,760 right counts. The nominal track width still needs a measured pivot. Override with --wheel-mm, --track-mm or --counts-per-rev. |
| Steering convention | --camera-bearing-sign +1 for the upright convoy camera | Verify that a target on either side moves toward the image center as B steers. The December 2 pivot increased encoder yaw and decreased the target image bearing. |
| Motor shaping | 30% breakaway, 250 percentage points/s slew, 90% absolute ceiling, 55% approach setting | Measure loaded wheel motion and stopping distance. The browser reports PWM and raw encoder feedback. |
| Freshness and ToF quality | Video 350 ms, odometry 300 ms, ToF 250 ms; status 0, signal at least 3,000 kcps and 25 times ambient, sigma at most 10 mm | Check both sensors on the same rear plate and verify left/right channel assignment. |
| Physical geometry | M12 card positions, bumper envelope, estimated camera and ToF recesses, 65.6 mm ToF spacing in convoy_geometry.json | Measure the actual axle, lens, rear reflecting plane and bumper positions. Use --layout to load corrected dimensions. |

The browser shows both batteries, wheel counts, PWM, driver status, last stop, ToF quality and UWB packets with ages and valid link distances. It also shows annotated video, detected IDs, capture age, estimated gap, heading, lateral offset and next waypoint. Compare displayed measurements with an independent ruler and video.

With the original A rear surface parallel to B, median raw left/right ranges were 124/127 mm at a measured 100 mm bumper gap and 226/228 mm at 200 mm. The near-range model uses a combined 26.5 mm sensor and rear-surface offset, with the existing 18.35 mm sensor recess. The offset applies to this target surface. At 200 mm the right signal-to-ambient ratio was about 17 and failed qualification despite its consistent raw range.

The 200 mm ruler reference used rear IDs 3 and 4 together at 640 × 480. Raw lens depth was 203 mm and raw bumper gap was 168.3 mm. The local forward correction fades with distance, lateral offset and heading from this reference. It requires both rear IDs and is disabled with calibrated intrinsics. A side view uses the appropriate tagged face in the rigid-body model. The two front ToFs sit on opposite sides of B's centerline. Their expected ranges differ with the angle of A's rear plane. In an aligned rear view a low-ratio channel may corroborate the other channel only within the tested raw range, with fresh status 0, low sigma, strong echoes, agreement between beams and matching visual geometry. The dashboard shows these checks separately from the individual raw measurements. UWB ranges are antenna-to-antenna telemetry until the live links and mounting offsets are calibrated.

The local environment is installed in .venv. On another computer install requirements.txt into its own environment and keep this folder beside simulator. The original Xbox control station, search routine and tuning dialog are available separately through station.py.

## Original teammate station


The forward-facing AI Thinker ESP32-CAM serves JPEG video and camera settings. The v0.4 ESP32-S3 mainboard drives the wheels and reads the two encoders and ToF sensors. The PC reads the Xbox controller, estimates the tag pose, computes odometry and sends wheel commands. Both boards join the same 2.4 GHz LAN independently. Their existing power-only connection is sufficient.

## Upload both sketches once

| Device | Sketch to open in Arduino IDE | Board and settings |
| --- | --- | --- |
| Motor mainboard | `esp32bot/esp32bot.ino` | **ESP32S3 Dev Module**, 16 MB flash, DIO 80 MHz, 16M Flash (3 MB APP/9.9 MB FATFS), PSRAM disabled. Use Hardware CDC and JTAG with USB CDC On Boot enabled. |
| Forward camera | `esp32cam/esp32cam.ino` | **AI Thinker ESP32-CAM**, with working PSRAM and the same programmer settings used for the camera test. |

The development build uses **Arduino-ESP32 3.3.12**. Keep every sketch tab in its own directory. Both boards join the external **Group55** router using their local `wifi_credentials.h`. Upload each sketch to its respective board, reset it, and note each board's IP address in Serial Monitor at **115200 baud**. The router hostnames are `group55-bot` and `group55-camera`. The mainboard's existing browser drive page is still available.

## Start the PC station

Open PowerShell **in this folder**. With internet access, install the dependencies once. Python 3.11 or 3.12 with Tk is suitable.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Join **Group55** on the PC. To identify both devices offline, run the read-only check below from this folder. Substitute the router's current addresses if DHCP has changed them. The check reads each board's `/status` and verifies `/odom` on the motor PCB. It works with the controller disconnected.

```powershell
.\.venv\Scripts\python.exe station.py --check --bot 192.168.31.35 --camera 192.168.31.107
```

A motor PCB running the integrated sketch reports **Motor PCB (API 2)**. If the check identifies older motor firmware, upload `esp32bot/esp32bot.ino` to the motor PCB. If it reports an unidentified HTTP server, check the two DHCP entries or the serial monitors. Both boards answer ping. When the two devices identify themselves at the opposite addresses, the station uses their verified roles for that run.

For the front-obstacle backup feature, update the **motor PCB only** with the current `esp32bot/esp32bot.ino` using **ESP32S3 Dev Module**. Run `--check` again and look for `Motor firmware provides front ToF quality data.` Earlier API 2 firmware can still drive and report distance, but the new station marks those ranges **unverified**. The camera uses its existing sketch.

Connect the controller and launch the GUI on the same network.

```powershell
.\.venv\Scripts\python.exe station.py --bot 192.168.31.35 --camera 192.168.31.107
```

The station flips the preview top-to-bottom by default and preserves left and right. It decodes AprilTags in the camera image, then maps the target's corners into the preview to fit its pose and draw the green outline. Saved calibration images use the preview orientation. `--native-video` uses the original sensor image, and `--rotate180` turns the original image through 180°. The camera defaults to tag36h11 **ID 4** and an **80 mm** outer black square. Change those with `--tag-id` and `--tag-size` (metres). The assumed VGA intrinsics use a 616 px focal length. For measured range and bearing, pass your own `--calibration camera.json` containing `camera_matrix`, `dist_coeffs`, `image_width`, and `image_height`. Calibrate in the selected orientation. The station scales the intrinsics to the received 4:3 image dimensions.

## Manual control and reconnects

Start with both triggers released and left X centered once. **RT** drives forward, **LT** reverses, and **left-stick X** steers or pivots in place. The full-range manual mixer uses the previous profile, with a 200-point left/right difference at rest tapering to 50 points at full throttle. `--full-throttle-diff 200` allows the maximum pivot difference across the whole throttle range. `--raw-axes` selects LT/RT/X on axes 4/5/0. Raw Xbox A defaults to button 0 and can be changed with `--a-button`.

**Manual and Auto** both cap each motor at **90%**, equivalent to at most **229/255 PWM** on this PCB. Each wheel starts at **+30% or −30%** to overcome friction. Smaller nonzero requests hold at 30% in the requested direction, including during Auto search pivots. A zero request lets that wheel stop independently. Above 30%, duty rises and falls at up to **250 percentage points per second** (0.4 s per 100 points), so 30% to 90% takes at least **0.24 s**. On release, the station drops to zero when the ramp reaches the 30% threshold. The dashboard shows the sent duty and the PWM reported by the board, which applies a brief startup ramp of its own. Wi-Fi latency can lengthen the ramp. The PCB's browser joystick uses its own control path.

Releasing the triggers ramps the wheels down before the station relinquishes the board. Direction changes that would reset the board's shared motor enable first ramp both wheels to zero. **Xbox A** ramps down the old mode and switches between Manual and Auto. **Esc** stops the robot and exits. The **Stop** button stops the robot and keeps the dashboard open. Explicit stops, faults, stale inputs, and the board watchdog can cut power immediately. **Resume manual** or a fresh A press enables control after an operator stop.

With a held trigger or stick, a brief Wi-Fi interruption now resumes from the **current** controller reading after communication and board health recover. Releasing or reversing the control during the outage changes what the robot does on return. The mainboard cuts motor output after 450 ms without renewal. Automatic mode also requires fresh camera and encoder samples. A cleared driver fault can be retried after healthy readings; repeated trips increase the wait up to five seconds. An active fault, low battery, or explicit operator stop keeps the wheels stopped.

The terminal and dashboard report board stops. Fault mask **1** means left, **2** right, and **3** both. A historical driver trip and currently healthy pins can appear together after a short pulse. A reported driver fault warrants checking that motor/driver and its wiring under load. A web Stop issued while the PC was disconnected is remembered across mainboard resets. To retain a log offline, append `2>&1 | Tee-Object -FilePath drive-session.txt` and launch Python with `-u`.

## Automatic tracking and search

The station decodes at camera resolution and displays an annotated preview, camera-relative X/Y/Z, range, bearing and face yaw. Image X points right, Y down, and Z forward. A tag to the right of image center has a positive image bearing. Auto uses the r6.2 steering direction by default (`--camera-bearing-sign -1`). A positive image bearing commands a negative encoder turn. Tracking, the remembered tag location and the search direction all use this mapping. For a chassis where a positive encoder turn brings a right-of-image tag toward the center, use `--camera-bearing-sign 1`. The GUI also shows source resolution/FPS, capture age, navigation state, robot pose, last target position, both raw encoder counts, ToF ranges, PWM, battery, and driver status.

1. Two fresh tag observations confirm the target. Auto steers continuously as it approaches, reaching full steering correction by a **15° bearing error**. On a far, off-center tag the outside wheel can run at **90%** and the inside wheel at **30%**. Inside **50 cm**, the nominal outside-wheel approach duty is **55%**. The PC uses encoder motion since image capture and a braking allowance to target a stop **20 cm in front of the camera**. After stopping, it can pivot in place for fine alignment. If another nudge would worsen the remaining error, the dashboard shows **ALIGNMENT_LIMIT**.
2. While tracking, the PC projects the tag onto the robot's local odometry map using the robot pose at image capture. If a fresh image loses the tag, encoder heading and distance PD guide the robot toward the remembered location, stopping at the configured stand-off. Fresh detections can interrupt recovery anywhere along the way.
3. Each search takes **seven stationary looks** at **0°, 60°, 120°, 180°, 240°, 300°, and 360°** relative to its starting heading, turning toward the last side where it saw the tag. Search turns use a **60%** duty ceiling and reduced proportional gain. A settled heading within **±5°** counts after a fresh image. Once the encoders show the robot has crossed that target, the station allows **3° extra** for that stop to avoid repeated reversals. Each target stays relative to the original heading, so one offset does not shift later stops. After the seventh look, the robot stays there and watches. Auto can also start this scan before its first tag detection.
4. During any Auto maneuver, a trusted reading of **150 mm or less from either front ToF sensor** takes priority. The station stops forward or turning commands and backs straight up at up to **45%**. When no sensor reports a trusted close obstacle, it stops reversing. Every sensor that triggered must report **more than 150 mm** before navigation resumes from fresh images. If a triggering sensor goes blind, the dashboard shows **TOF_WAIT_CLEAR**. Manual control remains available via A.
5. The PC accepts ToF measurements with range status 0, signal at least **3,000 kcps**, sigma at most **10 mm**, and signal at least **25 times ambient**. Board-reported age plus transport age must be at most **250 ms**. The dashboard shows rejected readings as weak, stale, unverified or otherwise invalid. A sensor with no trusted return cannot start a retreat or confirm clearance. These thresholds are in `front_tof.py` and can be changed on the PC after the motor-board update. The sensor reports signal, ambient and sigma alongside distance. [ST VL53L4CD driver](https://github.com/stm32duino/VL53L4CD/blob/main/src/vl53l4cd_api.cpp#L426-L465)
6. A missing video stream or stale odometry stops automatic motion, including backup. Camera capture time is mapped onto the PC's monotonic clock. Tracking uses a 350 ms maximum image age. Encoder feedback comes back in the same HTTP response as a wheel command. The board enforces its own independent motor watchdog.

**Video settings** controls VGA/XGA/UXGA, target 5–30 FPS, automatic/manual sensor gain and exposure, AE level, brightness and contrast. Each Apply reads the confirmed camera setting. Resolution changes restart the stream and take Auto out of drive; check the new image and press A to resume. **Motion tuning** adjusts the tracking, recovery, search and PD parameters for the running session. **Save calibration frame** saves a full-resolution image before overlays.

**SCAN_STALLED** is a PC navigation stop. The dashboard and terminal show the stop number, remaining heading error, and whether the encoders saw too little movement or the robot kept turning without getting closer. The timer counts commanded turning time. Pauses for video, tag confirmation, and stationary looks use their own timing. **Search duty** and **search tolerance deg** in Motion tuning adjust the search turn ceiling and accepted heading error.

## Calibrate encoder distance and angle

The starting values are **65 mm wheel diameter**, **140 mm effective track**, and **3,840 raw counts per wheel turn**. The first two are estimates. DFRobot specifies eight single-channel cycles and a 120:1 gearbox for the FIT0450. The firmware counts both edges on both channels, giving the nominal 3,840 count estimate. [DFRobot FIT0450 specifications](https://wiki.dfrobot.com/fit0450/)

1. Raise the wheels and check directions in manual. Forward should increase the left raw count and decrease the right raw count. Mark a wheel, turn it one full revolution, and measure the absolute change. Use that value for `--counts-per-rev`. The PC applies the right-side sign correction once.
2. Measure the loaded rolling circumference over several wheel revolutions on the actual floor. Divide by π to get the effective diameter. Measure the center-to-center wheel spacing for the initial track. Supply both in millimeters.
3. Mark the starting heading on the floor. Make a slow stationary turn in manual and compare measured physical rotation with the unwrapped heading on the dashboard. Correct track using **new track = previous track × reported rotation / measured rotation**. Check both directions. Slip and tire deformation limit the accuracy of encoder-only turns.
4. Measure the camera center relative to the wheel axle midpoint. Use positive forward and right offsets. Calibrate before comparing the recovered target position or expecting physically accurate 60° steps.

```powershell
.\.venv\Scripts\python.exe station.py --bot 192.168.31.35 --camera 192.168.31.107 --wheel-diameter-mm 65 --track-mm 140 --counts-per-rev 3840 --camera-forward-mm 0 --camera-right-mm 0
```

For a first floor test, present the tag straight ahead, confirm its reported bearing changes sign when moved left or right, then briefly cover it while keeping the recovery path clear. Watch the reported odometry heading and the seven look positions. Local software tests run with `python -m unittest discover -s tests -v` from this folder.
