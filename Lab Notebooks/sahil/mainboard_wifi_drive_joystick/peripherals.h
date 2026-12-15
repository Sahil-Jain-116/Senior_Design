#pragma once

class String;

// Drive arming requires both encoder counters to initialize.
// ToF and UWB diagnostics operate independently of that check.
bool setupPeripherals();
void pollPeripherals();
int encoderCount(int side);  // 0 = left, 1 = right
void appendSensorStatus(String &json);  // Appends fields to an open JSON object.
