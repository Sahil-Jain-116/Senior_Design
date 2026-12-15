#include <Arduino.h>
#include <Wire.h>
#include <driver/pulse_cnt.h>

#include "peripherals.h"
#include "tof.h"

namespace {
constexpr int encoderA[] = {39, 41};   // left, right
constexpr int encoderB[] = {40, 42};
constexpr int encoderLimit = 30000;
constexpr int tofGatePins[] = {16, 17};
constexpr int sdaPin = 8;
constexpr int sclPin = 9;
constexpr uint8_t tofAddresses[] = {0x31, 0x32};  // 7-bit Wire addresses

pcnt_unit_handle_t encoderUnits[2] = {};
uint32_t previousCount[2] = {};
int64_t totalCount[2] = {};
bool tofReady[] = {false, false};

// Updated and serialized on the Arduino loop task. HTTP never polls a sensor.
struct TofSample {
  tof::Reading reading;
  const char *state = "unavailable";
  uint32_t at = 0;
  bool seen = false;
};
TofSample ranges[2];

struct UwbPort {
  HardwareSerial &uart;
  int rx, tx;       // ESP32 pins
  char line[384];
  size_t used;
  bool discard;
  char latest[384];
  uint32_t at;
};

UwbPort uwb[] = {
    {Serial1, 11, 10, {}, 0, false, {}, 0},  // J14, left
    {Serial2, 13, 12, {}, 0, false, {}, 0},  // J15, right
};

bool setupCounter(int side) {
  pcnt_unit_config_t config = {};
  config.low_limit = -encoderLimit;
  config.high_limit = encoderLimit;
  config.flags.accum_count = 1;
  pcnt_unit_handle_t unit = nullptr;
  if (pcnt_new_unit(&config, &unit) != ESP_OK) return false;

  pcnt_glitch_filter_config_t filter = {};
  filter.max_glitch_ns = 1000;  // equivalent to 80 cycles at 80 MHz
  bool ok = pcnt_unit_set_glitch_filter(unit, &filter) == ESP_OK;
  pcnt_channel_handle_t channels[2] = {};
  for (int i = 0; ok && i < 2; ++i) {
    pcnt_chan_config_t channel = {};
    const bool countB = i == 1;
    channel.edge_gpio_num = countB ? encoderB[side] : encoderA[side];
    channel.level_gpio_num = countB ? encoderA[side] : encoderB[side];
    const auto rising = countB ? PCNT_CHANNEL_EDGE_ACTION_INCREASE : PCNT_CHANNEL_EDGE_ACTION_DECREASE;
    const auto falling = countB ? PCNT_CHANNEL_EDGE_ACTION_DECREASE : PCNT_CHANNEL_EDGE_ACTION_INCREASE;
    ok = pcnt_new_channel(unit, &channel, &channels[i]) == ESP_OK &&
         pcnt_channel_set_edge_action(channels[i], rising, falling) == ESP_OK &&
         pcnt_channel_set_level_action(channels[i], PCNT_CHANNEL_LEVEL_ACTION_INVERSE,
                                       PCNT_CHANNEL_LEVEL_ACTION_KEEP) == ESP_OK;
  }
  // Both limit watch points are needed for ESP-IDF to accumulate hardware wraps.
  bool lowWatch = ok && pcnt_unit_add_watch_point(unit, -encoderLimit) == ESP_OK;
  bool highWatch = lowWatch && pcnt_unit_add_watch_point(unit, encoderLimit) == ESP_OK;
  const bool enabled = highWatch && pcnt_unit_enable(unit) == ESP_OK;
  if (enabled && pcnt_unit_clear_count(unit) == ESP_OK && pcnt_unit_start(unit) == ESP_OK) {
    encoderUnits[side] = unit;
    return true;
  }
  if (enabled) pcnt_unit_disable(unit);
  if (highWatch) pcnt_unit_remove_watch_point(unit, encoderLimit);
  if (lowWatch) pcnt_unit_remove_watch_point(unit, -encoderLimit);
  for (auto channel : channels) {
    if (channel) pcnt_del_channel(channel);
  }
  pcnt_del_unit(unit);
  return false;
}

void readUwb(int side) {
  UwbPort &port = uwb[side];
  // Limit work per loop so a busy UART leaves time for the HTTP server.
  for (int remaining = 256; remaining > 0 && port.uart.available(); --remaining) {
    const int ch = port.uart.read();
    if (ch == '\r' || ch == '\n') {
      if (port.used && !port.discard) {
        port.line[port.used] = '\0';
        memcpy(port.latest, port.line, port.used + 1);
        port.at = millis();
        if (Serial) Serial.printf("J%d RX %s\n", 14 + side, port.line);
      }
      port.used = 0;
      port.discard = false;
    } else if (ch < 32 || ch > 126 || port.used >= sizeof(port.line) - 1) {
      port.discard = true;  // skip the rest of a malformed or oversized line
    } else if (!port.discard) {
      port.line[port.used++] = static_cast<char>(ch);
    }
  }
}

}  // namespace

