#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include "wifi_credentials.h"
#include "controls.h"

bool setupPeripherals();
void pollPeripherals();
int encoderCount(int side);

namespace {
WebServer http(80);
constexpr int runPin = 1;
constexpr int pwmPins[] = {18, 47};
constexpr int dirPins[] = {21, 7};
constexpr int faultPins[] = {38, 48};
constexpr int dutyLimit = 76;
constexpr uint32_t leaseMs = 450;
SemaphoreHandle_t lock;
bool hardwareReady = true;
volatile bool faultEdge = false;
uint32_t session = 0, expires = 0, enabledAt = 0;
int motion = 0;
int battery = 0;
const char *lastStop = "startup";
const char *names[] = {"stopped", "forward", "reverse", "left", "right"};

void IRAM_ATTR onFault() { faultEdge = true; }

bool driversHealthy() { return digitalRead(38) && digitalRead(48); }

void halt(const char *reason) {
  digitalWrite(runPin, LOW);
  ledcWrite(2, 0);
  ledcWrite(3, 0);
  session = 0;
  motion = 0;
  lastStop = reason;
}

bool expired() { return int32_t(millis() - expires) >= 0; }

// Motor timing runs independently of HTTP and sensor I/O.
void supervise(void *) {
  for (;;) {
    int mv = 5 * int(analogReadMilliVolts(4));
    xSemaphoreTake(lock, portMAX_DELAY);
    battery = mv;
    if (session) {
      if (expired()) halt("command timeout");
      else if (WiFi.status() != WL_CONNECTED) halt("Wi-Fi disconnected");
      else if (mv < 6300) halt("low battery");
      else if (!driversHealthy() || (motion && faultEdge)) halt("driver fault");
      else if (motion) {
        uint32_t elapsed = millis() - enabledAt;
        int duty = elapsed < 12 ? 0 : min(uint32_t(dutyLimit), (elapsed - 12) * dutyLimit / 80);
        ledcWrite(2, duty);
        ledcWrite(3, duty);
      }
    }
    xSemaphoreGive(lock);
    vTaskDelay(pdMS_TO_TICKS(5));
  }
}

void onDisconnect(WiFiEvent_t, WiFiEventInfo_t) {
  xSemaphoreTake(lock, portMAX_DELAY);
  if (session) halt("Wi-Fi disconnected");
  xSemaphoreGive(lock);
}

bool controllerRequest() {
  if (http.header("X-Car-Control") == "1") return true;
  http.send(403, "text/plain", "Use the car control page.");
  return false;
}

void arm() {
  if (!controllerRequest()) return;
  char token[9] = {};
  xSemaphoreTake(lock, portMAX_DELAY);
  if (session && expired()) halt("command timeout");
  bool ready = hardwareReady && !session && driversHealthy() && battery >= 6300 &&
               WiFi.status() == WL_CONNECTED;
  if (ready) {
    do { session = esp_random(); } while (!session);
    snprintf(token, sizeof(token), "%08lx", (unsigned long)session);
    expires = millis() + leaseMs;
  }
  xSemaphoreGive(lock);
  http.send(ready ? 200 : 409, "text/plain", ready ? token : "Car busy or drive unavailable");
}

void drive() {
  if (!controllerRequest()) return;
  String dir = http.arg("direction");
  String supplied = http.arg("token");
  int command = 0;
  for (int i = 1; i <= 4; ++i) if (dir == names[i]) command = i;
  xSemaphoreTake(lock, portMAX_DELAY);
  char token[9];
  snprintf(token, sizeof(token), "%08lx", (unsigned long)session);
  bool ok = session && !expired() && supplied == token && command &&
            (!motion || motion == command) && driversHealthy() && battery >= 6300 &&
            WiFi.status() == WL_CONNECTED;
  if (ok && !motion) {
    digitalWrite(dirPins[0], command == 2 || command == 3);
    digitalWrite(dirPins[1], command == 2 || command == 4);
    digitalWrite(runPin, HIGH);
    delayMicroseconds(1000);
    faultEdge = false;  // Ignore the wake transition with both PWM outputs at zero.
    enabledAt = millis();
    motion = command;
  }
  if (ok) expires = millis() + leaseMs;
  xSemaphoreGive(lock);
  http.send(ok ? 200 : 409, "text/plain", ok ? "OK" : "Press again to drive");
}

void stop() {
  if (!controllerRequest()) return;
  xSemaphoreTake(lock, portMAX_DELAY);
  halt("stop command");
  xSemaphoreGive(lock);
  http.send(200, "text/plain", "Stopped");
}

void status() {
  char json[384];
  xSemaphoreTake(lock, portMAX_DELAY);
  snprintf(json, sizeof(json),
    "{\"motion\":\"%s\",\"run\":%d,\"pwm\":[%lu,%lu],\"encoders\":[%d,%d],"
    "\"battery_mv\":%d,\"last_stop\":\"%s\",\"driver_ok\":%s,\"mac\":\"%s\"}",
    names[motion], digitalRead(runPin), (unsigned long)ledcRead(2), (unsigned long)ledcRead(3),
    encoderCount(0), encoderCount(1), battery, lastStop, driversHealthy() ? "true" : "false",
    WiFi.macAddress().c_str());
  xSemaphoreGive(lock);
  http.send(200, "application/json", json);
}
}

void setup() {
  for (int pin : {runPin, 18, 47, 21, 7}) { digitalWrite(pin, LOW); pinMode(pin, OUTPUT); }
  Serial.begin(115200);
  Serial.setTxTimeoutMs(5);
  for (int i = 0; i < 2; ++i) {
    pinMode(faultPins[i], INPUT);
    attachInterrupt(faultPins[i], onFault, FALLING);
    if (!ledcSetup(2 + i, 20000, 8)) hardwareReady = false;
    ledcWrite(2 + i, 0);
    ledcAttachPin(pwmPins[i], 2 + i);
  }
  lock = xSemaphoreCreateMutex();
  if (!lock) { for (;;) delay(1000); }
  if (!setupPeripherals()) hardwareReady = false;
  if (xTaskCreate(supervise, "drive-watch", 4096, nullptr, 4, nullptr) != pdPASS) hardwareReady = false;
  WiFi.persistent(false);
  WiFi.mode(WIFI_STA);
  WiFi.setHostname("group55-car");
  WiFi.onEvent(onDisconnect, ARDUINO_EVENT_WIFI_STA_DISCONNECTED);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  const char *headers[] = {"X-Car-Control"};
  http.collectHeaders(headers, 1);
  http.on("/", HTTP_GET, []() { http.send_P(200, "text/html; charset=utf-8", controlPage); });
  http.on("/status", HTTP_GET, status);
  http.on("/arm", HTTP_POST, arm);
  http.on("/drive", HTTP_POST, drive);
  http.on("/stop", HTTP_POST, stop);
  http.begin();
}

void loop() {
  static uint32_t lastRetry = 0, lastReport = 0;
  if (WiFi.status() != WL_CONNECTED && millis() - lastRetry >= 15000) {
    lastRetry = millis();
    WiFi.reconnect();
  }
  if (millis() - lastReport >= 2000) {
    lastReport = millis();
    Serial.printf("WIFI state=%d ip=%s mac=%s\n", WiFi.status(), WiFi.localIP().toString().c_str(),
                  WiFi.macAddress().c_str());
  }
  http.handleClient();
  pollPeripherals();
  delay(1);
}
