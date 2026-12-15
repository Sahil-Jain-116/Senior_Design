# Convoy Lab

A local two-robot simulator for the ECE 445 centralized following controller. A single computer receives simulated measurements from leader A and follower B and issues wheel-speed commands over a simulated Wi-Fi connection. The current deliverable is software-only; it does not connect to the real vehicles.

## Run

On this Windows computer, double-click `Start-Simulator.cmd`, then open **http://127.0.0.1:8765**. The launcher prefers a project virtual environment, then the installed Codex Python runtime, then ordinary Python. If another Convoy Lab server already occupies the port, use the existing tab or close that server first.

On any computer with Python 3.10 or newer:

```sh
python -m pip install -r requirements.txt
python server.py
```

The server binds only to loopback. One server owns one shared experiment; multiple tabs control that same experiment. Stop the server with Ctrl+C. The browser needs no build tools, CDNs, or internet connection.

The interface defaults to English. Use **English / 中文** in the header to switch languages; this preserves parameter inputs and the current experiment, and remembers an explicitly selected language in this browser. The main view contains the run controls, vehicle view, gap/error metrics and parking result. **Parameters** and **Debugging** are collapsed by default. Debugging contains step controls, optional sensor/estimate overlays, fault injection, plots, readings, events and exports.

Use **Run**, **Pause**, **Step 20 ms**, or **+1 s**. Changing **Mode** immediately resets the experiment to that scenario. Edit other parameters and select **Apply & reset** to start a reproducible new trial. **Reset** uses the last applied setup; **Defaults** restores the setup loaded when the page opened. Scenario faults occur at the configured time and duration. Manual fault buttons persist until toggled off or reset. A SAFE_STOP remains latched even after connectivity or visibility returns; reset the experiment to start again. The page pauses advancement and displays the stop reason prominently.

## Keyboard and random demos

Both servers now open in **Keyboard** mode. Press a movement key to start driving; no controller or separate Run click is needed.

| Control | Action |
| --- | --- |
| W / Up | Forward throttle |
| S / Down | Brake, then reverse |
| A / D or Left / Right | Steer; pivot in place when stopped |
| F | Toggle follower B, initially disabled |
| P | Pause or resume |
| Space | Stop both vehicles; Reset clears the latched stop |

Releasing movement keys releases the command. Editing a form field, hiding the tab, or leaving the window clears held keys and pauses keyboard driving. The first resumed frame arms at neutral before applying held keys. Keyboard throttle is 65% of the configured leader-speed ceiling, with the existing motor response and steering limits.

**Random start** creates a new separated layout, with B initially able to see one of A's tags. **New random route** selects and immediately runs a smooth automatic route; following is enabled automatically in this mode. The route ends with a straight segment and a stop for the parking demonstration. Its speed is capped at 0.22 m/s and 60% of the wheel-speed ceiling. The dotted preview is the ideal commanded route, so motor lag and network effects can shift the actual track.

Start and route seeds are independent of sensor noise. Reset replays the same layout and route; another click generates a new seed. Exported setups preserve `random_start`, `start_seed`, and `path_seed`. These demos deliberately use visible, non-overlapping starts and bounded curvatures; they do not represent arbitrary adversarial layouts or general obstacle planning.

Validation on 2026-11-03: 48 randomized demo trials completed parking without collision; results and seeds are in `experiments/keyboard-demo-20261103/`. Keyboard packet tests cover WASD/arrows, opposing keys and released keys. Browser checks cover driving, stationary pivoting, following toggles, emergency stop and automatic route startup.

## Gamepad control

Connect an Xbox/XInput-compatible controller to the Windows computer running `server.py`. The app reads the controller through Windows XInput directly, so browser Gamepad API support or browser device permissions are not needed. The connected device on the development computer was identified as **Xbox 360 Controller for Windows**, in slot 0. No extra Python dependencies or driver installation are needed. Non-Windows hosts and DirectInput-only controllers are not supported by this input adapter; scripted simulations still work there.

Choose **Gamepad** in **Mode**. The controller row shows connection state and operating instructions. Live stick percentages and device information are available under **Debugging**, including while paused.

