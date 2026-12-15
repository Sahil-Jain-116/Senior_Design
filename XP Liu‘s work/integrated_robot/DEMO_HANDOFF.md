# Two-car demo handoff | December 2, 2026

The two-car station runs on the laptop. Car B carries the forward camera, wheel encoders and two front ToFs. Car A carries the four visual tags. The last powered test started at 25 cm and stopped with ruler gaps of **17.8 cm left and 18.7 cm right**. The revised close-range controller continued docking and issued alignment commands in replay. A physical 10 cm park remains unverified. At shutdown B was disarmed, both wheel outputs were zero, the station had exited and the PC hotspot was off.

## Start on the demo laptop

For a new checkout on Windows:

~~~powershell
git clone --branch main https://github.com/UILPX/ECE445.git
Set-Location -LiteralPath "ECE445/XP Liu‘s work/integrated_robot"
~~~

1. Clone the project or pull the latest `main`. In the existing XP Liu personal-work folder, open PowerShell in `integrated_robot`. Keep the sibling `simulator` folder in place. Its `planning.py` and `model.py` implement the shared parking route and footprint checks. The `UILPX` branch also has the station at repository root.
2. Install Python 3.12 and run these commands while internet access is available. The tests run offline without powered boards.

   ~~~powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -B -m unittest discover -s tests -q
   ~~~

3. Put the laptop and both follower boards on the same router LAN. The flashed boards attempt to join their configured 2.4 GHz network (`Group55`). A matching SSID and password lets them use the router with the installed firmware. Look up the current IPv4 leases for **group55-bot** and **group55-camera** in the router, or read their USB serial startup output at 115200 baud. The old hotspot addresses were 192.168.137.155 and 192.168.137.234. Use the router leases for the demo. The leader is optional for a stationary-target run.
4. Check the motor board and camera without moving the car. The camera serves settings on port 80 and the video stream on port 81.

   ~~~powershell
   $bot = Read-Host 'Follower motor IPv4'
   $cam = Read-Host 'Follower camera IPv4'
   .\.venv\Scripts\python.exe -B convoy_web.py --bot $bot --camera $cam --check
   .\.venv\Scripts\python.exe -B convoy_web.py --bot $bot --camera $cam --open
   ~~~

5. The local dashboard opens at `http://127.0.0.1:8770` with both wheels stopped. Check fresh rear IDs 3 and 4, frame age, left/right ToF quality, encoder counts and zero PWM at rest. Press **Start B following** once the cars are in position. **Stop B** ends that session. For the leader joystick, use `Start-Convoy.cmd` and enter all three addresses. Leaving the leader address blank starts follower-only mode.

The installed integrated motor API was version 2 and the camera identified itself as `integrated-camera-1`. These runs used PC-side navigation changes and live camera settings. No firmware upload is part of laptop setup. If the router credentials require a rebuild, copy [wifi_credentials.example.h](wifi_credentials.example.h) to `esp32bot/wifi_credentials.h` and `esp32cam/wifi_credentials.h`, edit both local copies and follow the board-specific upload settings in [README.md](README.md). The historical single-tag/gamepad workflow is in [START_HERE.txt](START_HERE.txt).

## What changed and why

