#include "rivals.h"

namespace rivals {

namespace {

const char *const NAMES[COUNT] = {"sound", "shake", "near"};

volatile uint32_t gEdges[COUNT] = {};     // counted in interrupts: pulses can be very short
uint32_t gSeenEdges[COUNT] = {};
int gIdleLevel[COUNT] = {};               // level at power-on, taken as "nothing happening"
uint32_t gLastTriggerMs[COUNT] = {};
bool gEverTriggered[COUNT] = {};
bool gOccupied[COUNT] = {};
uint32_t gStartMs = 0;

void IRAM_ATTR onEdge0() { gEdges[0] = gEdges[0] + 1; }
void IRAM_ATTR onEdge1() { gEdges[1] = gEdges[1] + 1; }
void IRAM_ATTR onEdge2() { gEdges[2] = gEdges[2] + 1; }

void setLamp(uint8_t index, bool on) {
  digitalWrite(PIN_LAMP[index], on == LAMP_ACTIVE_HIGH ? HIGH : LOW);
}

// A trigger is any edge since the last poll, or the input sitting away from
// its idle level (the proximity sensor holds its output while something is near).
bool triggered(uint8_t index) {
  const uint32_t edges = gEdges[index];
  const bool edge = edges != gSeenEdges[index];
  gSeenEdges[index] = edges;
  return edge || digitalRead(PIN_INPUT[index]) != gIdleLevel[index];
}

}  // namespace

const char *name(uint8_t index) { return index < COUNT ? NAMES[index] : "?"; }

void begin() {
  static void (*const handlers[COUNT])() = {onEdge0, onEdge1, onEdge2};
  for (uint8_t i = 0; i < COUNT; i++) {
    pinMode(PIN_INPUT[i], INPUT_PULLUP);
    pinMode(PIN_LAMP[i], OUTPUT);
    setLamp(i, false);
  }
  delay(20);
  for (uint8_t i = 0; i < COUNT; i++) {
    gIdleLevel[i] = digitalRead(PIN_INPUT[i]);
    attachInterrupt(digitalPinToInterrupt(PIN_INPUT[i]), handlers[i], CHANGE);
  }
  gStartMs = millis();
}

void poll(uint32_t nowMs, uint16_t timeoutS) {
  const bool settling = nowMs - gStartMs < SETTLE_MS;
  for (uint8_t i = 0; i < COUNT; i++) {
    if (triggered(i) && !settling) {
      gLastTriggerMs[i] = nowMs;
      gEverTriggered[i] = true;
    }
    gOccupied[i] = gEverTriggered[i] && nowMs - gLastTriggerMs[i] < (uint32_t)timeoutS * 1000UL;
    setLamp(i, gOccupied[i]);
  }
}

uint8_t occupiedBits() {
  uint8_t bits = 0;
  for (uint8_t i = 0; i < COUNT; i++) bits |= gOccupied[i] ? (1 << i) : 0;
  return bits;
}

uint8_t triggeredBits() {
  const uint32_t now = millis();
  uint8_t bits = 0;
  for (uint8_t i = 0; i < COUNT; i++) {
    if (gEverTriggered[i] && now - gLastTriggerMs[i] < FLASH_MS) bits |= 1 << i;
  }
  return bits;
}

}  // namespace rivals
