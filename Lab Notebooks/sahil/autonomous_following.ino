/*
  ECE 445 — AprilTag Distance and Angle Tracking (ESP32-CAM + OV2640)

  Goal:
    1. Take a grayscale image using the ESP32-CAM's OV2640 camera.
    2. Look for a printed AprilTag from the tag36h11 family (ID 4).
    3. Print the tag's image position, apparent size, and processing time.
    4. Estimate distance/bearing and calculate throttle/steering.
    5. Apply brief motor commands using an Adafruit TB6612 driver.

  IMPORTANT:
    - Start with ENABLE_MOTORS=false and test camera/controller first.
    - With motors enabled, mount the robot securely with wheels off the ground.
    - Focal length is calibrated for your test setup; estimates remain approximate.
    - It is intended for the AI-Thinker-style classic ESP32-CAM photographed,
      NOT an ESP32-S3 camera board.
    - In Arduino IDE choose the AI Thinker ESP32-CAM board (if available).
    - CP2102 TXD -> ESP32-CAM U0R (RX); CP2102 RXD -> U0T (TX); GND -> GND.
    - UART signals must be 3.3-V logic. Provide a stable, suitable board supply.
    - For UART upload: hold IO0 to GND during reset/upload; remove and reset
      afterward to run this code. Serial Monitor baud rate: 115200.

  Library roles:
    esp_camera.h       Captures frames from the OV2640 camera.
    apriltag.h         AprilTag detector, detection structure, and functions.
    tag36h11.h         The specific family of tag patterns we want to read.
    common/image_u8.h Wraps raw grayscale camera pixels for the detector.
    common/zarray.h   The detector returns a dynamically sized detection list.
*/

// Package import from external April Tag Library for Arduino ESP32
// https://github.com/raspiduino/apriltag-esp32
#include "apriltag.h"       // Main AprilTag detection API
#include "tag36h11.h"       // Definitions for the tag36h11 family
#include "common/image_u8.h"  // 8-bit grayscale image type
#include "common/zarray.h"    // Array type used for lists of detections

// Package imports from built-in libraries
#include <Arduino.h>          // Arduino Serial, delay(), millis(), etc.
#include <math.h>             // sqrtf() for measuring tag edges in pixels
#include "esp_camera.h"       // ESP32 camera driver

// -----------------------------------------------------------------------------
// CAMERA GPIO MAP — AI-Thinker-style classic ESP32-CAM (OV2640)
// -----------------------------------------------------------------------------
// These GPIOs are *connections inside the camera board*. They tell the ESP32
// which pins carry camera data and timing signals. Do NOT use them for motors.
// If the board does not match the AI-Thinker layout, camera initialization fails
// or the captured frames may be wrong.
//
// PWDN: camera power-down signal; RESET=-1 means there is no reset GPIO wired.
// XCLK: the clock that the ESP32 generates for the camera.
const int CAM_PWDN = 32, CAM_RESET = -1, CAM_XCLK = 0;

// SIOD/SIOC: two-wire SCCB interface used to configure the camera sensor
// (similar in purpose to I2C SDA/SCL).
const int CAM_SIOD = 26, CAM_SIOC = 27;

// D0..D7: eight parallel pixel data connections from camera to ESP32.
const int CAM_D0 = 5, CAM_D1 = 18, CAM_D2 = 19, CAM_D3 = 21;
const int CAM_D4 = 36, CAM_D5 = 39, CAM_D6 = 34, CAM_D7 = 35;

// VSYNC: starts/ends a video frame; HREF marks valid pixel rows;
// PCLK indicates when camera pixel data should be sampled.
const int CAM_VSYNC = 25, CAM_HREF = 23, CAM_PCLK = 22;

// Only consider AprilTag ID 4. If another tag is seen, it is ignored.
// Tag ID is NOT the same thing as the AprilTag family (tag36h11).
const int TARGET_TAG_ID = 4; // Your currently printed AprilTag ID.

