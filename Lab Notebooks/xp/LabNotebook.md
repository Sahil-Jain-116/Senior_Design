# XP Liu | ECE 445 individual lab notebook

**Team 55 · Fall 2026 · Multi-Robot Cooperative Localization and Communication Testbed**

I worked on the controller PCB, power distribution, mechanical layout, camera pipeline and follower software. I assembled this retrospective on December 10 from design files, commits, my November 4 progress report and bench captures. A week heading gives the available date range. Where a session has a dated measurement, I give the date and test conditions. The earliest weeks also draw on [Sahil's project notes][sahil] and [Yuxiang's project notes][yuxiang].

## August 24–30 | Choosing the project

**Objective.** Find a project that would let us test cooperation between mobile robots.

I proposed the project idea that Sahil, Yuxiang and I chose to pursue. The initial use case was moving a solar panel with multiple robots. That raised a question that carried through to the final prototype: when one robot moves, how can a second robot estimate its position and heading relative to the first? Both teammates identify the original idea as mine. [Team formation record][yuxiang]

## August 31–September 6 | Defining the testbed

**Objective.** Turn the idea into a request for approval that explained what the team could build and measure.

Sahil prepared the initial draft for Yuxiang and me to review. The early project document describes a scaled multi-robot docking testbed. The surviving versions help trace the change from the solar-panel application to a general indoor localization and communication testbed. My individual edits that week cannot be recovered from the shared document. [Early RFA](../../source-documents/ECE_445_RFA_Scaled_Multi_Robot_Docking_Testbed.docx) · [Scope revision](../../source-documents/README_RFA_legacy.txt)

## September 7–13 | Approval and CAD

**Objective.** Complete the individual STM32 board design in KiCad. I completed the full CAD exercise, from drawing the schematic through placing the components and routing the PCB. I saved both the schematic and the finished board layout. The team also received project approval that week. [My schematic](../../STM32_CAD/STM32_CAD.kicad_sch) · [My PCB layout](../../STM32_CAD/STM32_CAD.kicad_pcb) · [Team chronology][yuxiang]

## September 14–20 | PCB design and the project proposal

**Objective.** Prepare a board for the soldering exercise and define the robot project in the team proposal.

