#include "lab_wifi.h"
#include <Arduino.h>
#include <Wire.h>
#include <VL53L4CD.h>
#include <math.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <WiFi.h>
#include <WebServer.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>

VL53L4CD sensor;

// Wi-Fi access point retained from WiFi_communication.ino.
const char *ssid = LAB_WIFI_SSID;
const char *password = LAB_WIFI_PASSWORD;
WebServer server(80);

// HTTP runs in its own task. Only loop() touches the sensor and motor.
// Copy complete commands/status under this short lock; never do I/O inside it.
portMUX_TYPE networkMux = portMUX_INITIALIZER_UNLOCKED;
char pendingCommand[64] = {0};
uint32_t pendingReceivedMs = 0;
bool commandPending = false;
char networkStatus[2048] = "{\"protocol\":3,\"ready\":0}";

// Explicit declarations also let this sketch be checked as ordinary C++.
void sensorFault(const char *reason);
void startWiFiControl();


// Aggressive VL53L4CD filtering
const uint16_t MIN_TRUSTED_MM = 30;
const uint16_t MAX_TRUSTED_MM = 600;

// Starting thresholds; tune from real measurements.
// ST's usual defaults are approximately
// 1024 kcps signal and 15 mm sigma.
const uint16_t MIN_SIGNAL_KCPS = 3000;
const uint16_t MAX_SIGMA_MM = 10;
const uint8_t MIN_SIGNAL_AMBIENT_RATIO = 25;

// Three consistent samples required for a new target
const uint8_t REQUIRED_GOOD_READINGS = 3;
const uint16_t MAX_SAMPLE_DIFFERENCE_MM = 35;

// BENCH TEST ONLY: uncertain readings mean clear.
// Set false before the robot drives on the ground.
const bool BENCH_UNCERTAIN_IS_CLEAR = true;

uint8_t goodReadingCount = 0;
uint16_t previousCandidateMM = 0;

// Diagnostic values
uint16_t signalKcps = 0;
uint16_t ambientKcps = 0;
uint16_t sigmaMM = 0;
uint8_t spadCount = 0;

const int SDA_PIN = 8;
const int SCL_PIN = 9;
const int LEFT_PWM = 41;
const int LEFT_DIR = 40;
const int RIGHT_PWM = 1;
const int RIGHT_DIR = 2;

// Both polarities reversed following the physical RT direction test.
// Positive wheel commands now move the robot forward.
const int LEFT_FORWARD_LEVEL = HIGH;
const int RIGHT_FORWARD_LEVEL = HIGH;
const int PWM_PINS[2] = {LEFT_PWM, RIGHT_PWM};
const int DIR_PINS[2] = {LEFT_DIR, RIGHT_DIR};
const int FORWARD_LEVELS[2] = {LEFT_FORWARD_LEVEL, RIGHT_FORWARD_LEVEL};

const int STOP_MM = 100;
const int RESTART_MM = 120;
const int FULL_DUTY_MM = 500;

// NEW: Any reported distance below 5 mm means clear.
const int IGNORE_BELOW_MM = 5;

constexpr float MAX_DUTY_PERCENT = 60.0f;

// Total left-minus-right allowance, as percent of one wheel's configured max.
constexpr float DIFF_AT_ZERO_THROTTLE_PERCENT = 200.0f;
constexpr float DIFF_AT_FULL_THROTTLE_PERCENT = 50.0f;
static_assert(DIFF_AT_ZERO_THROTTLE_PERCENT >= 0 &&
              DIFF_AT_ZERO_THROTTLE_PERCENT <= 200 &&
              DIFF_AT_FULL_THROTTLE_PERCENT >= 0 &&
              DIFF_AT_FULL_THROTTLE_PERCENT <= 200,
              "Differential allowances must be in 0..200 percent");

const bool WEAK_RETURN_MEANS_CLEAR = true;
const bool LIMIT_REVERSE_WITH_FRONT_TOF = false;

const uint32_t COMMAND_TIMEOUT_MS = 350;
const uint32_t SENSOR_TIMEOUT_MS = 200;
const uint32_t REVERSAL_PAUSE_MS = 100;

