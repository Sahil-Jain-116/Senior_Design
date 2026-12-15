#!/usr/bin/env python3
"""Create the application-neutral ECE 445 RFA while preserving the DOCX layout."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile
from xml.sax.saxutils import escape


SOURCE = Path(
    "/home/xp/.codex/attachments/b13dcd56-20f7-4e78-ad89-ecf40403230b/"
    "ECE_445_RFA_Scaled_Multi_Robot_Docking_Testbed.docx"
)
OUTPUT = Path(__file__).resolve().parents[1] / (
    "ECE_445_RFA_Heterogeneous_Multi_Robot_Testbed.docx"
)


REPLACEMENTS = {
    "Scaled Multi-Robot Relative Docking and Sensor Fusion Testbed for Solar Installation":
        "Heterogeneous Multi-Robot Cooperative Localization and Communication Testbed",
    "Utility-scale photovoltaic installation is a sequential workflow in which specialized robots may transport and stage panels, install them, and fasten them to tracker structures. These tasks are spatially coupled. A transport robot must stop at a repeatable pose from which an installation robot can retrieve a panel, while a fastening robot must reach a different pose on the opposite side of the tracker. If a supporting robot stops too far from its assigned pose or with the wrong heading, the next operation cannot begin reliably. In a multi-robot system, final relative docking accuracy is therefore as important as general path following.":
        "Industrial environments such as data centers, warehouses, and construction sites increasingly use multiple mobile robots with different chassis and task roles. These robots must share a constrained workspace containing racks, walls, narrow aisles, and temporary obstacles. Each robot must estimate its own motion and the relative pose of nearby teammates, exchange pose and status information, navigate to assigned waypoints, and meet at repeatable relative poses for cooperative tasks. Localization error, delayed or lost messages, and sensor occlusion can otherwise cause missed task handoffs or collisions.",
    "Testing sensing and coordination methods directly on full-scale construction robots is costly, slow, and potentially hazardous. In addition, no single positioning technology is ideal in all field conditions. Vision can provide accurate relative pose but is sensitive to lighting and occlusion. LiDAR is useful for geometry and obstacle detection but does not automatically identify another robot. Wheel odometry and inertial measurements update quickly but drift over time. Wireless ranging can remain available during visual occlusion but may be biased by multipath and antenna geometry. A controlled, scaled testbed is needed to measure these effects and determine which sensor combinations most efficiently produce precise and repeatable docking.":
        "Testing sensing and coordination methods directly on full-scale service robots is costly, slow, and potentially hazardous. No single positioning or communication technology is ideal in every indoor environment. Vision can identify robots and landmarks but is sensitive to lighting and occlusion. LiDAR provides obstacle geometry but can be ambiguous in repeated aisles. Wheel odometry and inertial measurements update quickly but drift. Wireless ranging can remain available during visual occlusion but may be biased by multipath, while Wi-Fi messages can be delayed or lost. A controlled, scaled testbed is needed to measure these effects and determine which sensor and communication strategies produce reliable cooperative navigation.",
    "We propose an independently developed, scaled three-robot testbed that represents a coordinated solar-installation crew. Robot A represents the primary installation robot and will use a larger tracked chassis. Robots B and C will use identical two-wheel differential-drive chassis based on the ECE 110 vehicle platform. Robot B represents a panel transportation and staging unit that docks behind A. Robot C represents a fastening unit that docks at a parameterized pose beside A and on the opposite side of a tracker row. Small 3D-printed photovoltaic panels will be carried by B to reproduce the mass, visibility, and occlusion effects of the intended workflow; the project will not include a panel-lifting mechanism.":
        "We propose an independently developed, scaled three-robot testbed for cooperative navigation in a reconfigurable indoor field. Robot A will use a larger tracked chassis, while Robots B and C will use two-wheel differential-drive chassis based on the ECE 110 vehicle platform. This creates a heterogeneous team without tying the system to one commercial application. Removable walls, rack-like structures, narrow aisles, and payload fixtures will reproduce the visibility, multipath, and traffic constraints found in data centers, warehouses, and other structured industrial spaces. The project will focus on localization, communication, navigation, and safe coordination rather than task-specific manipulation.",
    "The formation geometry will not be hard-coded. The laptop will select a formation preset containing the desired relative x-position, y-position, and heading of B and C with respect to A. When A stops, it will broadcast a stop event and the selected formation information over Wi-Fi. B and C will then estimate their relative poses locally, approach their assigned positions, perform low-speed final alignment, remain stationary for a defined settling interval, and report that docking is complete. The nominal rear docking clearance for B will be 10 cm between vehicle bodies.":
        "The laptop will load a known obstacle layout, assign waypoint or rendezvous poses, and start each experiment. Every robot will broadcast timestamped pose, motion state, and health messages over Wi-Fi. B and C will estimate their poses locally, use shared teammate state to coordinate passage through constrained areas, avoid obstacles, and approach assigned waypoints. A parameterized rendezvous mode will command B and C to stop at desired relative x-position, y-position, and heading with respect to A, providing a repeatable precision test without hard-coding one formation or application.",
    "Each follower will carry the same modular sensor suite so that software can enable or disable individual measurements without changing the mechanical platform. We will first characterize the measurement error of each sensor under static and controlled-motion tests. We will then compare single-sensor and fused localization configurations during ideal docking trials. Finally, we will evaluate selected non-ideal conditions, initially including changed illumination and partial visual-marker occlusion. Uneven surfaces, reduced traction, and additional tracker-induced occlusions will be investigated as time permits.":
        "Each follower will carry the same modular sensor suite so that software can enable or disable individual measurements without changing the mechanical platform. We will first characterize sensing and network performance under static and controlled-motion tests. We will then compare single-sensor and fused localization configurations during waypoint navigation and rendezvous trials. Finally, we will evaluate changed illumination, partial marker occlusion, blocked lines of sight, and communication interruption. Uneven surfaces, reduced traction, and denser obstacle layouts will be investigated as time permits.",
    "All course hardware and software will be developed independently for this project. No Libra Robotics product, hardware, software, or proprietary dataset will be reused. The testbed is intended to investigate a technical problem relevant to coordinated solar-installation robots, not to reproduce a commercial robot at full scale.":
        "All course hardware and software will be developed independently for this project. No employer product, hardware, software, or proprietary dataset will be reused. The testbed is intended to investigate general cooperative localization and communication methods, not to reproduce any commercial robot or application at full scale.",
    "The laptop selects a formation preset and starts an experiment while recording all sensor and ground-truth data.":
        "The laptop loads the obstacle layout, assigns waypoint and optional rendezvous poses, and starts synchronized logging.",
    "Robot A follows a commanded route through the scaled tracker field and stops at an installation position with a selected final heading.":
        "Robot A follows a commanded route through the field, while B and C receive task goals rather than continuous motor commands.",
    "Robot A broadcasts a leader-stopped event and the active formation preset.":
        "Each robot broadcasts timestamped pose, velocity, task state, and health messages over Wi-Fi.",
    "B and C perform a coarse approach using the enabled relative-position sensors and their local odometry.":
        "B and C fuse onboard measurements, follow collision-free routes through the known map, and react locally to detected obstacles.",
    "Inside the final docking region, B and C reduce their speed to approximately 5 cm/s and perform precision alignment.":
        "At a waypoint or rendezvous region, B and C reduce speed to approximately 5 cm/s and perform precision alignment.",
    "Each follower remains in a settling state until its measured velocity is near zero for at least one second, then reports completion.":
        "Each robot reports completion only after its velocity remains near zero for at least one second and its pose estimate is valid.",
    "The laptop computes final position and heading error from an independent overhead ground-truth system.":
        "The laptop compares trajectories with independent overhead ground truth and evaluates localization, network, navigation, and rendezvous performance.",
    "If an obstacle, communication loss, or invalid localization estimate is detected, the affected follower enters a local safe-stop state.":
        "If an unexpected obstacle, stale teammate state, communication timeout, or invalid localization estimate is detected, the affected robot enters a local safe-stop state.",
    "Subsystem 1: Robot Platforms and Configurable Formation Manager":
        "Subsystem 1: Heterogeneous Robot Platforms and Mission Manager",
    "Robot A will use an existing, personally owned tracked chassis and its existing drive controller. The course project will add only the interfaces and passive targets needed for coordination: AprilTag targets, LiDAR-detectable geometric or reflective targets, UWB anchor nodes, and a Wi-Fi communication bridge. A will serve as the moving reference robot and will announce when it has stopped.":
        "Robot A will use an existing, personally owned tracked chassis and drive controller. The course project will add the interfaces needed for coordination: AprilTag targets, LiDAR-detectable geometric or reflective targets, UWB nodes, and a Wi-Fi communication bridge. A will act as a heterogeneous team member and moving reference, broadcasting its motion state and responding to mission-level commands.",
    "Robots B and C will use identical differential-drive chassis. The current candidate is the ECE 110/SparkFun Shadow-style chassis; the exact chassis, motors, and encoder part numbers will be confirmed based on availability. Both followers will carry the same electronics, sensor mounts, 3D-printed payload fixtures, and software. Formation presets will specify a desired relative pose (x, y, and yaw) for each follower instead of assigning one fixed arrangement.":
        "Robots B and C will use differential-drive chassis. The current candidate is the ECE 110/SparkFun Shadow-style chassis; exact chassis, motors, and encoders will be confirmed based on availability. Both will carry the same core electronics and software so experiments remain comparable, while interchangeable payload and sensor mounts represent different task roles. Mission files will specify map waypoints and optional relative rendezvous poses instead of one fixed arrangement.",
    "3D-printed photovoltaic panel models, tracker rows, sensor mounts, and modular obstacles":
        "3D-printed payload fixtures, rack-like walls, sensor mounts, and modular obstacles",
    "Subsystem 2: Relative Perception and Sensor Evaluation":
        "Subsystem 2: Cooperative Localization, Obstacle Perception, and Sensor Evaluation",
    "Each follower will simultaneously carry multiple sensor types. Individual sensors can be enabled or disabled in software, allowing matched experiments on the same chassis. The planned comparison includes camera-based AprilTag pose estimation, 2D LiDAR geometry, UWB range measurements, wheel odometry, inertial measurements, and short-range time-of-flight sensing.":
        "Each follower will simultaneously carry multiple sensor types. Individual measurements can be enabled or disabled in software, allowing matched experiments on the same chassis. The planned comparison includes camera-based AprilTag landmark and teammate pose estimation, 2D LiDAR scan matching and obstacle detection, UWB peer-range measurements, wheel odometry, inertial measurements, and short-range time-of-flight sensing.",
    "Visual target: AprilTag mounted on the rear and side of Robot A":
        "Visual targets: unique AprilTags on each robot and at selected fixed map landmarks",
    "Wireless ranging: Qorvo DWM3001CDK UWB development boards; two anchors on A and one tag on each follower":
        "Wireless ranging: Qorvo DWM3001CDK UWB development boards distributed across robots and selected fixed reference points",
    "Short-range docking: two ST VL53L4CD time-of-flight sensors on the front of each follower":
        "Short-range obstacle and rendezvous sensing: two ST VL53L4CD time-of-flight sensors on each follower",
    "The UWB subsystem will primarily provide a robust distance constraint during approach or visual occlusion. It will not be assumed to provide sub-centimeter final docking by itself. During the final 10–50 cm of approach, the visual pose estimate, dual short-range ToF measurements, encoders, and IMU will provide the principal alignment information. Two front-mounted ToF sensors will also allow the controller to estimate relative angle from the difference between their readings when facing a planar target on A.":
        "UWB will primarily provide robust range constraints when vision is occluded and will not be assumed to provide precise pose by itself. LiDAR, fixed and robot-mounted AprilTags, encoders, and IMU will provide the principal localization information. During the final 10-50 cm of a rendezvous, visual relative pose and dual ToF measurements will support alignment; the difference between the two ToF readings can estimate relative angle when facing a planar robot or obstacle surface.",
    "Subsystem 3: Onboard Computing, Fusion, and Docking Control":
        "Subsystem 3: Onboard Computing, Sensor Fusion, and Navigation Control",
    "Each follower will use a Raspberry Pi 5 (4 GB) as its onboard high-level computer. The Pi will process camera and LiDAR data, read UWB measurements, run ROS 2 nodes, estimate relative pose, and execute the docking state machine. Encoder and IMU measurements will be fused with relative sensor measurements using an extended Kalman filter or an equivalent lightweight estimator.":
        "Each follower will use a Raspberry Pi 5 (4 GB) as its onboard high-level computer. The Pi will process camera and LiDAR data, read UWB measurements, run ROS 2 nodes, estimate planar pose in a known map, exchange teammate state, and execute the navigation state machine. Encoder and IMU measurements will be fused with landmark, scan-matching, and peer-relative measurements using an extended Kalman filter or equivalent lightweight estimator.",
    "The high-level state machine will include FOLLOW, WAIT_FOR_STOP, COARSE_APPROACH, VISUAL_ALIGN, FINAL_CREEP, SETTLE, DOCKED, and SAFE_STOP states. The target relative pose will be supplied through parameters, allowing B to dock behind A and C to dock at either side of A for different tracker configurations. The followers will perform all safety-critical stopping locally rather than relying on continuous motor commands from the laptop.":
        "The high-level state machine will include IDLE, NAVIGATE, YIELD, RENDEZVOUS_APPROACH, FINAL_ALIGN, SETTLE, GOAL_REACHED, and SAFE_STOP states. Map goals and optional relative rendezvous poses will be supplied through parameters, allowing the same hardware to demonstrate independent waypoint travel, coordinated aisle use, and multiple team formations. During rendezvous, a follower will first rotate toward the target region when the initial heading error is large, then drive toward a continuously updated target pose while applying differential-steering corrections, and finally perform a low-speed position and heading adjustment. The Raspberry Pi will compute desired linear and angular velocities, while the custom PCB will execute closed-loop wheel-speed control. Motor deadband and static-friction feedforward terms will be experimentally calibrated for each chassis. Velocity and curvature commands will be saturated, and the staged pose controller will operate only inside a verified obstacle-free approach region. Safety-critical stopping will occur locally rather than relying on continuous commands from the laptop.",
    "Subsystem 5: Independent Ground-Truth and Experiment System":
        "Subsystem 5: Reconfigurable Field and Independent Ground-Truth System",
    "Primary test area: modular 3 m x 3 m layout, expandable toward 5 m x 5 m if space and camera coverage permit":
        "Primary test area: modular 3 m x 3 m known-map layout, expandable toward 5 m x 5 m if space and camera coverage permit",
    "Environment: three short tracker rows with removable 3D-printed obstacles and adjustable surface sections":
        "Environment: removable rack-like walls, narrow aisles, movable obstacles, and adjustable surface sections",
    "A laptop will run the experiment manager, formation-preset interface, ROS 2 visualization, overhead ground-truth processing, synchronized data logging, and offline analysis. It will not close the low-level motor-control loop. Analysis scripts will compare estimated and ground-truth trajectories and report bias, root-mean-square error, 95th-percentile error, update rate, dropout rate, final docking error, settling time, and trial success rate for each sensor configuration.":
        "A laptop will run the mission interface, ROS 2 visualization, overhead ground-truth processing, synchronized logging, and offline analysis. It will not close the low-level motor-control loop. Analysis scripts will compare estimated and ground-truth trajectories and report localization bias, RMSE, 95th-percentile error, sensor update and dropout rates, Wi-Fi round-trip latency and packet delivery ratio, obstacle clearance, goal error, completion time, and trial success rate.",
    "Phase 1: Static Sensor Characterization":
        "Phase 1: Sensor and Network Characterization",
    "Place the robots at surveyed relative poses throughout the operating range. Measure the bias, noise, update rate, and dropout behavior of AprilTag vision, LiDAR, UWB, and short-range ToF sensing before allowing any sensor to control motion.":
        "Place robots and landmarks at surveyed poses throughout the field. Measure bias, noise, update rate, and dropout behavior for vision, LiDAR, UWB, and ToF sensing. Measure Wi-Fi round-trip latency, packet delivery ratio, and stale-message detection before coordinated motion tests.",
    "Phase 2: Ideal Single-Follower Docking":
        "Phase 2: Single-Robot Localization and Obstacle Navigation",
    "Use B to evaluate individual sensors and candidate fusion configurations on a level surface with controlled lighting and an unobstructed view of A. Test multiple initial positions and multiple final headings of A.":
        "Use B to evaluate individual sensors and candidate fusion configurations on a level surface with controlled lighting. Test multiple initial poses, waypoint routes, final headings, and repeatable obstacle layouts before adding inter-robot traffic. Controller tests will include a target initially beside or behind the follower, a moving target at several speeds and turn rates, a target that stops unexpectedly, and a blocked direct approach. The robot shall respect configured speed and curvature limits and stop or request a new route when direct pursuit is unsafe.",
    "Phase 3: Three-Robot Configurable Formations":
        "Phase 3: Three-Robot Communication and Coordination",
    "After B can dock reliably, duplicate the hardware and software on C. Demonstrate at least three parameterized formation presets, including B behind A and C on the opposite side of a tracker row.":
        "After B can navigate reliably, duplicate the core hardware and software on C. Demonstrate simultaneous pose and status exchange, coordinated passage through constrained aisles, and at least three parameterized waypoint or rendezvous configurations using all three robots.",
    "Repeat the most informative sensor configurations under changed illumination and partial visual-marker occlusion. If time permits, add uneven or low-traction surface sections, tracker-induced line-of-sight obstruction, and additional payload configurations.":
        "Repeat the most informative configurations under changed illumination, partial marker occlusion, blocked line of sight, a moved obstacle, and a temporary communication interruption. If time permits, add uneven or low-traction surfaces, denser layouts, and additional payload configurations.",
    "In ideal indoor conditions, at least one fused sensor configuration shall allow B and C to reach any of at least three commanded relative formation poses after A stops. After a one-second settling interval, the final planar position error shall be less than 1.0 cm and the absolute heading error shall be less than 2.0 degrees in at least 9 of 10 trials for each follower.":
        "In ideal indoor conditions, at least one fused configuration shall allow B and C to complete three commanded routes through a known obstacle layout and stop at assigned map poses in at least 9 of 10 trials per follower. After a one-second settling interval, planar goal error shall be below 5.0 cm and absolute heading error below 5.0 degrees. In rendezvous mode, relative position error shall be below 2.0 cm and relative heading error below 3.0 degrees.",
    "The testbed shall characterize at least three distinct single-sensor or fused configurations over a repeatable set of surveyed relative poses and docking trials. For each configuration, the system shall report position and heading bias, RMSE, 95th-percentile error, update rate, measurement dropout rate, final docking error, and docking time against an independently validated ground-truth system.":
        "The testbed shall characterize at least three single-sensor or fused configurations over repeatable surveyed poses and navigation trials. For each configuration, it shall report position and heading bias, RMSE, 95th-percentile error, update and dropout rates, goal error, obstacle clearance, and completion time against independent ground truth. During three-robot operation it shall also report Wi-Fi round-trip latency, packet delivery ratio, and the age of teammate-state messages.",
    "Under both changed-illumination and partial-occlusion tests, the selected fused configuration shall complete at least 8 of 10 docking trials with final planar position error below 3.0 cm and heading error below 5.0 degrees. If an obstacle, communication timeout, or invalid localization state occurs, the follower shall enter SAFE_STOP before contacting A or a tracker and shall maintain at least 5 cm of clearance.":
        "Under changed illumination and partial occlusion, the selected fused configuration shall complete at least 8 of 10 waypoint trials with planar goal error below 8.0 cm and heading error below 8.0 degrees. On an unexpected obstacle, communication timeout, or invalid localization state, the robot shall enter SAFE_STOP before contact and maintain at least 5 cm clearance. After communication returns, it shall require fresh valid state before resuming.",
    "Approval from course staff for any company sponsorship, material support, publication limitation, or later IP-transfer arrangement.":
        "Approval from course staff for any company sponsorship, material support, publication limitation, or later intellectual-property arrangement.",
}


CORE_REPLACEMENTS = {
    "Scaled Multi-Robot Relative Docking and Sensor Fusion Testbed for Solar Installation":
        "Heterogeneous Multi-Robot Cooperative Localization and Communication Testbed",
    "ECE 445, robotics, sensor fusion, relative docking, solar installation":
        "ECE 445, heterogeneous robotics, cooperative localization, communication, obstacle navigation",
}


def replace_xml_text(data: bytes, replacements: dict[str, str], member: str) -> bytes:
    text = data.decode("utf-8")
    for old, new in replacements.items():
        old_xml = escape(old)
        new_xml = escape(new)
        count = text.count(old_xml)
        if count != 1:
            raise RuntimeError(f"Expected one match in {member}, found {count}: {old[:70]}")
        text = text.replace(old_xml, new_xml)
    return text.encode("utf-8")


def main() -> None:
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)

    with TemporaryDirectory() as temp_dir:
        staged = Path(temp_dir) / OUTPUT.name
        copyfile(SOURCE, staged)
        with ZipFile(staged, "r") as source_zip, ZipFile(OUTPUT, "w", ZIP_DEFLATED) as output_zip:
            for info in source_zip.infolist():
                data = source_zip.read(info.filename)
                if info.filename == "word/document.xml":
                    data = replace_xml_text(data, REPLACEMENTS, info.filename)
                elif info.filename == "docProps/core.xml":
                    data = replace_xml_text(data, CORE_REPLACEMENTS, info.filename)
                output_zip.writestr(info, data)

    print(f"Created {OUTPUT}")
    print(f"Updated {len(REPLACEMENTS)} document passages and {len(CORE_REPLACEMENTS)} metadata fields")


if __name__ == "__main__":
    main()