| Work | Change and reason |
| --- | --- |
| Demo scope | The team reported shipment delays around the Shenzhen APEX meeting. Six DRV8874 parts arrived and were used for two working mainboards. Four UWB modules were available for bring-up. The professor said the delay would be considered. The live target is a two-car demo. Obstacle avoidance, calibrated UWB positioning and a later presentation video remain separate milestones. A mandatory printed deliverable was not established in this work. |
| Teammate integration | Copied the integrated motor/camera sketches, board APIs and existing tuning from the NAS. Retained motor breakaway and output shaping, encoder conventions, sensor status fields, communication timeouts and wheel-stop handling. Added the four-tag estimator, navigation controller, vehicle geometry, browser station and Windows launcher. |
| Target and steering | Changed from a single marker to a joint estimate of A's rear midpoint using every usable visible tag. From A's perspective, 4 is rear left, 3 rear right, 0 right side and 1 left side. The 65 mm black squares and their offsets are in [convoy_geometry.json](convoy_geometry.json). Corrected the upside-down mounted camera with a 180-degree rotation. A physical pivot checked steering sign +1. Four configured IDs do not imply four simultaneous detections. |
| Navigation and display | Reused the simulator's footprint-aware waypoint planner. B projects the target using the encoder pose at image capture. The page shows the video, frame age, fitted IDs, geometric residuals, raw versus corrected gaps, wheel counts, PWM, ToF signal/background/sigma and UWB link age. Confidence labels describe the checks that a reading passed. They are qualitative. |
| Frame loss during approach | An early trial steered toward a computed waypoint, then stopped when the tags left the image. Coarse tracking now retains an odometry-frame waypoint for up to 0.75 s, 6 cm displacement or 20 degrees of rotation with fresh clearance. Briefly aging out a frame still stops ordinary wheel commands, but preserves continuous capture history for reacquisition. |
| Close-range handoff | At close range the rear tags grow beyond the image edges. Two rear IDs, matching dual ToF and a stationary aligned target inside 23 cm can establish a rear-plane reference. A remaining single rear tag checks that reference without renewing it. Fresh encoders and two qualified ToFs can then continue through complete tag loss. Forward permission is the confirmed gap minus the target gap, capped at 14 cm and 7 s. Steering uses the left/right range difference. Invalid ranges pause drive; displacement, age and geometric disagreement limit resumption. The page displays remaining permitted advance. |
| Mechanical reference | The camera, wheel axle, ToF beams, rear tags and bumper have different origins. The model projects each into the bumper-gap measurement. ToF spacing is 65.6 mm. CAD heights are provisional and the effective track width of 140 mm still needs a measured turn. UWB returns currently supply telemetry only. |

## Measurements and trial history

| Trial or measurement | Observation | Interpretation |
| --- | --- | --- |
| Encoder scale | A powered straight run traveled 149 mm by ruler for 2,770 left and 2,760 right counts. | Use 185.6 counts/cm (about 0.0539 mm/count), equivalent to a 65.868 mm effective wheel diameter at 3,840 counts/revolution. Right encoder sign is reversed for forward travel. This is one straight-distance calibration. |
| Original rear surface at 10 and 20 cm | Median raw left/right ranges were 124/127 mm at 10 cm and 226/228 mm at 20 cm. At 20 cm the right channel returned status 0 on all 45 samples but its typical signal/background ratio was 17. | The combined recess and rear-surface offset is 26.5 mm. The PC's 25:1 standalone threshold produced false rejections in the aligned test. A narrowly qualified, visually corroborated pair can be used around the measured surface while tags confirm alignment. Blind docking uses two independently qualified ranges. The tests kept the original rear surface. |
| Camera reference at 20 cm | At 640 × 480, IDs 3 and 4 gave 203 mm lens depth and about 168.3 mm raw modeled bumper gap. | Recorded a local 200 mm ruler reference. The correction fades with viewpoint and distance and requires both rear IDs. A matching estimate at this point is a calibration check. Camera intrinsics are still approximate. |
| Earlier approach | From the corrected but unmeasured starting pose, the stationary target initially appeared about 79 cm away. The follower drove, later retained one tag, and stopped without parking. | The operator confirmed that the start had not actually been set to 30 cm. This trial cannot quantify a 30 cm camera error. |
| 20 cm approach | Ruler stop was 17.5 cm; raw ToFs both read 199 mm, equivalent to about 17.25 cm. Encoders estimated 2.79 cm of movement. The end image shows both rear tags clipped. | Implemented the close-range dual-ToF handoff. Replay checked transition and stop behavior. |
| 25 cm approach | Wheel counts estimated 7.12 cm of forward travel. Final raw ToF was 203/207 mm, giving about 17.8 cm. Ruler left/right was 17.8/18.7 cm, mean 18.25 cm. | The original run lost its reference during the transition from two tags to one. The real car stopped 8.25 cm beyond the desired mean gap. The updated controller's replay returned 8 docking commands, 3 alignment commands and 10 waits during the final no-tag samples. The replay uses the recorded trajectory and cannot measure the physical outcome of those new commands. |
| Last attempt with updated controller | The boards were online and both tags decoded, but initial camera frames frequently arrived several seconds late. A direct 14-frame comparison at requested 5, 8 and 12 FPS measured median ages of about 1.27, 1.57 and 1.58 s. Reconnecting and switching resolution back to VGA did not recover a fresh baseline. The last setting was VGA at 5 FPS. | The 350 ms startup gate rejected the images before motor enable. Final motor state was disarmed, RUN 0, PWM 0/0 and encoders 14086/-16889. The camera versus Wi-Fi contribution to the delay is unresolved. The final version has **not** demonstrated physical parking at 10 cm. |