bool proximityStopped = true;
bool haveCommand = false;
bool haveReading = false;
bool sensorUsable = false;

int motorDirection[2] = {1, 1};
bool reversalWaiting[2] = {false, false};

uint32_t reversalStartedMs[2] = {0, 0};
uint32_t lastCommandMs = 0;
uint32_t lastReadingMs = 0;
uint32_t lastPollMs = 0;
uint32_t lastReportMs = 0;

float requestedThrottle = 0;
float distanceLimit = 0;
float appliedDuty[2] = {0, 0};
float requestedSteering = 0; // -100 = full left, +100 = full right.
float mixedDuty[2] = {0, 0}; // Wheel requests before ToF limiting.
float targetDuty[2] = {0, 0}; // After limiting, before reversal pause.
float tofScale = 0;
float diffAllowancePercent = 0;
float requestedDiffPercent = 0; // Signed LEFT minus RIGHT, before ToF scaling.
float mixMeanShiftPercent = 0; // Both-wheel shift used to preserve differential.

// Additional diagnostics; they do not change the filtering decisions.
uint16_t signalPerSpadKcps = 0;
uint16_t ambientPerSpadKcps = 0;
uint32_t sampleCount = 0, acceptedSamples = 0, rejectedSamples = 0;
uint32_t hardwareErrorSamples = 0, i2cErrorCount = 0, timeoutCount = 0;
uint32_t sampleIntervalMs = 0;
int candidateDeltaMM = -1;
uint8_t lastI2CStatus = 0;
bool lastDataReady = false, lastReadTimedOut = false;
uint32_t lastSerialReportMs = 0;

int distanceMM = -1;
int rangeStatus = -1;
const char *tofState = "WAIT";

void rejectMeasurement(const char *reason) {
  rejectedSamples++;
  goodReadingCount = 0;

  if (BENCH_UNCERTAIN_IS_CLEAR) {
    // No trustworthy obstacle detected.
    // Allow controller to use configured max duty.
    distanceLimit = MAX_DUTY_PERCENT;
    proximityStopped = false;
    sensorUsable = true;
    tofState = reason;
  } else {
    // Fail-safe policy for actual driving.
    sensorFault(reason);
  }
}

// ------------------------------------------------
// MOTOR
// ------------------------------------------------

void setMotorDuty(uint8_t motor, float percent) {
  float target = constrain(percent, -MAX_DUTY_PERCENT, MAX_DUTY_PERCENT);
  if (target == 0) {
    ledcWrite(PWM_PINS[motor], 0);
    appliedDuty[motor] = 0;
    reversalWaiting[motor] = false;
    return;
  }
  int desiredDirection = target > 0 ? 1 : -1;
  if (desiredDirection != motorDirection[motor]) {
    ledcWrite(PWM_PINS[motor], 0);
    appliedDuty[motor] = 0;
    if (!reversalWaiting[motor]) {
      reversalWaiting[motor] = true;
      reversalStartedMs[motor] = millis();
    }
    if ((uint32_t)(millis() - reversalStartedMs[motor]) < REVERSAL_PAUSE_MS) return;
    digitalWrite(DIR_PINS[motor], desiredDirection > 0
        ? FORWARD_LEVELS[motor] : !FORWARD_LEVELS[motor]);
    motorDirection[motor] = desiredDirection;
  }
  reversalWaiting[motor] = false;
  appliedDuty[motor] = target;
  uint32_t pwm = (uint32_t)(fabsf(target) * 255.0f / 100.0f + 0.5f);
  ledcWrite(PWM_PINS[motor], pwm);
}

void stopMotors() {
  targetDuty[0] = targetDuty[1] = 0;
  setMotorDuty(0, 0);
  setMotorDuty(1, 0);
}

// ------------------------------------------------
// FAULTS
// ------------------------------------------------

void sensorFault(const char *reason) {
  distanceLimit = 0;
  sensorUsable = false;
  proximityStopped = true;
  tofState = reason;
}

void haltWithError(const char *message) {
  stopMotors();
  Serial.println(message);
  while (true) delay(1000);
}

// ------------------------------------------------
// CONTROLLER INPUT
// ------------------------------------------------

