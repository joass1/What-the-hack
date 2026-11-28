// room_selftest.cpp - non-blocking sweep of every output, one part at a time.
// Advanced from poll(); while it runs, the last applied Command is held and restored afterwards.
#include "room_internal.h"

namespace room {
namespace detail {
namespace {

enum class Step : uint8_t {
  Red, Green, Blue, White, PirLamp, RippleLamp, Relay, LouvreOpen, LouvreClose, Gauge, Buzzer, Count
};

const uint16_t STEP_MS[static_cast<uint8_t>(Step::Count)] = {
  700, 700, 700, 700, 700, 700, 1000, 1300, 1300, 2400, 900,
};

const Note TEST_SCALE[] = {{1047, 120}, {0, 30}, {1319, 120}, {0, 30}, {1568, 120}, {0, 30}, {2093, 200}};

bool running = false;
uint32_t startMs = 0;
int8_t lastStep = -1;

Frame blankFrame() {
  Frame f{};
  f.scene = Scene::Off;
  f.solid = Rgb{0, 0, 0};
  f.breathBpm = 0.0f;
  f.louvreOpen = false;
  f.gauge = 0.0f;
  return f;
}

// Returns the step for `elapsed` ms into the test and the time spent inside it; Count when done.
Step stepAt(uint32_t elapsed, uint32_t &intoStep) {
  for (uint8_t i = 0; i < static_cast<uint8_t>(Step::Count); i++) {
    if (elapsed < STEP_MS[i]) {
      intoStep = elapsed;
      return static_cast<Step>(i);
    }
    elapsed -= STEP_MS[i];
  }
  intoStep = 0;
  return Step::Count;
}

float triangle(uint32_t intoStep, uint32_t lengthMs) {
  const float t = static_cast<float>(intoStep) / lengthMs;  // 0..1
  return t < 0.5f ? t * 2.0f : (1.0f - t) * 2.0f;
}

void fillStep(Step s, uint32_t intoStep, Frame &f) {
  switch (s) {
    case Step::Red:        f.scene = Scene::Solid; f.solid = Rgb{1, 0, 0}; break;
    case Step::Green:      f.scene = Scene::Solid; f.solid = Rgb{0, 1, 0}; break;
    case Step::Blue:       f.scene = Scene::Solid; f.solid = Rgb{0, 0, 1}; break;
    case Step::White:      f.scene = Scene::Solid; f.solid = Rgb{1, 1, 1}; break;
    case Step::PirLamp:    f.pirLamp = true; break;
    case Step::RippleLamp: f.rippleLamp = true; break;
    case Step::Relay:      f.relay = true; break;
    case Step::LouvreOpen: f.louvreOpen = true; break;
    case Step::LouvreClose: f.louvreOpen = false; break;
    case Step::Gauge:
      f.gauge = triangle(intoStep, STEP_MS[static_cast<uint8_t>(Step::Gauge)]);
      break;
    case Step::Buzzer:
    case Step::Count:
    default:
      break;
  }
}

}  // namespace

void selfTestStart(uint32_t nowMs) {
  running = true;
  startMs = nowMs;
  lastStep = -1;
}

bool selfTestActive() { return running; }

bool selfTestFrame(uint32_t nowMs, Frame &out) {
  if (!running) return false;
  uint32_t intoStep = 0;
  const Step s = stepAt(nowMs - startMs, intoStep);
  if (s == Step::Count) {
    running = false;
    return false;
  }
  if (static_cast<int8_t>(s) != lastStep) {
    lastStep = static_cast<int8_t>(s);
    if (s == Step::Buzzer) buzzerPlay(TEST_SCALE, sizeof(TEST_SCALE) / sizeof(TEST_SCALE[0]));
  }
  out = blankFrame();
  fillStep(s, intoStep, out);
  return true;
}

}  // namespace detail
}  // namespace room