| Control | Action |
| --- | --- |
| Start / Run | Start or pause the simulation |
| RT | Proportional forward speed; partial trigger gives partial speed |
| LT | Brake; keep holding after stopping to reverse at up to half forward speed |
| Left stick left/right | Steer while driving; pivot in place with triggers released when stopped |
| Left stick up/down | Ignored |
| A / Following button | Toggle B following; initially disabled, including when A moves |
| B / Stop both | Latch a stop for both vehicles; Reset is required |

The server starts in manual mode with a 0.30 m/s leader speed ceiling, 0.50 m/s wheel speed ceiling (five times the previous profile), and 1.2 rad/s maximum steering rate. These are simulated speeds, not validated hardware limits. The standalone `Config()` benchmark retains its original 0.06/0.10 m/s defaults. Final parking stays at or below 0.05 m/s. Manual mode always runs in real time. RT sets a target speed rather than requiring full throttle. LT overrides RT when both are pressed. Steering reverses with reverse travel; when coasting to rest, pivot authority blends in below 0.04 m/s.

B starts approaching only after A-button permission, even if the leader has never moved. Toggling off clears B's pending commands and lets its wheels decay to rest without stopping A. Toggling on starts a fresh parking attempt. Reset disables following again. Pause freezes the simulated world; it preserves the following switch. Before starting/resuming, release both triggers and center horizontal steering once. No shoulder button is required. A/B/Start button actions use press edges so holding A does not repeatedly toggle following.

The default stick dead zone is 15%; triggers use a 5% dead zone. Debugging shows throttle, brake and steering percentages. Clicking another visible panel does not pause; hiding the tab does. Disconnecting a previously seen controller latches a stop. Input expires after 150 ms of simulation time without refresh, and command leases expire after 100 ms. Simulated motor response, network loss and latency still apply. B-button stop clears both vehicles' pending commands.

## Confirmed task and source requirements

User decisions on 2026-10-29:

- Start with A followed by B; later extend to an A → B → C queue.
- All vision processing and global estimation/control run on one computer. Both vehicles' encoder data are available over Wi-Fi.
- Two UWB modules per vehicle, on the left and right. A forward-facing camera on B observes A's rear AprilTag.
- B need not trace A's exact path or maintain tight spacing while moving.
- After A stops, target **10 cm of shell-to-shell clearance**, with aligned headings. A flat rear surface can be provided for ToF.

The historical [2026-10-02 design document](../design-review/ECE445_Design_Document_2026-10-02.docx), Section 1.3 HLR2, requires target-position error ≤5 cm and relative heading error ≤5° within 30 seconds after the leader stops, with both vehicles stopped together for at least one second. The scorer applies those numerical parking criteria to this two-vehicle queue. It checks the full planar target-position error, not only the ToF range. Actual wheel speeds below 3 mm/s define stopped in this simplified simulation.

The historical moving-position threshold (≤15 cm for ≥80% of scored samples) is exported as a **reference-only fraction** after the first two seconds. It is not a pass/fail requirement for the updated task. The original three-robot joint-trial count and strict vision-loss stop requirement are not certified by this simulator. The `strict` policy retains the old 150 ms vision-age stop trigger for comparison. The default `predict` policy uses UWB/odometry guidance to reacquire vision and does not stop solely because vision is absent.

## Geometry and provisional values

The active v0.4 PCB is 140 × 120 mm. The simulation uses a **provisional 160 × 140 mm shell**, a separate **200 × 200 mm collision footprint**, 65 mm wheels, and 150 mm wheel track. These are editable placeholders, not a released enclosure design. Connector clearance, PCB mounting, cooling, battery/motor placement, protruding wheels, camera/tag mounts, print orientation, and printer build volume still require mechanical validation. No printer model or enclosure fit is assumed to be verified.

Both shells currently share dimensions. Parking center distance is `shell_length + park_gap`: 0.16 + 0.10 = **0.26 m** by default. The legacy `drive_distance` field sets initial center spacing (0.75 m by default), not a rear-offset pursuit target. Moving control aims along the line toward A, using a geometry-based clearance (0.38 m center distance by default) and a loose 8 cm catch-up band. It does not reverse solely to restore a larger cruising gap. This is a motion clearance, not a required moving formation. The displayed shell gap is the longitudinal projected separation, so check lateral and heading errors as well.