// Both values must arrive in ONE packet. An old throttle-only client is rejected.
bool parseCommand(const char *line, float &throttle, float &steering) {
  if (strlen(line) < 7 || line[0] != 'T' || line[1] != ':') return false;
  char *end;
  throttle = strtof(line + 2, &end);
  if (end == line + 2 || strncmp(end, ",S:", 3) != 0 ||
      !isfinite(throttle) || throttle < -100 || throttle > 100) return false;
  const char *start = end + 3;
  steering = strtof(start, &end);
  return end != start && *end == '\0' && isfinite(steering) &&
      steering >= -100 && steering <= 100;
}

void acceptCommand(char *line) {
  float throttle, steering;
  if (!parseCommand(line, throttle, steering)) return;
  requestedThrottle = throttle;
  requestedSteering = steering;
  lastCommandMs = millis();
  haveCommand = true;
}

// Validate before publishing; acceptCommand() still performs the original
// validation in loop(). Invalid HTTP input cannot refresh the watchdog.
bool queueWiFiCommand(const char *line) {
  float throttle, steering;
  if (strlen(line) >= sizeof(pendingCommand) ||
      !parseCommand(line, throttle, steering)) return false;
  portENTER_CRITICAL(&networkMux);
  strcpy(pendingCommand, line);
  pendingReceivedMs = millis();
  commandPending = true;
  portEXIT_CRITICAL(&networkMux);
  return true;
}

void pollWiFiCommands() {
  char line[64];
  uint32_t receivedMs = 0;
  bool received = false;

  portENTER_CRITICAL(&networkMux);
  if (commandPending) {
    memcpy(line, pendingCommand, sizeof(line));
    receivedMs = pendingReceivedMs;
    commandPending = false;
    received = true;
  }
  portEXIT_CRITICAL(&networkMux);

  if (received &&
      (uint32_t)(millis() - receivedMs) < COMMAND_TIMEOUT_MS) {
    acceptCommand(line);
    // Measure command age from HTTP receipt, not from consumption in loop().
    lastCommandMs = receivedMs;
  }
}

void copyNetworkStatus(char *destination) {
  portENTER_CRITICAL(&networkMux);
  memcpy(destination, networkStatus, sizeof(networkStatus));
  portEXIT_CRITICAL(&networkMux);
}

void handleCommand() {
  // Python POSTs T:<signed throttle>,S:<signed steering>.
  if (!server.hasArg("plain")) {
    server.send(400, "text/plain", "Missing T: command body\n");
    return;
  }

  String body = server.arg("plain");
  size_t length = body.length();
  if (length == 0 || length >= sizeof(pendingCommand) ||
      strlen(body.c_str()) != length) {
    server.send(400, "text/plain", "Invalid command length or embedded NUL\n");
    return;
  }

  char line[64];
  memcpy(line, body.c_str(), length);
  while (length && (line[length - 1] == '\r' || line[length - 1] == '\n')) {
    --length;
  }
  line[length] = '\0';

  if (!queueWiFiCommand(line)) {
    server.send(400, "text/plain", "Use T:<-100..100>,S:<-100..100>\n");
    return;
  }

  char status[2048];
  copyNetworkStatus(status);
  server.sendHeader("Cache-Control", "no-store");
  // OK acknowledges receipt. JSON telemetry is refreshed every 50 ms.
  server.send(200, "text/plain", String("OK\n") + status);
}

void wifiServerTask(void *) {
  for (;;) {
    server.handleClient();
    // A stalled HTTP client blocks this task only, never the motor watchdog.
    vTaskDelay(1);
  }
}

