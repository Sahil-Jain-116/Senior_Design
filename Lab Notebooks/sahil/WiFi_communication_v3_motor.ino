#include "lab_wifi.h"
// Web Server Packages
#include <HTTP_Method.h>
#include <Middlewares.h>
#include <Uri.h>
#include <WebServer.h>

// Wifi Packages
#include <WiFi.h>
#include <WiFiAP.h>
#include <WiFiClient.h>
#include <WiFiGeneric.h>
#include <WiFiMulti.h>
#include <WiFiSTA.h>
#include <WiFiScan.h>
#include <WiFiServer.h>
#include <WiFiType.h>
#include <WiFiUdp.h>

//================================
// Wifi Configuration
//================================

const char* ssid = LAB_WIFI_SSID;
const char* password = LAB_WIFI_PASSWORD;

WebServer server(80);

//================================
// Robot Control
//================================
// Joystick values: -1.0 to +1.0
float throttle = 0.0f;
float steering = 0.0f;

// Differential-drive motor commands
float leftMotor = 0.0f;
float rightMotor = 0.0f;

// Communication watchdog
const unsigned long COMMAND_TIMEOUT = 500;
unsigned long lastCommandTime = 0;

// Controller ownership
String activeController = "";
unsigned long lastSequence = 0;

// Print throttle/motor values periodically
unsigned long lastLogTime = 0;
const unsigned long LOG_INTERVAL = 250;

//================================
// Pololu DRV8874 motor driver (PH/EN mode)
// IMPORTANT: PMODE -> GND, SLP -> regulated 3.3V on BOTH drivers.
// GPIO choices assume these pins exist on your specific ESP32-S3 board.
// PWM is EN/IN1 and DIR is PH/IN2
//================================
const int LEFT_PWM = 41;
const int LEFT_DIR = 40;
const int RIGHT_PWM = 1;
const int RIGHT_DIR = 2;

const int PWM_FREQUENCY = 20000;
const int PWM_RESOLUTION = 8;
const int PWM_MAX = 255;
const float MAX_MOTOR_COMMAND = 0.30f; // Low-duty initial test
const bool ENABLE_MOTORS = true;      // Set true ONLY after checking wiring
const bool REVERSE_LEFT = false;
const bool REVERSE_RIGHT = false;
bool motorsInitialized = false;

// Outputs 0% PWM; drivers remain awake because SLP is wired to 3.3V.
void motorOutputsOff() {
  if (!motorsInitialized) return;
  ledcWrite(LEFT_PWM, 0);
  ledcWrite(RIGHT_PWM, 0);
}

void initializeMotors() {
  pinMode(LEFT_DIR, OUTPUT);
  pinMode(RIGHT_DIR, OUTPUT);
  digitalWrite(LEFT_DIR, LOW);
  digitalWrite(RIGHT_DIR, LOW);

  bool leftOK = ledcAttach(LEFT_PWM, PWM_FREQUENCY, PWM_RESOLUTION);
  bool rightOK = ledcAttach(RIGHT_PWM, PWM_FREQUENCY, PWM_RESOLUTION);
  if (!leftOK || !rightOK) {
    Serial.println("[ERROR] Motor PWM initialization failed");
    while (true) delay(1000);
  }
  motorsInitialized = true;
  motorOutputsOff();
  Serial.println("[MOTOR] PWM/direction pins initialized");
  if (!ENABLE_MOTORS) Serial.println("[MOTOR] TEST MODE: hardware outputs remain at zero");
}

void applyMotorCommands(float left, float right) {
  if (!motorsInitialized || !ENABLE_MOTORS) {
    motorOutputsOff();
    return;
  }
  left = constrain(left, -1.0f, 1.0f);
  right = constrain(right, -1.0f, 1.0f);
  if (REVERSE_LEFT) left = -left;
  if (REVERSE_RIGHT) right = -right;

  // Prevent drive while changing direction.
  motorOutputsOff();
  digitalWrite(LEFT_DIR, left >= 0.0f ? HIGH : LOW);
  digitalWrite(RIGHT_DIR, right >= 0.0f ? HIGH : LOW);
  ledcWrite(LEFT_PWM, (int)roundf(fabsf(left) * PWM_MAX));
  ledcWrite(RIGHT_PWM, (int)roundf(fabsf(right) * PWM_MAX));
}

