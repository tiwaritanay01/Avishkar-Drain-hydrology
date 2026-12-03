#include <Arduino.h>
#include <ArduinoJson.h>
#include <ESP32Servo.h>

// GPIO Pin Assignments (zero conflicts)
const int PIN_TRIG = 5;
const int PIN_ECHO = 18;         // 5V -> 3.3V via 1k/2k voltage divider
const int PIN_POT_RAIN = 34;     // ADC1 input
const int PIN_SERVO = 13;        // Diversion gate 0..90 deg
const int PIN_PUMP_LED = 14;     // Pump indicator
const int PIN_LED_GREEN = 25;    // Normal
const int PIN_LED_YELLOW = 26;   // Warning
const int PIN_LED_RED = 27;      // Critical
const int PIN_BUZZER = 19;       // Critical alert
const int PIN_BTN_SENSOR = 32;   // Fault injection: sensor frozen/disconnected
const int PIN_BTN_ACT = 33;      // Fault injection: actuator stuck / pump unavailable

const char* DEVICE_ID = "sion-node-01";
const float MOUNT_HEIGHT_CM = 250.0; // Sensor mounted 250 cm above channel invert

Servo gateServo;
unsigned long seqNum = 0;
unsigned long lastTelemetryMs = 0;
const unsigned long TELEMETRY_INTERVAL_MS = 1000;

int actualGatePos = 0;
bool pumpOn = false;
String warningLevel = "normal";
String lastCommandId = "";

// Deterministic fault flags (toggled by buttons or serial fault_config)
bool faultSensorDisconnected = false;
bool faultSensorFrozen = false;
float frozenWaterLevelCm = 0.0;
bool faultServoStuck = false;
bool faultPumpUnavailable = false;
bool faultDropAck = false;

float readWaterLevelCm() {
  if (faultSensorDisconnected) {
    return -1.0;
  }
  if (faultSensorFrozen) {
    return frozenWaterLevelCm;
  }
  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
  long dur = pulseIn(PIN_ECHO, HIGH, 25000);
  if (dur <= 0) {
    return -1.0;
  }
  float distCm = (dur * 0.0343f) / 2.0f;
  float levelCm = MOUNT_HEIGHT_CM - distCm;
  if (levelCm < 0.0f) levelCm = 0.0f;
  if (levelCm > MOUNT_HEIGHT_CM) levelCm = MOUNT_HEIGHT_CM;
  frozenWaterLevelCm = levelCm;
  return levelCm;
}

float readRainfallMmHr() {
  int raw = analogRead(PIN_POT_RAIN);
  return (raw / 4095.0f) * 150.0f; // 0..150 mm/h deterministic scaling
}

void updateIndicators() {
  digitalWrite(PIN_PUMP_LED, pumpOn ? HIGH : LOW);
  digitalWrite(PIN_LED_GREEN, warningLevel == "normal" ? HIGH : LOW);
  digitalWrite(PIN_LED_YELLOW, warningLevel == "warning" ? HIGH : LOW);
  digitalWrite(PIN_LED_RED, warningLevel == "critical" ? HIGH : LOW);
  if (warningLevel == "critical") {
    tone(PIN_BUZZER, 1200, 150);
  } else {
    noTone(PIN_BUZZER);
  }
}

void sendAck(const String& cmdId, bool applied, const char* errMsg = nullptr) {
  if (faultDropAck) return;
  StaticJsonDocument<256> doc;
  doc["type"] = "command_ack";
  doc["command_id"] = cmdId;
  doc["applied"] = applied;
  doc["actual_gate_position"] = actualGatePos;
  doc["pump_status"] = pumpOn ? "on" : "off";
  if (errMsg != nullptr) {
    doc["error"] = errMsg;
  }
  serializeJson(doc, Serial);
  Serial.println();
}

