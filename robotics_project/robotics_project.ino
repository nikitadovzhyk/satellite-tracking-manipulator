#include <Arduino.h>
#include <DRV8834.h>

// -------------------------------------------------
// PIN DEFINITIONS (CNC SHIELD – ESP32)
// -------------------------------------------------

#define X_STEP 26
#define X_DIR  16
#define Y_STEP 25
#define Y_DIR  27
#define ENABLE_PIN 12

#define X_LIMIT     13     // AZ zero
#define Y_LIMIT_MIN 23     // EL min
#define Y_LIMIT_MAX 5      // EL max

// -------------------------------------------------
// MOTOR CONFIG
// -------------------------------------------------

#define MOTOR_STEPS 200
#define MICROSTEPS  16

#define STEP_CHUNK  1      // microsteps per iteration
#define MOVE_RPM    2      // slow & strong
#define HOME_RPM    2

#define STEP_DELAY_MS 3    // IMPORTANT – like in calibration

// -------------------------------------------------
// DRIVERS
// -------------------------------------------------

DRV8834 stepX(MOTOR_STEPS, X_DIR, X_STEP);
DRV8834 stepY(MOTOR_STEPS, Y_DIR, Y_STEP);

// -------------------------------------------------
// HELPERS
// -------------------------------------------------

inline bool azLimitHit()     { return digitalRead(X_LIMIT)     == LOW; }
inline bool elMinHit()      { return digitalRead(Y_LIMIT_MIN) == LOW; }
inline bool elMaxHit()      { return digitalRead(Y_LIMIT_MAX) == LOW; }

// -------------------------------------------------
// HOMING
// -------------------------------------------------

void homeAll() {
  Serial.println("HOMING");

  stepX.begin(HOME_RPM);
  stepX.setMicrostep(MICROSTEPS);

  while (!azLimitHit()) {
    stepX.move(-STEP_CHUNK);
    delay(STEP_DELAY_MS);
  }

  stepY.begin(HOME_RPM);
  stepY.setMicrostep(MICROSTEPS);

  while (!elMinHit()) {
    stepY.move(-STEP_CHUNK);
    delay(STEP_DELAY_MS);
  }

  Serial.println("HOME_DONE");
}

// -------------------------------------------------
// MOVE EXECUTION (BLOCKING, SAFE)
// -------------------------------------------------

void moveAzimuth(long steps) {
  int dir = (steps > 0) ? 1 : -1;
  steps = abs(steps);

  for (long i = 0; i < steps; i++) {
    if (dir < 0 && azLimitHit()) {
      Serial.println("AZ LIMIT HIT");
      break;
    }
    stepX.move(dir * STEP_CHUNK);
    delay(STEP_DELAY_MS);
  }
}

void moveElevation(long steps) {
  int dir = (steps > 0) ? 1 : -1;
  steps = abs(steps);

  for (long i = 0; i < steps; i++) {
    if (dir < 0 && elMinHit()) {
      Serial.println("EL MIN LIMIT HIT");
      break;
    }
    if (dir > 0 && elMaxHit()) {
      Serial.println("EL MAX LIMIT HIT");
      break;
    }
    stepY.move(dir * STEP_CHUNK);
    delay(STEP_DELAY_MS);
  }
}

// -------------------------------------------------
// SETUP
// -------------------------------------------------

void setup() {
  Serial.begin(115200);

  pinMode(X_LIMIT, INPUT_PULLUP);
  pinMode(Y_LIMIT_MIN, INPUT_PULLUP);
  pinMode(Y_LIMIT_MAX, INPUT_PULLUP);

  stepX.begin(MOVE_RPM);
  stepY.begin(MOVE_RPM);

  stepX.setMicrostep(MICROSTEPS);
  stepY.setMicrostep(MICROSTEPS);

  delay(500);
  homeAll();
}

// -------------------------------------------------
// LOOP (WAIT FOR COMMANDS)
// -------------------------------------------------

void loop() {
  if (!Serial.available()) return;

  String cmd = Serial.readStringUntil('\n');
  cmd.trim();

  if (cmd == "HOME") {
    homeAll();
    return;
  }

  long az, el;
  if (sscanf(cmd.c_str(), "MOVE AZ:%ld,EL:%ld", &az, &el) == 2) {
    moveAzimuth(az);
    moveElevation(el);
    Serial.println("MOVE_DONE");
  }
}