//=================================================
// HTML Webpage of a Joy-con
//=================================================
const char webpage[] = R"rawliteral(
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport"
      content="width=device-width, initial-scale=1">

<title>Senior Design Robot Controller</title>

<style>
  * {
    box-sizing: border-box;
  }

  body {
    margin: 0;
    padding: 24px 12px;
    background: #f2f5fa;
    font-family: Arial, sans-serif;
    color: #202938;
    text-align: center;
  }

  .panel {
    background: white;
    max-width: 430px;
    margin: auto;
    padding: 24px;
    border-radius: 18px;
    box-shadow: 0 4px 20px #00000012;
  }

  h2 {
    margin: 0 0 8px;
  }

  .subtitle {
    color: #64748b;
    margin-bottom: 25px;
  }

  /* Joystick base */
  #joystick {
    position: relative;
    width: 240px;
    height: 240px;
    margin: 25px auto;
    border: 3px solid #64748b;
    border-radius: 50%;
    background: #e2e8f0;

    touch-action: none;
    user-select: none;
    -webkit-user-select: none;
    cursor: grab;
    overflow: hidden;
  }

  #joystick.dragging {
    cursor: grabbing;
    border-color: #2563eb;
  }

  /* Center crosshair */
  .crosshair {
    position: absolute;
    background: #94a3b8;
    opacity: 0.45;
    pointer-events: none;
  }

  .horizontal {
    left: 0;
    top: 50%;
    width: 100%;
    height: 1px;
  }

  .vertical {
    left: 50%;
    top: 0;
    width: 1px;
    height: 100%;
  }

  /* Movable joystick knob */
  #stick {
    position: absolute;
    left: 50%;
    top: 50%;
    width: 66px;
    height: 66px;
    border-radius: 50%;

    background: #2563eb;
    border: 3px solid white;
    box-shadow: 0 4px 12px #0003;

    transform: translate3d(-50%, -50%, 0);
    will-change: transform;
    pointer-events: none;
  }

  #stick.returning {
    transition: transform 120ms ease-out;
  }

  .values {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin-top: 20px;
  }

  .value {
    background: #f1f5f9;
    border-radius: 10px;
    padding: 12px;
  }

  .value strong {
    display: block;
    font-size: 24px;
    margin-top: 6px;
  }

  #stop {
    width: 100%;
    margin-top: 22px;
    padding: 16px;
    background: #dc2626;
    border: none;
    border-radius: 10px;
    color: white;
    font-size: 20px;
    font-weight: bold;
    cursor: pointer;
    touch-action: manipulation;
  }

  #stop:active {
    background: #991b1b;
  }

  #status {
    margin-top: 18px;
    font-weight: bold;
    color: #64748b;
  }

  .note {
    color: #64748b;
    font-size: 13px;
  }
</style>
</head>

<body>

<div class="panel">

  <h2>Senior Design Leader Robot</h2>

  <p class="subtitle">
    Wireless Analog Joystick Controller
  </p>

  <p>Drag to control speed and steering</p>

  <div id="joystick">
    <div class="crosshair horizontal"></div>
    <div class="crosshair vertical"></div>
    <div id="stick"></div>
  </div>

  <div class="values">

    <div class="value">
      Throttle
      <strong id="throttleValue">0%</strong>
    </div>

    <div class="value">
      Steering
      <strong id="steeringValue">0%</strong>
    </div>

    <div class="value">
      Left Motor
      <strong id="leftValue">0%</strong>
    </div>

    <div class="value">
      Right Motor
      <strong id="rightValue">0%</strong>
    </div>

  </div>

  <button id="stop">STOP</button>

  <p id="status">Initializing...</p>

  <p class="note">
    Joystick automatically returns to center.
  </p>

