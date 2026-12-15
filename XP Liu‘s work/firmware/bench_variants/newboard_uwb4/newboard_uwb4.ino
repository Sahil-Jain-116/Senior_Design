// Native USB bench diagnostics. Outputs are disabled at boot and between timed tests.
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <WebServer.h>
#include <Wire.h>
#include <Preferences.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <esp_heap_caps.h>
#include <esp_system.h>
#include <esp_wifi.h>
#include "wifi_credentials.h"
#include "bench.h"

// Robot v0.4 bench firmware. Motor motion requires a fresh USB serial token.
const int motorPins[] = {1, 18, 47, 21, 7};
const char *bleService = "44500001-1111-2222-3333-444455556666";
const char *bleEcho = "44500002-1111-2222-3333-444455556666";
WebServer server(80);
WiFiUDP udp;
unsigned long heartbeat = 0, lastHeartbeat = 0, lastRetry = 0;
unsigned long httpEchoes = 0, udpEchoes = 0, networkJoins = 0;
unsigned long adcMv = 0, lastAdc = 0, bootLowSamples = 0;
bool ramOk = false, nvsOk = false, heapOk = false, flashMd5Ok = false;
bool connectedBefore = false, bleActive = false;
int i2cDevices = 0, i2cErrors = 0, i2cSda = 0, i2cScl = 0;
volatile unsigned long bleWrites = 0;
String flashMd5;

const char *resetName() {
  switch (esp_reset_reason()) {
    case ESP_RST_POWERON: return "POWER_ON";
    case ESP_RST_SW: return "SOFTWARE";
    case ESP_RST_BROWNOUT: return "BROWNOUT";
    case ESP_RST_PANIC: return "PANIC";
    case ESP_RST_TASK_WDT: return "TASK_WATCHDOG";
    case ESP_RST_INT_WDT: return "INTERRUPT_WATCHDOG";
    case ESP_RST_WDT: return "WATCHDOG";
    default: return "OTHER";
  }
}

void sampleAdc() {
  unsigned long sum = 0;
  for (int i = 0; i < 16; i++) sum += analogReadMilliVolts(4);
  adcMv = sum / 16;
  lastAdc = millis();
}

void selfTest() {
  const size_t size = 32768;
  uint8_t *buffer = (uint8_t *)malloc(size);
  ramOk = buffer != nullptr;
  if (buffer) {
    for (int pass = 0; pass < 2; pass++) {
      for (size_t i = 0; i < size; i++) buffer[i] = (uint8_t)((i * 37) ^ (pass ? 0xaa : 0x55));
      for (size_t i = 0; i < size; i++) {
        if (buffer[i] != (uint8_t)((i * 37) ^ (pass ? 0xaa : 0x55))) ramOk = false;
      }
    }
    free(buffer);
  }
  heapOk = heap_caps_check_integrity_all(true);
  // Only this disposable key is written; Wi-Fi credentials are not printed.
  Preferences prefs;
  if (prefs.begin("bringup-test", false)) {
    uint32_t value = esp_random();
    bool wrote = prefs.putUInt("probe", value) == sizeof(value);
    prefs.end();
    if (prefs.begin("bringup-test", false)) {
      nvsOk = wrote && prefs.isKey("probe") && prefs.getUInt("probe") == value;
      bool removed = prefs.remove("probe");
      nvsOk = nvsOk && removed;
      prefs.end();
    }
  }
  flashMd5 = ESP.getSketchMD5();
  flashMd5Ok = flashMd5.length() == 32;
  Wire.begin(8, 9, 100000);
  Wire.setTimeOut(20);
  i2cSda = digitalRead(8);
  i2cScl = digitalRead(9);
  if (i2cSda && i2cScl) {
    for (int address = 8; address < 120; address++) {
      Wire.beginTransmission(address);
      uint8_t error = Wire.endTransmission();
      if (error == 0) i2cDevices++;
      else if (error != 2) i2cErrors++;
    }
  } else {
    i2cErrors = -1;
  }
}