UWB antenna centers are 140 mm apart. ToF apertures are at the shell front, 100 mm apart, looking at a 160 mm-wide rear plate. The camera is initially at the follower axle/center (`camera_offset = 0`, positive forward), facing forward, with a 70° horizontal field of view and 160 mm-wide tag. Tags are modelled on the front, rear, left and right shell faces with known mounts; detections report the common vehicle-center pose. The face is logged with each camera sample. Physical IDs and mount calibration are still provisional. Only horizontal clipping is modelled. With the camera moved 80 mm forward to the shell front, a 160 mm tag at a 100 mm surface gap clips this field of view. This is intentionally visible as lost detections. Real camera calibration and vertical placement are not modelled.

All noise, timing, precision and drivetrain numbers are **assumptions**, not measurements or guaranteed component specifications. Tune them from bench logs. In particular, encoder counts per wheel revolution must be measured with the actual decoding convention.

## Algorithm

`algorithm.py` is the replaceable algorithm module. It receives only timestamped observations and encoder-derived velocities, never a `Robot`, a world position, a collision label, or a hidden NLOS flag.

The relative state is `[x, y, psi]`: A's center and heading in B's frame, with x forward, y left, and positive angle counterclockwise. Encoder-derived velocities drive:

```text
dx/dt   = v_A cos(psi) - v_B + omega_B y
dy/dt   = v_A sin(psi) - omega_B x
dpsi/dt = omega_A - omega_B
```

An extended Kalman filter (EKF) initializes from the first usable AprilTag observation. It predicts using both vehicles' received odometry and corrects with visual pose, four configurable cross-vehicle UWB ranges, and eligible ToF returns. UWB geometry uses the actual antenna offsets rather than pretending every range is center-to-center distance. A one-second fixed-lag window replays predictions and measurements at their sampling ticks when delayed observations arrive. Encoder input remains the latest velocity known at each PC tick; this is an approximation to a full asynchronous odometry smoother.

Measurements receive innovation gates. Multiple UWB links with a large common positive residual are rejected as suspicious; this is a heuristic for biased measurements, not perfect NLOS detection. Subtle correlated biases can still pass. Covariance is an approximate confidence measure and may be optimistic with systematic errors.

ToF returns are fused only if recent vision, predicted finite-plate intersection, small relative angle, and range consistency support association. A ToF sensor itself supplies no object identity. Unassociated close readings still limit forward speed or stop motion. This heuristic is not guaranteed to distinguish every obstacle from the rear plate.

Moving control uses direct pursuit toward the leader, radial encoder-velocity feedforward, a loose catch-up band, common wheel-speed scaling, and acceleration limits. It does not chase a point behind the leader that swings around when A rotates. The legacy `lookahead` configuration key is retained for old setup files but no longer controls moving pursuit. After the leader has remained nearly stationary for 0.5 seconds, the target distance ramps down to the parking distance. The parking controller first regulates position, then heading, and uses hysteresis to remain stopped. It may briefly reverse to correct overshoot. Parameters are intended for low-speed indoor trials.

States include IDLE (following disabled), ACQUIRE, FOLLOW, PARK, ALIGN and COMPLETE. PREDICT covers brief visual gaps. UWB_ALIGN / UWB_FOLLOW turn toward A and approach to a coarse standoff, seeking any of the four shell tags. Visual recovery never requests the rear side merely to see a tag. Final parking still targets the rear, same heading and 10 cm shell gap.

For parking, `planning.py` checks the direct segment in the estimated leader frame. If A blocks it, a small visibility graph around the inflated leader rectangle selects a short route; otherwise the target is used directly. The envelope includes B's circumscribed radius and a tracking margin. Nearby corner lookahead is accepted only if its shortcut remains clear. This is a local two-vehicle guide, not MPPI or a general obstacle planner. During an active docking turn, accepted UWB and odometry bridge temporary camera clipping rather than restarting visual recovery on each edge crossing. Stale observations, covariance limits and ToF guards still apply. The green cross shows the current guide point. Final position/heading regulation stays slow; surrounding maneuvers may use up to 0.12 m/s. UWB-only acquisition stays at or below 0.08 m/s and does not initiate final 10 cm docking. The independent scorer includes recovery time in the 30-second parking requirement.

Accepted UWB ranges must cover both follower antennas to refresh the recovery observation age. Vision loss alone has no timeout when these UWB updates remain available. The legacy configuration key `prediction_timeout` now limits encoder-only operation when BOTH accepted vision and directional UWB updates are unavailable (default 5 seconds, speed cap 0.035 m/s). Initial pose acquisition still requires an AprilTag observation; UWB distances alone are not treated as an unambiguous initial pose or perfect heading. Recovery depends on the last visual pose, encoder continuity and accepted UWB geometry, and is not a general obstacle-avoidance planner.