void handleSerialLine(const String& line) {
  StaticJsonDocument<512> doc;
  DeserializationError err = deserializeJson(doc, line);
  if (err) return;

  const char* msgType = doc["type"] | "";
  if (strcmp(msgType, "fault_config") == 0) {
    faultSensorDisconnected = doc["sensor_disconnected"] | faultSensorDisconnected;
    faultSensorFrozen = doc["sensor_frozen"] | faultSensorFrozen;
    faultServoStuck = doc["servo_stuck"] | faultServoStuck;
    faultPumpUnavailable = doc["pump_unavailable"] | faultPumpUnavailable;
    faultDropAck = doc["drop_ack"] | faultDropAck;
    return;
  }

  if (strcmp(msgType, "actuator_command") != 0) return;

  String cmdId = doc["command_id"] | "";
  if (cmdId.length() == 0) {
    sendAck("", false, "missing_command_id");
    return;
  }
  if (cmdId == lastCommandId) {
    sendAck(cmdId, false, "duplicate_command");
    return;
  }

  int reqGate = doc["gate_position"] | -1;
  String reqPump = doc["pump_status"] | "";
  String reqWarn = doc["warning_level"] | "normal";

  // Bounds & validity checks on ESP32
  if (reqGate < 0 || reqGate > 90) {
    sendAck(cmdId, false, "gate_out_of_bounds");
    return;
  }
  if (reqPump != "on" && reqPump != "off") {
    sendAck(cmdId, false, "invalid_pump_status");
    return;
  }
  if (reqWarn != "normal" && reqWarn != "warning" && reqWarn != "critical") {
    sendAck(cmdId, false, "invalid_warning_level");
    return;
  }

  lastCommandId = cmdId;
  if (!faultServoStuck) {
    actualGatePos = reqGate;
    gateServo.write(actualGatePos);
  }
  if (!faultPumpUnavailable) {
    pumpOn = (reqPump == "on");
  } else {
    pumpOn = false;
  }
  warningLevel = reqWarn;
  updateIndicators();

  bool fullyApplied = !faultServoStuck && !(faultPumpUnavailable && reqPump == "on");
  sendAck(cmdId, fullyApplied, fullyApplied ? nullptr : "actuator_fault_active");
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
  pinMode(PIN_PUMP_LED, OUTPUT);
  pinMode(PIN_LED_GREEN, OUTPUT);
  pinMode(PIN_LED_YELLOW, OUTPUT);
  pinMode(PIN_LED_RED, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_BTN_SENSOR, INPUT_PULLUP);
  pinMode(PIN_BTN_ACT, INPUT_PULLUP);

  gateServo.attach(PIN_SERVO);
  gateServo.write(0);
  updateIndicators();
}

void loop() {
  // Pushbutton fault toggles (active LOW)
  faultSensorDisconnected = (digitalRead(PIN_BTN_SENSOR) == LOW) || faultSensorDisconnected;
  faultServoStuck = (digitalRead(PIN_BTN_ACT) == LOW) || faultServoStuck;

  while (Serial.available()) {
    String line = Serial.readStringUntil('\n');
    line.trim();
    if (line.length() > 0) {
      handleSerialLine(line);
    }
  }

  unsigned long now = millis();
  if (now - lastTelemetryMs >= TELEMETRY_INTERVAL_MS) {
    lastTelemetryMs = now;
    seqNum++;
    float wl = readWaterLevelCm();
    float rf = readRainfallMmHr();
    const char* sStatus = (wl < 0.0f) ? "disconnected" : (faultSensorFrozen ? "frozen" : "healthy");

    StaticJsonDocument<320> doc;
    doc["type"] = "telemetry";
    doc["device_id"] = DEVICE_ID;
    doc["sequence"] = seqNum;
    doc["timestamp_ms"] = now;
    doc["water_level_cm"] = round(wl * 10.0f) / 10.0f;
    doc["rainfall_mm_h"] = round(rf * 10.0f) / 10.0f;
    doc["sensor_status"] = sStatus;
    doc["gate_position"] = actualGatePos;
    doc["pump_status"] = pumpOn ? "on" : "off";
    serializeJson(doc, Serial);
    Serial.println();
  }
}