The [December 2 evidence directory](evidence/2026-12-02) contains raw ranges, encoder runs, reference measurements, trial timelines, end images and the actual replay output. [The final powered trial](evidence/2026-12-02/20261202-023534/trial.json), [its ruler check](evidence/2026-12-02/20261202-023534/ruler.json) and [its updated-controller replay](evidence/2026-12-02/20261202-023534/bounded-handoff-replay.json) are the best starting points. Preflight attempts that exited before motor enable did not create a motion trace. The workstation passed all 89 offline tests on Python 3.12.14, NumPy 2.5.5, OpenCV contrib 4.10.0.84, pygame 2.6.1 and Pillow 13.0.0.

## Resume testing on the router

First sample the idle dashboard. Record capture age over several seconds and compare it with the 350 ms acquisition gate. If the stream is late, compare the camera's `X-Capture-Ms` and `X-Send-Ms` to separate on-camera delay from delivery delay. Verify the two board addresses independently. The latest test did not complete the suggested physical camera reset. After acquiring both rear tags, run once from a measured 25 cm gap. Check for `TOF_DOCK`, `TOF_ALIGN` and `PARKED` in the trace. Once disarmed, measure both bumper ends with a ruler.

With the dashboard running and the cars already positioned for movement, `.\.venv\Scripts\python.exe -B -m bench.trial_25cm --bot $bot` runs one supervised **powered** trial. It checks that the dashboard controls the nominated board and saves evidence in `runs`. For **stationary** ToF capture use `-m bench.sample_stationary_range --bot $bot --gap-mm 200`. For a separate **powered** straight-line encoder check in a clear lane use `-m bench.straight_calibration --bot $bot`. Each command accepts `--output`. Archived original scripts document the workstation's historical addresses and paths.

## Hardware and bench design history

- The [mechanical directory](../Robot_V1/v0.4/mechanical) preserves M08 hardware-fit work, M09 motor retention, M10 compact packaging, M11 lift-off roof, M12 chassis/shell/tag positions, and M13 tub, flat lid, caster, motor-fit variants and UWB supports. STEP/STL, print plates and available fit reports are included with their respective revisions. The live tracking geometry uses M12. An exported or sliced M13 part alone does not establish a physical fit.
- [Urbana UART bridge](../firmware/urbana_uart_bridge/BENCH_RESULTS.md) covers corrected Pmod contact, flash identification, UART flashing and heartbeat checks on the second board. The [later bench record](../firmware/evidence/newboard-2026-12-01/BENCH_PROGRESS.md) continues through motor connector/encoder mapping, U3 replacement restoring J10 drive, native USB recovery after rework, and controlled UWB module swaps. Earlier USB failures belong to the earlier board state.
- The [archived bench sketches](../firmware/bench_variants) and [mainboard UWB test](../firmware/mainboard_uwb_test) are separate from the demo firmware. In a later USB bench configuration, a saved UWB pair exchanged range frames but reported a median near 75 cm for an operator-estimated 30 cm separation. On the live convoy station the two UWB ports showed startup text without a fresh range. The demo controller currently relies on vision, encoders and ToF.
