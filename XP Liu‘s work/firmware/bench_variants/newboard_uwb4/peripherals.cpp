#include <Arduino.h>
#include <Wire.h>
#include <driver/pcnt.h>
#include <vl53l4cd_class.h>

namespace {
constexpr int encA[] = {39, 41}, encB[] = {40, 42};
constexpr int gates[] = {16, 17};
VL53L4CD left(&Wire, -1), right(&Wire, -1);
VL53L4CD *tof[] = {&left, &right};
bool tofReady[2] = {};
struct UwbPort {
  HardwareSerial &uart;
  int rx, tx;
  char line[384];
  size_t used;
  bool discard;
  uint32_t bytes, frames, rejected;
};
UwbPort uwb[] = {{Serial1, 11, 10}, {Serial2, 13, 12}};

bool setupCounter(int side) {
  auto unit = (pcnt_unit_t)side;
  for (int ch = 0; ch < 2; ++ch) {
    pcnt_config_t cfg = {};
    cfg.unit = unit;
    cfg.channel = (pcnt_channel_t)ch;
    cfg.pulse_gpio_num = ch ? encB[side] : encA[side];
    cfg.ctrl_gpio_num = ch ? encA[side] : encB[side];
    cfg.counter_h_lim = 30000;
    cfg.counter_l_lim = -30000;
    cfg.lctrl_mode = PCNT_MODE_KEEP;
    cfg.hctrl_mode = PCNT_MODE_REVERSE;
    cfg.pos_mode = ch ? PCNT_COUNT_INC : PCNT_COUNT_DEC;
    cfg.neg_mode = ch ? PCNT_COUNT_DEC : PCNT_COUNT_INC;
    if (pcnt_unit_config(&cfg) != ESP_OK) return false;
  }
  return pcnt_set_filter_value(unit, 80) == ESP_OK && pcnt_filter_enable(unit) == ESP_OK &&
         pcnt_counter_clear(unit) == ESP_OK && pcnt_counter_resume(unit) == ESP_OK;
}

void readUwb(int side) {
  auto &port = uwb[side];
  for (int budget = 256; budget > 0 && port.uart.available(); --budget) {
    int ch = port.uart.read();
    ++port.bytes;
    if (ch == '\r' || ch == '\n') {
      if (port.used && !port.discard && Serial) {
        port.line[port.used] = 0;
        ++port.frames;
        Serial.printf("J%d RX %s\n", 14 + side, port.line);
      }
      port.used = 0;
      port.discard = false;
    } else if (ch < 32 || ch > 126 || port.used == sizeof(port.line) - 1) {
      if (!port.discard) ++port.rejected;
      port.discard = true;
    } else if (!port.discard) {
      port.line[port.used++] = char(ch);
    }
  }
}
}

bool setupPeripherals() {
  bool countersReady = true;
  for (int i = 0; i < 2; ++i) {
    digitalWrite(gates[i], HIGH);
    pinMode(gates[i], OUTPUT);
    pinMode(encA[i], INPUT);
    pinMode(encB[i], INPUT);
    if (!setupCounter(i)) countersReady = false;
    uwb[i].uart.setRxBufferSize(2048);
    uwb[i].uart.begin(115200, SERIAL_8N1, uwb[i].rx, uwb[i].tx);
  }
  Wire.begin(8, 9, 100000);
  Wire.setTimeOut(20);
  delay(20);
  for (int i = 0; i < 2; ++i) {
    digitalWrite(gates[i], LOW);
    delay(20);
    auto &sensor = *tof[i];
    uint16_t id = 0;
    tofReady[i] = !sensor.VL53L4CD_GetSensorId(&id) && id == 0xEBAA &&
                  !sensor.VL53L4CD_SetI2CAddress(i ? 0x64 : 0x62) &&
                  !sensor.VL53L4CD_SensorInit() && !sensor.VL53L4CD_SetRangeTiming(100, 0) &&
                  !sensor.VL53L4CD_StartRanging();
    Serial.printf("TOF_INIT side=%d id=0x%04X ready=%d\n", i, id, tofReady[i]);
    if (!tofReady[i]) digitalWrite(gates[i], HIGH);
  }
  return countersReady;
}

int encoderCount(int side) {
  int16_t count = 0;
  pcnt_get_counter_value((pcnt_unit_t)side, &count);
  return count;
}

void pollPeripherals() {
  readUwb(0);
  readUwb(1);
  static uint32_t lastPoll = 0;
  if (millis() - lastPoll < 20) return;
  lastPoll = millis();
  for (int i = 0; i < 2; ++i) {
    if (!tofReady[i]) continue;
    auto &sensor = *tof[i];
    uint8_t ready = 0;
    if (sensor.VL53L4CD_CheckForDataReady(&ready) || !ready) continue;
    VL53L4CD_Result_t sample = {};
    int error = sensor.VL53L4CD_GetResult(&sample);
    error |= sensor.VL53L4CD_ClearInterrupt();
    if (Serial) Serial.printf("TOF side=%d mm=%u status=%u err=%d\n", i, sample.distance_mm,
                              sample.range_status, error);
  }
}

void queryUwb() {
  const char *queries[] = {"AT?", "AT+GETVER?", "AT+GETCFG?", "AT+GETPAN?", "AT+GETRPT?"};
  for (const char *cmd : queries) {
    for (int i=0;i<2;++i) { uwb[i].uart.println(cmd); Serial.printf("J%d TX %s\n",14+i,cmd); }
    uint32_t start=millis();
    while(millis()-start<400) { pollPeripherals(); delay(1); }
  }
}

void uwbStatus() {
  for (int i=0;i<2;++i) {
    auto &p=uwb[i];
    Serial.printf("UWB_STATUS J%d bytes=%lu frames=%lu rejected=%lu rx_level=%d tx_level=%d\n",14+i,p.bytes,p.frames,p.rejected,digitalRead(p.rx),digitalRead(p.tx));
  }
}

// Bounded maintenance channel for recorded UWB diagnostics; no factory reset.
void usbUwbCommand() {
  char line[96]={};
  Serial.readBytesUntil('\n',line,sizeof(line)-1);
  if ((line[0]!='0' && line[0]!='1') || line[1]!=',') { Serial.println("UWB_COMMAND_REJECT"); return; }
  const char *cmd=line+2;
  bool allowed=!strcmp(cmd,"AT?") || !strncmp(cmd,"AT+GET",6) ||
    !strcmp(cmd,"AT+SETCFG=0,0,1,1") || !strcmp(cmd,"AT+SETCFG=0,1,1,1") ||
    !strcmp(cmd,"AT+RESTART") || !strcmp(cmd,"AT+SAVE");
  for (const char *c=cmd;*c;++c) if(*c<32 || *c>126) allowed=false;
  if (!allowed) { Serial.println("UWB_COMMAND_REJECT"); return; }
  int side=line[0]-'0';
  uwb[side].uart.println(cmd);Serial.printf("J%d TX %s\n",14+side,cmd);
}