SAFE_STOP still latches on excessive position uncertainty, stale wheel telemetry, no reliable visual/UWB updates beyond the encoder-only window, a close obstacle, or parking timeout during precise parking. The optional strict policy also stops on visual age. Fresh ToF below 4.5 cm triggers a stop; forward speed starts reducing before that. Packet leases expire after 100 ms at each simulated robot; motor response then decays to zero.

## Model boundaries

- Fixed 20 ms simulation/control tick; maximum configured sensor rate 50 Hz. Intermediate rates average correctly across ticks, and delays are quantized up to the next tick.
- Differential-drive kinematics with first-order wheel response, encoder count quantization, scale error, and asymmetric ground slip. No motor PWM, torque/current, tire contact dynamics, or electrical model.
- AprilTag produces noisy relative poses. There is no image rendering, detector, camera calibration workflow, rolling shutter, or vertical geometry.
- ToF is an approximate five-ray horizontal cone over 18°, returning the nearest valid intersection with a finite rear plate or injected barrier, up to 1.2 m. Actual optical signal processing can behave differently.
- Four UWB cross-ranges are enabled by default; individual links can be disabled. Actual MAUWBM role assignment, ranging schedule, throughput, correlated errors, RF interference and multi-robot role switching need bench validation. The simulator does not automatically provide those links on the real radios.
- The injected barrier is placed in front of B; it blocks vision and biases UWB while present. This is a controlled fault scenario, not general environment ray-tracing or obstacle avoidance. Persistent injected barriers cause stopping; the local parking route only avoids the estimated leader footprint, not arbitrary scene obstacles.
- Wi-Fi loss affects all sensor uplinks and command downlinks. Sensor delay fields include capture-to-PC transport. Command delay/drop are separately configurable. No real network protocol or ESP32 firmware is implemented.
- Truth trajectories, collision footprints, error metrics, and the pass indicator are scorer/viewer outputs only. Collision detection halts the simulated experiment.
- A virtual 120-second cap bounds scripted trials; manual trials continue until paused, reset or stopped by a protection condition. The three-robot estimator, inter-follower avoidance and coordinated final stopping remain future extensions.