void startWiFiControl() {
  WiFi.mode(WIFI_AP);
  if (!WiFi.softAP(ssid, password)) {
    haltWithError("Wi-Fi access point failed to start.");
  }

  server.on("/", HTTP_GET, []() {
    server.send(200, "text/plain",
        "Robot Wi-Fi controller is ready.\n"
        "Run controller_wifi.py on the PC connected to the configured test network.\n"
        "GET /status shows telemetry; POST /command accepts T:<throttle>,S:<steering>.\n");
  });
  server.on("/status", HTTP_GET, []() {
    char status[2048];
    copyNetworkStatus(status);
    server.sendHeader("Cache-Control", "no-store");
    server.send(200, "text/plain", status);
  });
  server.on("/command", HTTP_POST, handleCommand);
  server.onNotFound([]() {
    server.send(404, "text/plain", "Use GET /status or POST /command.\n");
  });
  server.begin();

  if (xTaskCreate(wifiServerTask, "robot_http", 8192,
                  nullptr, 1, nullptr) != pdPASS) {
    haltWithError("Could not start HTTP task.");
  }

  Serial.print("Wi-Fi SSID: ");
  Serial.println(ssid);
  Serial.print("Robot IP: ");
  Serial.println(WiFi.softAPIP());
}

// ------------------------------------------------
// TOF DISTANCE
// ------------------------------------------------


void applyDistanceReading(uint16_t mm, uint8_t status) {
  sampleIntervalMs = haveReading ? (uint32_t)(millis() - lastReadingMs) : 0;
  candidateDeltaMM = goodReadingCount > 0
      ? abs((int)mm - (int)previousCandidateMM) : -1;
  sampleCount++;
  signalPerSpadKcps = sensor.ranging_data.signal_per_spad_kcps;
  ambientPerSpadKcps = sensor.ranging_data.ambient_per_spad_kcps;
  distanceMM = mm;
  rangeStatus = status;
  haveReading = true;
  lastReadingMs = millis();

  // Read extra quality metrics from the Pololu library.
  signalKcps = sensor.ranging_data.signal_rate_kcps;
  ambientKcps = sensor.ranging_data.ambient_rate_kcps;
  sigmaMM = sensor.ranging_data.sigma_mm;
  spadCount = sensor.ranging_data.number_of_spad;

  // Serious device/processing failures still stop the motor.
  if (status == 5 || status == 8 ||
      status == 10 || status == 255) {
    hardwareErrorSamples++;
    goodReadingCount = 0;
    sensorFault("SENSOR_ERROR");
    return;
  }

  // 1. Strict status filter: only accept status 0.
  if (status != 0) {
    rejectMeasurement("BAD_STATUS");
    return;
  }

  // 2. Reject distances outside our trusted range.
  if (mm < MIN_TRUSTED_MM || mm > MAX_TRUSTED_MM) {
    rejectMeasurement("OUT_OF_RANGE");
    return;
  }

  // 3. Reject low return-signal strength.
  if (signalKcps < MIN_SIGNAL_KCPS) {
    rejectMeasurement("WEAK_SIGNAL");
    return;
  }

  // 4. Reject excessive measurement uncertainty.
  if (sigmaMM > MAX_SIGMA_MM) {
    rejectMeasurement("HIGH_SIGMA");
    return;
  }

  // 5. Reject poor signal relative to ambient light.
  if ((uint32_t)signalKcps <
      (uint32_t)ambientKcps *
          MIN_SIGNAL_AMBIENT_RATIO) {
    rejectMeasurement("LOW_SNR");
    return;
  }

  // 6. Check temporal consistency.
  // This function is called once per NEW sensor sample.
  if (goodReadingCount == 0 ||
      abs((int)mm - (int)previousCandidateMM) >
          MAX_SAMPLE_DIFFERENCE_MM) {
    goodReadingCount = 1;
  } else if (goodReadingCount < REQUIRED_GOOD_READINGS) {
    goodReadingCount++;
  }

  previousCandidateMM = mm;

  if (goodReadingCount < REQUIRED_GOOD_READINGS) {
    // Not confirmed yet.
    if (BENCH_UNCERTAIN_IS_CLEAR) {
      distanceLimit = MAX_DUTY_PERCENT;
      proximityStopped = false;
      sensorUsable = true;
      tofState = "VERIFYING";
    } else {
      distanceLimit = 0;
      proximityStopped = true;
      sensorUsable = true;
      tofState = "VERIFYING";
    }
    return;
  }

  acceptedSamples++;
  // 7. Measurement accepted.
  // Apply original stop/restart and speed limiting.

  if (mm <= STOP_MM) {
    proximityStopped = true;
  } else if (mm >= RESTART_MM) {
    proximityStopped = false;
  }

  float fraction =
      (float)((int)mm - STOP_MM) /
      (FULL_DUTY_MM - STOP_MM);

  fraction = constrain(fraction, 0.0f, 1.0f);

  distanceLimit = proximityStopped
      ? 0
      : fraction * MAX_DUTY_PERCENT;

  sensorUsable = true;
  tofState = "VALID_FILTERED";
}


