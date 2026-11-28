// room_servo.cpp - louvre and gauge SG90 servos on LEDC (50 Hz, 14-bit), slew limited.
#include "room_internal.h"

namespace room {
namespace detail {
namespace {

struct Axis {
  uint8_t pin;
  float posDeg;     // last commanded angle
  float targetDeg;
  float slewDegS;
  uint32_t lastDuty;
};

Axis louvre{PIN_SERVO_LOUVRE, LOUVRE_CLOSED_DEG, LOUVRE_CLOSED_DEG, LOUVRE_SLEW_DEG_S, 0};
Axis gauge{PIN_SERVO_GAUGE, GAUGE_ZERO_DEG, GAUGE_ZERO_DEG, GAUGE_SLEW_DEG_S, 0};
float gaugeLevelTarget = 0.0f;
float gaugeLevelFiltered = 0.0f;
uint32_t lastUpdateMs = 0;
bool attached = false;

float clampf(float v, float lo, float hi) {
  if (!(v >= lo)) return lo;  // also catches NaN
  return v > hi ? hi : v;
}

// Angle -> LEDC duty. The pulse is clamped to SERVO_MIN_US..SERVO_MAX_US no matter what.
uint32_t dutyForDeg(float deg) {
  const float span = static_cast<float>(SERVO_MAX_US - SERVO_MIN_US);
  float us = SERVO_MIN_US + clampf(deg, 0.0f, SERVO_RANGE_DEG) / SERVO_RANGE_DEG * span;
  us = clampf(us, SERVO_MIN_US, SERVO_MAX_US);
  const float counts = static_cast<float>(1u << SERVO_RES_BITS);
  return static_cast<uint32_t>(us * counts / SERVO_PERIOD_US + 0.5f);
}

void writeAxis(Axis &a) {
  const uint32_t duty = dutyForDeg(a.posDeg);
  if (duty == a.lastDuty) return;
  ledcWrite(a.pin, duty);
  a.lastDuty = duty;
}

void slewAxis(Axis &a, float dtS) {
  const float maxStep = a.slewDegS * dtS;
  const float err = a.targetDeg - a.posDeg;
  if (err > maxStep) {
    a.posDeg += maxStep;
  } else if (err < -maxStep) {
    a.posDeg -= maxStep;
  } else {
    a.posDeg = a.targetDeg;
  }
}

float gaugeDegForLevel(float level) {
  const float l = GAUGE_REVERSE ? 1.0f - level : level;
  return GAUGE_ZERO_DEG + clampf(l, 0.0f, 1.0f) * GAUGE_SPAN_DEG;
}

}  // namespace

void servoBegin() {
  const bool okL = ledcAttach(PIN_SERVO_LOUVRE, SERVO_FREQ_HZ, SERVO_RES_BITS);
  const bool okG = ledcAttach(PIN_SERVO_GAUGE, SERVO_FREQ_HZ, SERVO_RES_BITS);
  attached = okL && okG;
  if (!attached) addFault(FAULT_SERVO_ATTACH);
  gauge.posDeg = gauge.targetDeg = gaugeDegForLevel(0.0f);  // honours GAUGE_REVERSE
  writeAxis(louvre);
  writeAxis(gauge);
  lastUpdateMs = millis();
}

void servoSetTargets(bool louvreOpen, float gaugeLevel) {
  louvre.targetDeg = louvreOpen ? LOUVRE_OPEN_DEG : LOUVRE_CLOSED_DEG;
  gaugeLevelTarget = clampf(gaugeLevel, 0.0f, 1.0f);
}

void servoUpdate(uint32_t nowMs) {
  const uint32_t elapsed = nowMs - lastUpdateMs;
  if (elapsed < SERVO_UPDATE_MS) return;
  lastUpdateMs = nowMs;
  // Cap dt so a stalled loop does not produce one big jump.
  const float dtS = (elapsed > 100 ? 100 : elapsed) / 1000.0f;

  const float alpha = 1.0f - expf(-dtS / GAUGE_FILTER_TAU_S);
  gaugeLevelFiltered += (gaugeLevelTarget - gaugeLevelFiltered) * alpha;
  gauge.targetDeg = gaugeDegForLevel(gaugeLevelFiltered);

  slewAxis(louvre, dtS);
  slewAxis(gauge, dtS);
  if (!attached) return;
  writeAxis(louvre);
  writeAxis(gauge);
}

}  // namespace detail
}  // namespace room
