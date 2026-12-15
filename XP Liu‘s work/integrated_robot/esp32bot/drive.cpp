#include <Arduino.h>
#include <Preferences.h>
#include <WebServer.h>
#include <esp_timer.h>

#include "controls.h"
#include "drive.h"
#include "peripherals.h"

namespace {
constexpr int runPin = 1;
constexpr int batterySensePin = 4;
constexpr int pwmPins[] = {18, 47};     // left, right
constexpr int dirPins[] = {21, 7};
constexpr int faultPins[] = {38, 48};   // active low
constexpr int pwmFrequencyHz = 20000;
constexpr int pwmResolutionBits = 8;
constexpr uint32_t maxDuty = 255;       // out of 255
constexpr int batteryDividerRatio = 5;
constexpr int minBatteryMv = 6300;
constexpr uint32_t commandTimeoutMs = 450;
constexpr uint32_t driverSettleMs = 12;
constexpr uint32_t dutyRampMs = 80;

enum Motion { Stopped, Forward, Reverse, Left, Right, ForwardLeft, ForwardRight, ReverseLeft, ReverseRight };
constexpr const char *motionNames[] = {"stopped", "forward", "reverse", "left", "right",
                                       "forward left", "forward right", "reverse left", "reverse right"};

WebServer http(80);
SemaphoreHandle_t driveMutex;
volatile uint32_t faultEdges[2] = {};  // Each aligned word has a single ISR writer.
uint32_t edgesAtEnable[2] = {};
bool driveAvailable = false;
char bootId[17] = {};
uint32_t session = 0;                  // zero means disarmed
uint32_t commandDeadline = 0;
uint32_t motionStartedAt = 0;
Motion motion = Stopped;
int wheelTarget[2] = {};  // Signed percent of the existing PWM cap.
int batteryMv = 0;
const char *lastStop = "startup";
uint32_t safetySeq = 0;
uint32_t operatorStopSeq = 0;
Preferences stopMemory;
const char *safetyReason = "none";
uint8_t lastFaultMask = 0;

void IRAM_ATTR onLeftFault() { ++faultEdges[0]; }
void IRAM_ATTR onRightFault() { ++faultEdges[1]; }

uint8_t liveFaultMask() {
  return (!digitalRead(faultPins[0]) ? 1 : 0) | (!digitalRead(faultPins[1]) ? 2 : 0);
}

// Called with driveMutex held. A zero wheel request may retain the session.
void idleWheels() {
  digitalWrite(runPin, LOW);
  ledcWrite(pwmPins[0], 0);
  ledcWrite(pwmPins[1], 0);
  wheelTarget[0] = wheelTarget[1] = 0;
  motion = Stopped;
}

void halt(const char *reason, bool safetyTrip = false) {
  idleWheels();
  session = 0;
  lastStop = reason;
  if (safetyTrip) {
    ++safetySeq;
    safetyReason = reason;
  }
}

bool commandExpired() {
  return static_cast<int32_t>(millis() - commandDeadline) >= 0;
}

// Check protection before accepting a renewal. A short fault pulse remains
// attributable to each side after the active-low fault inputs return high.
void checkSession() {
  if (!session) return;
  uint8_t faults = liveFaultMask();
  if (motion != Stopped) {
    if (faultEdges[0] != edgesAtEnable[0]) faults |= 1;
    if (faultEdges[1] != edgesAtEnable[1]) faults |= 2;
  }
  if (faults) {
    lastFaultMask = faults;
    halt("driver fault", true);
  } else if (batteryMv < minBatteryMv) {
    halt("low battery", true);
  } else if (WiFi.status() != WL_CONNECTED) {
    halt("Wi-Fi disconnected");
  } else if (commandExpired()) {
    halt("command timeout");
  }
}

// The supervisor runs independently of web requests and sensor I/O.
void superviseDrive(void *) {
  for (;;) {
    const int sampleMv = batteryDividerRatio * static_cast<int>(analogReadMilliVolts(batterySensePin));
    xSemaphoreTake(driveMutex, portMAX_DELAY);
    batteryMv = sampleMv;
    checkSession();
    if (session && motion != Stopped) {
        const uint32_t elapsed = millis() - motionStartedAt;
        const uint32_t ramp = elapsed < driverSettleMs ? 0 : min(elapsed - driverSettleMs, dutyRampMs);
        const uint32_t cap = ramp * maxDuty / dutyRampMs;
        const uint32_t left = cap * abs(wheelTarget[0]) / 100;
        const uint32_t right = cap * abs(wheelTarget[1]) / 100;
        if (!ledcWrite(pwmPins[0], left) || !ledcWrite(pwmPins[1], right)) {
          halt("PWM fault", true);
          driveAvailable = false;
        }
    }
    xSemaphoreGive(driveMutex);
    vTaskDelay(pdMS_TO_TICKS(5));
  }
}

bool isControlRequest() {
  if (http.header("X-Car-Control") == "1") return true;
  http.send(403, "text/plain", "Use the car control page.");
  return false;
}

// The endpoints share the eight-digit hexadecimal token for the current press.
void formatToken(char (&buffer)[9]) {
  snprintf(buffer, sizeof(buffer), "%08lx", static_cast<unsigned long>(session));
}

void handleArm() {
  if (!isControlRequest()) return;
  // Clients resuming after a disconnection may bind this request to the
  // boot and safety state they just observed. Browser arms remain supported.
  const bool guarded = http.hasArg("boot_id") || http.hasArg("safety_seq");
  const String expectedBoot = http.arg("boot_id");
  const String expectedSafety = http.arg("safety_seq");
  char token[9] = {};
  xSemaphoreTake(driveMutex, portMAX_DELAY);
  checkSession();
  const char *denial = nullptr;
  if (guarded && (expectedBoot != bootId || expectedSafety != String(safetySeq))) denial = "boot or safety state changed";
  else if (!driveAvailable) denial = "drive hardware unavailable";
  else if (liveFaultMask()) denial = "driver fault active";
  else if (batteryMv < minBatteryMv) denial = "low battery";
  else if (WiFi.status() != WL_CONNECTED) denial = "Wi-Fi disconnected";
  else if (session) denial = "session busy";
  if (!denial) {
    do {
      session = esp_random();
    } while (!session);
    formatToken(token);
    commandDeadline = millis() + commandTimeoutMs;
  }
  xSemaphoreGive(driveMutex);
  http.send(denial ? 409 : 200, "text/plain", denial ? denial : token);
}

bool readAxis(const char *name, int &axis) {
  const String value = http.arg(name);
  if (value.isEmpty() || value.length() > 4) return false;
  unsigned int i = value[0] == '-' ? 1 : 0;
  if (i == value.length()) return false;
  for (; i < value.length(); ++i) {
    if (value[i] < '0' || value[i] > '9') return false;
  }
  axis = value.toInt();
  return axis >= -100 && axis <= 100;
}

Motion stickMotion(int x, int y) {
  if (y > 0) return x < 0 ? ForwardLeft : x > 0 ? ForwardRight : Forward;
  if (y < 0) return x < 0 ? ReverseLeft : x > 0 ? ReverseRight : Reverse;
  return x < 0 ? Left : x > 0 ? Right : Stopped;
}

void applyWheels(int left, int right, Motion requested) {
  if (requested == Stopped) {
    if (motion != Stopped) idleWheels();
    return;
  }

  const int mix[] = {left, right};
  bool restart = motion == Stopped;
  for (int i = 0; i < 2; ++i) {
    if (mix[i] && (mix[i] < 0) != digitalRead(dirPins[i])) restart = true;
  }
  if (restart) {
    // Disable the bridge and zero both duties before changing a DIR pin.
    idleWheels();
    for (int i = 0; i < 2; ++i) {
      if (mix[i]) digitalWrite(dirPins[i], mix[i] < 0);
    }
    digitalWrite(runPin, HIGH);
    delayMicroseconds(1000);
    // Baseline after the existing 1 ms zero-duty bridge settle. A fault pin
    // held low still trips the supervisor; pulse counts latch subsequent edges.
    edgesAtEnable[0] = faultEdges[0];
    edgesAtEnable[1] = faultEdges[1];
    motionStartedAt = millis();
  }
  for (int i = 0; i < 2; ++i) wheelTarget[i] = mix[i];
  motion = requested;
}

void sendStatus(bool full);

void handleDrive() {
  if (!isControlRequest()) return;
  int x = 0, y = 0, left = 0, right = 0;
  const bool analog = http.hasArg("x") || http.hasArg("y");
  const bool wheels = http.hasArg("left") || http.hasArg("right");
  const bool feedback = http.hasArg("feedback");
  if (feedback && http.arg("feedback") != "1") {
    http.send(400, "text/plain", "Expected feedback=1 or omit the field");
    return;
  }
  if (wheels) {
    if (analog || http.hasArg("direction") || !readAxis("left", left) || !readAxis("right", right)) {
      http.send(400, "text/plain", "Expected left and right integer wheel percentages from -100 to 100");
      return;
    }
    x = left - right;
    y = left + right;
  } else if (analog) {
    if (!readAxis("x", x) || !readAxis("y", y) || http.hasArg("direction")) {
      http.send(400, "text/plain", "Expected integer x and y from -100 to 100");
      return;
    }
  } else {
    const String direction = http.arg("direction");
    if (direction == "forward") y = 100;
    else if (direction == "reverse") y = -100;
    else if (direction == "left") x = -100;
    else if (direction == "right") x = 100;
    else {
      http.send(400, "text/plain", "Unknown direction");
      return;
    }
  }
  if (!wheels) {
    const int scale = max(100, max(abs(y + x), abs(y - x)));
    left = 100 * (y + x) / scale;
    right = 100 * (y - x) / scale;
  }
  const Motion requested = stickMotion(x, y);
  const String suppliedToken = http.arg("token");
  char token[9];
  xSemaphoreTake(driveMutex, portMAX_DELAY);
  checkSession();
  formatToken(token);
  const char *denial = nullptr;
  if (!session) denial = lastStop;
  else if (suppliedToken != token) denial = "different drive session";
  else if (!analog && !wheels && motion != Stopped && motion != requested) denial = "release to change direction";
  if (!denial) {
    applyWheels(left, right, requested);
    commandDeadline = millis() + commandTimeoutMs;
  }
  xSemaphoreGive(driveMutex);
  if (denial) http.send(409, "text/plain", denial);
  else if (feedback) sendStatus(false);
  else http.send(200, "text/plain", "OK");
}

void handleStop() {
  if (!isControlRequest()) return;
  const bool operatorStop = !http.hasArg("token");
  xSemaphoreTake(driveMutex, portMAX_DELAY);
  checkSession();
  char token[9];
  formatToken(token);
  if (operatorStop) {
    ++operatorStopSeq;
    halt("operator stop", true);
  } else if (session && http.arg("token") == token) {
    halt("stop command");
  }
  xSemaphoreGive(driveMutex);
  // Only an explicit web Stop advances the counter. The HTTP loop is its only
  // writer. Stop the bridge first and keep the watchdog independent of flash I/O.
  if (operatorStop && stopMemory.putUInt("web-stop", operatorStopSeq) != sizeof(operatorStopSeq)) {
    xSemaphoreTake(driveMutex, portMAX_DELAY);
    driveAvailable = false;
    xSemaphoreGive(driveMutex);
    http.send(503, "text/plain", "Stopped; could not save operator stop to flash");
    return;
  }
  http.send(200, "text/plain", "Stopped");
}

void sendStatus(bool full) {
  char encoderText[2][24] = {"null", "null"};
  for (int i = 0; i < 2; ++i) {
    int64_t count;
    if (readEncoder(i, count)) snprintf(encoderText[i], sizeof(encoderText[i]), "%lld", (long long)count);
  }
  const long long sampledMs = esp_timer_get_time() / 1000;
  char base[640];
  xSemaphoreTake(driveMutex, portMAX_DELAY);
  snprintf(base, sizeof(base),
           "{\"api\":2,\"boot_id\":\"%s\",\"uptime_ms\":%lld,\"encoders\":[%s,%s],"
           "\"motion\":\"%s\",\"run\":%d,\"pwm\":[%lu,%lu],\"armed\":%s,\"drive_available\":%s,"
           "\"battery_mv\":%d,\"last_stop\":\"%s\",\"driver_ok\":%s,\"last_fault_mask\":%u,"
           "\"safety_seq\":%lu,\"safety_reason\":\"%s\",\"operator_stop_seq\":%lu",
           bootId, sampledMs, encoderText[0], encoderText[1],
           motionNames[motion], digitalRead(runPin),
           static_cast<unsigned long>(ledcRead(pwmPins[0])),
           static_cast<unsigned long>(ledcRead(pwmPins[1])),
           session ? "true" : "false", driveAvailable ? "true" : "false",
           batteryMv, lastStop, liveFaultMask() ? "false" : "true", (unsigned)lastFaultMask,
           (unsigned long)safetySeq, safetyReason, (unsigned long)operatorStopSeq);
  xSemaphoreGive(driveMutex);
  String json;
  if (!json.reserve(full ? 2816 : 1024)) {
    http.send(503, "text/plain", "Status temporarily unavailable");
    return;
  }
  json = base;
  if (full) {
    json += ",\"mac\":\"";
    json += WiFi.macAddress();
    json += '"';
  }
  appendSensorStatus(json, full);
  json += '}';
  http.sendHeader("Cache-Control", "no-store");
  http.send(200, "application/json", json);
}
}  // namespace

