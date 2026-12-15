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
// Robot Commands
//================================
// The robot starts as stopped
char currentCommand = 'X';

// Safety timeout (milliseconds)
const unsigned long COMMAND_TIMEOUT = 500;
unsigned long lastCommandTime = 0;

//=================================================
// Webpage showing a basic controller with buttons
//=================================================
const char webpage[] = R"rawliteral(
<!DOCTYPE html>
<html>
<head>
  <title>Senior Design Robot Controller</title>

  <meta name="viewport"
        content="width=device-width, initial-scale=1">

  <style>
    body {
      font-family: Arial, sans-serif;
      text-align: center;
      margin-top: 40px;
      background-color: #f4f4f4;
    }

    h2 {
      color: #333;
    }

    button {
      width: 75px;
      height: 60px;
      font-size: 24px;
      margin: 5px;
      cursor: pointer;
      border-radius: 8px;
      border: 1px solid #999;
      background-color: white;
    }

    button:active {
      background-color: #ddd;
    }

    #x {
      background-color: #e74c3c;
      color: white;
    }

    #status {
      margin-top: 25px;
      color: #333;
    }
  </style>
</head>

<body>

  <h2>Senior Design Leader Robot</h2>

  <p>Use WASD to move and X to stop.</p>

  <button id="w">W</button><br>

  <button id="a">A</button>
  <button id="x">X</button>
  <button id="d">D</button><br>

  <button id="s">S</button>

  <h3 id="status">Command: X</h3>
  <p id="connection">Waiting for communication...</p>

<script>

let currentKey = "X";
let activeKeys = new Set();

// ==========================================
// Send command to ESP32
// ==========================================

function sendCommand(key) {

  fetch("/command?key=" + key, {
    cache: "no-store"
  })
  .then(response => {

    if (!response.ok) {
      throw new Error("HTTP error");
    }

    return response.text();

  })
  .then(data => {

    document.getElementById("connection").innerText =
      "ESP32 acknowledged: " + data;

  })
  .catch(error => {

    document.getElementById("connection").innerText =
      "Communication error!";

  });
}

// ==========================================
// Update current command
// ==========================================

function updateCommand(key) {

  if (key === currentKey) return;

  currentKey = key;

  document.getElementById("status").innerText =
    "Command: " + key;

  sendCommand(key);
}

// ==========================================
// Keyboard pressed
// ==========================================

document.addEventListener("keydown", function(event) {

  let key = event.key.toUpperCase();

  if (!["W", "A", "S", "D", "X"].includes(key)) {
    return;
  }

  event.preventDefault();

  if (key === "X") {

    activeKeys.clear();
    updateCommand("X");
    return;
  }

  activeKeys.delete(key);
  activeKeys.add(key);

  updateCommand(key);
});

// ==========================================
// Keyboard released
// ==========================================

document.addEventListener("keyup", function(event) {

  let key = event.key.toUpperCase();

  if (!["W", "A", "S", "D"].includes(key)) {
    return;
  }

  activeKeys.delete(key);

  let remaining = Array.from(activeKeys);

  let nextKey = remaining.length > 0
    ? remaining[remaining.length - 1]
    : "X";

  updateCommand(nextKey);
});

// ==========================================
// Stop when browser loses focus
// ==========================================

window.addEventListener("blur", function() {

  activeKeys.clear();
  updateCommand("X");

});

// ==========================================
// Repeat active command every 100 ms
// ==========================================

setInterval(function() {

  if (currentKey !== "X") {
    sendCommand(currentKey);
  }

}, 100);

// ==========================================
// On-screen button support
// ==========================================

["w", "a", "s", "d", "x"].forEach(id => {

  let button = document.getElementById(id);

  button.addEventListener("pointerdown", function(event) {

    event.preventDefault();

    if (id === "x") {

      activeKeys.clear();
      updateCommand("X");

    } else {

      updateCommand(id.toUpperCase());

    }
  });

  button.addEventListener("pointerup", function() {
    updateCommand("X");
  });

  button.addEventListener("pointercancel", function() {
    updateCommand("X");
  });

});

</script>

</body>
</html>
)rawliteral";

// =====================================
// Process Commands
// =====================================
void processCommand(char command) {
  Serial.println("[Control] Processing command...");
  
  // This function is where we define what the command does
  switch (command) {
    case 'W':
      Serial.println("[Robot] Requested action: Move Forward");
      break;
    
    case 'A':
      Serial.println("[Robot] Requested action: Turn Left");
      break;
    
    case 'S':
      Serial.println("[Robot] Requested action: Move Backward");
      break;
    
    case 'D':
      Serial.println("[Robot] Requested action: Turn Right");
      break;
    
    case 'X':
      Serial.println("[Robot] Requested action: Stop");
      break;

    default:
      Serial.println("[Input Error] Unkown command!");
      break;
  }
}

//===============================================
// Receive command from Webserver and process it
//===============================================
void handleCommand() {
  // Base Case: No command is issued
  if (!server.hasArg("key")) {
    Serial.println("[Wi-Fi Error] No command provided!");
    server.send(400, "text/plain", "Missing command");
    return;
  }

  // Get the input from the Webserver
  String input = server.arg("key");

  // Input validation: Is is 1 character and one of W, A, S, D, or X?
  if (input.length() != 1 || String("WASDX").indexOf(input.charAt(0)) < 0) {
    // If not then tell user that it was an invalid command
    Serial.println("[Wi-Fi Error] Invalid command!");
    server.send(400, "text/plain", "Invalid command");
    return;
  }

  // Extract the command from the input
  char receivedCommand = input.charAt(0);

  // Update watchdog
  lastCommandTime = millis();

  // To reduce the number of function calls, we will only process a command if it changed
  if (receivedCommand != currentCommand) {
    // Update the currentCommand for the next time
    currentCommand = receivedCommand;

    // Print the recieved command to the Serial output
    Serial.print("[ESP32] Command Received from WebServer: ");
    Serial.println(currentCommand);

    // Execute the command
    processCommand(currentCommand);
  }

  // Send acknowledgement from ESP32 to WebServer
  server.send(200, "text/plain", String(receivedCommand));
}


void setup() {
  // put your setup code here, to run once:
  Serial.begin(115200);
  delay(1000);

  Serial.println();
  Serial.println("Starting Leader Robot...");

  // Start Wi-Fi access
  WiFi.mode(WIFI_AP);

  bool success = WiFi.softAP(ssid, password);

  if (!success) {
    Serial.println("Wi-Fi failed to start!");
    return;
  }

  Serial.println("Wi-Fi Started!");

  Serial.print("SSID: ");
  Serial.println(ssid);

  Serial.print("IP Address: ");
  Serial.println(WiFi.softAPIP());

  // Webpage
  server.on("/", HTTP_GET, []() {
    server.send(200, "text/html", webpage);
  });

  // Command endpoint
  server.on("/command", HTTP_GET, handleCommand);

  // Start Server
  server.begin();

  lastCommandTime = millis();

  Serial.println("Web Server Started!");
  Serial.println("Waiting for commands...");

}

void loop() {
  // put your main code here, to run repeatedly:
  server.handleClient();

  // Stop if communication is lost
  if (currentCommand != 'X' && millis() - lastCommandTime > COMMAND_TIMEOUT) {
    currentCommand = 'X';
    
    Serial.println("Communication timeout!");
    processCommand('X');
  }

}
