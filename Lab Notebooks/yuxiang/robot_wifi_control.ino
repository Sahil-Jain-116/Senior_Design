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
/*
External supply +6 V to Pololu VIN
External supply negative to Pololu GND
ESP32 GND	to Pololu GND
Motor’s two power wires	to Pololu OUT1 and OUT2
ESP32 GPIO6 to	Pololu IN1/EN
ESP32 GPIO7	to Pololu IN2/PH
Pololu PMODE to GND
Pololu SLP to ESP32 3V3
Pololu VM, IMODE, FLT, CS, VREF	Leave unconnected
*/
//run py controller_wifi.py after disconnecting usb and connecting to the esp32 wifi.
// Wi-Fi access point retained from WiFi_communication.ino.
const char *ssid = LAB_WIFI_SSID;
const char *password = LAB_WIFI_PASSWORD;
WebServer server(80);

// HTTP runs in its own task. Only loop() touches the sensor and motor.
// Copy complete commands/status under this short lock; never do I/O inside it.
portMUX_TYPE networkMux = portMUX_INITIALIZER_UNLOCKED;
char pendingCommand[32] = {0};
uint32_t pendingReceivedMs = 0;
bool commandPending = false;
char networkStatus[200] = "Starting; motor stopped.\n";

// Explicit declarations also let this sketch be checked as ordinary C++.
void sensorFault(const char *reason);
void startWiFiControl();


// Aggressive VL53L4CD filtering
const uint16_t MIN_TRUSTED_MM = 30;
const uint16_t MAX_TRUSTED_MM = 600;

// Starting thresholds; tune from real measurements.
// ST's usual defaults are approximately
// 1024 kcps signal and 15 mm sigma.
const uint16_t MIN_SIGNAL_KCPS = 2000;
const uint16_t MAX_SIGMA_MM = 10;
const uint8_t MIN_SIGNAL_AMBIENT_RATIO = 3;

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
const int PWM_PIN = 6;
const int DIR_PIN = 7;
const int FORWARD_LEVEL = HIGH;

const int STOP_MM = 100;
const int RESTART_MM = 120;
const int FULL_DUTY_MM = 500;

// NEW: Any reported distance below 5 mm means clear.
const int IGNORE_BELOW_MM = 5;

constexpr float MAX_DUTY_PERCENT = 60.0f;

const bool WEAK_RETURN_MEANS_CLEAR = true;
const bool LIMIT_REVERSE_WITH_FRONT_TOF = false;

const uint32_t COMMAND_TIMEOUT_MS = 350;
const uint32_t SENSOR_TIMEOUT_MS = 200;
const uint32_t REVERSAL_PAUSE_MS = 100;

bool proximityStopped = true;
bool haveCommand = false;
bool haveReading = false;
bool sensorUsable = false;

int motorDirection = 1;
bool reversalWaiting = false;

uint32_t reversalStartedMs = 0;
uint32_t lastCommandMs = 0;
uint32_t lastReadingMs = 0;
uint32_t lastPollMs = 0;
uint32_t lastReportMs = 0;

float requestedThrottle = 0;
float distanceLimit = 0;
float appliedDuty = 0;

int distanceMM = -1;
int rangeStatus = -1;
const char *tofState = "WAIT";

