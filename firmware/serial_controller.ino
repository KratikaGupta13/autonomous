#include <ArduinoJson.h>

// ==============================================================================
// 1. MOTOR DEFINITIONS (CYTRON DRIVERS)
// ==============================================================================
struct WheelMotor {
  uint8_t pwmPin;
  uint8_t dirPin;
  int8_t directionSign; // Change to -1 if a specific wheel spins backward!
};

// Map these pins to your Arduino Mega -> Cytron driver wiring
WheelMotor motorFL = {5, 4, 1};    // Front-Left
WheelMotor motorRL = {6, 7, 1};    // Rear-Left
WheelMotor motorFR = {8, 9, 1};    // Front-Right
WheelMotor motorRR = {10, 11, 1};  // Rear-Right

// ==============================================================================
// 2. SAFETY TIMEOUT (WATCHDOG)
// ==============================================================================
unsigned long lastPacketMs = 0;
const unsigned long SERIAL_TIMEOUT_MS = 500; // Stop bot if Pi disconnects for 0.5s

// ==============================================================================
// 3. MOTOR CONTROL LOGIC
// ==============================================================================
void applyMotorCommand(const WheelMotor &motor, int rawCmd) {
  // Constrain to standard Arduino 8-bit PWM limits (-255 to 255)
  int signedCmd = constrain(rawCmd * motor.directionSign, -255, 255);

  if (signedCmd == 0) {
    analogWrite(motor.pwmPin, 0); // Stop
    return;
  }

  // Set direction (HIGH = Forward, LOW = Reverse)
  digitalWrite(motor.dirPin, (signedCmd > 0) ? HIGH : LOW);
  // Apply speed
  analogWrite(motor.pwmPin, abs(signedCmd));
}

void stopAllWheels() {
  analogWrite(motorFL.pwmPin, 0);
  analogWrite(motorRL.pwmPin, 0);
  analogWrite(motorFR.pwmPin, 0);
  analogWrite(motorRR.pwmPin, 0);
}

// ==============================================================================
// 4. MAIN SETUP
// ==============================================================================
void setup() {
  // 115200 matches your ROS 2 serial_bridge.py
  Serial.begin(115200);
  Serial.setTimeout(50);

  // Initialize all motor pins as outputs
  WheelMotor motors[4] = {motorFL, motorRL, motorFR, motorRR};
  for (int i = 0; i < 4; i++) {
    pinMode(motors[i].pwmPin, OUTPUT);
    pinMode(motors[i].dirPin, OUTPUT);
  }

  stopAllWheels();
}

// ==============================================================================
// 5. MAIN LOOP (JSON LISTENER)
// ==============================================================================
void loop() {
  // Check if ROS 2 is talking to us
  if (Serial.available() > 0) {
    String incoming = Serial.readStringUntil('\n');
    incoming.trim();

    if (incoming.length() > 0) {
      // Decode the JSON string sent by Python: {"fl": 100, "fr": 100, ...}
      StaticJsonDocument<200> doc;
      DeserializationError error = deserializeJson(doc, incoming);

      if (!error) {
        int fl = doc["fl"] | 0;
        int fr = doc["fr"] | 0;
        int rl = doc["rl"] | 0;
        int rr = doc["rr"] | 0;

        // Drive the motors
        applyMotorCommand(motorFL, fl);
        applyMotorCommand(motorRL, rl);
        applyMotorCommand(motorFR, fr);
        applyMotorCommand(motorRR, rr);

        // Reset the safety timer because we got a valid command!
        lastPacketMs = millis();
      }
    }
  }

  // If the Raspberry Pi crashes, the Wi-Fi drops, or the USB cable unplugs,
  // this will catch it and stop the robot from driving into a wall.
  if (millis() - lastPacketMs > SERIAL_TIMEOUT_MS) {
    stopAllWheels();
  }
}