// -----------------------------------------------------------------------------
// DISTANCE ESTIMATION AND FOLLOWING CONTROLLER SETTINGS
// -----------------------------------------------------------------------------
// Measure the black outer tag square, corresponding to the detected corners.
const float TAG_WIDTH_M = 0.080f;        // 80 mm; change if the measured tag differs.
const float FOCAL_LENGTH_PX = 616.0f;   // Calibrate this
const float TARGET_DISTANCE_M = 0.30f;  // Desired camera-to-tag separation.
const float DISTANCE_DEADBAND_M = 0.05f;
const float KP_DISTANCE = 0.50f;        // throttle per meter of distance error.
const float KP_ANGLE = 0.80f;           // steering per radian of bearing error.
const float MAX_THROTTLE = 0.25f;
const float MAX_STEERING = 0.15f;
const float MAX_WHEEL_COMMAND = 0.30f;
// -----------------------------------------------------------------------------
// MOTOR DRIVER — ADAFRUIT TB6612 (TWO DC MOTORS)
// -----------------------------------------------------------------------------
// Each motor has two direction inputs. Keep the TB6612 PWMA, PWMB, and STBY
// pins HIGH by connecting them to the ESP32-CAM's regulated 3V3 output.
// Motor A is left and motor B is right. No microSD card can use these GPIOs.
// GPIO2 and GPIO15 are boot-strapping pins: verify normal startup with driver
// connected, and disconnect the motor battery during uploads/resets.
const int LEFT_IN1 = 13;    // TB6612 AIN1
const int LEFT_IN2 = 14;    // TB6612 AIN2
const int RIGHT_IN1 = 15;   // TB6612 BIN1
const int RIGHT_IN2 = 2;    // TB6612 BIN2

const bool ENABLE_MOTORS = true;  // Set true ONLY after power/wiring checks
const bool REVERSE_LEFT = false;   // Set true if left wheel drives backward
const bool REVERSE_RIGHT = false;  // Set true if right wheel drives backward
const int MOTOR_PWM_FREQ = 20000;
const int MOTOR_PWM_BITS = 8;      // 0.255 duty
const uint32_t MOTOR_PULSE_MS = 100; // Brief motion between camera captures

bool motorsReady = false;

// The OV2640 camera already uses LEDC channel 0. Use separate channels 4..7
// for motor inputs, requiring Arduino-ESP32 core 3.x.
void stopMotors() {
  if (!motorsReady) return;
  ledcWrite(LEFT_IN1, 0);
  ledcWrite(LEFT_IN2, 0);
  ledcWrite(RIGHT_IN1, 0);
  ledcWrite(RIGHT_IN2, 0);
}

bool initMotors() {
  pinMode(LEFT_IN1, OUTPUT); pinMode(LEFT_IN2, OUTPUT);
  pinMode(RIGHT_IN1, OUTPUT); pinMode(RIGHT_IN2, OUTPUT);
  digitalWrite(LEFT_IN1, LOW); digitalWrite(LEFT_IN2, LOW);
  digitalWrite(RIGHT_IN1, LOW); digitalWrite(RIGHT_IN2, LOW);

  bool ok = ledcAttachChannel(LEFT_IN1, MOTOR_PWM_FREQ, MOTOR_PWM_BITS, 4) &&
            ledcAttachChannel(LEFT_IN2, MOTOR_PWM_FREQ, MOTOR_PWM_BITS, 5) &&
            ledcAttachChannel(RIGHT_IN1, MOTOR_PWM_FREQ, MOTOR_PWM_BITS, 6) &&
            ledcAttachChannel(RIGHT_IN2, MOTOR_PWM_FREQ, MOTOR_PWM_BITS, 7);
  motorsReady = ok;
  if (ok) stopMotors();
  return ok;
}

// With PWMA/PWMB tied HIGH, IN1=PWM and IN2=LOW moves one direction;
// IN1=LOW and IN2=PWM moves the other. IN1=IN2=LOW coasts/stops driving.
void setWheel(int in1, int in2, float command, bool reverse) {
  command = constrain(command, -MAX_WHEEL_COMMAND, MAX_WHEEL_COMMAND);
  if (reverse) command = -command;
  int duty = (int)lroundf(fabsf(command) * 255.0f);
  ledcWrite(in1, 0);
  ledcWrite(in2, 0);
  if (command > 0.0f) ledcWrite(in1, duty);
  else if (command < 0.0f) ledcWrite(in2, duty);
}

