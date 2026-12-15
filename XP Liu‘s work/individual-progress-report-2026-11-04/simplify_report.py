"""Use plain English and correct ownership of sensor testing."""
from pathlib import Path
import ast
import json

root = Path(__file__).resolve().parent
path = root / 'build_report.py'
source = path.read_text(encoding='utf-8')
paragraphs = {
    'My work on this testbed spans': 'I designed the printed circuit board (PCB), selected parts, and worked on the power circuit, vehicle model, network, cameras, and following software. Since Design Review, I changed the PCB to make soldering easier. I also made the vehicle smaller and moved the board and battery. While waiting for the PCB, I tested the following and parking code in simulation. After one change, all 264 cases in a saved test set passed. Another 48 demo cases also passed. At the progress demo, both the ESP32 camera and phone camera worked. The phone preview ran at about 30 frames per second at 720p. The PCB arrived late, and we have not soldered it yet. My next steps are to assemble one board, test its power and motors, and connect the parts for a two-vehicle demo.',
    'The project provides a small indoor platform': 'Our project uses small indoor robots to study how they share data, find each other, and move together. The design uses wheel encoders, ultra-wideband (UWB) radios, cameras with AprilTags, and time-of-flight (ToF) sensors. A host computer uses the data to control the robots. I am now focusing on two robots: leader A and follower B. The original goal of three robots comes later. When A stops, B should stop behind it and face the same direction. The target gap between their shells is 10 cm. In simulation, a pass requires position error of at most 5 cm and heading error of at most 5 degrees within 30 s. Both robots must then stay stopped for at least 1 s.',
    'I have been responsible for the printed circuit board': 'I designed the printed circuit board (PCB), power circuit, and vehicle model. I also selected parts and worked on the following code, simulator, network, ESP32 camera, and phone camera. I made the first vehicle 3D model and later changed its size and part locations. These jobs affect each other. The board connectors determine where wires go, and the vehicle model sets the sensor positions. UWB and ToF testing are my teammates\' work. I will use their results when connecting the system.',
    'Figure 1 shows the intended data': 'Figure 1 shows how the system is meant to work. The host computer sends movement commands. The robot boards drive the motors and send back sensor data. The browser simulator currently uses simulated data. The camera page shows real video, but that video does not yet control a real vehicle.',
    'At the November 4 progress demonstration': 'At the November 4 demo, I showed working ESP32 and phone cameras. The PCB is still unsoldered. This report covers my design work, simulation results, and remaining assembly tasks.',
    'I revised the controller into': 'I changed the controller to the v0.4 PROTO2 board shown in Figure 2. It is 140 by 120 mm and has four copper layers. It includes an ESP32-S3, two DRV8874 motor drivers, encoder connections, battery-voltage sensing, USB debugging, and connections for UWB, ToF, and cameras. I enlarged pads for hand soldering, made headers and test points easier to reach, and added clearer part-value labels. I also changed the power-module pads to fit the selected modules. Putting more parts on the board reduces loose wiring. I still need to check how power faults affect the controller.',
    'The simplified board retains': 'The new board keeps the motor-enable circuit tied to reset. I removed the separate watchdog, fault latch, and motor-current reporting circuit to simplify assembly. This means the firmware has more work to do. It must require a new START command after reset, reject old commands, handle a low battery, and stop after a fault. These functions still need to be tested on the assembled board.',
    'My first fabricated PCB design': 'My first fabricated board was v0.3 PROTO1, shown in Figure 3(a). It was 100 by 100 mm with two copper layers. Its power converters were mounted on the vehicle and connected by wires. The current v0.4 board is larger, at 140 by 120 mm, and has four layers. It provides more room for power modules, soldering, and connectors. The board became larger to make assembly easier. I made the overall vehicle smaller by changing where the parts fit.',
    'I also designed the 32 by 40': 'I designed the 32 by 40 mm MAUWBM UWB adapter in Figure 3(b). It connects the UWB module to the main board. Its six-pin header carries 3.3 V, ground, serial transmit and receive signals (UART), and reset/wakeup. One pin is unused. The board has local capacitors, optional power and run lights, a reset button, and two mounting holes. The antenna extends past the board edge. A separate adapter also makes the module easier to replace.',
    'The adapter work required': 'For this adapter, I checked the module orientation and matched the vendor pin numbers to the PCB pads. I prepared a panel with two adapter boards and a separate solder-paste stencil for the top side. I checked the board connections and manufacturing files. My part of this work is the adapter design; my teammate is responsible for UWB testing.',
    'The battery-monitor analog-to-digital': 'I checked the battery-voltage circuit using all four resistors shown in Figure 4. The circuit lowers the battery voltage for the analog-to-digital converter (ADC). R22 and R65 add up to 200 kΩ. When switch U14 is on, R23 and R47 are in parallel. Each is 100 kΩ, so together they are 50 kΩ. Ignoring the small resistance of the switch, the voltage at an 8.4 V battery input is',
    'The corresponding Thevenin resistance': 'The resistance seen by C22 is 200 kΩ || 100 kΩ || 100 kΩ = 40 kΩ. With C22 = 100 nF, the time constant is τ = RC = 4 ms. Waiting 50 ms gives 12.5 time constants. In this simple model, the remaining voltage error after a step is below 0.001%. This only describes the resistor-capacitor circuit. The ADC itself can add error. After soldering, I will compare its readings with a meter.',
    'Each motor driver uses': 'Each motor driver uses a 4.7 kΩ IPROPI resistor and a 3.3 V reference. The datasheet gives a current-mirror ratio of A<sub>IPROPI</sub> = 450 μA/A [1]. The estimated current limit is',
    'The modeled 3.2-3.4 V rail': 'With a 3.2-3.4 V supply, 1% resistor tolerance, and 6% variation in the current-mirror ratio, the calculated limit is 1.413-1.727 A. IMODE is tied low. In this mode, the driver briefly turns off at the current limit and then retries [1]. This is a calculation, not a measured motor current or heat limit. Current limiting also does not replace the firmware stop function.',
    'A remaining interface issue': 'One power-design issue remains. The DFR0570 output is specified as 3.2-3.4 V, while the UWB documentation gives a 3.3 V maximum. I added a UWB supply jumper and a connection for a separate regulated supply. These allow a power-supply change if needed. They do not, by themselves, solve the voltage mismatch. I need to address this board-level issue with the teammate responsible for UWB before connecting the full system.',
    'I created the original vehicle 3D model and developed': 'I made the first vehicle 3D model and chose the initial part locations. I later made the vehicle smaller and moved the main board and battery. Figure 5 shows the current M07B model in Fusion. Its shell is 232 by 300 mm. The battery is in the center, and the main board is at the rear above the power converter. I moved the board 65 mm back, rotated the battery holder, and added board clips and phone-strap grooves. I still need to check that the clips hold well and that there is enough room for the wires.',
    'The M07B base and eight mounts': 'I sent the M07B base and eight mounts to the A2L printer on November 3. The saved record shows that the printer accepted the job and started preparation. I still need to confirm the finished parts and their fit. The simulator uses an older 160 by 140 mm shell and a 200 by 200 mm collision area. I need to update these sizes and the sensor positions before using the simulation to judge real clearance.',
    'I designed a router-based': 'I designed the network so that one router creates a local area network (LAN) for all ESP32 devices. The host computer and robot controllers use this network. I still need to test delays, lost data, and what happens when a device disconnects.',
    'I made both the ESP32 camera': 'I set up both the ESP32 camera and phone camera. The phone page lets me change the IP address, port, camera, and resolution. A small program on the computer gets H.264 video through scrcpy [2] and passes it to the browser. The page is hosted at ece445.xpsxp.org. I also made a portable Windows program so the demo can move to another computer. Live preview works. Camera calibration, AprilTag position measurements, and using video to control the vehicle are still unfinished.',
    'I developed the simulator so': 'I built the simulator to test the code while waiting for the boards. The controller uses sensor readings with timestamps and speeds from the wheel encoders. It cannot read the simulator\'s exact robot positions or collision flags. I describe A relative to B using (x, y, ψ). Here, x points forward from B, y points left, and ψ is the difference in heading. The motion equations are',
    'An extended Kalman filter predicts': 'I use an extended Kalman filter to combine the sensor readings. It first predicts motion from wheel data, then updates the estimate using camera position, UWB distance, and suitable ToF readings. The controller runs every 20 ms. It keeps one second of past states so that a delayed reading can be applied at the time it was taken. Wheel-speed updates still use the latest data available at each step. I included the antenna positions and checks that reject readings far from the prediction. ToF updates the estimated position only when the geometry and recent camera data suggest it sees the leader. A nearby object can still cause the robot to slow down.',
    'During motion, B pursues': 'While A moves, B follows within a loose distance range. When A has nearly stopped for 0.5 s, B starts the parking step. Figure 6 shows the main states. If vision is lost briefly, UWB and wheel data can help the robot keep track of A. The first position estimate still needs a camera reading. On the real vehicle, I plan to use AprilTag position and heading estimates [3]. The current simulator creates noisy position readings instead of processing camera images.',
    'A significant revision was': 'I improved the check for collisions while the follower turns near the leader. Checking only the start and end positions can miss a corner hitting the other robot during a turn. The revised controller checks the area covered by the turning body. If it needs more room, it makes a short move before turning and approaching again. This fixed one simulated collision, but can take longer. Old sensor data, a poor position estimate, a close obstacle, or a parking timeout can also trigger SAFE_STOP. The real body size and motor response still need to be checked.',
    'For the October 29 electrical review': 'On October 29, I compared the schematic connections with the PCB pads and ran the KiCad electrical and layout checks. All 406 main-board pads and 42 adapter-board pads matched the schematics. The normal rule settings reported no errors or missing connections. I also turned on warnings that had been disabled. This showed footprint-name warnings and five small track-to-via endpoint warnings on the main board. I recorded these warnings. These checks cover the design files; they do not show that a soldered board works.',
    'The circuit verification used': 'I used ngspice 46 to check the circuit with the selected resistor and capacitor values and simplified component models. All 38 checks in that set passed. At an 8.4 V battery input, 16 combinations of resistor tolerance gave 1.653260-1.707022 V at the ADC, close to Equation (1). These results do not test heat, firmware, radio behavior, or the full power-converter response. A separate vendor simulation failed to converge, so I did not count it as a pass.',
    'Table 1 separates': 'Table 1 lists the current state of the hardware I worked on. The camera demo showed that live video works. Driving and following with the assembled vehicle are still to be tested.',
    'For the November 9-12 sensor tests': 'For the November 9-12 work, I will focus on the motors, encoders, and cameras. I will check each motor direction and its encoder counts. For the camera, I will calibrate it at a fixed resolution and compare AprilTag position and heading readings with known distances and angles. My teammates will provide the UWB and ToF test results needed to connect their sensors to the system.',
    'I evaluated the close-parking change': 'I ran the old and new parking controllers on the same saved cases. A case passes only if it meets the position, heading, stopped-time, and collision checks. I saved the random seeds, settings, and results in the project repository. Table 2 shows the comparison. The 263 cases that already passed took the same time after the change. One recorded-input test took longer: 26.34 s instead of 20.72 s. Making more room to turn caused this delay, but the result was still within the 30 s target.',
    'In the 48-case batch': 'In the 48 random demo cases, final position error was 2.08-2.23 cm and heading error was 0.27-1.47 degrees. These routes started with visible tags and used limited turns. All 48 passed in the simulator. This does not show the success rate of the real vehicles. I have not yet measured acceleration, wheel slip, network delays, or camera error on the assembled system. The simulated vehicle size also needs updating.',
    'After soldering, I will first': 'After soldering, I will inspect the joints and part polarity. With power off, I will check resistance between power and ground. I will then use a current-limited supply with the motors and sensitive sensors disconnected. I will measure the 3.3 V, 5 V, and motor supplies and check reset and motor-enable behavior. Next, I will test one motor at a time with the wheels raised. I will record direction, encoder counts, voltage drops, temperature, and stopping behavior. I will fix power or reset problems before running the vehicle on the floor.',
    'I have carried a broad share': 'I worked on the board, power circuit, vehicle model, network, cameras, and following software. The PCB arrived later than expected, and we have not soldered it yet. Assembly and real-vehicle tests are behind the Design Review plan. While waiting, I improved the board for soldering, changed the vehicle layout, and tested the control code in simulation. This helped me prepare, but hardware testing is still needed.',
    'My next priority is': 'My next goal is to get one board working and then connect two vehicles. My teammates will handle UWB and ToF tests. Table 3 shows my plan. If a test fails, I will record the problem, fix it, and adjust the schedule. I will focus on getting two vehicles to work reliably before adding a third.',
    'The IEEE Code of Ethics connects': 'The IEEE Code of Ethics asks engineers to protect safety and privacy, report results honestly, and give credit to others [4]. I will start motor tests with the wheels raised, use low speed for floor tests, and keep a power switch within reach. I will check current and temperature before longer runs. I also need to test the full stop function. For camera tests, I will avoid recording bystanders and save only the images needed for testing.',
    'Responsible reporting is equally': 'I will clearly state which results come from design checks, simulation, or real hardware. I will not claim my teammates\' sensor tests as my own work. Reusing the phone and replacing only the mounts that need changes can reduce waste. My goal for the next stage is to build a working two-vehicle system and report both its results and its problems.',
}

