#include <Arduino.h>
#include <WebServer.h>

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
volatile bool faultEdge = false;       // falling edge recorded by the ISR
bool driveAvailable = false;
uint32_t session = 0;                  // zero means disarmed
uint32_t commandDeadline = 0;
uint32_t motionStartedAt = 0;
Motion motion = Stopped;
int wheelTarget[2] = {};  // Signed percent of the existing PWM cap.
int batteryMv = 0;
const char *lastStop = "startup";

void IRAM_ATTR onFault() {
  faultEdge = true;
}

bool driversHealthy() {
  return digitalRead(faultPins[0]) && digitalRead(faultPins[1]);
}

// Called with driveMutex held. Invalidate the token when stopping the wheels.
void idleWheels() {
  digitalWrite(runPin, LOW);
  ledcWrite(pwmPins[0], 0);
  ledcWrite(pwmPins[1], 0);
  wheelTarget[0] = wheelTarget[1] = 0;
  motion = Stopped;
}

void halt(const char *reason) {
  idleWheels();
  session = 0;
  lastStop = reason;
}

bool commandExpired() {
  return static_cast<int32_t>(millis() - commandDeadline) >= 0;
}

// The supervisor runs independently of web requests and sensor I/O.
void superviseDrive(void *) {
  for (;;) {
    const int sampleMv = batteryDividerRatio * static_cast<int>(analogReadMilliVolts(batterySensePin));
    xSemaphoreTake(driveMutex, portMAX_DELAY);
    batteryMv = sampleMv;
    if (session) {
      if (commandExpired()) {
        halt("command timeout");
      } else if (WiFi.status() != WL_CONNECTED) {
        halt("Wi-Fi disconnected");
      } else if (batteryMv < minBatteryMv) {
        halt("low battery");
      } else if (!driversHealthy() || (motion != Stopped && faultEdge)) {
        halt("driver fault");
      } else if (motion != Stopped) {
        const uint32_t elapsed = millis() - motionStartedAt;
        const uint32_t ramp = elapsed < driverSettleMs ? 0 : min(elapsed - driverSettleMs, dutyRampMs);
        const uint32_t cap = ramp * maxDuty / dutyRampMs;
        const uint32_t left = cap * abs(wheelTarget[0]) / 100;
        const uint32_t right = cap * abs(wheelTarget[1]) / 100;
        if (!ledcWrite(pwmPins[0], left) || !ledcWrite(pwmPins[1], right)) {
          halt("PWM fault");
          driveAvailable = false;
        }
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
  char token[9] = {};
  xSemaphoreTake(driveMutex, portMAX_DELAY);
  if (session && commandExpired()) halt("command timeout");
  const bool ready = driveAvailable && !session && driversHealthy() &&
                     batteryMv >= minBatteryMv && WiFi.status() == WL_CONNECTED;
  if (ready) {
    do {
      session = esp_random();
    } while (!session);
    formatToken(token);
    commandDeadline = millis() + commandTimeoutMs;
  }
  xSemaphoreGive(driveMutex);
  http.send(ready ? 200 : 409, "text/plain", ready ? token : "Car busy or drive unavailable");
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

// Positive x turns the nose right. Normalize the mix to preserve the turn
// radius when either wheel would otherwise exceed the 30 percent duty cap.
void applyStick(int x, int y, Motion requested) {
  if (requested == Stopped) {
    if (motion != Stopped) idleWheels();
    return;
  }

  const int mix[] = {y + x, y - x};
  const int scale = max(100, max(abs(mix[0]), abs(mix[1])));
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
    faultEdge = false;
    motionStartedAt = millis();
  }
  for (int i = 0; i < 2; ++i) wheelTarget[i] = 100 * mix[i] / scale;
  motion = requested;
}

void handleDrive() {
  if (!isControlRequest()) return;
  int x = 0, y = 0;
  const bool analog = http.hasArg("x") || http.hasArg("y");
  if (analog) {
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
  const Motion requested = stickMotion(x, y);
  const String suppliedToken = http.arg("token");
  char token[9];
  xSemaphoreTake(driveMutex, portMAX_DELAY);
  formatToken(token);
  const bool accepted = session && !commandExpired() && suppliedToken == token &&
                        (analog || motion == Stopped || motion == requested) &&
                        driversHealthy() && batteryMv >= minBatteryMv && WiFi.status() == WL_CONNECTED &&
                        !(motion != Stopped && faultEdge);
  if (accepted) {
    applyStick(x, y, requested);
    commandDeadline = millis() + commandTimeoutMs;
  }
  xSemaphoreGive(driveMutex);
  http.send(accepted ? 200 : 409, "text/plain", accepted ? "OK" : "Release and try again");
}

void handleStop() {
  if (!isControlRequest()) return;
  xSemaphoreTake(driveMutex, portMAX_DELAY);
  char token[9];
  formatToken(token);
  if (!http.hasArg("token") || http.arg("token") == token) halt("stop command");
  xSemaphoreGive(driveMutex);
  http.send(200, "text/plain", "Stopped");
}

void handleStatus() {
  const String mac = WiFi.macAddress();
  char base[384];
  xSemaphoreTake(driveMutex, portMAX_DELAY);
  snprintf(base, sizeof(base),
           "{\"motion\":\"%s\",\"run\":%d,\"pwm\":[%lu,%lu],\"encoders\":[%d,%d],"
           "\"battery_mv\":%d,\"last_stop\":\"%s\",\"driver_ok\":%s,\"mac\":\"%s\"",
           motionNames[motion], digitalRead(runPin),
           static_cast<unsigned long>(ledcRead(pwmPins[0])),
           static_cast<unsigned long>(ledcRead(pwmPins[1])),
           encoderCount(0), encoderCount(1), batteryMv, lastStop,
           driversHealthy() ? "true" : "false", mac.c_str());
  xSemaphoreGive(driveMutex);
  String json;
  if (!json.reserve(2304)) {
    http.send(503, "text/plain", "Status temporarily unavailable");
    return;
  }
  json = base;
  appendSensorStatus(json);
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
    attachInterrupt(faultPins[side], onFault, FALLING);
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
  driveAvailable = hardwareReady;
  if (xTaskCreate(superviseDrive, "drive-watch", 4096, nullptr, 4, nullptr) != pdPASS) {
    driveAvailable = false;
  }
}

void onDriveDisconnect(WiFiEvent_t, WiFiEventInfo_t) {
  xSemaphoreTake(driveMutex, portMAX_DELAY);
  if (session) halt("Wi-Fi disconnected");
  xSemaphoreGive(driveMutex);
}

void startDriveServer() {
  const char *headers[] = {"X-Car-Control"};
  http.collectHeaders(headers, 1);
  http.on("/", HTTP_GET, []() { http.send_P(200, "text/html; charset=utf-8", controlPage); });
  http.on("/status", HTTP_GET, handleStatus);
  http.on("/arm", HTTP_POST, handleArm);
  http.on("/drive", HTTP_POST, handleDrive);
  http.on("/stop", HTTP_POST, handleStop);
  http.begin();
}

void handleDriveClient() {
  http.handleClient();
}
