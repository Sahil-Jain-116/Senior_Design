// Group55 v0.4 leader mainboard. Open this sketch to build all of its tabs.
#include <Arduino.h>
#include <WiFi.h>

#include "drive.h"
#include "peripherals.h"
#include "wifi_credentials.h"

constexpr uint32_t wifiRetryMs = 15000;
constexpr uint32_t wifiReportMs = 2000;

void setup() {
  // Hold RUN and both PWM outputs low before initializing sensors or Wi-Fi.
  const bool motorsReady = setupMotorOutputs();
  Serial.begin(115200);
  //Serial.setTxTimeoutMs(5);

  const bool encodersReady = setupPeripherals();
  startDriveSupervisor(motorsReady && encodersReady);

  WiFi.persistent(false);
  WiFi.mode(WIFI_STA);
  WiFi.setHostname("group55-car");
  WiFi.onEvent(onDriveDisconnect, ARDUINO_EVENT_WIFI_STA_DISCONNECTED);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  startDriveServer();
}

void loop() {
  static uint32_t lastRetry = 0;
  static uint32_t lastReport = 0;
  const uint32_t now = millis();

  if (WiFi.status() != WL_CONNECTED && now - lastRetry >= wifiRetryMs) {
    lastRetry = now;
    WiFi.reconnect();
  }
  if (now - lastReport >= wifiReportMs) {
    lastReport = now;
    Serial.printf("WIFI state=%d ip=%s mac=%s\n", WiFi.status(),
                  WiFi.localIP().toString().c_str(), WiFi.macAddress().c_str());
  }

  handleDriveClient();
  pollPeripherals();
  delay(1);
}
