// Smart Parking Gate Simulation (Tinkercad / Wokwi)
// ------------------------------------------------
// This sketch simulates the hardware side of the Smart Parking system.
// It uses a Servo to represent the gate, an Ultrasonic Sensor to detect
// vehicle presence, and receives serial commands from the Python backend
// to open/close the gate.

#include <Servo.h>

// Pin Definitions
const int SERVO_PIN = 9;
const int TRIG_PIN = 6;
const int ECHO_PIN = 7;
const int GREEN_LED = 4;
const int RED_LED = 5;

// Variables
Servo gateServo;
int gateAngle_Closed = 0;
int gateAngle_Open = 90;
long duration;
int distance;
bool isGateOpen = false;
unsigned long gateOpenTime = 0;
const int GATE_TIMEOUT = 5000; // Close gate after 5 seconds automatically

void setup() {
  Serial.begin(9600);
  
  // Pin modes
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  pinMode(GREEN_LED, OUTPUT);
  pinMode(RED_LED, OUTPUT);
  
  // Attach servo and set to closed position
  gateServo.attach(SERVO_PIN);
  closeGate();
  
  Serial.println("System Ready. Send 'OPEN' to authorize entry.");
}

void loop() {
  // 1. Monitor Serial for Cloud/Backend commands
  if (Serial.available() > 0) {
    String command = Serial.readStringUntil('\n');
    command.trim();
    
    if (command == "OPEN") {
      Serial.println("Command Received: Opening Gate...");
      openGate();
    } else if (command == "CLOSE") {
      closeGate();
    }
  }
  
  // 2. Ultrasonic Sensor (Vehicle detection simulation)
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  
  duration = pulseIn(ECHO_PIN, HIGH);
  distance = duration * 0.034 / 2; // Convert to cm
  
  // 3. Auto-close mechanism
  if (isGateOpen && (millis() - gateOpenTime > GATE_TIMEOUT)) {
    // Check if vehicle is still under the gate
    if (distance > 20) { 
      // Safe to close (no vehicle detected directly under)
      Serial.println("Timeout: Closing Gate...");
      closeGate();
    } else {
      // Vehicle is blocking the gate, extend timeout
      gateOpenTime = millis(); 
    }
  }
  
  delay(100); // small delay for stability
}

// Function to open the gate and turn on Green LED
void openGate() {
  gateServo.write(gateAngle_Open);
  digitalWrite(GREEN_LED, HIGH);
  digitalWrite(RED_LED, LOW);
  isGateOpen = true;
  gateOpenTime = millis();
}

// Function to close the gate and turn on Red LED
void closeGate() {
  gateServo.write(gateAngle_Closed);
  digitalWrite(GREEN_LED, LOW);
  digitalWrite(RED_LED, HIGH);
  isGateOpen = false;
}
