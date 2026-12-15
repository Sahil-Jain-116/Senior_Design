# Leader–Follower Robot Testbed

**University of Illinois Urbana-Champaign · ECE 445 Senior Design · Fall 2026 · Team 55**  
Xiuping Liu · Sahil Jain · Yuxiang Xing

Two differential-drive robots take turns leading and following. The follower uses AprilTags to find the leader, ultra-wideband (UWB) radio to estimate their separation, and wheel encoders to keep tracking when tags leave the camera’s field of view. The final approach targets a **100 mm bumper gap**. In the documented 250 mm approach trial, the robot stopped at **178 mm on the left and 187 mm on the right**. The revised controller still needs a repeat with physical gap measurements.

| Assembled robot | Electronics inside the chassis |
| :---: | :---: |
| ![White robot with front sensor openings and a side AprilTag](docs/images/assembled-robot.webp) | ![Populated controller PCB installed between the drive wheels](docs/images/controller-board.webp) |
| Front camera, dual time-of-flight sensors and chassis-mounted tags | Four-layer ESP32-S3 controller with dual DRV8874 motor drivers |

[Faculty handout (PDF)](https://github.com/UILPX/ECE445/blob/UILPX/integrated_robot/ECE445_Team55_Faculty_Handout.pdf) · [System design and test results](docs/system-and-validation.md) · [Run the demo](docs/demo.md)

## Explore the project

| To review | Start here |
| --- | --- |
| Proposal and design review | [Request for approval](ECE_445_RFA_Heterogeneous_Multi_Robot_Testbed.docx) · [October design review (PDF)](design-review/ECE445_Design_Document_2026-10-02.pdf). The proposal describes a three-robot platform. The field build documented here uses two. |
| Electrical design | [v0.4 KiCad project](https://github.com/UILPX/ECE445/blob/UILPX/Robot_V1/v0.4/Robot_V1.kicad_pro) · [Schematic (PDF)](https://github.com/UILPX/ECE445/blob/UILPX/Robot_V1/v0.4/review/Schematic.pdf) · [PCB layers (PDF)](https://github.com/UILPX/ECE445/blob/UILPX/Robot_V1/v0.4/review/PCB_Layers.pdf) · [PCB wiring and bench guide (中文)](XP%20Liu%E2%80%98s%20work/Robot_V1/v0.4/PCB_GUIDE_zh.md) |
| Mechanical design | [M13 chassis, STEP assembly and print files](https://github.com/UILPX/ECE445/tree/UILPX/Robot_V1/v0.4/mechanical/minimal_chassis_v13) |
| Firmware and controls | [Motor board](https://github.com/UILPX/ECE445/blob/UILPX/integrated_robot/esp32bot/esp32bot.ino) · [Camera](https://github.com/UILPX/ECE445/blob/UILPX/integrated_robot/esp32cam/esp32cam.ino) · [Host control station](https://github.com/UILPX/ECE445/blob/UILPX/integrated_robot/README.md) · [Simulator](https://github.com/UILPX/ECE445/blob/UILPX/simulator/README.md) |
| Physical testing | [Motor-driver diagnosis](docs/system-and-validation.md#motor-driver-bring-up) · [Sensor calibration and drive trials](docs/system-and-validation.md#test-results) |
| Demo and setup | [Setup and offline test instructions](docs/demo.md) · [December 3 field handoff](https://github.com/UILPX/ECE445/blob/UILPX/integrated_robot/DEMO_HANDOFF.md) |

`main` is the course archive and project overview. The working field software lives on [the UILPX branch](https://github.com/UILPX/ECE445/tree/UILPX). The [October v0.3 design baseline](Robot_V1/v0.3/) and [earlier repository guide](https://github.com/UILPX/ECE445/blob/27ee60d033cef88f00cfe7457011b64691ccfd92/README.md) are available for design history.

## Team and project records

| Team member | Work documented in this repository |
| --- | --- |
| Xiuping Liu | [Hardware and integration collection](XP%20Liu%E2%80%98s%20work/README.md): controller PCB, sensor interfaces, chassis, bench validation and two-car integration. |
| Sahil Jain | [Lab notebook](Lab%20Notebooks/sahil/LabNotebook.md): Wi-Fi joystick control, encoder experiments, AprilTag distance and bearing tests. |
| Yuxiang Xing | [Controller and camera work](Lab%20Notebooks/yuxiang): host-side control, robot Wi-Fi sketches and AprilTag steering experiments. |

For the Wi-Fi experiments under `Lab Notebooks/`, copy the adjacent `lab_wifi.example.h` to `lab_wifi.h` and enter the SSID and password for your own test network. The integrated robot uses the `wifi_credentials.h` template in its setup guide.
