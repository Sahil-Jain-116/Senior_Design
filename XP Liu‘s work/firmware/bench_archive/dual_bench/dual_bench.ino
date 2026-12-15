#include <Arduino.h>
#include <Wire.h>
#include "driver/pcnt.h"
#include "soc/gpio_struct.h"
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

const char *const queries[] = {"AT?", "AT+GETVER?", "AT+GETCAP?", "AT+GETCFG?", "AT+GETPAN?", "AT+GETRPT?"};
constexpr size_t queryCount = sizeof(queries) / sizeof(queries[0]);
UwbPort ports[] = {{"J14", Serial1, 11, 10}, {"J15", Serial2, 13, 12}};
const int motorPins[] = {1, 18, 47, 21, 7};

void pollUwb(UwbPort &p);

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


VL53L4CD left(&Wire,-1), right(&Wire,-1);
VL53L4CD* sensors[]={&left,&right};
const int gates[]={16,17}, pwms[]={18,47}, dirs[]={21,7};
const int encA[]={39,41}, encB[]={40,42};
int initCode[]={-1,-1};
uint16_t sensorId[2]={};
bool counters=true, pwmOk=true;
volatile bool faultEdge=false;
void IRAM_ATTR faultISR(){faultEdge=true;}
int batMv(){return 5*int(analogReadMilliVolts(4));}
bool driverReady(){return digitalRead(38)&&digitalRead(48)&&!digitalRead(35);}
void stopDrive(){digitalWrite(1,LOW); ledcWrite(2,0); ledcWrite(3,0);}
int readCount(int side){int16_t value=0;pcnt_get_counter_value((pcnt_unit_t)side,&value);return value;}
bool setupCounter(int side){
  auto unit=(pcnt_unit_t)side;
  for(int ch=0;ch<2;ch++){
    pcnt_config_t cfg={};
    cfg.unit=unit; cfg.channel=(pcnt_channel_t)ch;
    cfg.pulse_gpio_num=ch?encB[side]:encA[side];
    cfg.ctrl_gpio_num=ch?encA[side]:encB[side];
    cfg.counter_h_lim=30000; cfg.counter_l_lim=-30000;
    cfg.lctrl_mode=PCNT_MODE_KEEP;cfg.hctrl_mode=PCNT_MODE_REVERSE;
    cfg.pos_mode=ch?PCNT_COUNT_INC:PCNT_COUNT_DEC;
    cfg.neg_mode=ch?PCNT_COUNT_DEC:PCNT_COUNT_INC;
    if(pcnt_unit_config(&cfg)!=ESP_OK)return false;
  }
  return pcnt_set_filter_value(unit,80)==ESP_OK&& pcnt_filter_enable(unit)==ESP_OK&&pcnt_counter_clear(unit)==ESP_OK&&pcnt_counter_resume(unit)==ESP_OK;
}
void diag(){
  Serial.printf("BENCH idL=%04x errL=%d idR=%04x errR=%d bat=%d faults=%d,%d usbN=%d run=%d pwm=%lu,%lu enc=%d,%d\n",sensorId[0],initCode[0],sensorId[1],initCode[1],batMv(),digitalRead(38),digitalRead(48),digitalRead(35),digitalRead(1),ledcRead(2),ledcRead(3),readCount(0),readCount(1));
}
void pulse(int side, bool reverse){
  stopDrive();
  if(!counters||!pwmOk||!driverReady()||batMv()<6300){Serial.println("PULSE rejected supply/driver");diag();return;}
  digitalWrite(dirs[side],reverse);
  digitalWrite(1,HIGH);delayMicroseconds(1000);
  faultEdge=false;const uint32_t wake=micros();
  while(micros()-wake<12000){if(faultEdge||!driverReady()){stopDrive();Serial.println("PULSE rejected wake");return;}}
  int before[]={readCount(0),readCount(1)}, minBat=20000;
  const char *reason="complete";
  const uint32_t start=millis();
  while(millis()-start<350){
    int bat=batMv();minBat=min(bat,minBat);
    if(faultEdge||!driverReady()){reason="fault";break;}
    if(bat<6300){reason="low_battery";break;}
    if(!Serial||Serial.available()){reason="usb_stop";break;}
    uint32_t t=millis()-start;
    ledcWrite(2+side,t<80?76*t/80:76);delay(1);
  }
  bool edgeDuringDrive=faultEdge;
  stopDrive();
  unsigned elapsed=millis()-start;delay(220);
  digitalWrite(dirs[side],LOW);
  Serial.printf("PULSE side=%d dir=%d reason=%s ms=%u deltaL=%d deltaR=%d minBat=%d edgeBeforeStop=%d edgeAfterStop=%d\n",side,reverse,reason,elapsed,readCount(0)-before[0],readCount(1)-before[1],minBat,edgeDuringDrive,faultEdge);
  diag();
}
void setup(){
  for(int pin:motorPins){digitalWrite(pin,LOW);pinMode(pin,OUTPUT);}
  Serial.begin(115200);Serial.setTxTimeoutMs(15);Serial.setTimeout(80);
  pinMode(38,INPUT);pinMode(48,INPUT);pinMode(35,INPUT);
  attachInterrupt(38,faultISR,FALLING);attachInterrupt(48,faultISR,FALLING);
  for(int i=0;i<2;i++){
    pinMode(encA[i],INPUT);pinMode(encB[i],INPUT);
    if(!setupCounter(i)) counters=false;
    if(!ledcSetup(i+2,20000,8))pwmOk=false;
    ledcWrite(i+2,0);ledcAttachPin(pwms[i],i+2);
    digitalWrite(gates[i],HIGH);pinMode(gates[i],OUTPUT);
  }
  Wire.begin(8,9,100000);delay(20);
  for(int i=0;i<2;i++){
    digitalWrite(gates[i],LOW);delay(20);
    auto &s=*sensors[i];
    int err=s.VL53L4CD_GetSensorId(&sensorId[i]);
    if(!err&&sensorId[i]!=0xEBAA)err=255;
    if(!err)err=s.VL53L4CD_SetI2CAddress(i?0x64:0x62);
    if(!err)err=s.VL53L4CD_SensorInit();
    if(!err)err=s.VL53L4CD_SetRangeTiming(100,0);
    if(!err)err=s.VL53L4CD_StartRanging();
    initCode[i]=err;
    if(err)digitalWrite(gates[i],HIGH);
  }
  for(auto &p:ports){p.uart.setRxBufferSize(2048);p.uart.begin(115200,SERIAL_8N1,p.rxPin,p.txPin);p.due=millis()+300;}
}
void loop(){
  for(auto &p:ports)pollUwb(p);
  static uint32_t last=0;
  if(millis()-last>=20){
    last=millis();
    for(int i=0;i<2;i++){
      if(initCode[i])continue;
      auto &s=*sensors[i];uint8_t ready=0;
      int err=s.VL53L4CD_CheckForDataReady(&ready);
      if(!err&&!ready)continue;
      VL53L4CD_Result_t result={};
      if(!err)err=s.VL53L4CD_GetResult(&result);
      if(!err)err=s.VL53L4CD_ClearInterrupt();
      Serial.printf("TOF side=%d mm=%u status=%u err=%d\n",i,result.distance_mm,result.range_status,err);
    }
  }
  if(Serial.available()){
    String cmd=Serial.readStringUntil('\n');cmd.trim();
    if(cmd=="status")diag();
    if(cmd=="only-left")right.VL53L4CD_StopRanging();
    if(cmd=="only-right"){left.VL53L4CD_StopRanging();right.VL53L4CD_StartRanging();}
    if(cmd=="both"){left.VL53L4CD_StartRanging();right.VL53L4CD_StartRanging();}
    if(cmd=="left-forward")pulse(0,false);
    if(cmd=="right-forward")pulse(1,false);
    if(cmd=="left-reverse")pulse(0,true);
    if(cmd=="right-reverse")pulse(1,true);
    if(cmd=="right-anchor")Serial2.println("AT+SETCFG=0,1,1,1");
    if(cmd=="right-tag")Serial2.println("AT+SETCFG=0,0,1,1");
    if(cmd=="right-save")Serial2.println("AT+SAVE");
    if(cmd=="right-restart")Serial2.println("AT+RESTART");
    if(cmd=="query")for(auto &p:ports){p.nextQuery=0;p.due=millis();}
  }
  delay(1);
}
