// room_io.cpp - public API: turns a Command into a Frame and services every subsystem.
#include "room_internal.h"

namespace room {

using namespace detail;

namespace {

const Note CHIRP_ON[] = {{CHIRP_LOW_HZ, CHIRP_NOTE_MS}, {0, CHIRP_GAP_MS}, {CHIRP_HIGH_HZ, CHIRP_NOTE_MS}};
const Note CHIRP_OFF[] = {{CHIRP_HIGH_HZ, CHIRP_NOTE_MS}, {0, CHIRP_GAP_MS}, {CHIRP_LOW_HZ, CHIRP_NOTE_MS}};
const Note CHIRP_TICK[] = {{TICK_HZ, TICK_MS}};

Command current{Presence::Empty, false, false, false, 0.0f, 0.0f};
bool prevRoomOn = false;
uint16_t faultBits = 0;

int8_t pinLevel[3] = {-1, -1, -1};  // last written: PIR lamp, Ripple lamp, relay
uint32_t lastOnboardMs = 0;
uint8_t onboard[3] = {255, 255, 255};

float sanitize01(float v) {
  if (!(v >= 0.0f)) return 0.0f;  // also catches NaN
  return v > 1.0f ? 1.0f : v;
}

Command sanitize(const Command &in) {
  Command c = in;
  if (static_cast<uint8_t>(c.presence) > static_cast<uint8_t>(Presence::Unknown)) c.presence = Presence::Unknown;
  c.ripple = sanitize01(c.ripple);
  if (!(c.breathBpm > 0.0f)) c.breathBpm = 0.0f;
  return c;
}

// Room off overrides everything. With the room on: still breathes, unknown pulses dim blue,
// moving (and empty while the room is still on, e.g. during a hold-off timer) is warm white.
Scene sceneFor(const Command &c) {
  if (!c.roomOn) return Scene::Off;
  switch (c.presence) {
    case Presence::Still:   return Scene::Breathe;
    case Presence::Unknown: return Scene::BluePulse;
    case Presence::Moving:
    case Presence::Empty:
    default:                return Scene::Warm;
  }
}

Frame frameFor(const Command &c) {
  Frame f{};
  f.scene = sceneFor(c);
  f.solid = Rgb{0, 0, 0};
  f.breathBpm = c.breathBpm;
  f.louvreOpen = c.roomOn;
  f.gauge = c.ripple;
  f.pirLamp = c.pirOn;
  f.pirBlink = c.pirWrong;
  f.rippleLamp = c.roomOn;
  f.relay = c.roomOn;
  return f;
}

void writePin(uint8_t slot, uint8_t pin, bool on, bool activeHigh) {
  const int8_t lvl = (on == activeHigh) ? HIGH : LOW;
  if (pinLevel[slot] == lvl) return;
  digitalWrite(pin, lvl);
  pinLevel[slot] = lvl;
}

void pushFrame(const Frame &f, uint32_t nowMs) {
  lightSetScene(f.scene, f.solid, f.breathBpm);
  servoSetTargets(f.louvreOpen, f.gauge);
  const bool blinkOn = ((nowMs / PIR_WRONG_TOGGLE_MS) & 1u) == 0;
  writePin(0, PIN_LAMP_PIR, f.pirBlink ? blinkOn : f.pirLamp, LAMP_ACTIVE_HIGH);
  writePin(1, PIN_LAMP_RIPPLE, f.rippleLamp, LAMP_ACTIVE_HIGH);
  writePin(2, PIN_RELAY, f.relay, RELAY_ACTIVE_HIGH);
}

uint8_t onboardLevel(float v) { return static_cast<uint8_t>(sanitize01(v) * ONBOARD_RGB_MAX + 0.5f); }

// Mirror the room light dimly on the DevKit's WS2812 (RMT write ~30 us, only on change).
void updateOnboard(uint32_t nowMs) {
  if (nowMs - lastOnboardMs < ONBOARD_UPDATE_MS) return;
  lastOnboardMs = nowMs;
  const Rgb c = lightCurrent();
  const uint8_t v[3] = {onboardLevel(c.r), onboardLevel(c.g), onboardLevel(c.b)};
  if (v[0] == onboard[0] && v[1] == onboard[1] && v[2] == onboard[2]) return;
  rgbLedWrite(PIN_ONBOARD_RGB, v[0], v[1], v[2]);
  for (uint8_t i = 0; i < 3; i++) onboard[i] = v[i];
}

}  // namespace

namespace detail {
void addFault(uint16_t bit) { faultBits |= bit; }
}  // namespace detail

void begin() {
  pinMode(PIN_LAMP_PIR, OUTPUT);
  pinMode(PIN_LAMP_RIPPLE, OUTPUT);
  pinMode(PIN_RELAY, OUTPUT);
  servoBegin();     // LEDC timer A: 50 Hz / 14-bit, shared by both servos
  lightBegin();     // LEDC timer B: 5 kHz / 10-bit, shared by R, G, B
  buzzerBegin();    // LEDC timer C: buzzer only (retuned per note)
  inputsBegin();
  dhtBegin();
  pushFrame(frameFor(current), millis());
}

void apply(const Command &cmd) {
  const Command c = sanitize(cmd);
  if (c.roomOn != prevRoomOn) {
    if (c.roomOn) {
      buzzerPlay(CHIRP_ON, sizeof(CHIRP_ON) / sizeof(CHIRP_ON[0]));
    } else {
      buzzerPlay(CHIRP_OFF, sizeof(CHIRP_OFF) / sizeof(CHIRP_OFF[0]));
    }
    prevRoomOn = c.roomOn;
  }
  current = c;
}

Inputs poll() {
  const uint32_t nowMs = millis();
  Frame f{};
  if (!selfTestFrame(nowMs, f)) f = frameFor(current);
  pushFrame(f, nowMs);
  servoUpdate(nowMs);
  lightUpdate(nowMs);
  buzzerUpdate(nowMs);
  inputsUpdate(nowMs);
  dhtUpdate(nowMs);
  updateOnboard(nowMs);

  Inputs in{};
  inputsCollect(in);
  dhtCollect(in, nowMs);
  return in;
}

void chirpCalibration() { buzzerPlay(CHIRP_TICK, 1); }

void setMuted(bool muted) { buzzerSetMuted(muted); }

void selfTest() { selfTestStart(millis()); }

bool selfTestRunning() { return selfTestActive(); }

uint16_t faults() { return faultBits; }

}  // namespace room
