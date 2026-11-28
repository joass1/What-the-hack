// room_buzzer.cpp - non-blocking note sequencer for the KY-006 passive buzzer (LEDC tone).
#include "room_internal.h"

namespace room {
namespace detail {
namespace {

constexpr uint8_t MAX_NOTES = 8;

Note queue[MAX_NOTES];
uint8_t queueLen = 0;
uint8_t noteIndex = 0;
bool playing = false;
bool muted = false;
bool attached = false;
bool toneOn = false;
uint32_t noteStartMs = 0;

void silence() {
  if (!toneOn) return;
  ledcWriteTone(PIN_BUZZER, 0);  // freq 0 -> duty 0
  toneOn = false;
}

void startNote(uint32_t nowMs) {
  noteStartMs = nowMs;
  const Note &n = queue[noteIndex];
  if (n.hz == 0 || muted || !attached) {
    silence();
    return;
  }
  toneOn = ledcWriteTone(PIN_BUZZER, n.hz) != 0;
}

}  // namespace

void buzzerBegin() {
  attached = ledcAttach(PIN_BUZZER, BUZZER_ATTACH_HZ, BUZZER_RES_BITS);
  if (!attached) {
    addFault(FAULT_BUZZER_ATTACH);
    return;
  }
  ledcWrite(PIN_BUZZER, 0);
}

void buzzerPlay(const Note *notes, uint8_t count) {
  if (notes == nullptr || count == 0 || muted) return;
  queueLen = count > MAX_NOTES ? MAX_NOTES : count;
  for (uint8_t i = 0; i < queueLen; i++) queue[i] = notes[i];
  noteIndex = 0;
  playing = true;
  startNote(millis());
}

void buzzerSetMuted(bool m) {
  muted = m;
  if (!m) return;
  playing = false;
  silence();
}

void buzzerUpdate(uint32_t nowMs) {
  if (!playing) return;
  // Signed: noteStartMs may be 1 ms newer than nowMs when a chirp starts inside poll().
  if (static_cast<int32_t>(nowMs - noteStartMs) < static_cast<int32_t>(queue[noteIndex].ms)) return;
  noteIndex++;
  if (noteIndex >= queueLen) {
    playing = false;
    silence();
    return;
  }
  startNote(nowMs);
}

}  // namespace detail
}  // namespace room