// ------------------------------------------------
// SENSOR POLLING
// ------------------------------------------------

void pollSensor() {
  uint32_t now = millis();

  if (now - lastPollMs < 5) return;
  lastPollMs = now;

  bool ready = sensor.dataReady();
  lastDataReady = ready;
  lastI2CStatus = sensor.last_status;

  if (sensor.last_status != 0) {
    i2cErrorCount++;
    sensorFault("I2C_ERROR");
    return;
  }

  if (!ready) return;

  uint16_t mm = sensor.read(false);
  bool timedOut = sensor.timeoutOccurred();
  lastReadTimedOut = timedOut;
  lastI2CStatus = sensor.last_status;
  if (timedOut) timeoutCount++;
  if (lastI2CStatus != 0) i2cErrorCount++;

  if (timedOut || sensor.last_status != 0) {
    sensorFault(
        timedOut ? "TIMEOUT" : "I2C_ERROR");
    return;
  }

  applyDistanceReading(
      mm, sensor.ranging_data.range_status);
}

// ------------------------------------------------
// COMMAND WATCHDOG AND MOTOR OUTPUT
// ------------------------------------------------

bool commandIsFresh() {
  return haveCommand &&
      (uint32_t)(millis() - lastCommandMs)
      < COMMAND_TIMEOUT_MS;
}

void mixWheelCommands(float throttlePercent, float steeringPercent,
                      float &leftPercent, float &rightPercent) {
  // Work in percentages of the configured max, not absolute PWM duty.
  float t = constrain(throttlePercent, -100.0f, 100.0f);
  float s = constrain(steeringPercent, -100.0f, 100.0f) / 100.0f;
  diffAllowancePercent = DIFF_AT_ZERO_THROTTLE_PERCENT +
      (DIFF_AT_FULL_THROTTLE_PERCENT - DIFF_AT_ZERO_THROTTLE_PERCENT) *
      fabsf(t) / 100.0f;
  requestedDiffPercent = s * diffAllowancePercent;

  // Start with t +/- half the requested difference. If either wheel would
  // exceed +/-100, shift BOTH equally toward zero until it fits. This transfers
  // unused headroom to the other wheel without losing the requested difference.
  // The feasible average lies between -100+abs(half) and 100-abs(half).
  float halfDifference = requestedDiffPercent * 0.5f;
  float meanLimit = 100.0f - fabsf(halfDifference);
  float adjustedMean = constrain(t, -meanLimit, meanLimit);
  mixMeanShiftPercent = adjustedMean - t;
  leftPercent = adjustedMean + halfDifference;
  rightPercent = adjustedMean - halfDifference;
}

void updateMotor() {
  if (!haveReading || (uint32_t)(millis() - lastReadingMs) >= SENSOR_TIMEOUT_MS) {
    sensorFault("STALE");
  }

  float leftPercent, rightPercent;
  mixWheelCommands(requestedThrottle, -requestedSteering, leftPercent, rightPercent);
  mixedDuty[0] = leftPercent * MAX_DUTY_PERCENT / 100.0f;
  mixedDuty[1] = rightPercent * MAX_DUTY_PERCENT / 100.0f;

  if (!commandIsFresh() || !sensorUsable) {
    tofScale = 0;
    stopMotors();
    return;
  }

  // Apply one common scale so the ToF cap preserves the steering ratio.
  // Any wheel commanded forward is subject to the front sensor, including
  // the inside wheel during a sharp reverse turn. Straight reverse can retreat.
  float cappedMagnitude = 0;
  for (uint8_t motor = 0; motor < 2; motor++) {
    float component = LIMIT_REVERSE_WITH_FRONT_TOF
        ? fabsf(mixedDuty[motor]) : (mixedDuty[motor] > 0 ? mixedDuty[motor] : 0);
    if (component > cappedMagnitude) cappedMagnitude = component;
  }
  tofScale = 1.0f;
  if (cappedMagnitude > distanceLimit && cappedMagnitude > 0) {
    tofScale = distanceLimit / cappedMagnitude;
  }
  for (uint8_t motor = 0; motor < 2; motor++) {
    targetDuty[motor] = mixedDuty[motor] * tofScale;
    setMotorDuty(motor, targetDuty[motor]);
  }
}