void driveMotors(float left, float right) {
  if (!ENABLE_MOTORS || !motorsReady) return;
  setWheel(LEFT_IN1, LEFT_IN2, left, REVERSE_LEFT);
  setWheel(RIGHT_IN1, RIGHT_IN2, right, REVERSE_RIGHT);
}


// Global pointers hold the tag family and detector so they can be initialized
// once in setup() and reused for every new frame inside loop().
apriltag_family_t* tagFamily = nullptr;
apriltag_detector_t* detector = nullptr;

// -----------------------------------------------------------------------------
// CAMERA INITIALIZATION
// -----------------------------------------------------------------------------
// Returns true if the camera driver starts successfully; false on failure.
bool initCamera() {
  camera_config_t c = {}; // Start with all configuration fields zeroed.

  // The camera driver uses the ESP32's LEDC PWM peripheral to generate XCLK.
  // Here LEDC channel 0/timer 0 are used for the camera clock, not motor PWM.
  c.ledc_channel = LEDC_CHANNEL_0;
  c.ledc_timer = LEDC_TIMER_0;

  // Assign the parallel camera data pins.
  c.pin_d0 = CAM_D0; c.pin_d1 = CAM_D1;
  c.pin_d2 = CAM_D2; c.pin_d3 = CAM_D3;
  c.pin_d4 = CAM_D4; c.pin_d5 = CAM_D5;
  c.pin_d6 = CAM_D6; c.pin_d7 = CAM_D7;

  // Assign the camera timing, configuration, and power-control pins.
  c.pin_xclk = CAM_XCLK;
  c.pin_pclk = CAM_PCLK;
  c.pin_vsync = CAM_VSYNC;
  c.pin_href = CAM_HREF;
  c.pin_sccb_sda = CAM_SIOD;
  c.pin_sccb_scl = CAM_SIOC;
  c.pin_pwdn = CAM_PWDN;
  c.pin_reset = CAM_RESET;

  // Drive the camera clock at 20 MHz (common OV2640 setting).
  c.xclk_freq_hz = 20000000;

  // Feed the detector grayscale pixels (one byte per pixel), not JPEG data.
  // VGA is 640x480 pixels; higher resolution can cost more memory/time.
  c.pixel_format = PIXFORMAT_GRAYSCALE;
  c.frame_size = FRAMESIZE_VGA;

  // JPEG quality is included because camera_config_t has this field.
  // It does not control compression while PIXFORMAT_GRAYSCALE is selected.
  c.jpeg_quality = 12;

  // Hold just one frame buffer to reduce memory usage.
  c.fb_count = 1;

  // Prefer PSRAM (external RAM) when the board has it; otherwise use DRAM.
  // On this camera, large grayscale VGA frames are easier to buffer in PSRAM.
  c.fb_location = psramFound() ? CAMERA_FB_IN_PSRAM : CAMERA_FB_IN_DRAM;

  // Ask for the latest camera frame available when acquiring a frame.
  c.grab_mode = CAMERA_GRAB_LATEST;

  // Start the driver with the settings above.
  esp_err_t err = esp_camera_init(&c);
  if (err != ESP_OK) {
    // If camera pins, power, memory or cable are wrong, report the error.
    Serial.printf("ERROR: Camera init 0x%x; verify board pins/PSRAM\n", err);
    return false;
  }
  return true;
}

