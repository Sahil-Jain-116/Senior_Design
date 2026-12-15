# MULTI-ROBOT COOPERATIVE LOCALIZATION AND COMMUNICATION TESTBED



## Lab Notebook of Sahil Jain's Contributions



Date: Week of 8/24

Objectives: 

* Write Initial Web Board Post due Thursday
* Talk to classmates about forming a group

Work Done: 

* Wrote an initial web board post about an idea for a Smart Desk Lamp that adjusts light intensity to the surroundings
* Talked to XP Liu and Yuxiang Xing about forming a group
* Discussed and decided to pursue XP's idea



Date: Week of 8/31

Objectives:

* Submit Lab Safety Training
* Start drafting some content for the Request for Approval (RFA)

Work Done:

* Submitted the Lab Safety Training by the deadline
* Created an initial draft of the RFA for Yuxiang's and XP's review



Date: Week of 9/7

Objectives:

* Nothing - too busy with other classwork

Work Done:

* Nothing - too busy with other classwork



Date: Week of 9/14

Objectives:

* Start drafting some content for the Project Proposal
* Finish Soldering assignment

Work Done:

* XP designed the PCB
* Made an attempt at getting the programming part working on my own
* With Yuxiang and a neighboring group, got the programming part to work and learned lots about how to program the PCB
* Created an initial draft of the Project Proposal for Yuxiang's and XP's review



Date: Week of 9/21

Objectives: 

* Start drafting some content for the Team Contract

Work Done:

* Created an initial draft of the Team Contract for Yuxiang's and XP's review



Date: Week of 9/28

Objectives: 

* Start drafting some content for the Design Document

Work Done:

* Created an initial draft of the Design Document for Yuxiang's and XP's review



Date: Week of 10/5

Objectives: 

* Prepare for Design Review on Wednesday
* Do peer review of another group's Design Review (Adaptive Light-Filtering Glasses) on Tuesday

Work Done:

* Peer reviewed group 4 and their topic on Adaptive Light-Filtering Glasses. Gained some insights on expectations for the Design Review.

* Had a meeting with group members discussing plan for Design Review on Tuesday 9:00 PM. I will talk about:
    * Problem statement
    * Subsystem 4: Computer Control and Wireless Communication System
    * Testing field

    

Date: Week of 10/12

Objectives: 

* Prepare for Breadboard Demo on Wednesday
* Finish the Teamwork Evaluation 1 assignment due Wednesday

Work Done:

* Visited the lab on Tuesday at 2:00 PM to collect the parts XP ordered
* Constructed the ECE 110 cart, but subsituted the basic motors with the ordered motors (has encoders)
* With Yuxiang, wired the motors to the power supply and powered the encoders using the battery pack in the ECE 110 kit
* Tested encoder channel A readings for various voltages to the motors (2 volts to 6 volts)
* Together, we showed our initial progress towards the project on Wednesday
* Finished the Teamwork Evaluation 1 assignment



Date: Week of 10/19

Objectives: 

* Assign jobs for designing the leader robot for progress demo (week of 11/2)
* Understand how to code ESP32 using Arduino IDE by designing a basic program to blink an LED connected to GPIO 2

Work Done:

* Visited the lab on Tuesday at 2:00 PM to collect the parts XP ordered and pick up the PCB
* Programmed LED_blink.ino through an online tutorial which blinks an LED connected to GPIO 2 (on for 500 ms and off for 500 ms)
* Modified the program to blink the LED slower (on for 1000 ms and off for 1000 ms)
* Discussed with team on how jobs should be divided for designing the leader robot for progress demo (week of 11/2)


Date: Week of 10/26

Objectives: 

* Make significant progress towards the leader robot while XP is making the PCB

Work Done:

* Visited the lab on Monday at 9:00 AM
* Programmed WiFi_communication.ino with the support of some online research on how to use Wi-Fi capabilities on ESP32
    * This program allows the ESP32 to create its own Wi-Fi network using Access Point (AP) mode and host a web server at 192.168.4.1
    * The computer connects to this network and accesses a webpage containing WASD movement controls and an X (Stop) command. When a key is pressed, JavaScript sends an HTTP request to the ESP32, which validates the command, prints the requested action to the Serial Monitor for debugging, and sends an acknowledgment back to the webpage.
* Successfully designed bidirectional Wi-Fi communication between PC and ESP32-S3, including operation without a USB connection to the computer. This provides the foundation for integrating motor control an eventually an external controller.
* Wrote a procedure on how to run this program and communicate with the robot over Wi-Fi


Date: Week of 11/02

Objectives:

* Integrate the ESP32-S3 Wi-Fi communication system with the leader robot's motors.
* Improve the web interface to support variable speed and steering.
* Test the motor drivers and power distribution in preparation for the progress demonstration.
* Progress Demo - November 4th, 10:30 am

Work Done:

* Upgraded the original WiFi_communication.ino program by replacing the WASD/X interface with a virtual joystick.
    * The joystick allows continuous throttle and steering control instead of fixed directional commands.
    * Improved the smoothness of the joystick using JavaScript pointer events, requestAnimationFrame(), and CSS transforms.
    * Updated the communication protocol to transmit normalized throttle and steering values over Wi-Fi.
* Implemented differential-drive motor control using the joystick inputs.
    * Calculated individual left and right motor commands from throttle and steering values.
    * Added PWM and direction control for the two FIT0450 motors through their Pololu motor drivers.
    * Incorporated a motor speed limit and automatic stopping when joystick input is released or communication times out.
* Wired the motor drivers to the ESP32-S3 development board and connected the 6V battery pack for motor power.
    * Used the ESP32's regulated 3.3V supply to enable the motor drivers through their SLP pins.
    * Troubleshot motor-driver connections, GPIO assignments, and power connections.
    * Investigated the buck converter for eventually powering the ESP32 independently of USB.
* Successfully tested wireless joystick control of both motors.
    * Verified forward and backward movement, variable motor speeds, and left/right turning.
    * Corrected the reversed steering response by adjusting the differential-drive calculations.
    * Confirmed that the web interface and motor control function together.
* Went to Progress Demo

Results:

* Successfully integrated Wi-Fi communication, virtual joystick control, and differential-drive motor operation on the ESP32-S3.
* The leader robot can now receive variable throttle and steering commands wirelessly and control both motors accordingly.
* The system is ready for further testing and integration with the custom PCB

Next Steps:

* Verify reliable operation of the complete leader robot using battery power.
* Continue testing motor response and communication reliability.
* While team members continue PCB development and follower-tracking simulation:
    * Develop follower robots
    * Program and test additonal sensors for the leader to send the necessary data to the followers

Date: Week of 11/09

Objectives:

- Begin development of an autonomous follower robot using an ESP32-CAM and AprilTag detection.
- Establish reliable camera communication and identify the leader robot using a printed AprilTag.

Work Done:

- Selected AprilTag-based visual tracking as the approach for the follower robot, with an AprilTag mounted on the leader and an ESP32-CAM mounted on the follower.
- Set up the ESP32-CAM using a CP2102 USB-to-UART adapter to upload Arduino programs and monitor serial communication.
- Developed the first AprilTag detection program using the OV2640 camera and the `apriltag-esp32` library.
  - Configured the camera to capture grayscale images and recognize AprilTags from the `tag36h11` family.
  - Implemented detection of a specified AprilTag ID and extraction of its center coordinates and apparent width in pixels.
  - Added Serial Monitor output to display detection results and processing time.
- Successfully uploaded and tested the program, confirming that the ESP32-CAM could recognize a printed AprilTag and report its position and size.

Results:

- Successfully implemented onboard AprilTag detection without requiring external image processing on a computer.
- Established the foundation for estimating the leader's relative position and developing autonomous follower movement.

Date: Week of 11/16

Objectives:

- Extend the AprilTag detection program to estimate distance and horizontal bearing to the leader.
- Conduct experiments to calibrate the camera and improve measurement accuracy.
- Develop and validate throttle and steering calculations for autonomous following.

Work Done:

- Extended the working AprilTag detection program to calculate distance and bearing using the detected tag's width and horizontal position.
  - Implemented the pinhole-camera approximation \(d=fL/p\) for distance estimation.
  - Calculated horizontal bearing using the tag's offset from the image center and the camera focal length.
  - Added proportional throttle and steering calculations to determine individual left and right motor commands.
- Conducted and logged experiments at multiple known distances using an 80 mm AprilTag in ECE 445 Follower Camera Test.xlsx
  - Recorded actual distances, detected pixel widths, estimated distances, horizontal offsets, and processing times.
  - Compared estimated distances with physical measurements to evaluate camera accuracy.
- Identified that the initial focal length of 500 pixels caused systematic underestimation of distance.
  - Used the experimental results to refine the focal length and ultimately adjusted it to 616 pixels.
  - Changed the target following distance to 0.30 m for testing.
  - Successfully verified that the program estimated distance and horizontal bearing properly and produced the expected throttle and steering commands in response to changes in the AprilTag's position.
- Observed detection processing times of approximately 1.2–1.3 seconds per cycle, identifying a potential limitation for real-time following.
- Investigated H-bridge motor-driver and battery-power options for integrating autonomous movement with the ESP32-CAM.

Results:

- Successfully calibrated the ESP32-CAM's distance and bearing estimation using a focal length of 616 pixels.
- Verified correct throttle and steering calculations for maintaining a target following distance of 30 cm.
- Completed software-side validation of the AprilTag-based following controller, preparing it for physical motor integration.

Next Steps:

- Integrate a motor driver with the ESP32-CAM to control the follower's motors.
- Test physical motor responses to the calculated throttle and steering commands.
- Establish a reliable wireless power supply and evaluate autonomous following performance.

Date: Week of 11/23

Objectives:

- Integrate the AprilTag tracking system with the follower robot's motor-control hardware.
- Investigate issues with simultaneous motor operation and forward movement.
- Improve the follower's throttle and steering algorithm for smoother motion.