// ------------------------------------------------
// TELEMETRY
// ------------------------------------------------


void reportStatus() {
  uint32_t now = millis();
  if ((uint32_t)(now - lastReportMs) < 50) return;
  lastReportMs = now;

  // All 8 Pololu RangingData members plus the software's diagnostic state.
  // -1 means a value is unavailable; no raw-register reads are added.
  char message[2048];
  int n = snprintf(message, sizeof(message),
      "{\"protocol\":3,\"ready\":1,\"ms\":%lu,\"frame\":%lu,"
      "\"range_mm\":%d,\"range_status\":%d,\"signal_kcps\":%u,\"ambient_kcps\":%u,"
      "\"sigma_mm\":%u,\"spads\":%u,\"signal_per_spad_kcps\":%u,\"ambient_per_spad_kcps\":%u,"
      "\"age_ms\":%ld,\"sample_dt_ms\":%lu,\"candidate_delta_mm\":%d,"
      "\"good\":%u,\"required\":%u,\"accepted\":%lu,\"rejected\":%lu,\"hardware_errors\":%lu,"
      "\"tof\":\"%s\",\"sensor_usable\":%d,\"filtered_valid\":%d,\"proximity_stopped\":%d,"
      "\"bench_clear\":%d,\"i2c_status\":%u,\"data_ready\":%d,\"read_timed_out\":%d,"
      "\"i2c_errors\":%lu,\"timeouts\":%lu,\"command_age_ms\":%ld,\"link\":%d,"
      "\"throttle\":%.2f,\"steering\":%.2f,\"cap\":%.2f,\"scale\":%.4f,"
      "\"diff_allowance_pct\":%.2f,\"requested_diff_pct\":%.2f,\"mix_mean_shift_pct\":%.2f,"
      "\"left_mixed\":%.2f,\"right_mixed\":%.2f,\"left_target\":%.2f,\"right_target\":%.2f,"
      "\"left_out\":%.2f,\"right_out\":%.2f,\"left_reversing\":%d,\"right_reversing\":%d,"
      "\"min_mm\":%u,\"max_mm\":%u,\"min_signal\":%u,\"max_sigma\":%u,\"min_ratio\":%u,"
      "\"max_delta_mm\":%u,\"stop_mm\":%d,\"restart_mm\":%d,\"full_mm\":%d,"
      "\"max_duty\":%.1f,\"sensor_timeout_ms\":%lu,\"command_timeout_ms\":%lu,"
      "\"reverse_limited\":%d,\"timing_budget_ms\":50,\"intermeasurement_ms\":60}",
      (unsigned long)now, (unsigned long)sampleCount,
      distanceMM, rangeStatus, (unsigned)signalKcps, (unsigned)ambientKcps,
      (unsigned)sigmaMM, (unsigned)spadCount, (unsigned)signalPerSpadKcps, (unsigned)ambientPerSpadKcps,
      haveReading ? (long)(uint32_t)(now - lastReadingMs) : -1L,
      (unsigned long)sampleIntervalMs, candidateDeltaMM,
      (unsigned)goodReadingCount, (unsigned)REQUIRED_GOOD_READINGS,
      (unsigned long)acceptedSamples, (unsigned long)rejectedSamples, (unsigned long)hardwareErrorSamples,
      tofState, sensorUsable, strcmp(tofState, "VALID_FILTERED") == 0, proximityStopped,
      BENCH_UNCERTAIN_IS_CLEAR, (unsigned)lastI2CStatus, lastDataReady, lastReadTimedOut,
      (unsigned long)i2cErrorCount, (unsigned long)timeoutCount,
      haveCommand ? (long)(uint32_t)(now - lastCommandMs) : -1L, commandIsFresh(),
      requestedThrottle, requestedSteering, distanceLimit, tofScale,
      diffAllowancePercent, requestedDiffPercent, mixMeanShiftPercent,
      mixedDuty[0], mixedDuty[1], targetDuty[0], targetDuty[1],
      appliedDuty[0], appliedDuty[1], reversalWaiting[0], reversalWaiting[1],
      (unsigned)MIN_TRUSTED_MM, (unsigned)MAX_TRUSTED_MM, (unsigned)MIN_SIGNAL_KCPS,
      (unsigned)MAX_SIGMA_MM, (unsigned)MIN_SIGNAL_AMBIENT_RATIO, (unsigned)MAX_SAMPLE_DIFFERENCE_MM,
      STOP_MM, RESTART_MM, FULL_DUTY_MM, MAX_DUTY_PERCENT,
      (unsigned long)SENSOR_TIMEOUT_MS, (unsigned long)COMMAND_TIMEOUT_MS,
      LIMIT_REVERSE_WITH_FRONT_TOF);
  if (n > 0 && n < (int)sizeof(message)) {
    portENTER_CRITICAL(&networkMux);
    memcpy(networkStatus, message, (size_t)n + 1);
    portEXIT_CRITICAL(&networkMux);
  }

  // Keep optional USB diagnostics short; never wait for a PC to read them.
  if ((uint32_t)(now - lastSerialReportMs) >= 200) {
    lastSerialReportMs = now;
    char compact[180];
    int m = snprintf(compact, sizeof(compact),
        "d=%d rs=%d sig=%u amb=%u sg=%u spad=%u n=%u/%u L=%.1f R=%.1f link=%d tof=%s\n",
        distanceMM, rangeStatus, (unsigned)signalKcps, (unsigned)ambientKcps,
        (unsigned)sigmaMM, (unsigned)spadCount, (unsigned)goodReadingCount,
        (unsigned)REQUIRED_GOOD_READINGS, appliedDuty[0], appliedDuty[1], commandIsFresh(), tofState);
    if (m > 0 && m < (int)sizeof(compact) && Serial && Serial.availableForWrite() >= m) {
      Serial.write((const uint8_t *)compact, m);
    }
  }
}