Reference hardware sources: [v0.4 engineering record](../Robot_V1/v0.4/Engineering.txt), [ST VL53L4CD](https://www.st.com/en/imaging-and-photonics-solutions/vl53l4cd.html), [Makerfabs MAUWBM](https://www.makerfabs.com/mauwb-dw3000-chipset.html).

## Test and evaluate

Offline gain-search experiments are available in `optimize.py` and `optimize_refine.py`. They use six CPU processes by default and do not edit controller defaults or deploy candidates. Run from this directory:

```sh
python optimize.py --output experiments/new-search --workers 6
python optimize_refine.py --source experiments/new-search --output experiments/new-refined --workers 6
python optimize.py --output experiments/local-refined-20261102 --replay holdout-140 --profile baseline
```

The search preserves speed limits, independent parking scoring and observation-loss protections. It varies plant/sensor assumptions while keeping the estimator's noise assumptions nominal. Training and held-out cases have separate seeds; the refinement stage adds the existing recorded operator input as a mandatory gate. When conducting another refinement, use a previously unused `--holdout-offset` in blocks of 48. Manifests, source hashes, per-trial results, recorded gates and replay traces are retained. `eligible_for_review` is advisory and does not replace later regression checks; an `acceptance.json` rejection overrides it.

2026-11-02 experiment: 558 formal evaluations across 29 distinct gain profiles found no acceptable improvement over the existing gains (0.8 distance, 2.5 heading). A first candidate reduced mean parking time from 8.03 to 7.78 seconds on 48 held-out synthetic cases, but collided in the recorded operator replay and was rejected. A smaller local grid also retained the baseline. Across three disjoint held-out batches the baseline passed 143/144 cases, with a collision in `holdout-140`; this case has a saved replay. These synthetic outcomes are not a real-world reliability estimate. See `experiments/optimization-summary-20261102.json` for decisions, limitations and artifact locations. Runtime parameters and public deployment were not changed. Future work should evaluate collision checks over the swept vehicle footprint during curved parking maneuvers.

From this directory:

```sh
python -m unittest discover -s tests -v
python evaluate.py --seeds 55 56 57 --scenarios straight arc s_curve occlusion --output evaluation.json
```

Behavior tests cover parking on different routes, brief and prolonged visual loss, strict-policy latching, communication lease expiry, NLOS rejection, persistent barriers, delayed observations, deterministic seeds, sampling rate, geometric constraints, close-range tag clipping, and invalid configuration. `evaluation.json` records seeded trial outcomes, including failures. Passing a virtual trial is not evidence of physical stopping performance or course acceptance.

Validation on 2026-10-29: all 13 behavior tests passed. The saved `evaluation.json` contains 12/12 passing parking trials, with no collisions, for straight, arc, S-curve and 0.8-second visual occlusion scenarios across seeds 55–57. Parking took 13.8–15.34 seconds after the scorer detected A stopped. Final position errors were 1.01–1.54 cm and heading errors 0.01–0.48 degrees. These saved results used the original 1.5-second prediction window and the stated provisional assumptions, not measured sensor characteristics. Browser checks also exercised stepping, accelerated running, scenario reset and displayed truth scoring; HTTP checks covered both export formats and invalid-configuration rejection.

## Files

| File | Responsibility |
| --- | --- |
| `model.py` | Configuration, geometry, kinematics |
| `algorithm.py` | Relative-pose EKF and replaceable following controller |
| `simulation.py` | Sensor/packet generation, orchestration, independent truth scoring |
| `server.py` | Local HTTP interface and log export |
| `static/` | Interactive UI, plots and top-down scene |
| `tests/test_simulator.py` | Behavior regression tests |
| `evaluate.py` | Headless multi-seed evaluation |

The future third robot should be added with a separate B–C relative state and shared centralized telemetry, plus explicit cross-pair measurement scheduling and collision handling. It must not inherit ground-truth positions from this simulator.

Updated recovery validation on 2026-10-29 (24 tests passed): manual startup remains stationary for 40 seconds before departure; long visual occlusion continues using UWB without a vision-timeout stop; losing both observation sources stops after the encoder-only window. Both left and right quarter-turn trials reacquire the rear tag after more than 5 seconds of visual loss and meet the 30-second parking benchmark without collision under the default test assumptions. These are simulated input sequences, not a physical vehicle validation.

Pursuit/focus regression checks (26 tests passed on 2026-10-29): both visual and UWB pursuit point toward A while it moves; a close follower does not reverse to restore an arbitrary gap; manual initial idle extends beyond 120 seconds without motion or an implicit cutoff. Previous saved evaluation results remain historical.

Arc-turn update (2026-10-29): visual following, UWB guidance and docking now reduce translation continuously with heading error instead of forcing zero forward speed above roughly 35 degrees. The rear-recovery ring target moves continuously and joins the rear approach without the old 55-degree waypoint switch. Final heading alignment, targets behind the vehicle, proximity limits and stop conditions can still require in-place turning. In the deterministic right quarter-turn trial, near-zero-translation turning before the parking pass fell from 5.96 s to 3.72 s, and parking time fell from 23.76 s to 21.48 s; both runs had no collision. These are scenario-specific simulation results.

## Parking hold stability

Close parking also checks the car corners swept during final heading alignment. When the estimated position is within 6 cm of the parking target, the remaining heading change exceeds 15 degrees, and the sampled rotation has less than 1.5 cm separating-axis clearance, the controller first creates turn room. The provisional staging target is normally 6 cm farther behind the final target. After heading alignment it closes the remaining distance along the leader axis, avoiding large turns toward a tiny noisy position-error vector.

During this staged docking maneuver, a short wheel-command rollout evaluates slower arcs, rotation, retreat and stopping against the estimated leader footprint. It models wheel-command acceleration limits, a provisional 100 ms command/telemetry allowance and a fixed 200 ms motor response over 0.8 seconds, sampled every 50 ms. It uses received odometry and estimated relative pose, not hidden plant positions or the randomized plant motor constant. Alternative commands cannot restore forward speed restricted by ToF. The 30-second independent parking deadline, 10 cm shell-gap target, normal gains, moving pursuit and operator controls remain unchanged.

This guard is deliberately scoped to staged close docking; it is not a general obstacle planner or a guarantee for all coarse approaches, sensor biases or real vehicle dynamics. The square-footprint regression demonstrates why clear start/end orientations do not imply a collision-free turn. The saved `parking_turn_collision.json` fixture must finish parking, not merely avoid contact by stopping indefinitely.

Parking-sweep validation on 2026-11-02: the fixed 264-case suite improved from 263 passes / one collision to 264 passes / zero collisions. Parking times were unchanged on the 263 paired successes. The 96 previously reserved cases passed on both versions; the rescued `holdout-140` case completed in 17.26 seconds. The separate recorded operator trace still passed but took 26.34 seconds instead of 20.72, reflecting the added turn-room maneuver. Local tests passed (47 Windows-compatible tests; six Linux deployment checks skipped locally), including the ToF override constraint and the original recorded-trace regression. See `experiments/parking-sweep-20261102/comparison.json`. On one local case under concurrent benchmark load, controller computation had a 0.94 ms 95th percentile and 2.70 ms observed maximum, excluding estimation, vision and communication; this is not a real-time guarantee.

Final heading alignment enters below 2.5 cm estimated position error. Position correction resumes only after 0.3 s above 4 cm, or immediately above 6 cm. A 2-degree heading deadband avoids repeated tiny corrections; completion requires a one-second estimated hold within 4 cm and 2 degrees. These internal thresholds do not change the independent 5 cm / 5 degree / 30 s score. Once complete, wheel commands stay zero until fresh leader odometry indicates motion; noisy poses alone do not restart parking. Observation freshness, uncertainty, proximity and operator-stop checks still run before the hold. Tests include a recorded manual-input replay of the 170.56 s parking timeout, plus position-spike and departure checks.

## Public NAS deployment

Automatic updates run in a separate Docker deployment container; see [deployment setup and operations](deploy/README.md). Push simulator changes to `UILPX` to trigger the build/test/health-check pipeline. Local commits alone do not deploy. Neither the application nor its updater requires a NAS host Python service or cron job.

The public demo is served at https://ece445.xpsxp.org from the US NAS. `web_server.py` is a separate WSGI transport; `server.py` retains Windows XInput for the local desktop. The public site starts in Keyboard mode. Visitors can choose Gamepad and use their own browser's standard-mapped controller (press a controller button once to expose it). Browser support and HTTPS are required for gamepads; keyboard and automatic scenarios remain available without a controller. RT/LT/left-stick/A/B/Start mappings are unchanged. See the [Gamepad API documentation](https://developer.mozilla.org/en-US/docs/Web/API/Gamepad_API/Using_the_Gamepad_API).

Each browser cookie owns an isolated in-memory simulation. Tabs in the same browser profile share that cookie; different browsers and private windows have independent experiments. Idle sessions expire after 20 minutes; at most 16 sessions are retained. Restarting the container clears sessions. Public exports retain a bounded recent history (1500 scored samples, 5000 measurements, 1500 manual-input samples); `history_limited` marks truncated-capable exports. The public app sends only simulated wheel commands and never connects to physical vehicles or reads a server-side controller.

Deploy from this directory using `docker compose up -d --build`. Gunicorn runs one process with eight threads because sessions are in memory. Do not increase its worker count without adding shared session storage or sticky routing. The container runs as an unprivileged user with a read-only root filesystem, bounded memory/CPU/processes and no added Linux capabilities. It publishes only `127.0.0.1:19445`; Cloudflare Tunnel on the same NAS forwards the public hostname to that loopback port. No NAS files or credentials are mounted into the simulator container. `PUBLIC_ORIGIN` must match the external HTTPS origin.

NAS deployment directory: `/vol2/1000/docker/ece445-simulator`. Check with `docker compose ps`, `docker compose logs --tail=50`, and `curl http://127.0.0.1:19445/healthz`. The existing XPN-US tunnel receives one additional hostname rule; existing services retain their routes. DNS is a proxied CNAME to that existing tunnel. Container restart policy is `unless-stopped`. Remove only the simulator hostname rule/DNS record and run `docker compose down` in this directory to withdraw the demo; other NAS services are independent.

Validation: `python -m unittest discover -s tests -q` and `node tests/test_browser_input.cjs`. Public transport tests cover per-browser isolation, bad analog input, cross-origin writes, inaccessible filesystem paths, session expiration/capacity, and bounded exports.