bool setupPeripherals() {
  bool encodersReady = true;
  for (int side = 0; side < 2; ++side) {
    pinMode(tofGatePins[side], OUTPUT);
    digitalWrite(tofGatePins[side], HIGH);
    pinMode(encoderA[side], INPUT);
    pinMode(encoderB[side], INPUT);
    if (!setupCounter(side)) encodersReady = false;

    UwbPort &port = uwb[side];
    port.uart.setRxBufferSize(2048);
    port.uart.begin(115200, SERIAL_8N1, port.rx, port.tx);
  }

  if (!Wire.begin(sdaPin, sclPin, 100000)) {
    Serial.println("ToF I2C bus could not start.");
    return encodersReady;
  }
  delay(20);
  // The v0.4 gate releases a sensor on LOW. Isolate a failed side so the
  // next unit can still use the factory address during its own initialization.
  for (int side = 0; side < 2; ++side) {
    digitalWrite(tofGatePins[side], LOW);
    delay(20);
    tofReady[side] = tof::begin(tofAddresses[side]);
    if (tofReady[side]) ranges[side].state = "waiting";
    if (!tofReady[side]) digitalWrite(tofGatePins[side], HIGH);
    Serial.printf("TOF init side=%d address=0x%02X ready=%d\n", side, tofAddresses[side], tofReady[side]);
  }
  return encodersReady;
}

// Called only from Arduino's loop task. Extend the SDK count to 64 bits even
// across the signed 32-bit boundary, including when no PC is connected.
bool readEncoder(int side, int64_t &out) {
  int count = 0;
  if (!encoderUnits[side] || pcnt_unit_get_count(encoderUnits[side], &count) != ESP_OK) return false;
  const uint32_t sample = static_cast<uint32_t>(count);
  const uint32_t change = sample - previousCount[side];
  totalCount[side] += change <= INT32_MAX ? static_cast<int64_t>(change)
                                         : static_cast<int64_t>(change) - (INT64_C(1) << 32);
  previousCount[side] = sample;
  out = totalCount[side];
  return true;
}

void pollPeripherals() {
  readUwb(0);
  readUwb(1);

  static uint32_t lastTofPoll = 0;
  const uint32_t now = millis();
  if (now - lastTofPoll < 20) return;
  lastTofPoll = now;
  for (int side = 0; side < 2; ++side) {
    int64_t unused;
    readEncoder(side, unused);
    if (!tofReady[side]) continue;
    tof::Reading reading;
    const tof::Poll result = tof::poll(tofAddresses[side], reading);
    if (result == tof::Poll::Waiting) continue;
    TofSample &sample = ranges[side];
    sample.seen = true;
    sample.at = now;
    sample.reading = reading;
    sample.state = result == tof::Poll::BusError ? "bus_error" :
                   reading.status == 0 ? "valid" : "invalid";
    if (Serial) {
      Serial.printf("TOF side=%d mm=%u status=%u err=%d\n", side, reading.millimeters,
                    reading.status, result == tof::Poll::BusError ? 1 : 0);
    }
  }
}


// UWB input is already limited to printable ASCII. Escape JSON delimiters.
void appendSensorStatus(String &json, bool includeUwb) {
  const uint32_t now = millis();
  json += ",\"tof\":[";
  for (int side = 0; side < 2; ++side) {
    if (side) json += ',';
    const TofSample &s = ranges[side];
    const bool valid = strcmp(s.state, "valid") == 0;
    const bool measured = valid || strcmp(s.state, "invalid") == 0;
    json += "{\"state\":\"";
    json += s.state;
    json += "\",\"mm\":";
    json += valid ? String(s.reading.millimeters) : String("null");
    json += ",\"status\":";
    json += measured ? String(s.reading.status) : String("null");
    json += ",\"signal_kcps\":";
    json += measured ? String(s.reading.signalKcps) : String("null");
    json += ",\"ambient_kcps\":";
    json += measured ? String(s.reading.ambientKcps) : String("null");
    json += ",\"sigma_mm\":";
    json += measured ? String(s.reading.sigmaQuarterMm * 0.25f, 2) : String("null");
    json += ",\"age_ms\":";
    json += s.seen ? String(now - s.at) : String("null");
    json += '}';
  }
  json += ']';
  if (!includeUwb) return;
  json += ",\"uwb\":[";
  for (int side = 0; side < 2; ++side) {
    if (side) json += ',';
    const UwbPort &port = uwb[side];
    json += "{\"line\":";
    if (port.latest[0]) {
      json += '"';
      for (const char *p = port.latest; *p; ++p) {
        if (*p == '"' || *p == '\\') json += '\\';
        json += *p;
      }
      json += '"';
    } else {
      json += "null";
    }
    json += ",\"age_ms\":";
    json += port.latest[0] ? String(now - port.at) : String("null");
    json += '}';
  }
  json += ']';
}