// ------------------------------------------------
// SETUP
// ------------------------------------------------

void setup() {
  Serial.begin(115200);

  for (uint8_t motor = 0; motor < 2; motor++) {
    pinMode(PWM_PINS[motor], OUTPUT);
    digitalWrite(PWM_PINS[motor], LOW);
    pinMode(DIR_PINS[motor], OUTPUT);
    digitalWrite(DIR_PINS[motor], FORWARD_LEVELS[motor]);
  }
  for (uint8_t motor = 0; motor < 2; motor++) {
    if (!ledcAttach(PWM_PINS[motor], 20000, 8)) {
      haltWithError("Motor PWM setup failed.");
    }
  }

  stopMotors();
  delay(1500);

  if (!Wire.begin(SDA_PIN, SCL_PIN, 100000)) {
    haltWithError("I2C setup failed.");
  }

  Wire.setTimeOut(20);
  sensor.setTimeout(200);

  if (!sensor.init()) {
    haltWithError("ToF not detected: check wiring.");
  }

  if (!sensor.setRangeTiming(50, 60)) {
    haltWithError("ToF timing setup failed.");
  }

  sensor.startContinuous();

  if (sensor.last_status != 0) {
    haltWithError("ToF start failed.");
  }

  startWiFiControl();

  Serial.println("READY Wi-Fi v3: additive steering, stationary spin, reversed motor polarity.");
  Serial.println("POST T:<-100..100>,S:<-100..100>; S negative=left, positive=right");
}

// ------------------------------------------------
// MAIN LOOP
// ------------------------------------------------

void loop() {
  pollWiFiCommands();
  updateMotor();

  pollSensor();

  pollWiFiCommands();
  updateMotor();

  reportStatus();

  delay(1);
}
