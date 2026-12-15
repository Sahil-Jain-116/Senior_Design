# System design and validation

[Project overview](../README.md) · [Demo guide](demo.md)

## How the follower sees and moves

```mermaid
flowchart LR
    A["AprilTags on the lead car"] --> C["Follower camera"]
    C --> H["Host: estimate relative pose"]
    U["Four cross-car UWB ranges"] --> H
    E["Wheel travel from both cars"] --> H
    T["Front ToF sensors"] --> G["Close-range clearance"]
    H --> N["Choose a waypoint and steering command"]
    G --> N
    N --> M["ESP32-S3 wheel controller"]
    M --> D["Two DRV8874 drivers and motors"]
```

The host can assign either car as the follower. Vision provides a relative pose when tags are visible. At a distance, the controller accepts consistent radio ranges to approach the leader. At a predicted center-to-center separation of 650 mm or less, it carries the previous pose forward using both cars’ wheel travel and limits radio corrections. The front time-of-flight sensors measure near-field clearance. The center-to-center threshold and the final bumper-gap target use different reference points. [Field handoff and control decisions](https://github.com/UILPX/ECE445/blob/f9da6fe393328955f0bdb3ef978d4d265f86e602/integrated_robot/DEMO_HANDOFF.md)

## Test results

| Question | Method and result | Evidence |
| --- | --- | --- |
| How well did the encoders track a straight move? | A reverse command requested 500 mm. The laser reference moved 500 mm and the wheels reported 502.35 and 502.62 mm on that run. | [Laser and encoder capture](https://github.com/UILPX/ECE445/blob/f9da6fe393328955f0bdb3ef978d4d265f86e602/integrated_robot/evidence/2026-12-02/onboard-50cm-reverse-laser.json) |
| Can the radios estimate a bumper gap? | Four links were calibrated at five stationary positions along one straight lane. At a sixth position, the estimate was 538.15 mm against a 515.94 mm reference derived from wheel travel and the initial ToF measurement. This checks one alignment and one held-out distance. | [Calibration measurements and fit](https://github.com/UILPX/ECE445/blob/f9da6fe393328955f0bdb3ef978d4d265f86e602/integrated_robot/evidence/2026-12-02/uwb-aligned-lane-calibration.json) |
| Did the follower reach the 100 mm parking target? | In an earlier powered approach starting at 250 mm, ruler readings at rest were 178 mm left and 187 mm right. The December 3 field handoff reports improved following and offline regression coverage. A measured repeat with the latest controller remains open. | [Physical ruler check](https://github.com/UILPX/ECE445/blob/f9da6fe393328955f0bdb3ef978d4d265f86e602/integrated_robot/evidence/2026-12-02/20261202-023534/ruler.json) · [Field handoff](https://github.com/UILPX/ECE445/blob/f9da6fe393328955f0bdb3ef978d4d265f86e602/integrated_robot/DEMO_HANDOFF.md) |

## Motor-driver bring-up

![Motor controller, gearmotor and test leads on the bench](images/motor-bench.webp)

One motor channel produced no output. Swapping the motor plugs while keeping the encoder wiring fixed showed that both motors ran through J9 and neither ran through J10. The fault stayed on the controller board.

| Check | Observation |
| --- | --- |
| Output path | The U3 output leads had continuity to J10. Resistance across the unplugged motor connector was 25 MΩ. |
| Charge pump | The working channel measured +5 V across C6. The suspect channel measured −0.11 V across C11. |
| Repair and retest | Replacing U3 restored +5 V across C11. Four unloaded 350 ms pulses produced motion in both directions. At about 30% duty the encoder registered −300 and +264 counts. |

The bench record includes the swap procedure, electrical readings and retest logs. [Bench evidence](https://github.com/UILPX/ECE445/blob/f9da6fe393328955f0bdb3ef978d4d265f86e602/firmware/evidence/newboard-2026-12-01/BENCH_PROGRESS.md)
