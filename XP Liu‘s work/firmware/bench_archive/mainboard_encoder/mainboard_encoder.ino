#include <Arduino.h>
#include <Wire.h>
#include <vl53l4cd_class.h>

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

VL53L4CD leftTof(&Wire, -1);
bool tofRunning = false;
constexpr int leftGate = 16;
constexpr int rightGate = 17;
uint32_t lastPoll = 0;

int tofAck() {
  Wire.beginTransmission(0x29);
  return Wire.endTransmission();
}

void startTof() {
  tofRunning = false;
  // The two NMOS gates invert XSHUT. HIGH holds a sensor in shutdown.
  digitalWrite(rightGate, HIGH);
  digitalWrite(leftGate, HIGH);
  delay(10);
  int offAck = tofAck();
  digitalWrite(leftGate, LOW);
  delay(20);
  int onAck = tofAck();
  uint16_t id = 0;
  int status = onAck;
  if (status == 0) status = leftTof.VL53L4CD_GetSensorId(&id);
  Serial.printf("J17 PROBE off_ack=%d on_ack=%d id=0x%04X sda=%d scl=%d\n", offAck, onAck, id, digitalRead(8), digitalRead(9));
  if (status || id != 0xEBAA) return;
  status = leftTof.VL53L4CD_SensorInit();
  if (!status) status = leftTof.VL53L4CD_SetRangeTiming(100, 0);
  if (!status) status = leftTof.VL53L4CD_StartRanging();
  Serial.printf("J17 START result=%d\n", status);
  tofRunning = !status;
}

void pollTof() {
  if (!tofRunning || millis() - lastPoll < 20) return;
  lastPoll = millis();
  uint8_t ready = 0;
  int status = leftTof.VL53L4CD_CheckForDataReady(&ready);
  if (!status && !ready) return;
  VL53L4CD_Result_t result = {};
  if (!status) status = leftTof.VL53L4CD_GetResult(&result);
  if (!status) status = leftTof.VL53L4CD_ClearInterrupt();
  if (status) {
    Serial.printf("J17 BUS_ERROR %d\n", status);
    tofRunning = false;
    return;
  }
  Serial.printf("J17 SAMPLE mm=%u status=%u\n", result.distance_mm, result.range_status);
}
constexpr int runPin = 1, rightPwm = 47, rightDir = 7;
constexpr int leftFault = 38, rightFault = 48, vbusN = 35;
constexpr int jogChannel = 3;
bool pwmReady = false;
char expectedJog[16] = {};
uint32_t tokenTime = 0;
volatile bool sawFault = false;
void IRAM_ATTR onDriverFault() { sawFault = true; }

int batteryEstimateMv() {
  return int(analogReadMilliVolts(4)) * 5;
}

void issueJogToken() {
  snprintf(expectedJog, sizeof(expectedJog), "J%08lX", (unsigned long)esp_random());
  tokenTime = millis();
  Serial.printf("J10 TOKEN %s fault_l=%d fault_r=%d usb_n=%d bat_est_mv=%d run=%d\n",
                expectedJog, digitalRead(leftFault), digitalRead(rightFault), digitalRead(vbusN),
                batteryEstimateMv(), digitalRead(runPin));
}

