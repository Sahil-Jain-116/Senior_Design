#pragma once
#include <Arduino.h>
bool setupPeripherals();
void pollPeripherals();
int encoderCount(int side);
void queryUwb();
void uwbStatus();
void usbUwbCommand();
namespace bench {
bool ready=false;
char token[16]={};
uint32_t issued=0;
volatile bool fault=false;
void IRAM_ATTR faultISR() { fault=true; }
void stop() { digitalWrite(1,LOW); ledcWrite(2,0); ledcWrite(3,0); }
bool healthy() { return digitalRead(38) && digitalRead(48) && analogReadMilliVolts(4)*5>=6300; }
// Modes: 0 = enable with both PWM outputs zero; 1 = J10 at 76/255.
// A separate host keepalive is required every 800 ms; all modes stop at 15 s.
void measure() {
  char line[40]={}, supplied[16]={}; int mode=-1;
  Serial.readBytesUntil('\n',line,sizeof(line)-1);
  bool valid=sscanf(line,"%15[^,],%d",supplied,&mode)==2 && token[0] &&
    !strcmp(token,supplied) && millis()-issued<4000 && (mode==0 || mode==1);
  token[0]=0;
  if(!valid || !ready || !healthy()) { stop(); Serial.println("MEASURE_REJECT"); return; }
  stop(); digitalWrite(7,LOW); digitalWrite(1,HIGH);
  delayMicroseconds(1000); fault=false;
  uint32_t quiet=micros();
  while(micros()-quiet<12000) {
    if(fault || !digitalRead(38) || !digitalRead(48)) { stop(); Serial.println("MEASURE_REJECT wake_fault"); return; }
    delayMicroseconds(10);
  }
  uint32_t start=millis(), lastHost=start, lastReport=start;
  const char *reason="timeout";
  Serial.printf("MEASURE_START mode=%d max_ms=15000\n",mode);
  while(millis()-start<15000) {
    bool abort=false;
    while(Serial.available()) { if(Serial.read()=='.') lastHost=millis(); else abort=true; }
    if(abort) { reason="serial_stop"; break; }
    if(millis()-lastHost>800) { reason="host_timeout"; break; }
    if(fault || !healthy()) { reason="fault_or_supply"; break; }
    int duty=mode==0 ? 0 : min(76,int(millis()-start)*76/100);
    ledcWrite(3,duty);
    if(millis()-lastReport>=1000) {
      lastReport=millis();
      Serial.printf("MEASURE_ACTIVE ms=%lu run=%d duty=%d enc12=%d enc13=%d\n",millis()-start,digitalRead(1),duty,encoderCount(0),encoderCount(1));
    }
    delay(1);
  }
  stop();
  Serial.printf("MEASURE_STOP mode=%d ms=%lu reason=%s run=%d pwm_l=%lu pwm_r=%lu fault_l=%d fault_r=%d\n",mode,millis()-start,reason,digitalRead(1),(unsigned long)ledcRead(2),(unsigned long)ledcRead(3),digitalRead(38),digitalRead(48));
}
void jog() {
  char line[48]={}, supplied[16]={}; int side=-1, direction=-1, duty=0;
  Serial.readBytesUntil('\n',line,sizeof(line)-1);
  bool valid=sscanf(line,"%15[^,],%d,%d,%d",supplied,&side,&direction,&duty)==4 &&
    token[0] && !strcmp(token,supplied) && millis()-issued<4000 &&
    (side==0 || side==1) && (direction==0 || direction==1) && duty>=1 && duty<=76;
  token[0]=0;
  if(!valid || !ready || !healthy()) { stop(); Serial.println("JOG_REJECT"); return; }
  int before=encoderCount(side); const int dir[]={21,7};
  stop(); digitalWrite(dir[side],direction); digitalWrite(1,HIGH);
  delayMicroseconds(1000); fault=false;
  uint32_t quiet=micros();
  while(micros()-quiet<12000) {
    if(fault || !digitalRead(38) || !digitalRead(48)) { stop(); Serial.println("JOG_REJECT wake_fault"); return; }
    delayMicroseconds(10);
  }
  uint32_t start=millis(); const char *reason="timeout"; int peak=0;
  while(millis()-start<350) {
    if(fault || !healthy()) { reason="fault_or_supply"; break; }
    if(Serial.available()) { reason="serial_stop"; break; }
    int pwm=min(duty,int(millis()-start)*duty/80);
    ledcWrite(2+side,pwm); peak=max(peak,pwm); delay(1);
  }
  stop();
  Serial.printf("JOG_STOP side=%d dir=%d ms=%lu reason=%s peak=%d encoder_delta=%d run=%d pwm_l=%lu pwm_r=%lu fault_l=%d fault_r=%d\n",
    side,direction,millis()-start,reason,peak,encoderCount(side)-before,digitalRead(1),
    (unsigned long)ledcRead(2),(unsigned long)ledcRead(3),digitalRead(38),digitalRead(48));
}
}
void benchBegin() {
  bench::ready=true;
  const int pins[]={18,47};
  for(int i=0;i<2;++i) {
    if(!ledcSetup(2+i,20000,8)) bench::ready=false;
    ledcWrite(2+i,0); ledcAttachPin(pins[i],2+i);
  }
  bench::stop();
  attachInterrupt(38,bench::faultISR,FALLING); attachInterrupt(48,bench::faultISR,FALLING);
  if(!setupPeripherals()) bench::ready=false;
  Serial.printf("BENCH_READY=%d commands: u=UWB e=encoders q=token !=jog s=stop\n",bench::ready);
}
bool benchCommand(char c) {
  if(c=='u') queryUwb();
  else if(c=='p') uwbStatus();
  else if(c=='>') usbUwbCommand();
  else if(c=='e') Serial.printf("ENC left=%d right=%d\n",encoderCount(0),encoderCount(1));
  else if(c=='q') {
    snprintf(bench::token,sizeof(bench::token),"J%08lX",(unsigned long)esp_random()); bench::issued=millis();
    Serial.printf("JOG_TOKEN %s ready=%d healthy=%d\n",bench::token,bench::ready,bench::healthy());
  } else if(c=='v') bench::measure();
  else if(c=='!') bench::jog();
  else if(c=='s') { bench::token[0]=0; bench::stop(); Serial.println("STOPPED"); }
  else return false;
  return true;
}