seen = set()
lines = []
for line in source.splitlines(keepends=True):
    if line.startswith("p('"):
        call = ast.parse(line).body[0].value
        value = ast.literal_eval(call.args[0])
        for prefix, replacement in paragraphs.items():
            if value.startswith(prefix):
                assert prefix not in seen, prefix
                line = 'p(' + repr(replacement) + ')\n'
                seen.add(prefix)
                break
    lines.append(line)
assert seen == set(paragraphs), set(paragraphs) - seen
source = ''.join(lines)

changes = {
 '1.1 Project objective and current scope':'1.1 Project goal',
 '1.2 My responsibilities and subsystem interfaces':'1.2 My role',
 '2 Individual Design Work':'2 My Design Work',
 '2.1 PCB integration and assembly changes':'2.1 Main PCB',
 '2.2 First prototype and UWB adapter board':'2.2 First PCB and UWB adapter',
 '2.3 Electrical calculations and design limits':'2.3 Power-circuit calculations',
 '2.4 Mechanical packaging revisions':'2.4 Vehicle model',
 '2.5 Network architecture and camera access':'2.5 Network and cameras',
 '2.6 Following and parking algorithm':'2.6 Following and parking code',
 '3 Verification and Current Results':'3 Tests and Results',
 '3.1 Board checks and physical subsystem status':'3.1 Board checks and hardware progress',
 '3.2 Controlled software experiments':'3.2 Simulation tests',
 '3.3 Verification still required':'3.3 Remaining hardware tests',
 '4 Conclusion and Remaining Plan':'4 Problems and Next Steps',
 '4.1 Self-assessment and schedule':'4.1 Progress and schedule',
 '4.2 Ethics and engineering responsibility':'4.2 Safety and ethics',
 'Figure 1. Intended system interfaces and the integration boundary of my work. This is an architecture diagram, not a claim of completed hardware integration.':'Figure 1. Planned system connections. The full hardware system is not connected yet.',
 'Figure 2. Top-side computer-aided design (CAD) rendering of my v0.4 controller PCB. The rendering illustrates placement and assembly access; no components have yet been soldered to the physical board.':'Figure 2. Computer-aided design (CAD) view of my v0.4 main board. The real board is still unsoldered.',
 'Figure 3. Earlier main-board CAD rendering and later UWB adapter assembly drawing. These are design illustrations, not photographs of soldered or tested boards; the images use different scales.':'Figure 3. My first main board and UWB adapter design. These are CAD views at different scales.',
 'Figure 4. Simplified battery-sense circuit with U14 enabled. Resistor labels are in ohms; the calculations use the actual populated values.':'Figure 4. Battery-voltage sensing circuit with U14 on. Resistor values are in ohms.',
 'Figure 5. M07B Fusion-derived assembly view: front phone/sensors, central battery, and rear PCB above the converter. Hardware bodies are fit references, not evidence of a completed physical assembly.':'Figure 5. My M07B Fusion model. The phone and sensors are at the front, the battery is in the center, and the board is at the rear. This is a CAD view.',
 'Figure 6. Main controller states and recovery/stop branches. Guard conditions, rather than elapsed animation time alone, control the transitions.':'Figure 6. Main steps in the following and parking code, including recovery and stopping.',
 'Figure 7. Parking times for the 48 synthetic random demo cases recorded November 3. Range: 6.80-7.40 s; mean: 7.13 s. The axes show test index and elapsed parking time, not physical trial measurements.':'Figure 7. Parking time in 48 simulated demo cases on November 3. Range: 6.80-7.40 s; average: 7.13 s.',
 'Target integration architecture; current camera preview and simulator are separate.':'Planned connections; camera preview and simulation are still separate.',
 'Timestamped estimation':'Position estimate',
 'wheel actuation and feedback':'motor control and feedback',
 'Four resistors are 1%; diagram shows the enabled-state loading.':'All four resistors have 1% tolerance; U14 is on.',
 'Synthetic demo trial index':'Simulation case number',
 'Table 1. Physical subsystem evidence as of November 4, 2026.':'Table 1. My hardware progress as of November 4, 2026.',
 "['Subsystem','Procedure and observed result','Current limit']":"['Part','What I checked','What is still missing']",
 'No assembled-board power, motor, or safety validation.':'Power, motor, and stop tests on the assembled board.',
 'Ran the camera and confirmed usable image output during the progress demonstration.':'Ran the camera and showed live images at the demo.',
 'No retained accuracy, latency, or frame-rate benchmark.':'Measured image quality, delay, and frame rate.',
 'Selected the rear camera and 720p profile; confirmed live browser video and the displayed frame-rate counter. Approximately 30 frames/s at 1280 × 720.':'Showed the rear camera in the browser at 1280 × 720, about 30 frames/s.',
 'Preview only; no calibrated pose or physical control loop.':'Camera calibration and using video to control a real vehicle.',
 'Table 2. Retained software-only parking results.':'Table 2. Parking results in simulation.',
 "['Test set','Baseline','Revised controller']":"['Test set','Old code','New code']",
 'Fixed 264-case suite':'Same 264 test cases',
 'Separate 96-case suite':'Separate 96 test cases',
 'Recorded-input replay':'Recorded-input test',
 'Not compared in this batch':'Not run for this set',
 'Table 3. My remaining work and planned exit criteria.':'Table 3. My plan for the next two weeks.',
 "['Target dates','My deliverable','Exit criterion / contingency']":"['Dates','My task','What I need to check']",
 'Solder the first PCB and perform staged bring-up.':'Solder one PCB and power it up in steps.',
 'Inspection and rail/reset checks recorded before connecting motors. Isolate and repair any failed domain.':'Check joints, supply voltages, and reset before connecting motors. Fix any problems first.',
 'Integrate motors, encoders, cameras, and UWB; coordinate ToF results.':'Connect motors, encoders, and cameras. Use the sensor results from my teammates.',
 'Confirm directions and units; log UWB at known distances and camera pose at known placements. Resolve incompatible supply levels first.':'Check motor direction, encoder counts, and camera readings at known positions. Check supply levels before connecting sensors.',
 'Run low-speed A/B following, stopping, and parking trials.':'Test two-vehicle following, stopping, and parking at low speed.',
 'Measure pose/clearance against a physical reference; retain failures and stop tests. Prepare mock-demo evidence.':'Measure position, heading, and spacing. Save failed runs and stop-test results. Prepare the mock demo.',
 'Mock-demo week onward':'After Nov. 15',
 'Fix observed faults; then evaluate extension to C.':'Fix problems, then consider a third vehicle.',
 'Prioritize repeatable two-vehicle operation over an unsupported three-vehicle claim.':'Get two vehicles working reliably first.',
}
for old,new in changes.items():
    assert old in source, old
    source=source.replace(old,new)
source='\n'.join(line for line in source.split('\n') if not line.startswith(" ['UWB',") and not line.startswith(" ['ToF',"))
path.write_text(source,encoding='utf-8')

notes_path=root/'research-notes.json'
notes=json.loads(notes_path.read_text(encoding='utf-8'))
notes['author_confirmations']['sensor_testing_ownership']='UWB and ToF testing belong to teammates. Keep XP UWB adapter design; omit teammate sensor tests from XP results and personal test plan.'
notes['writing_style']='Plain English, short sentences, simple section titles; keep necessary technical terms and numerical results.'
notes_path.write_text(json.dumps(notes,indent=2,ensure_ascii=False),encoding='utf-8')
print('Updated',len(seen),'paragraphs, headings, captions, and tables.')
