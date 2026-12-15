#include <Arduino.h>

// Robot v0.4. Both MAUWBM ports use 115200 baud, 8N1.
// USB commands: i = board status, a/b = query J14/J15, ? = help.
struct UwbPort {
  const char *name;
  HardwareSerial &uart;
  int rxPin;
  int txPin;
  char line[384];
  size_t length;
  bool discard;
  uint32_t received;
  uint32_t frames;
  uint32_t discarded;
  uint8_t nextQuery;
  uint32_t due;
};

const char *const queries[] = {"AT?", "AT+GETVER?", "AT+GETCFG?", "AT+GETPAN?", "AT+GETRPT?"};
constexpr size_t queryCount = sizeof(queries) / sizeof(queries[0]);
UwbPort ports[] = {{"J14", Serial1, 11, 10}, {"J15", Serial2, 13, 12}};
const int motorPins[] = {1, 18, 47, 21, 7};

void pollUwb(UwbPort &p) {
  for (int budget = 256; budget > 0 && p.uart.available(); --budget) {
    int ch = p.uart.read();
    if (ch < 0) break;
    ++p.received;
    if (ch == '\r' || ch == '\n') {
      if (p.length && !p.discard) {
        p.line[p.length] = '\0';
        Serial.printf("%s RX %s\n", p.name, p.line);
        ++p.frames;
      }
      p.length = 0;
      p.discard = false;
    } else if (!p.discard) {
      if (ch < 32 || ch > 126 || p.length >= sizeof(p.line) - 1) {
        ++p.discarded;
        p.discard = true;
      } else {
        p.line[p.length++] = char(ch);
      }
    }
  }
  if (p.nextQuery < queryCount && int32_t(millis() - p.due) >= 0) {
    const char *command = queries[p.nextQuery++];
    p.uart.println(command);
    Serial.printf("%s TX %s\n", p.name, command);
    p.due = millis() + 400;
  }
}

void status() {
  Serial.printf("ECE445-UWB-TEST-v1 uptime_ms=%lu run=%d pwm_l=%d pwm_r=%d\n",
                millis(), digitalRead(1), digitalRead(18), digitalRead(47));
  for (const UwbPort &p : ports) {
    Serial.printf("%s STATUS rx_pin=%d tx_pin=%d rx_bytes=%lu lines=%lu discarded=%lu\n",
                  p.name, p.rxPin, p.txPin, p.received, p.frames, p.discarded);
  }
}

void setup() {
  for (int pin : motorPins) {
    digitalWrite(pin, LOW);
    pinMode(pin, OUTPUT);
  }
  Serial.begin(115200);
  Serial.setTxTimeoutMs(20);
  for (UwbPort &p : ports) {
    p.uart.setRxBufferSize(2048);
    p.uart.begin(115200, SERIAL_8N1, p.rxPin, p.txPin);
    p.due = millis() + 1000;
  }
}

void loop() {
  for (UwbPort &p : ports) pollUwb(p);
  if (Serial.available()) {
    int cmd = Serial.read();
    if (cmd == 'T') ports[0].uart.println("AT+SETCFG=0,0,1,1");
    if (cmd == 'R') ports[0].uart.println("AT+SETCFG=7,1,1,1");
    if (cmd == 'S') ports[0].uart.println("AT+SAVE");
    if (cmd == 'X') ports[0].uart.println("AT+RESTART");
    if (cmd == 'C') ports[0].uart.println("AT+GETCAP?");
    if (cmd == 'G') ports[0].uart.println("AT+GETCFG?");
    if (cmd == 'i') status();
    if (cmd == '?') Serial.println("i=status a=query J14 b=query J15");
    if (cmd == 'a' || cmd == 'b') {
      UwbPort &p = ports[cmd == 'a' ? 0 : 1];
      p.nextQuery = 0;
      p.due = millis();
    }
  }
  delay(1);
}