String statusJson() {
  wifi_config_t stationConfig = {};
  bool configRead = esp_wifi_get_config(WIFI_IF_STA, &stationConfig) == ESP_OK;
  String data;
  data.reserve(1100);
  data = "{\"firmware\":\"ECE445-BENCH-v4-USB\",\"uptime_ms\":" + String(millis());
  data += ",\"reset\":\"" + String(resetName()) + "\",\"heartbeat\":" + String(heartbeat);
  data += ",\"ip\":\"" + WiFi.localIP().toString() + "\",\"mac\":\"" + WiFi.macAddress() + "\"";
  data += ",\"bssid\":\"" + WiFi.BSSIDstr() + "\",\"rssi_dbm\":" + String(WiFi.RSSI());
  data += ",\"bssid_locked\":" + String(configRead ? (stationConfig.sta.bssid_set ? "true" : "false") : "null");
  data += ",\"wifi_connected\":" + String(WiFi.status() == WL_CONNECTED ? "true" : "false");
  data += ",\"joins\":" + String(networkJoins) + ",\"free_heap\":" + String(ESP.getFreeHeap());
  data += ",\"min_heap\":" + String(ESP.getMinFreeHeap()) + ",\"flash_bytes\":" + String(ESP.getFlashChipSize());
  data += ",\"ram_ok\":" + String(ramOk ? "true" : "false") + ",\"nvs_ok\":" + String(nvsOk ? "true" : "false");
  data += ",\"heap_ok\":" + String(heapOk ? "true" : "false") + ",\"sketch_md5\":\"" + flashMd5 + "\"";
  data += ",\"adc_pin_mv\":" + String(adcMv) + ",\"bat_sw_est_mv\":" + String(adcMv * 5);
  data += ",\"boot_pin\":" + String(digitalRead(0)) + ",\"boot_low_samples\":" + String(bootLowSamples);
  data += ",\"vbus_present_n\":" + String(digitalRead(35));
  data += ",\"fault_l_n\":" + String(digitalRead(38)) + ",\"fault_r_n\":" + String(digitalRead(48));
  data += ",\"run_request_pin\":" + String(digitalRead(1));
  data += ",\"pwm_l_pin\":" + String(digitalRead(18)) + ",\"pwm_r_pin\":" + String(digitalRead(47));
  data += ",\"i2c_sda_idle\":" + String(i2cSda) + ",\"i2c_scl_idle\":" + String(i2cScl);
  data += ",\"i2c_devices\":" + String(i2cDevices) + ",\"i2c_errors\":" + String(i2cErrors);
  data += ",\"http_echoes\":" + String(httpEchoes) + ",\"udp_echoes\":" + String(udpEchoes);
  data += ",\"ble_active\":" + String(bleActive ? "true" : "false") + ",\"ble_writes\":" + String(bleWrites) + "}";
  return data;
}

class EchoCallbacks : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic *characteristic) override {
    if (characteristic->getValue().length() > 128) characteristic->setValue("TOO_LONG");
    bleWrites++;
  }
};

void startBle() {
  if (bleActive) return;
  // ESP32-S3 IDF 4.4 coexistence requires Wi-Fi modem sleep to remain enabled.
  WiFi.setSleep(true);
  BLEDevice::init("ECE445-Mainboard");
  BLEServer *bleServer = BLEDevice::createServer();
  BLEService *service = bleServer->createService(bleService);
  BLECharacteristic *echo = service->createCharacteristic(bleEcho,
      BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_WRITE);
  echo->setValue("ECE445-BLE-READY");
  echo->setCallbacks(new EchoCallbacks());
  service->start();
  BLEAdvertising *advertising = BLEDevice::getAdvertising();
  advertising->addServiceUUID(bleService);
  advertising->setScanResponse(true);
  BLEDevice::startAdvertising();
  bleActive = true;
  Serial.println("BLE_STARTED ECE445-Mainboard");
}