</div>

<script>

// ====================================
// Configuration
// ====================================

const SEND_INTERVAL = 100;
const DEADZONE = 0.08;

// ====================================
// Elements and State
// ====================================

const area = document.getElementById("joystick");
const stick = document.getElementById("stick");
const statusText = document.getElementById("status");

let throttle = 0;
let steering = 0;

let stickX = 0;
let stickY = 0;

let dragging = false;
let activePointer = null;

let renderPending = false;
let busy = false;

let sequence = 0;

const controllerID =
  Math.random().toString(36).slice(2) +
  Date.now().toString(36);

const testMode = location.protocol === "file:";

// ====================================
// Smooth Visual Updates
// ====================================

function requestRender() {
  if (renderPending) return;

  renderPending = true;

  requestAnimationFrame(() => {
    renderPending = false;
    renderJoystick();
  });
}

function renderJoystick() {

  stick.style.transform =
    `translate3d(-50%, -50%, 0)
     translate3d(${stickX}px, ${stickY}px, 0)`;

  const leftRaw = throttle + steering;
  const rightRaw = throttle - steering;

  const scale = Math.max(
    1,
    Math.abs(leftRaw),
    Math.abs(rightRaw)
  );

  document.getElementById("throttleValue").textContent =
    Math.round(throttle * 100) + "%";

  document.getElementById("steeringValue").textContent =
    Math.round(steering * 100) + "%";

  document.getElementById("leftValue").textContent =
    Math.round(leftRaw / scale * 100) + "%";

  document.getElementById("rightValue").textContent =
    Math.round(rightRaw / scale * 100) + "%";
}

// ====================================
// Update Joystick From Pointer
// ====================================

function updateJoystick(event) {

  const rect = area.getBoundingClientRect();

  const cx = rect.left + rect.width / 2;
  const cy = rect.top + rect.height / 2;

  // Allow room for the knob at the edge
  const radius = rect.width / 2 - 38;

  let dx = event.clientX - cx;
  let dy = event.clientY - cy;

  const distance = Math.hypot(dx, dy);

  // Constrain movement to circle
  if (distance > radius) {
    dx = dx / distance * radius;
    dy = dy / distance * radius;
  }

  stickX = dx;
  stickY = dy;

  steering = dx / radius;
  throttle = -dy / radius;

  // Apply deadzone
  if (Math.abs(throttle) < DEADZONE) {
    throttle = 0;
  }

  if (Math.abs(steering) < DEADZONE) {
    steering = 0;
  }

  requestRender();
}

// ====================================
// Reset Joystick
// ====================================

function resetJoystick() {

  dragging = false;
  activePointer = null;

  throttle = 0;
  steering = 0;

  stickX = 0;
  stickY = 0;

  area.classList.remove("dragging");
  stick.classList.add("returning");

  requestRender();
}

// ====================================
// Pointer Events
// ====================================

area.addEventListener("pointerdown", event => {

  if (dragging) return;

  event.preventDefault();

  dragging = true;
  activePointer = event.pointerId;

  stick.classList.remove("returning");
  area.classList.add("dragging");

  area.setPointerCapture(event.pointerId);

  updateJoystick(event);
});

area.addEventListener("pointermove", event => {

  if (!dragging ||
      event.pointerId !== activePointer) {
    return;
  }

  updateJoystick(event);
});

function finishPointer(event) {

  if (event.pointerId !== activePointer) {
    return;
  }

  resetJoystick();
}

area.addEventListener("pointerup", finishPointer);
area.addEventListener("pointercancel", finishPointer);

area.addEventListener("lostpointercapture", event => {
  if (event.pointerId === activePointer) {
    resetJoystick();
  }
});

// ====================================
// STOP Button and Page Safety
// ====================================

document.getElementById("stop").addEventListener(
  "pointerdown", () => {
    resetJoystick();
  }
);

document.getElementById("stop").addEventListener(
  "click", resetJoystick
);

window.addEventListener("blur", resetJoystick);