bool setupMotorOutputs() {
  for (int pin : {runPin, pwmPins[0], pwmPins[1], dirPins[0], dirPins[1]}) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  bool ready = true;
  for (int side = 0; side < 2; ++side) {
    pinMode(faultPins[side], INPUT);
    attachInterrupt(faultPins[side], side == 0 ? onLeftFault : onRightFault, FALLING);
    if (!ledcAttach(pwmPins[side], pwmFrequencyHz, pwmResolutionBits) ||
        !ledcWrite(pwmPins[side], 0)) ready = false;
  }
  return ready;
}

void startDriveSupervisor(bool hardwareReady) {
  driveMutex = xSemaphoreCreateMutex();
  if (!driveMutex) {
    Serial.println("Drive startup stopped: could not allocate the motor mutex.");
    for (;;) delay(1000);
  }
  bool stopMemoryReady = stopMemory.begin("drive-station", false);
  if (stopMemoryReady) {
    operatorStopSeq = stopMemory.getUInt("web-stop", 0);
  } else {
    Serial.println("Drive unavailable: operator-stop storage unavailable.");
  }
  driveAvailable = hardwareReady && stopMemoryReady;
  if (xTaskCreate(superviseDrive, "drive-watch", 4096, nullptr, 4, nullptr) != pdPASS) {
    driveAvailable = false;
  }
}

void onDriveDisconnect(WiFiEvent_t, WiFiEventInfo_t) {
  xSemaphoreTake(driveMutex, portMAX_DELAY);
  checkSession();
  if (session) halt("Wi-Fi disconnected");
  xSemaphoreGive(driveMutex);
}

void startDriveServer() {
  snprintf(bootId, sizeof(bootId), "%08lx%08lx", (unsigned long)esp_random(), (unsigned long)esp_random());
  const char *headers[] = {"X-Car-Control"};
  http.collectHeaders(headers, 1);
  http.on("/", HTTP_GET, []() { http.send_P(200, "text/html; charset=utf-8", controlPage); });
  http.on("/status", HTTP_GET, []() { sendStatus(true); });
  http.on("/odom", HTTP_GET, []() { sendStatus(false); });
  http.on("/arm", HTTP_POST, handleArm);
  http.on("/drive", HTTP_POST, handleDrive);
  http.on("/stop", HTTP_POST, handleStop);
  http.begin();
}

void handleDriveClient() {
  http.handleClient();
}