void jogRight() {
  char token[16] = {};
  size_t n = Serial.readBytesUntil('\n', token, sizeof(token)-1);
  if (!n || !expectedJog[0] || millis()-tokenTime > 4000 || strcmp(token, expectedJog)) {
    expectedJog[0] = 0;
    Serial.println("J10 REJECT token");
    return;
  }
  expectedJog[0] = 0;
  sawFault = false;
  if (!pwmReady || !digitalRead(leftFault) || !digitalRead(rightFault) ||
      digitalRead(vbusN) || batteryEstimateMv() < 6300) {
    Serial.println("J10 REJECT supply_or_driver");
    return;
  }
  digitalWrite(rightDir, LOW);
  ledcWrite(jogChannel, 0);
  digitalWrite(runPin, HIGH);
  // Keep both outputs at zero during the driver's specified turn-on interval.
  delayMicroseconds(1000);
  bool wakeEdge = sawFault;
  sawFault = false;
  const uint32_t quietStart = micros();
  while (micros() - quietStart < 12000) {
    if (sawFault || !digitalRead(leftFault) || !digitalRead(rightFault) || digitalRead(vbusN)) {
      digitalWrite(runPin, LOW);
      Serial.printf("J10 REJECT unstable_at_wake_us=%lu wake_edge=%d fault_l=%d fault_r=%d\n",
                    (unsigned long)(micros()-quietStart+1000), int(wakeEdge), digitalRead(leftFault), digitalRead(rightFault));
      return;
    }
    delayMicroseconds(10);
  }
  const uint32_t start = millis();
  int lastDuty = 0;
  const char *why = "timeout";
  while (millis()-start < 350) {
    if (sawFault || !digitalRead(leftFault) || !digitalRead(rightFault)) { why = "fault"; break; }
    if (digitalRead(vbusN) || !Serial || Serial.available()) { why = "stop"; break; }
    if (batteryEstimateMv() < 6300) { why = "battery"; break; }
    uint32_t elapsed = millis()-start;
    int duty = elapsed < 80 ? 76 * int(elapsed) / 80 : 76;
    if (duty != lastDuty) {
      ledcWrite(jogChannel, duty);
      lastDuty = duty;
    }
    delay(1);
  }
  digitalWrite(runPin, LOW);
  ledcWrite(jogChannel, 0);
  Serial.printf("J10 STOP reason=%s ms=%lu peak_pwm=%d fault_seen=%d fault_l=%d fault_r=%d run=%d pwm_l=%d pwm_r=%lu\n",
                why, (unsigned long)(millis()-start), lastDuty, int(sawFault), digitalRead(leftFault),
                digitalRead(rightFault), digitalRead(runPin), digitalRead(18), (unsigned long)ledcRead(jogChannel));
}
constexpr int encA = 41, encB = 42;
portMUX_TYPE encLock = portMUX_INITIALIZER_UNLOCKED;
volatile uint32_t edgeA = 0, edgeB = 0, invalidSteps = 0;
volatile int64_t wheelSteps = 0;
volatile uint8_t previousAB = 0;
bool encoderStarted = false;
void IRAM_ATTR onEncoderEdge() {
  portENTER_CRITICAL_ISR(&encLock);
  uint8_t now = (digitalRead(encA) << 1) | digitalRead(encB);
  uint8_t changed = previousAB ^ now;
  if (changed & 2) ++edgeA;
  if (changed & 1) ++edgeB;
  if (changed == 3) ++invalidSteps;
  if (changed == 1 || changed == 2) {
    wheelSteps += ((previousAB >> 1) ^ (now & 1)) ? 1 : -1;
  }
  previousAB = now;
  portEXIT_CRITICAL_ISR(&encLock);
}

void encoderStatus() {
  if (!encoderStarted) {
    previousAB = (digitalRead(encA) << 1) | digitalRead(encB);
    attachInterrupt(encA, onEncoderEdge, CHANGE);
    attachInterrupt(encB, onEncoderEdge, CHANGE);
    encoderStarted = true;
  }
  portENTER_CRITICAL(&encLock);
  int64_t position = wheelSteps;
  uint32_t a = edgeA, b = edgeB, invalid = invalidSteps;
  uint8_t levels = previousAB;
  portEXIT_CRITICAL(&encLock);
  Serial.printf("J13 ENC a=%u b=%u edges_a=%lu edges_b=%lu pos=%lld invalid=%lu\n",
                levels >> 1, levels & 1, (unsigned long)a, (unsigned long)b,
                (long long)position, (unsigned long)invalid);
}
void setup() {
  for (int pin : motorPins) {
    digitalWrite(pin, LOW);
    pinMode(pin, OUTPUT);
  }
  Serial.begin(115200);
  Serial.setTxTimeoutMs(20);
  Serial.setTimeout(100);
  pinMode(encA, INPUT);
  pinMode(encB, INPUT);
  pinMode(leftFault, INPUT);
  pinMode(rightFault, INPUT);
  pinMode(vbusN, INPUT);
  attachInterrupt(leftFault, onDriverFault, FALLING);
  attachInterrupt(rightFault, onDriverFault, FALLING);
  pwmReady = ledcSetup(jogChannel, 20000, 8) > 0;
  if (pwmReady) {
    ledcWrite(jogChannel, 0);
    ledcAttachPin(rightPwm, jogChannel);
  }
  digitalWrite(rightGate, HIGH);
  pinMode(rightGate, OUTPUT);
  digitalWrite(leftGate, HIGH);
  pinMode(leftGate, OUTPUT);
  Wire.begin(8, 9, 100000);
  startTof();
  for (UwbPort &p : ports) {
    p.uart.setRxBufferSize(2048);
    p.uart.begin(115200, SERIAL_8N1, p.rxPin, p.txPin);
    p.due = millis() + 1000;
  }
}

void loop() {
  for (UwbPort &p : ports) pollUwb(p);
  pollTof();
  if (Serial.available()) {
    int cmd = Serial.read();
    if (cmd == 'T') ports[0].uart.println("AT+SETCFG=0,0,1,1");
    if (cmd == 'R') ports[0].uart.println("AT+SETCFG=7,1,1,1");
    if (cmd == 'S') ports[0].uart.println("AT+SAVE");
    if (cmd == 'X') ports[0].uart.println("AT+RESTART");
    if (cmd == 'C') ports[0].uart.println("AT+GETCAP?");
    if (cmd == 'G') ports[0].uart.println("AT+GETCFG?");
    if (cmd == 'j') startTof();
    if (cmd == 'k') issueJogToken();
    if (cmd == '!') jogRight();
    if (cmd == 'e') encoderStatus();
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





