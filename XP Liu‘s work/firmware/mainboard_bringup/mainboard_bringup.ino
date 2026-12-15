#include <Arduino.h>
#include <esp_system.h>

// Robot v0.4 / ESP32-S3-WROOM-1-N16. Keep motors disconnected for this test.
// These are commanded GPIO levels, not a measurement of TP5 MOTOR_ENABLE.
const int motorPins[] = {1, 18, 47, 21, 7};
unsigned long lastHeartbeat = 0;
unsigned long heartbeatCount = 0;

const char *resetName(esp_reset_reason_t reason) {
  switch (reason) {
    case ESP_RST_POWERON: return "POWER_ON";
    case ESP_RST_EXT: return "EXTERNAL";
    case ESP_RST_SW: return "SOFTWARE";
    case ESP_RST_PANIC: return "PANIC";
    case ESP_RST_INT_WDT: return "INTERRUPT_WATCHDOG";
    case ESP_RST_TASK_WDT: return "TASK_WATCHDOG";
    case ESP_RST_WDT: return "WATCHDOG";
    case ESP_RST_BROWNOUT: return "BROWNOUT";
    default: return "OTHER";
  }
}

void printInfo() {
  Serial.println("\nECE445 MAINBOARD BRINGUP v1");
  Serial.printf("chip=%s revision=%d cpu_mhz=%u flash_bytes=%u\n",
                ESP.getChipModel(), ESP.getChipRevision(),
                ESP.getCpuFreqMHz(), ESP.getFlashChipSize());
  Serial.printf("reset=%s (%d) uptime_ms=%lu\n",
                resetName(esp_reset_reason()), (int)esp_reset_reason(), millis());
  Serial.println("RUN_REQUEST=LOW; PWM_L=LOW; PWM_R=LOW; DIR_L=LOW; DIR_R=LOW");
  Serial.println("No motor enable, Wi-Fi, Bluetooth, or peripheral tests.");
  Serial.println("Commands: i = information, r = software reset");
}

void setup() {
  // Set the output latch low before enabling each output; RUN_REQUEST first.
  for (int pin : motorPins) {
    digitalWrite(pin, LOW);
    pinMode(pin, OUTPUT);
  }
  Serial.begin(115200);
  Serial.setTxTimeoutMs(100);
  unsigned long start = millis();
  while (!Serial && millis() - start < 3000) {
    delay(10);
  }
  printInfo();
}

void loop() {
  while (Serial.available()) {
    char command = Serial.read();
    if (command == 'i') {
      printInfo();
    } else if (command == 'r') {
      Serial.println("RESET_REQUESTED: software restart in 250 ms");
      Serial.flush();
      delay(250);
      ESP.restart();
    }
  }
  if (millis() - lastHeartbeat >= 1000) {
    lastHeartbeat = millis();
    heartbeatCount++;
    Serial.printf("HEARTBEAT count=%lu uptime_ms=%lu free_heap=%u reset=%s\n",
                  heartbeatCount, millis(), ESP.getFreeHeap(),
                  resetName(esp_reset_reason()));
  }
  delay(5);
}