document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    resetJoystick();
  }
});

// ====================================
// Wi-Fi Communication
// ====================================

async function sendCommand() {

  // Local HTML testing
  if (testMode) {
    statusText.textContent = "HTML Test Mode";
    statusText.style.color = "#2563eb";
    return;
  }

  // Only one HTTP request in flight
  if (busy || document.hidden) return;

  busy = true;

  const seq = ++sequence;

  const url =
    `/drive?t=${throttle.toFixed(3)}` +
    `&s=${steering.toFixed(3)}` +
    `&seq=${seq}` +
    `&id=${controllerID}`;

  try {

    const response = await fetch(url, {
      cache: "no-store",
      signal: AbortSignal.timeout(400)
    });

    if (!response.ok) {
      throw new Error("HTTP " + response.status);
    }

    const ack = await response.text();

    statusText.textContent =
      "ESP32 Connected | ACK: " + ack;

    statusText.style.color = "#15803d";

  } catch (error) {

    resetJoystick();

    statusText.textContent =
      "Connection error - STOP";

    statusText.style.color = "#dc2626";

  } finally {
    busy = false;
  }
}

// Network updates are separate from rendering
setInterval(sendCommand, SEND_INTERVAL);

// Initialize
requestRender();
sendCommand();

</script>
</body>
</html>
)rawliteral";

// =====================================
// Safety / Stop Function
// =====================================

void stopRobot(const char* reason) {

  throttle = 0.0f;
  steering = 0.0f;

  leftMotor = 0.0f;
  rightMotor = 0.0f;

  motorOutputsOff(); // Physically command zero PWM on both motor drivers.

  Serial.println();
  Serial.println("========== ROBOT STOP ==========");

  Serial.print("[SAFETY] Reason: ");
  Serial.println(reason);

  Serial.println("[MOTOR] Left motor: 0.00");
  Serial.println("[MOTOR] Right motor: 0.00");

  Serial.println("================================");
}

// ===========================================================
// Parse Joystick Values - check if joystick values are valid
// ============================================================
bool parseJoystickValue(String input, float &value) {
  if (input.length() == 0) {
    return false;
  }

  char* endPtr;

  value = strtof(input.c_str(), &endPtr);

  return endPtr != input.c_str() && *endPtr == '\0' && isfinite(value) && value >= -1.0f && value <= 1.0f;
}

// ===================================== 
// Process Differential Drive
// =====================================
void processDrive(float t, float s) {
  throttle = t;
  steering = s;

  float left = throttle - steering;
  float right = throttle + steering;

  // Normalize to [-1, 1]
  float scale = max(1.0f, max(fabsf(left), fabsf(right)));

  leftMotor = (left / scale) * MAX_MOTOR_COMMAND;
  rightMotor = (right / scale) * MAX_MOTOR_COMMAND;

  applyMotorCommands(leftMotor, rightMotor);
} 