// -----------------------------------------------------------------------------
// APRILTAG DETECTOR INITIALIZATION
// -----------------------------------------------------------------------------
// The tag family defines valid bit patterns. The detector finds square tag
// borders and decodes their bit patterns from each grayscale frame.
bool initDetector() {
  tagFamily = tag36h11_create(); // Register the AprilTag '36h11' marker family.
  if (!tagFamily) return false;

  detector = apriltag_detector_create(); // Allocate detector state/configuration.
  if (!detector) return false;

  apriltag_detector_add_family(detector, tagFamily);

  // Speed/accuracy adjustment:
  // 2.0 means the detector searches a downsampled image (usually faster,
  // but small/distant tags may be harder to recognize).
  // 1.0 searches more detail but can run slower on the classic ESP32.
  detector->quad_decimate = 2.0f;

  // 0.0 = no additional image blur; >0 may help noisy frames at extra cost.
  detector->quad_sigma = 0.0f;

  // Improve the estimated positions of the four tag corners.
  detector->refine_edges = 1;

  // The classic ESP32 uses one detector worker in this configuration.
  detector->nthreads = 1;
  detector->debug = 0; // Disable extra detector debugging output.
  return true;
}

// -----------------------------------------------------------------------------
// HELPER — MEASURE HOW LARGE A DETECTED TAG LOOKS IN THE IMAGE
// -----------------------------------------------------------------------------
// A detected AprilTag reports its 4 corner positions, d->p[0] ... d->p[3].
// This function computes the length of every side and averages the four.
// The result is in PIXELS; the calibrated camera model estimates distance.
// Typically: tag closer to camera -> larger 'widthPx' value.
float tagSidePixels(const apriltag_detection_t* d) {
  float total = 0.0f;
  for (int i=0; i<4; ++i) {
    int j = (i+1) % 4; // Next corner; final corner wraps to first.
    float dx = (float)(d->p[i][0] - d->p[j][0]);
    float dy = (float)(d->p[i][1] - d->p[j][1]);
    total += sqrtf(dx*dx + dy*dy); // Pythagorean pixel distance.
  }
  return total / 4.0f; // Average of the four observed tag sides.
}

// -----------------------------------------------------------------------------
// SETUP — RUNS ONCE AFTER POWER-UP / RESET
// -----------------------------------------------------------------------------
void setup() {
  Serial.begin(115200); // CP2102 serial console baud rate.
  delay(800);           // Give the serial interface time to initialize.
  Serial.println("\nAprilTag distance, angle, and dry-run following");
  Serial.printf("Looking for tag36h11 ID %d\n", TARGET_TAG_ID);

  if (!initCamera()) {
    Serial.println("Camera failed. Check camera GPIO map and power.");
    while (true) delay(1000); // Stop running if no working camera.
  }
  if (!initDetector()) {
    Serial.println("AprilTag detector failed. Check library/PSRAM.");
    while (true) delay(1000); // Stop running if detector setup failed.
  }
  if (!initMotors()) {
    Serial.println("Motor PWM initialization failed.");
    while (true) delay(1000);
  }
  Serial.printf("Motor outputs: %s\n", ENABLE_MOTORS ? "ENABLED" : "DISABLED (dry run)");
  Serial.println("READY"); // Safe to show the printed tag to the camera.
}