Work Done:

- Continued working with David on integrating the ESP32-CAM, Adafruit TB6612 motor driver, and FIT0450 motors.
  - Verified that both motors operated when connected directly to the power supply and responded to independent motor-control tests.
  - Confirmed that the software generated throttle, steering, and individual left/right motor commands based on AprilTag measurements.
  - Investigated why the motors responded to standalone tests but struggled to move simultaneously during autonomous following.
- Compared the original onboard AprilTag program with David's PC-based tracking implementation.
  - Examined the differences between running AprilTag detection on the ESP32-CAM and processing camera images through OpenCV on a computer.
  - Investigated how motor-control timing, PWM duty cycles, and starting-power requirements affected physical movement.
- Evaluated improvements to the differential-drive algorithm.
  - Identified cases where large steering corrections caused one motor to receive a very small or negative command.
  - Explored adjusting both motors' forward speeds to allow the robot to turn while continuing to approach the leader.
  - Reviewed angular tolerances and target-distance settings to reduce unnecessary steering corrections.

Results:

- Successfully verified basic motor operation and confirmed that AprilTag measurements could be converted into motor commands.
- Identified motor-command timing and throttle/steering mixing as potential causes of inconsistent movement.
- Evaluated a revised differential-steering approach intended to support simultaneous forward movement and turning.

Next Steps:

- Continue testing the revised differential-drive control algorithm.
- Improve the integration between AprilTag tracking and physical motor movement.
- Coordinate with teammates on the final robot hardware and software configuration.

Date: Week of 11/30

Objectives:

- Redesign the leader robot using XP's 3D-printed chassis.
- Modify the wireless communication and control software to support interchangeable leader and follower roles.
- Prepare the final project presentation and project video.

Work Done:

- Worked extensively with David on redesigning the leader robot to use the new chassis designed and 3D-printed by XP.
  - Reorganized and integrated the existing electrical components, motor connections, and ESP32-S3 development hardware into the new chassis.
  - Modified the networking configuration to connect the robot to an external Wi-Fi router rather than relying solely on its own access point.
  - Updated the control software to support operating the robot as either a manually controlled leader or a follower.
  - Worked with David on integrating the updated firmware and testing the robot's control interfaces.
- Coordinated hardware integration with XP, who was responsible for validating the custom PCB.
  - David and I focused on software development, robot assembly, and control-system integration rather than PCB validation.
- Created the initial draft of the final ECE 445 PowerPoint presentation on Sunday.
  - Organized the slides around project objectives, functional blocks, design changes, verification results, and engineering challenges.
  - Included explanations of AprilTag recognition, distance and bearing estimation, and wireless motor control.
  - Shared the presentation with XP and David, who reviewed the slides and made additional edits.
- Edited the project video using CapCut.
  - Incorporated audio recordings provided by XP and David.
  - Organized demonstration footage and added labels, titles, and transitions.
  - Adjusted the pacing and presentation of the footage to explain the leader–follower system and its intended solar-panel transportation application.

Results:

- Redesigned and integrated the leader robot using XP's 3D-printed chassis.
- Updated the communication and control architecture to support an external router and interchangeable robot roles.
- Participated in the final ECE 445 project demonstration.
  - Demonstrated the integrated leader–follower robot system and its implemented control capabilities.
  - Presented the team's hardware and software developments, including the redesigned chassis and robot-control interfaces.
  - Successfully completed the final demonstration and discussed the project's results and limitations.
- Created the initial final-presentation draft and incorporated feedback from XP and David.
- Produced an edited demonstration video using CapCut.

Next Steps:

- Finalize the PowerPoint presentation and prepare for the final project presentation and questions
- Document the final design changes, testing results, and limitations.

Date: Week of 12/07

Objectives:

- Complete the final ECE 445 presentation and project report.
- Organize project documentation and supporting materials for submission.
- Prepare for laboratory checkout and the conclusion of the project.

Work Done:

- Continued working with XP and David on finalizing the project presentation.
  - Reviewed technical explanations, design changes, subsystem results, and challenges encountered during development.
  - Refined slides and presentation content to accurately communicate the team's contributions and project outcomes.
- Worked on the final ECE 445 report.
  - Documented the final hardware and software architecture, implementation process, and changes from the original design.
  - Organized experimental results, verification outcomes, and engineering challenges for inclusion in the report.
  - Reviewed lessons learned and possible improvements to the leader–follower system.
- Prepared project materials for final submission and laboratory checkout.
  - Organized relevant source code, demonstration materials, and project documentation.
  - Coordinated with teammates regarding equipment organization, component returns, and remaining checkout requirements.

Results:

- Made progress toward completing the final presentation and report.
- Consolidated documentation covering the project's implementation, testing, and limitations.
- Organized materials and identified remaining tasks needed for laboratory checkout.

Next Steps:

- Submit the final presentation and project report.
- Complete laboratory checkout and return borrowed equipment.
- Archive project files and ensure all final documentation is complete.