from pathlib import Path
import re, shutil
root=Path(r'C:\Users\xpliu\ECE445')
dst=root/'tmp/urbana-esp32-bridge/newboard_bench'
dst.mkdir(exist_ok=True)
src=root/'tmp/mainboard-uart-20261201/mainboard_uart_test'
shutil.copyfile(src/'wifi_credentials.h',dst/'wifi_credentials.h')
text=(src/'mainboard_uart_test.ino').read_text()
text=text.replace('#include "wifi_credentials.h"','#include "wifi_credentials.h"\n#include "bench.h"')
text=text.replace('ECE445-NET-TEST-v4-UART','ECE445-BENCH-v1-UART')
text=text.replace('// Bare Robot v0.4 mainboard only. No command enables motors or drives sensors.', '// Robot v0.4 bench firmware. Motor motion requires a fresh UART token.')
text=text.replace('motor request and PWM held LOW','motor outputs LOW at boot; token-gated 350 ms jog available')
text=text.replace('  sampleAdc();\n  Serial0.println', '  sampleAdc();\n  benchBegin();\n  Serial0.println',1)
text=text.replace('ECE445 bare-mainboard test: /status /echo /blob. Motors disabled.', 'ECE445 bench test: /status /echo /blob. Motor commands require UART token.')
text=text.replace('void loop() {','void loop() {\n  pollPeripherals();',1)
text=text.replace("    else if (command == 'r')", "    else if (benchCommand(command)) {}\n    else if (command == 'r')",1)
text=text.replace('  Serial0.begin(115200, SERIAL_8N1, 44, 43);','  Serial0.begin(115200, SERIAL_8N1, 44, 43);\n  Serial0.setTimeout(100);')
(dst/'newboard_bench.ino').write_text(text)
p=(root/'ECE445/firmware/mainboard_wifi_drive/peripherals.cpp').read_text()
p=re.sub(r'\bSerial\b','Serial0',p)
p=p.replace('  delay(20);\n  for (int i = 0; i < 2; ++i) {','  Wire.setTimeOut(20);\n  delay(20);\n  for (int i = 0; i < 2; ++i) {',1)
p=p.replace('    if (!tofReady[i]) digitalWrite(gates[i], HIGH);','    Serial0.printf("TOF_INIT side=%d id=0x%04X ready=%d\\n", i, id, tofReady[i]);\n    if (!tofReady[i]) digitalWrite(gates[i], HIGH);')
p+='''
void queryUwb() {
  const char *queries[] = {"AT?", "AT+GETVER?", "AT+GETCFG?", "AT+GETPAN?", "AT+GETRPT?"};
  for (const char *cmd : queries) {
    for (int i=0;i<2;++i) { uwb[i].uart.println(cmd); Serial0.printf("J%d TX %s\\n",14+i,cmd); }
    uint32_t start=millis();
    while(millis()-start<400) { pollPeripherals(); delay(1); }
  }
}
'''
(dst/'peripherals.cpp').write_text(p)
print('Prepared',dst,'(credentials copied without display)')