// -----------------------------------------------------------------------------
// LOOP — RUNS REPEATEDLY, PROCESSING ONE FRAME AT A TIME
// -----------------------------------------------------------------------------
void loop() {
  stopMotors(); // Never hold a motor command while AprilTag detection runs.
  const uint32_t t0 = millis(); // Start timing this full processing cycle.

  // Request a camera frame. 'fb' points to the driver's image buffer.
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) {
    Serial.println("CAMERA: no frame");
    delay(100);
    return; // Skip this iteration; loop() will automatically run again.
  }

  // The AprilTag detector expects grayscale, 8-bit pixel data.
  // Also verify there are at least width*height bytes of image data.
  if (fb->format != PIXFORMAT_GRAYSCALE || fb->len < (size_t)fb->width * fb->height) {
    Serial.println("CAMERA: unexpected format");
    esp_camera_fb_return(fb); // Always release a borrowed camera buffer.
    delay(100);
    return;
  }

  // Wrap the camera pixels in the image structure AprilTag expects.
  // stride = bytes per image row, here 1 byte per pixel x frame width.
  // im.buf points to fb->buf — no extra frame copy is made here.
  image_u8_t im = {
    .width = (int)fb->width,
    .height = (int)fb->height,
    .stride = (int)fb->width,
    .buf = fb->buf
  };

  // Run AprilTag detection on this frame.
  // 'ds' is a collection of any detected tags, not just ID 4.
  zarray_t* ds = apriltag_detector_detect(detector, &im);

  // Initialize the best-matching tag measurements for this frame.
  bool found = false;
  float centerX = 0, centerY = 0, widthPx = 0;
  int n = ds ? zarray_size(ds) : 0;

  // Examine every detection, ignoring IDs other than TARGET_TAG_ID.
  for (int i = 0; i < n; ++i) {
    apriltag_detection_t* d = nullptr;
    zarray_get(ds, i, &d); // Get a pointer to detection i.
    if (!d || d->id != TARGET_TAG_ID) continue;

    const float w = tagSidePixels(d);
    if (w > widthPx) {
      // If multiple target-tag detections exist, keep the largest in the image.
      found = true;
      widthPx = w;
      centerX = d->c[0]; // Pixel x-position of tag center.
      centerY = d->c[1]; // Pixel y-position of tag center.
    }
  }

  int frameW = fb->width; // Preserve image width before returning buffer.
  if (ds) apriltag_detections_destroy(ds); // Free detection results.
  esp_camera_fb_return(fb); // Release camera frame for later captures.

  if (found) {
    // Normalized horizontal error:
    //   -1 = tag at left edge, 0 = tag centered, +1 = tag at right edge.
    // This shows where the target appears in the camera image.
    float errX = (centerX - frameW / 2.0f) / (frameW / 2.0f);

    // Estimate the distance from the camera to the tag.
    // This assumes the tag is approximately face-on; calibrate focal length.
    const float distanceM = FOCAL_LENGTH_PX * TAG_WIDTH_M / widthPx;

    // Bearing is positive when the tag is right of the image center.
    const float bearingRad = atanf((centerX - frameW * 0.5f) / FOCAL_LENGTH_PX);
    const float bearingDeg = bearingRad * (180.0f / PI);

    // Proportional distance/bearing controller.
    const float distanceError = distanceM - TARGET_DISTANCE_M;
    float throttle = 0.0f;
    float steering = 0.0f;
    if (distanceError > DISTANCE_DEADBAND_M) {
      throttle = constrain(KP_DISTANCE * distanceError, 0.0f, MAX_THROTTLE);
      steering = constrain(KP_ANGLE * bearingRad, -MAX_STEERING, MAX_STEERING);
    }

    // Differential-drive commands: positive steering turns right.
    // Forward-only wheel values for the initial safe bench test.
    const float left = constrain(throttle + steering, 0.0f, MAX_WHEEL_COMMAND);
    const float right = constrain(throttle - steering, 0.0f, MAX_WHEEL_COMMAND);

    // Print detection measurements, distance, bearing, and motor commands.
    Serial.printf("TAG ID=%d x=%.1f y=%.1f width=%.1fpx errorX=%+.2f detect=%lums\n",
                  TARGET_TAG_ID, centerX, centerY, widthPx, errX,
                  (unsigned long)(millis()-t0));
    Serial.printf("  EST distance=%.2fm bearing=%+.1fdeg | t=%.2f s=%+.2f L=%.2f R=%.2f | %s\n",
                  distanceM, bearingDeg, throttle, steering, left, right,
                  ENABLE_MOTORS ? "MOTOR PULSE" : "DRY RUN");

    // Because AprilTag detection may take over one second, drive only a short
    // pulse using the fresh result. Stop before taking the next image.
    if (ENABLE_MOTORS && (left > 0.0f || right > 0.0f)) {
      driveMotors(left, right);
      delay(MOTOR_PULSE_MS);
      stopMotors();
    }
  } else {
    // n may be >0 if other tags were found but ID 4 was not.
    Serial.printf("NO TAG ID=%d | detections=%d | detect=%lums\n",
                  TARGET_TAG_ID, n, (unsigned long)(millis()-t0));
  }

  stopMotors();
  delay(30); // Short pause between processing cycles.
}