Both teammates credit me with the board design in their entries for this week. Yuxiang and Sahil worked on programming the board. Sahil also prepared the team's first proposal draft. The dated accounts give us a division of work, but do not identify the board revision or document an electrical test I personally ran that week. [Sahil's entry][sahil] · [Yuxiang's entry][yuxiang]

## September 21–27 | Team contract

**Objective.** Agree on who would own each part of the robot. Sahil circulated the first team contract draft. I took responsibility for the controller PCB and power circuitry, component selection, and the vehicle's mechanical layout. My software responsibilities covered the camera and network setup, the simulator, and the follower's control software. My November progress report records how I carried out that division of work. [Team contract chronology][sahil] · [My progress report, §1.2][ipr]

## September 28–October 4 | Design document

**October 2.** I edited the team's design document. The saved Word revision names me as the last editor at 11:55 p.m. Champaign time. Two open questions were how the operator would drive the leader and how the follower would locate it. These required separate interfaces for motor commands and relative-position measurements. The October 2 document preserves the design at review time. [Design document](../../design-review/ECE445_Design_Document_2026-10-02.docx) · [Design-review context][yuxiang]

## October 5–11 | Releasing the first controller PCB

**October 5.** I revised the v0.3 controller schematic around the ESP32-S3-N16, two motor drivers and a supervised motor-enable path. A board reset or loss of control power had to leave the drive in a predictable state. I separated the dense schematic sheets and recorded the power-off cases and subsystem checks before routing. [Schematic revision][schematic] · [Simulation and power-off review][poweroff]

**October 8.** I completed routing, changed connector orientation and added two camera expansion connections. I exported the Gerbers, drill files and paste stencil for the first five-board prototype run. The 100 × 100 mm, two-layer board used external wired power converters. The release established what the fabricator could build. Electrical behavior still needed bench verification. [PROTO1 fabrication release][proto1]

## October 12–18 | Reconciling the parts needed to build the robot

**October 13.** I merged the PROTO1 design into the shared project and reconciled the parts list against purchase records, self-service inventory and supplier carts. The audit covered the battery, motor and encoder, wiring, power components, cameras and UWB modules. This let us separate stock we could collect from parts still awaiting procurement. Sahil and Yuxiang used the ordered motors in the breadboard test and observed channel-A encoder pulses over a 2–6 V motor-supply sweep. Their test gave the board team an independent check on motor and encoder wiring. [Hardware merge][merge] · [Motor test account][yuxiang]

## October 19–25 | Making the board easier to assemble

**October 22.** I prepared placement mats, a wiring guide and inspection instructions for PROTO1. For v0.4 I enlarged pads for hand soldering, made test points and headers accessible, and provided room for the power modules. That increased the board to 140 × 120 mm and four layers. The v0.4 pre-fabrication review dated October 22 cleared manufacturing consistency checks and left power sequencing and loaded operation for bench tests. Figure 1 shows the resulting layout. [Assembly guide revision][assembly] · [Pre-fabrication review](../../XP%20Liu%E2%80%98s%20work/Robot_V1/v0.4/review/preflight/Report.txt)

![v0.4 controller PCB top view](../../XP%20Liu%E2%80%98s%20work/Robot_V1/v0.4/review/PCB_Top.png)

**Figure 1.** Top view of the 140 × 120 mm PROTO2 controller. The larger footprint gave me room to bring power modules, connectors and probe points onto one board.

## October 26–November 1 | Checking board connectivity and power sensing

**October 29.** I compared the schematic nets with the PCB pads. All 406 mainboard pads and 42 UWB adapter pads matched. The normal KiCad rule settings reported zero errors or missing connections. Enabling additional warnings exposed footprint-name warnings and five small track-to-via endpoint warnings. I recorded these for review. I also checked the UWB module orientation and prepared a two-up adapter panel and a separate top stencil. [Individual progress report, §§2.2–3.1][ipr] · [UWB carrier files](../../XP%20Liu%E2%80%98s%20work/Robot_V1/UWB_Carrier)

For the battery-sense circuit, the two 100 kΩ resistors in parallel give 50 kΩ. At the maximum battery voltage the predicted ADC input was

**(1)** V_ADC = 8.4 V × 50 kΩ / (200 kΩ + 50 kΩ) = **1.68 V**.

The resistor-tolerance sweep gave 1.653–1.707 V. The 38 simplified circuit checks passed. A separate vendor simulation failed to converge. An assembled-board measurement against a meter was still needed to quantify ADC error. [Calculations and test results][ipr]

## November 2–8 | A corner collision in simulation and the first camera preview

**November 2–3.** I reproduced a parking case where the follower cleared the leader before and after a turn but clipped it with a corner during the turn. I changed the controller to check the area swept by the chassis and to move for clearance before turning. On the same 264 simulated cases, the old controller had one collision and the revised controller had zero. The maneuver cost time on one replay, from 20.72 s to 26.34 s. A separate set of 48 seeded demo runs passed with a mean parking time of 7.13 s. [Controller change][sweep] · [Comparison table in §3.2][ipr]

**November 4.** I demonstrated an ESP32 camera and a phone-camera preview. The phone stream ran at 1280 × 720 and approximately 30 frames/s. I packaged the Wi-Fi video bridge for another Windows computer. The preview established that frames reached the operator. Camera calibration and closed-loop control of the robot were still pending. On the mechanical side, the printed M07B base exposed two fit problems at the board clips and motor mounts. I recorded both in my progress report. [Camera bridge][bridge] · [Progress demo and M07B layout][ipr]

## November 9–15 | Making camera and hardware work reproducible

**November 10–11.** I packaged the ESP32-CAM firmware, AprilTag tools and English setup instructions so another team member could reproduce the camera setup. I then checked in the v0.4 hardware, mechanical models, verification files and my progress report. The report was dated November 4 and describes earlier work, including the October 29 PCB checks. The November 11 commit records when the package was shared. [Camera tools][camera] · [Hardware and report package][package]

## November 16–22 | Bringing up the bare mainboard

**November 19–20.** I ran the ESP32-S3 from an external current-limited supply with motors and peripherals disconnected. Before network tests I measured 0 V from TP5 to TP6. I verified startup, serial commands, software reset and Wi-Fi echo traffic. All 250 UDP echo payloads matched. When the hotspot returned, the board received a new DHCP address and the checker timed out at the old one. A separate check at the new address verified recovery. The distinction mattered for the field setup because a host timeout alone did not identify which side had failed. [Bench measurements](../../XP%20Liu%E2%80%98s%20work/firmware/mainboard_network_test/BENCH_RESULTS.md) · [Original captures](../../XP%20Liu%E2%80%98s%20work/firmware/evidence/README.md)

## November 23–29 | Revising the chassis and tag mounts

**November 24–25, from local CAD file dates.** I worked through chassis revisions M09–M12. In M12 the removable shell locks at the front and rear, while the four 65 mm tag squares stay on carriers attached to the chassis. Removing the cover for service therefore preserves the tag locations used for pose estimation. I checked sensor sight lines and the shell removal path in CAD. With the keys removed, the shell cleared 15 sampled positions over a 100 mm lift. The outer white tag margin was partly obscured at some oblique views, leaving camera coverage to verify on the robot. Figure 2 shows the assembly. [M12 design and fit checks](../../XP%20Liu%E2%80%98s%20work/Robot_V1/v0.4/mechanical/minimal_chassis_v12/README.md)

![M12 vehicle assembly and tag locations](../../XP%20Liu%E2%80%98s%20work/Robot_V1/v0.4/mechanical/minimal_chassis_v12/vehicle/M12_review.png)

**Figure 2.** M12 CAD review. The camera and ToF openings are in the shell. The chassis carries the tags and their reference geometry.

## November 30–December 6 | Isolating hardware faults and testing two-car parking

**December 1 · Motor-channel isolation.** With both wheels raised, I commanded J9 and J10 separately at 76/255 duty for 350 ms in each direction. I then swapped only the two motor-power plugs and left the encoder wiring fixed. Table 1 shows why I narrowed the fault to the J10 drive path. Each motor/encoder assembly produced counts on J9, while J10 produced none with either assembly. Resoldering the suspected U3 connection did not restore movement in the immediate retest. [Bench setup, swap and retest][bench]

**Table 1.** Encoder deltas in counts, including coast. Each pair is direction 0 / direction 1.

| Motor-power connection | J9 command | J10 command |
| --- | --- | --- |
| Before controlled swap | J13 encoder +514 / −474 | Both encoders 0 / 0 |
| After controlled swap | J12 encoder +517 / −491 | Both encoders 0 / 0 |

**December 1 · UWB.** I exchanged the complete J14/J15 module connections. The known anchor worked on either mainboard port. The silent serial interface moved with its module/carrier/harness. With a replacement module configured as tag 0 and the other as anchor 7, both ends produced 201 range reports in 20 s. The median was 75 cm at an estimated physical separation of 30 cm. This demonstrated two-way communication and exposed a range discrepancy worth checking on a measured baseline. [Paired-ranging capture and configuration][bench]

**December 2–3 · Docking.** I started a stationary-leader run at a 25 cm bumper gap with a 10 cm target. At the stop, the two ruler readings were 17.8 and 18.7 cm. Their mean was 18.25 cm, leaving the follower 8.25 cm short of its required travel. The camera went from two rear tags to one and then lost both before the follower reached the target. I revised the transition so that recent visual pose, encoders, UWB and qualified ToF readings could carry the final approach through a brief loss of tags. Replaying that run exercised the revised alignment logic. The physical result for that specific run remains 18.25 cm. [Field measurements and replay](https://github.com/UILPX/ECE445/blob/3d800290a7da01d1dc20cbcc3c9cc159236547e0/integrated_robot/DEMO_HANDOFF.md) · [Follow-controller checkpoint][field]

For the final presentation I reviewed slides and provided narration. Sahil assembled the first slide draft and edited the video. [Presentation division of work][sahil]

## December 7–10 | Reporting final performance

**December 7–9.** I helped finalize the presentation and checked the team's reported performance against the earlier trials. The operator and follower videos are dated December 7, and the final report PDF is dated December 9. The team reported that the follower met its commanded **travel-distance** target in 8 of 10 indoor trials and 6 of 10 rough-ground trials. A later demonstration reached approximately 10 cm parking separation. Those are separate experiments. We built two vehicles, so the original three-vehicle formation requirement remained untested. [Final presentation work][sahil] · [Earlier measured docking run][field]

**December 10.** Reconstructed the dated entries and linked the design and test evidence for checkout.

[sahil]: https://github.com/UILPX/ECE445/blob/319fb5a/Lab%20Notebooks/sahil/LabNotebook.md
[yuxiang]: https://github.com/UILPX/ECE445/blob/319fb5a/Lab%20Notebooks/yuxiang/Yuxiang_Xing_ECE445_Lab_Notebook.md
[schematic]: https://github.com/UILPX/ECE445/commit/c3227a5
[poweroff]: https://github.com/UILPX/ECE445/commit/940e723
[proto1]: https://github.com/UILPX/ECE445/commit/e811a18
[merge]: https://github.com/UILPX/ECE445/commit/572cf41
[assembly]: https://github.com/UILPX/ECE445/commit/5e194e5
[ipr]: ../../XP%20Liu%E2%80%98s%20work/individual-progress-report-2026-11-04/report-text.txt
[sweep]: https://github.com/UILPX/ECE445/commit/791732e
[bridge]: https://github.com/UILPX/ECE445/commit/c8aa0a6
[camera]: https://github.com/UILPX/ECE445/commit/9d0b339
[package]: https://github.com/UILPX/ECE445/commit/102a11b
[bench]: ../../XP%20Liu%E2%80%98s%20work/firmware/evidence/newboard-2026-12-01/BENCH_PROGRESS.md
[field]: https://github.com/UILPX/ECE445/commit/f9da6fe