void setup() {
  for (int pin : motorPins) {
    digitalWrite(pin, LOW);
    pinMode(pin, OUTPUT);
  }
  for (int pin : {0, 35, 38, 48}) pinMode(pin, INPUT);
  Serial.begin(115200);
  Serial.setTxTimeoutMs(100);
  // Native USB CDC is the diagnostic console.
  Serial.setTimeout(100);
  analogReadResolution(12);
  analogSetPinAttenuation(4, ADC_11db);
  delay(300);
  selfTest();
  sampleAdc();
  benchBegin();
  Serial.println("ECE445-BENCH-v4-USB: motor outputs LOW at boot; token-gated 350 ms jog available");
  Serial.println("Commands: i=info r=reset w=Wi-Fi reconnect b=BLE enable");
  Serial.printf("SELFTEST ram=%d heap=%d nvs=%d sketch_md5_read=%d i2c_devices=%d i2c_errors=%d\n",
                ramOk, heapOk, nvsOk, flashMd5Ok, i2cDevices, i2cErrors);
  WiFi.persistent(false);
  WiFi.mode(WIFI_STA);
  WiFi.setHostname("ece445-mainboard");
  WiFi.setAutoReconnect(true);
  WiFi.setSleep(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  lastRetry = millis();
  server.on("/", HTTP_GET, []() { server.send(200, "text/plain", "ECE445 bench test: /status /echo /blob. Motor commands require USB serial token.\n"); });
  server.on("/status", HTTP_GET, []() { server.send(200, "application/json", statusJson()); });
  server.on("/echo", HTTP_POST, []() {
    String body = server.arg("plain");
    if (body.length() > 4096) { server.send(413, "text/plain", "too large"); return; }
    httpEchoes++;
    server.send(200, "text/plain", body);
  });
  server.on("/blob", HTTP_GET, []() {
    int bytes = server.hasArg("bytes") ? server.arg("bytes").toInt() : 65536;
    bytes = constrain(bytes, 1, 1048576);
    uint8_t block[1024];
    for (int i = 0; i < 1024; i++) block[i] = (uint8_t)i;
    server.setContentLength(bytes);
    server.send(200, "application/octet-stream", "");
    for (int sent = 0; sent < bytes && server.client().connected(); sent += 1024) {
      server.sendContent((const char *)block, min(1024, bytes - sent));
      delay(1);
    }
  });
  server.begin();
}

void loop() {
  pollPeripherals();
  bool connected = WiFi.status() == WL_CONNECTED;
  if (connected && !connectedBefore) {
    networkJoins++;
    udp.begin(4455);
    Serial.printf("WIFI_CONNECTED ip=%s rssi=%d bssid=%s\n", WiFi.localIP().toString().c_str(),
                  WiFi.RSSI(), WiFi.BSSIDstr().c_str());
  } else if (!connected && connectedBefore) {
    udp.stop();
    Serial.println("WIFI_DISCONNECTED");
  }
  connectedBefore = connected;
  if (!connected && millis() - lastRetry > 15000) {
    lastRetry = millis();
    WiFi.reconnect();
  }
  server.handleClient();
  int packetSize = udp.parsePacket();
  if (packetSize > 0) {
    uint8_t buffer[1400];
    IPAddress remote = udp.remoteIP();
    uint16_t remotePort = udp.remotePort();
    int count = udp.read(buffer, sizeof(buffer));
    if (packetSize <= 1400 && count == packetSize) {
      udp.beginPacket(remote, remotePort);
      udp.write(buffer, count);
      udp.endPacket();
      udpEchoes++;
    }
  }
  if (digitalRead(0) == LOW) bootLowSamples++;
  while (Serial.available()) {
    char command = Serial.read();
    if (command == 'i') Serial.println(statusJson());
    else if (benchCommand(command)) {}
    else if (command == 'r') {
      Serial.println("RESET_REQUESTED"); Serial.flush(); delay(250); ESP.restart();
    } else if (command == 'w') {
      Serial.println("WIFI_RECONNECT_REQUESTED");
      udp.stop();
      WiFi.disconnect(false, false);
      connectedBefore = false;
      lastRetry = millis();
      delay(500);
      WiFi.reconnect();
    } else if (command == 'b') startBle();
  }
  if (millis() - lastAdc >= 2000) sampleAdc();
  if (millis() - lastHeartbeat >= 1000) {
    lastHeartbeat = millis();
    heartbeat++;
    Serial.printf("HB count=%lu uptime_ms=%lu wifi=%d heap=%u reset=%s adc_mv=%lu\n",
                  heartbeat, millis(), (int)WiFi.status(), ESP.getFreeHeap(), resetName(), adcMv);
  }
  delay(2);
}
