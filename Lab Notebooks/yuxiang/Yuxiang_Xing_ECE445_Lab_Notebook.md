# ECE 445 Individual Lab Notebook

**Yuxiang Xing · Fall 2026**  
Multi-Robot Cooperative Localization and Communication Testbed  
With teammates Sahil Jain and XP Liu

## August 24–30 — Team formation

I completed the initial discussion-board post due August 27. Sahil, XP, and I discussed project ideas and decided to pursue XP’s idea for a cooperative robot testbed. The application we had in mind was moving a solar panel with multiple robots.

## August 31–September 6 — Request for approval

Sahil prepared the first draft of our request for approval (RFA) for XP and me to review. Safety training was due September 2, and the early project approval deadline was September 3.

## September 7–13 — RFA approval and CAD assignment

Our RFA, due September 10, was approved. I completed the individual CAD assignment due Friday, September 11.

## September 14–20 — Soldering and project proposal

I completed the soldering assignment due September 18. XP designed the board, and I worked with Sahil and a neighboring group to get it programmed. The technical and writing components of our project proposal were also due September 18. Sahil prepared the first proposal draft for our team.

## September 21–27 — Team contract

We worked from Sahil’s draft of the team contract, which was due September 25.

## September 28–October 4 — Design document

Sahil put together the first design-document draft for XP and me to review. Two questions for our design review were how we would drive the leader remotely and how the follower would determine the leader’s position.

## October 5–11 — Design review

We met on Tuesday evening, October 6, to divide up the presentation for Wednesday’s design review. Sahil took the problem statement, computer control and wireless communication, and the test field. Our next hardware milestone was the breadboard demo.

## October 12–18 — First motor and encoder bench test

Sahil and I tested the cart’s drive motors and encoders with the ESP32 disconnected. We powered the motors from the bench supply and the encoders from the ECE 110 battery pack. We varied the **motor supply from 2 V to 6 V** and observed pulses on encoder channel A as the wheels turned. That gave us a way to verify the motor and encoder wiring independently of the controller. We showed the setup at the October 14 breadboard demo.

## October 19–25 — Wired motor control and ToF readings

I got the motors responding to commands with the ESP32 connected by cable. I also got the time-of-flight (ToF) sensor reporting distance in the wired setup. For the wireless test, I wanted to see whether I could still read the sensor while commanding the motors from my Xbox controller.

## October 26–November 1 — First wireless Xbox and ToF test

During the week of October 28, I got wireless commands from my Xbox controller through to the robot for the first time. I could issue a motor command and still read the ToF distance in the same setup. Sahil worked on the other manual control interface. His ESP32-S3 hosted a webpage where he tested WASD movement commands and a stop command. My next test was to drive the assembled cart around with the sensor running.

## November 2–8 — First drive with the Xbox controller

I drove the assembled leader around under wireless Xbox control for the first time. Both FIT0450 motors responded, so I could drive forward and steer while the ToF sensor continued reporting distance. The motors ran from the 6 V battery pack through their motor drivers. Sahil also got variable throttle and steering working from the virtual joystick on his webpage. Our team attended the progress demo on November 4.

## November 9–15 — Camera and AprilTag bench test

We used a printed AprilTag on the leader and an ESP32-CAM on the follower. In Sahil’s onboard camera test, the ESP32 recognized the printed `tag36h11` target and reported its center and apparent width in pixels. Those readings gave us a way to tell which direction to steer and how far away the leader was. The next step was to see how the follower responded to a moving tag.

## November 16–22 — First basic AprilTag tracking

During the week of November 18, we first got AprilTag detection and basic tracking working together. When the tag moved off-center, the follower produced a steering correction toward it. When the tag was farther away, its smaller apparent width produced a larger range estimate and a forward command. Tracking was still uneven as the tag moved.

In Sahil’s calibration tests with an 80 mm tag, a focal length of 500 pixels made the leader appear closer than its measured distance. He adjusted the focal length to 616 pixels. The onboard loop took about 1.2–1.3 seconds per cycle in those tests, long enough for a moving tag to change position between corrections.

## November 23–29 — Wi-Fi testing and consistent following

In the week leading up to November 29, I compared the Wi-Fi link in the ECE Building with the link at my apartment. The camera connection dropped in the building and stayed up at the apartment. That pointed to local Wi-Fi interference in the ECE Building. Each time the stream dropped, the controller lost the live tag position it needed to steer.

We tested a version that streamed frames from the ESP32-CAM and detected the tag on a PC. We also checked the wheel commands. Both motors ran individually, but a large steering correction could leave one wheel with too little drive to keep moving. We tried a smaller difference between the left and right motor commands so the follower could keep rolling through a turn.

**Sunday, November 29.** I got consistent AprilTag following. The follower could keep tracking the moving leader while making steering corrections.

## November 30–December 6 — Final integration and demo

We integrated the leader electronics into XP’s 3D-printed chassis and used an external Wi-Fi router. At our test resolution, I measured a sustained camera stream of about 12 frames per second over the router.

**Wednesday, December 2 — Final demo.** I could drive and steer the leader with the Xbox controller while the ToF sensor reported distance. Integration on the breadboard testing platform between full manual control with the controller and full autonomous control with tag tracking and searching was first complete. All code was then moved onto the custom robot, then UWB radio readings were taken and the final complete algorithm used UWB for initial yaw, vision and UWB for tracking, time of flight for docking at close distance and encoders for correction.

## December 7–9 — Final documentation

We reviewed the final presentation and worked on the report. I organized my notes on Xbox driving, ToF testing, the Wi-Fi comparison, and the November 29 and December 2 tracking results. Final submission and lab checkout were the remaining items on the team’s list.