void rejectMeasurement(const char *reason) {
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

void setMotorDuty(float percent) {
  float target = constrain(
      percent, -MAX_DUTY_PERCENT, MAX_DUTY_PERCENT);

  if (target == 0) {
    ledcWrite(PWM_PIN, 0);
    appliedDuty = 0;
    reversalWaiting = false;
    return;
  }

  int desiredDirection = target > 0 ? 1 : -1;

  if (desiredDirection != motorDirection) {
    ledcWrite(PWM_PIN, 0);
    appliedDuty = 0;

    if (!reversalWaiting) {
      reversalWaiting = true;
      reversalStartedMs = millis();
    }

    if ((uint32_t)(millis() - reversalStartedMs)
        < REVERSAL_PAUSE_MS) {
      return;
    }

    digitalWrite(
        DIR_PIN,
        desiredDirection > 0
            ? FORWARD_LEVEL
            : !FORWARD_LEVEL);

    motorDirection = desiredDirection;
  }

  reversalWaiting = false;
  appliedDuty = target;

  uint32_t pwm = (uint32_t)(
      fabsf(target) * 255.0f / 100.0f + 0.5f);

  ledcWrite(PWM_PIN, pwm);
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
  setMotorDuty(0);
  Serial.println(message);
  while (true) delay(1000);
}

// ------------------------------------------------
// CONTROLLER INPUT
// ------------------------------------------------

void acceptCommand(char *line) {
  if (line[0] != 'T' || line[1] != ':') return;

  char *end;
  float value = strtof(line + 2, &end);

  if (end == line + 2 ||
      *end != '\0' ||
      !isfinite(value) ||
      value < -100 ||
      value > 100) {
    return;
  }

  requestedThrottle = value;
  lastCommandMs = millis();
  haveCommand = true;
}

// Validate before publishing; acceptCommand() still performs the original
// validation in loop(). Invalid HTTP input cannot refresh the watchdog.
bool queueWiFiCommand(const char *line) {
  if (strlen(line) < 3 || strlen(line) >= sizeof(pendingCommand) ||
      line[0] != 'T' || line[1] != ':') return false;

  char *end;
  float value = strtof(line + 2, &end);
  if (end == line + 2 || *end != '\0' || !isfinite(value) ||
      value < -100 || value > 100) return false;

  portENTER_CRITICAL(&networkMux);
  strcpy(pendingCommand, line);
  pendingReceivedMs = millis();
  commandPending = true;  // Latest complete command replaces any older pending one.
  portEXIT_CRITICAL(&networkMux);
  return true;
}

void pollWiFiCommands() {
  char line[32];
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
  // Python POSTs the same ASCII T:-100..100 line used by the serial version.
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

  char line[32];
  memcpy(line, body.c_str(), length);
  while (length && (line[length - 1] == '\r' || line[length - 1] == '\n')) {
    --length;
  }
  line[length] = '\0';

  if (!queueWiFiCommand(line)) {
    server.send(400, "text/plain", "Use T:<number from -100 to 100>\n");
    return;
  }

  char status[200];
  copyNetworkStatus(status);
  server.sendHeader("Cache-Control", "no-store");
  // OK acknowledges receipt. The status snapshot is refreshed every 200 ms.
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
        "GET /status shows telemetry; POST /command accepts T:-100..100.\n");
  });
  server.on("/status", HTTP_GET, []() {
    char status[200];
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

  if (sensor.last_status != 0) {
    sensorFault("I2C_ERROR");
    return;
  }

  if (!ready) return;

  uint16_t mm = sensor.read(false);
  bool timedOut = sensor.timeoutOccurred();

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

void updateMotor() {
  if (!haveReading ||
      (uint32_t)(millis() - lastReadingMs)
      >= SENSOR_TIMEOUT_MS) {
    sensorFault("STALE");
  }

  if (!commandIsFresh() || !sensorUsable) {
    setMotorDuty(0);
    return;
  }

  float requestedDuty =
      requestedThrottle *
      MAX_DUTY_PERCENT / 100.0f;

  float limit =
      (requestedDuty >= 0 ||
       LIMIT_REVERSE_WITH_FRONT_TOF)
          ? distanceLimit
          : MAX_DUTY_PERCENT;

  float magnitude = fabsf(requestedDuty);

  if (magnitude > limit) {
    magnitude = limit;
  }

  setMotorDuty(
      requestedDuty < 0
          ? -magnitude
          : magnitude);
}

// ------------------------------------------------
// TELEMETRY
// ------------------------------------------------


void reportStatus() {
  uint32_t now = millis();

  if (now - lastReportMs < 200) return;
  lastReportMs = now;

  char message[200];

  int n = snprintf(
      message, sizeof(message),
      "d=%d rs=%d sig=%u amb=%u sg=%u "
      "n=%u/%u req=%.0f%% cap=%.0f%% "
      "out=%.0f%% link=%d tof=%s\n",
      distanceMM,
      rangeStatus,
      signalKcps,
      ambientKcps,
      sigmaMM,
      goodReadingCount,
      REQUIRED_GOOD_READINGS,
      requestedThrottle,
      distanceLimit,
      appliedDuty,
      commandIsFresh() ? 1 : 0,
      tofState
  );

  if (n > 0 && n < (int)sizeof(message)) {
    portENTER_CRITICAL(&networkMux);
    memcpy(networkStatus, message, (size_t)n + 1);
    portEXIT_CRITICAL(&networkMux);
  }

  if (n > 0 && n < (int)sizeof(message) &&
      Serial && Serial.availableForWrite() >= n) {
    Serial.write((const uint8_t *)message, n);
  }
}


// ------------------------------------------------
// SETUP
// ------------------------------------------------

void setup() {
  Serial.begin(115200);

  pinMode(PWM_PIN, OUTPUT);
  digitalWrite(PWM_PIN, LOW);

  pinMode(DIR_PIN, OUTPUT);
  digitalWrite(DIR_PIN, FORWARD_LEVEL);

  if (!ledcAttach(PWM_PIN, 20000, 8)) {
    delay(1500);
    Serial.println("PWM setup failed.");
    while (true) delay(1000);
  }

  setMotorDuty(0);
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

  Serial.println("READY Wi-Fi: original v4 motor/ToF logic retained.");
  Serial.println("T:-100 reverse, T:0 stop, T:100 forward");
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