//=============================================================================
// Receive HTTP Joystick commands from Webserver, parse them, and process them
//=============================================================================
void handleDrive() {
  IPAddress clientIP = server.client().remoteIP();

  // Check required parameters
  if (!server.hasArg("t") || !server.hasArg("s") || !server.hasArg("seq") || !server.hasArg("id")) {
    server.send(400, "text/plain", "Missing parameters");
    return;
  }

  float receivedThrottle;
  float receivedSteering;

  // Validate analog values
  if (!parseJoystickValue(server.arg("t"), receivedThrottle) || !parseJoystickValue(server.arg("s"), receivedSteering)) {
    Serial.println("[ERROR] Invalid joystick values");

    server.send(400, "text/plain", "Invalid joystick");
    return;
  }

  String controllerID = server.arg("id");
  String seqText = server.arg("seq");

  // Validate session identifier
  if (controllerID.length() == 0 || controllerID.length() > 64) {
    server.send(400, "text/plain", "Invalid controller ID");
    return;
  }

  // Validate sequence number
  if (seqText.length() == 0 || seqText.length() > 10) {
    server.send(400, "text/plain", "Invalid sequence");
    return;
  }

  for (unsigned int i = 0; i < seqText.length(); i++) {

    if (seqText[i] < '0' || seqText[i] > '9') {

      server.send(400, "text/plain", "Invalid sequence");
      return;
    }
  }

  unsigned long seq = strtoul(seqText.c_str(), nullptr, 10);

  // Release controller ownership on timeout
  if (activeController.length() > 0 && millis() - lastCommandTime > COMMAND_TIMEOUT) {
    stopRobot("Controller timeout");
    activeController = "";
    lastSequence = 0;
  }

  // Assign controller ownership
  if (activeController.length() == 0) {
    activeController = controllerID;
    lastSequence = 0;

    Serial.println();
    Serial.println("[WiFi] New controller connected");

    Serial.print("[WiFi] Client IP: ");
    Serial.println(clientIP);
  }

  // Reject other active controllers
  if (controllerID != activeController) {
    server.send(409, "text/plain", "Controller busy");
    return;
  }

  // Reject older/out-of-order commands
  if (seq <= lastSequence) {
    server.send(409, "text/plain", "Stale command");
    return;
  }

  lastSequence = seq;
  lastCommandTime = millis();

  // Process received joystick input
  processDrive(receivedThrottle, receivedSteering);

  // Periodically log values
  if (millis() - lastLogTime >= LOG_INTERVAL) {
    Serial.println();
    Serial.println("========== WiFi JOYSTICK ==========");

    Serial.print("[WiFi] Received from: ");
    Serial.println(clientIP);

    Serial.printf("[CONTROLLER] Throttle: %.2f\n", throttle);

    Serial.printf("[CONTROLLER] Steering: %.2f\n", steering);

    Serial.printf("[MOTOR] Left: %.2f | Right: %.2f\n", leftMotor, rightMotor);

    Serial.println("==================================");

    lastLogTime = millis();
  }

  // Return acknowledgment
  server.send(200, "text/plain", String(seq));
}


void setup() {
  // put your setup code here, to run once:
  Serial.begin(115200);
  delay(1000);

  Serial.println();
  Serial.println("====================================");
  Serial.println(" SENIOR DESIGN LEADER ROBOT");
  Serial.println(" Virtual Joystick Wi-Fi Controller");
  Serial.println("====================================");

  Serial.println("[SYSTEM] Initializing ESP32-S3...");

  // Initialize safe motor commands
  throttle = 0;
  steering = 0;
  leftMotor = 0;
  rightMotor = 0;
  initializeMotors();

  // Configure Wi-Fi Access Point
  WiFi.mode(WIFI_AP);

  if (!WiFi.softAP(ssid, password)) {

    Serial.println("[ERROR] Wi-Fi initialization failed!");

    while (true) {
      delay(1000);
    }
  }

  Serial.println("[WiFi] Access Point started");

  Serial.print("[WiFi] SSID: ");
  Serial.println(ssid);

  Serial.print("[WiFi] IP Address: ");
  Serial.println(WiFi.softAPIP());

  // Webpage endpoint
  server.on("/", HTTP_GET, []() {
    server.send(200, "text/html", webpage);

  });

  // Joystick control endpoint
  server.on("/drive", HTTP_GET, handleDrive);

  // Unknown endpoints
  server.onNotFound([]() {

    server.send(404, "text/plain", "Not found");

  });

  // Start web server
  server.begin();

  lastCommandTime = millis();

  Serial.println("[SERVER] Web server started");
  Serial.println("[SERVER] Ready for joystick commands");

  Serial.println("[SYSTEM] Initialization complete");
  Serial.println("====================================");

}

void loop() {
  // put your main code here, to run repeatedly:
  server.handleClient();

  // Detect controller communication loss
  if (activeController.length() > 0 && millis() - lastCommandTime > COMMAND_TIMEOUT) {

    stopRobot("Wi-Fi communication timeout");

    activeController = "";
    lastSequence = 0;

    Serial.println("[WiFi] Controller disconnected");
  }
}
