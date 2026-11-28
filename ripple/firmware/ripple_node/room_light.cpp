// room_light.cpp - RGB room light: LEDC 5 kHz / 10-bit, gamma corrected, 400 ms cross-fades.
#include "room_internal.h"

namespace room {
namespace detail {
namespace {

constexpr float TWO_PI_F = 6.28318531f;
constexpr uint32_t DUTY_FULL = 1u << LIGHT_RES_BITS;  // LEDC accepts 0..2^res inclusive
const uint8_t LIGHT_PINS[3] = {PIN_LIGHT_R, PIN_LIGHT_G, PIN_LIGHT_B};

Scene scene = Scene::Off;
Rgb solidColour{0, 0, 0};
float breathPeriodS = BREATH_DEFAULT_PERIOD_S;
float breathPhase = 0.0f;  // 0..1
float pulsePhase = 0.0f;   // 0..1
Rgb fadeFrom{0, 0, 0};
Rgb current{0, 0, 0};
uint32_t fadeStartMs = 0;
uint32_t lastUpdateMs = 0;
uint32_t lastDuty[3] = {UINT32_MAX, UINT32_MAX, UINT32_MAX};

float clamp01(float v) {
  if (!(v >= 0.0f)) return 0.0f;  // also catches NaN
  return v > 1.0f ? 1.0f : v;
}

Rgb scaled(const Rgb &c, float k) { return Rgb{c.r * k, c.g * k, c.b * k}; }

Rgb lerp(const Rgb &a, const Rgb &b, float t) {
  return Rgb{a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t};
}

bool sameColour(const Rgb &a, const Rgb &b) {
  return a.r == b.r && a.g == b.g && a.b == b.b;
}

// 0..1..0 raised-cosine wave for a phase in 0..1 (0 at phase 0, 1 at phase 0.5).
float swell(float phase) { return 0.5f - 0.5f * cosf(TWO_PI_F * phase); }

float advance(float phase, float dtS, float periodS) {
  phase += dtS / periodS;
  return phase - floorf(phase);
}

float periodForBpm(float bpm) {
  if (!(bpm > 0.0f)) return BREATH_DEFAULT_PERIOD_S;
  const float p = 60.0f / bpm;
  if (p < BREATH_MIN_PERIOD_S) return BREATH_MIN_PERIOD_S;
  return p > BREATH_MAX_PERIOD_S ? BREATH_MAX_PERIOD_S : p;
}

Rgb sceneColour() {
  const Rgb warm{WARM_R, WARM_G, WARM_B};
  switch (scene) {
    case Scene::Warm:
      return warm;
    case Scene::Breathe:
      return scaled(warm, (1.0f - BREATH_DEPTH) + BREATH_DEPTH * swell(breathPhase));
    case Scene::BluePulse:
      return Rgb{0, 0, UNKNOWN_BLUE_MIN + (UNKNOWN_BLUE_MAX - UNKNOWN_BLUE_MIN) * swell(pulsePhase)};
    case Scene::Solid:
      return solidColour;
    case Scene::Off:
    default:
      return Rgb{0, 0, 0};
  }
}

uint32_t gammaDuty(float v) {
  const float lin = powf(clamp01(v) * LIGHT_MAX_LEVEL, LIGHT_GAMMA);
  return static_cast<uint32_t>(lin * DUTY_FULL + 0.5f);
}

void writeOutputs(const Rgb &c) {
  const float ch[3] = {c.r, c.g, c.b};
  for (uint8_t i = 0; i < 3; i++) {
    const uint32_t duty = gammaDuty(ch[i]);
    if (duty == lastDuty[i]) continue;
    ledcWrite(LIGHT_PINS[i], duty);
    lastDuty[i] = duty;
  }
}

}  // namespace

void lightBegin() {
  bool ok = true;
  for (uint8_t i = 0; i < 3; i++) {
    ok = ledcAttach(LIGHT_PINS[i], LIGHT_PWM_HZ, LIGHT_RES_BITS) && ok;
    if (LIGHT_INVERT) ok = ledcOutputInvert(LIGHT_PINS[i], true) && ok;
  }
  if (!ok) addFault(FAULT_LIGHT_ATTACH);
  writeOutputs(current);
  lastUpdateMs = millis();
}

void lightSetScene(Scene next, const Rgb &solid, float breathBpm) {
  breathPeriodS = periodForBpm(breathBpm);  // phase accumulator: no jump when bpm changes
  const bool changed = next != scene || (next == Scene::Solid && !sameColour(solid, solidColour));
  if (!changed) return;
  if (next == Scene::Breathe) breathPhase = 0.5f;  // start at the bright peak
  if (next == Scene::BluePulse) pulsePhase = 0.0f;
  fadeFrom = current;
  fadeStartMs = millis();
  scene = next;
  solidColour = Rgb{clamp01(solid.r), clamp01(solid.g), clamp01(solid.b)};
}

void lightUpdate(uint32_t nowMs) {
  const uint32_t elapsed = nowMs - lastUpdateMs;
  if (elapsed < LIGHT_UPDATE_MS) return;
  lastUpdateMs = nowMs;
  const float dtS = (elapsed > 100 ? 100 : elapsed) / 1000.0f;
  breathPhase = advance(breathPhase, dtS, breathPeriodS);
  pulsePhase = advance(pulsePhase, dtS, UNKNOWN_PULSE_PERIOD_S);

  // Signed: fadeStartMs may be 1 ms newer than nowMs (it is stamped with millis()).
  const int32_t sinceFade = static_cast<int32_t>(nowMs - fadeStartMs);
  const float t = clamp01(static_cast<float>(sinceFade) / LIGHT_FADE_MS);
  const float eased = t * t * (3.0f - 2.0f * t);  // smoothstep
  current = lerp(fadeFrom, sceneColour(), eased);
  writeOutputs(current);
}

Rgb lightCurrent() { return current; }

}  // namespace detail
}  // namespace room
