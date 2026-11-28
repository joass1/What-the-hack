// ir_remote.cpp - see ir_remote.h.
//
// Capture: GPIO CHANGE interrupt + micros(); the ISR only stores deltas.
// Replay:  RMT TX (core 4.0.0 rmtWrite streams any number of symbols through
//          the IDF copy encoder) with the hardware 38 kHz carrier.
#include "ir_remote.h"

#include <Arduino.h>
#include <Preferences.h>
#include <string.h>

#include "driver/gpio.h"
#include "esp32-hal-rmt.h"

namespace irremote {
namespace {

constexpr uint8_t kSlotCount = 2;
constexpr uint32_t kRmtTickHz = 1000000;  // 1 RMT tick = 1 us
constexpr uint16_t kMaxHalfTicks = 32767;  // rmt_data_t duration fields are 15 bits
constexpr uint16_t kMaxSplitTicks = 2 * kMaxHalfTicks;  // longest duration sent as 2 halves
// Durations that need two halves (> kMaxHalfTicks after compensation); the frame
// time cap bounds how many fit in one frame, so the symbol buffer is bounded too.
constexpr uint16_t kMaxLongDurations = kMaxFrameUs / (kMaxHalfTicks + 1 - kMarkExcessUs) + 1;
constexpr uint16_t kTailSpaceTicks = 100;  // trailing LOW so no zero-length half is sent
constexpr size_t kMaxHalves = kMaxDurations + kMaxLongDurations + 2;
constexpr size_t kTxSymbols = (kMaxHalves + 1) / 2;
constexpr uint32_t kSendTimeoutMs = 2000;
constexpr uint8_t kEventQueueSize = 8;
constexpr uint16_t kSaturatedUs = 0xFFFF;

const char* const kSlotKeys[kSlotCount] = {kKeyOff, kKeyOn};

// ---- Capture state (shared with the ISR) -------------------------------------
uint16_t gCapBuf[kMaxDurations];
volatile uint16_t gCapLen = 0;
volatile uint32_t gCapLastUs = 0;
volatile uint32_t gCapTotalUs = 0;
volatile bool gCapStarted = false;  // first falling edge (start of a mark) seen
volatile bool gCapFull = false;     // buffer or frame-time cap reached
volatile bool gArmed = false;       // ISR records only while armed
portMUX_TYPE gMux = portMUX_INITIALIZER_UNLOCKED;

// ---- Main-loop state ---------------------------------------------------------
uint16_t gCodes[kSlotCount][kMaxDurations];
uint16_t gLens[kSlotCount] = {0, 0};
bool gSaved[kSlotCount] = {false, false};
rmt_data_t gTx[kTxSymbols];

Preferences gPrefs;
bool gPrefsOk = false;
bool gTxReady = false;
bool gBegun = false;

bool gLearning = false;
uint8_t gLearnSlot = 0;
uint32_t gLearnStartMs = 0;
bool gMuted = false;
uint32_t gMuteUntilMs = 0;

Event gEvents[kEventQueueSize];
uint8_t gEvHead = 0;
uint8_t gEvCount = 0;

// ---- ISR -----------------------------------------------------------------------
inline void IRAM_ATTR storeDelta(uint32_t now) {
  uint32_t delta = now - gCapLastUs;
  gCapLastUs = now;
  if (delta == 0) delta = 1;  // RMT treats a zero duration as end-of-data
  if (delta > kSaturatedUs) delta = kSaturatedUs;
  if (gCapLen >= kMaxDurations || gCapTotalUs + delta > kMaxFrameUs) {
    gCapFull = true;
    return;
  }
  gCapBuf[gCapLen] = static_cast<uint16_t>(delta);
  gCapLen = gCapLen + 1;
  gCapTotalUs = gCapTotalUs + delta;
}

volatile uint32_t gEdgeCount = 0;   // every edge on the receiver pin, for wiring checks

void IRAM_ATTR onRxEdge() {
  const uint32_t now = micros();
  // gpio_get_level directly: digitalRead() does a peripheral-manager lookup per call
  const bool lineLow = gpio_get_level(static_cast<gpio_num_t>(kRxPin)) == 0;
  gEdgeCount = gEdgeCount + 1;
  portENTER_CRITICAL_ISR(&gMux);
  if (gArmed && !gCapFull) {
    if (gCapStarted) {
      storeDelta(now);
    } else if (lineLow) {  // a frame must start with a mark (line pulled LOW)
      gCapStarted = true;
      gCapLastUs = now;
    }
  }
  portEXIT_CRITICAL_ISR(&gMux);
}

// ---- Helpers -------------------------------------------------------------------
inline uint8_t slotIndex(Slot slot) { return static_cast<uint8_t>(slot); }
inline bool validSlot(Slot slot) { return slotIndex(slot) < kSlotCount; }
inline bool timeReached(uint32_t nowMs, uint32_t atMs) {
  return static_cast<int32_t>(nowMs - atMs) >= 0;
}

void pushEvent(Event e) {
  if (gEvCount == kEventQueueSize) {  // drop the oldest rather than the newest
    gEvHead = (gEvHead + 1) % kEventQueueSize;
    gEvCount--;
  }
  gEvents[(gEvHead + gEvCount) % kEventQueueSize] = e;
  gEvCount++;
}

Event popEvent() {
  if (gEvCount == 0) return Event::None;
  const Event e = gEvents[gEvHead];
  gEvHead = (gEvHead + 1) % kEventQueueSize;
  gEvCount--;
  return e;
}

// Clears any partial capture; re-arms the ISR only if a window is open and the
// receiver is not muted by our own transmission.
void resetCapture() {
  const bool arm = gLearning && !gMuted;
  portENTER_CRITICAL(&gMux);
  gCapLen = 0;
  gCapTotalUs = 0;
  gCapStarted = false;
  gCapFull = false;
  gArmed = arm;
  portEXIT_CRITICAL(&gMux);
}

// A usable code: ends with a mark (odd count), enough edges, no zero entries,
// and fits the replay time budget (which also bounds the RMT symbol buffer).
bool validCode(const uint16_t* d, uint16_t n) {
  if (n == 0 || n > kMaxDurations || (n % 2) == 0) return false;
  if (static_cast<uint32_t>(n) + 1 < kMinEdges) return false;
  uint32_t total = 0;
  for (uint16_t i = 0; i < n; i++) {
    if (d[i] == 0) return false;
    total += d[i];
  }
  return total <= kMaxFrameUs;
}

// ---- Flash ---------------------------------------------------------------------
void loadSlot(uint8_t s) {
  gLens[s] = 0;
  gSaved[s] = false;
  const char* key = kSlotKeys[s];
  if (!gPrefsOk || !gPrefs.isKey(key)) return;
  const size_t bytes = gPrefs.getBytesLength(key);
  if (bytes == 0 || (bytes % 2) != 0 || bytes > sizeof(gCodes[s])) return;
  if (gPrefs.getBytes(key, gCodes[s], bytes) != bytes) return;
  const uint16_t n = static_cast<uint16_t>(bytes / 2);
  if (!validCode(gCodes[s], n)) return;  // never trust flash content blindly
  gLens[s] = n;
  gSaved[s] = true;
}

void saveSlot(uint8_t s) {
  const size_t bytes = static_cast<size_t>(gLens[s]) * sizeof(uint16_t);
  gSaved[s] = gPrefsOk && gPrefs.putBytes(kSlotKeys[s], gCodes[s], bytes) == bytes;
}

// ---- Learning ------------------------------------------------------------------
void closeLearn() {
  gLearning = false;
  resetCapture();  // disarms, since gLearning is false
}

// Called when a frame has ended. Returns true if it was stored.
bool finishFrame(uint16_t len) {
  portENTER_CRITICAL(&gMux);
  gArmed = false;
  portEXIT_CRITICAL(&gMux);
  uint16_t n = len;
  if (n > 0 && (n % 2) == 0) n--;  // cut at a cap: keep it ending with a mark
  if (!validCode(gCapBuf, n)) return false;
  const uint8_t s = gLearnSlot;
  memcpy(gCodes[s], gCapBuf, static_cast<size_t>(n) * sizeof(uint16_t));
  gLens[s] = n;
  saveSlot(s);
  return true;
}

void serviceLearn() {
  portENTER_CRITICAL(&gMux);
  const uint32_t nowUs = micros();
  const uint32_t lastUs = gCapLastUs;
  const uint16_t len = gCapLen;
  const bool started = gCapStarted;
  const bool full = gCapFull;
  portEXIT_CRITICAL(&gMux);

  if (started && (full || nowUs - lastUs >= kFrameEndIdleUs)) {
    if (finishFrame(len)) {
      closeLearn();
      pushEvent(Event::Learned);
      return;
    }
    resetCapture();  // too short: noise or sunlight, keep listening
  }
  if (!gCapStarted && timeReached(millis(), gLearnStartMs + kLearnWindowMs)) {
    closeLearn();
    pushEvent(Event::LearnTimeout);
  }
}

void serviceMute() {
  if (!gMuted || !timeReached(millis(), gMuteUntilMs)) return;
  gMuted = false;
  resetCapture();  // discards anything heard during the mute, re-arms if learning
}

// ---- Replay --------------------------------------------------------------------
struct HalfWriter {
  size_t symbols;
  bool secondHalf;
  bool overflow;
};

void putHalf(HalfWriter& w, uint8_t level, uint16_t ticks) {
  if (w.symbols >= kTxSymbols) {
    w.overflow = true;
    return;
  }
  rmt_data_t& sym = gTx[w.symbols];
  if (!w.secondHalf) {
    sym.level0 = level;
    sym.duration0 = ticks;
    w.secondHalf = true;
    return;
  }
  sym.level1 = level;
  sym.duration1 = ticks;
  w.secondHalf = false;
  w.symbols++;
}

// Even index = mark (level 1, carrier on), odd index = space (level 0).
uint16_t compensated(uint16_t us, bool mark) {
  if (mark) return us > 2 * kMarkExcessUs ? us - kMarkExcessUs : us;
  const uint32_t longer = static_cast<uint32_t>(us) + kMarkExcessUs;
  return longer > kMaxSplitTicks ? kMaxSplitTicks : static_cast<uint16_t>(longer);
}

// Returns the number of RMT symbols written to gTx, or 0 on overflow.
size_t buildSymbols(const uint16_t* d, uint16_t n) {
  HalfWriter w{0, false, false};
  for (uint16_t i = 0; i < n; i++) {
    const bool mark = (i % 2) == 0;
    uint16_t us = compensated(d[i], mark);
    if (us > kMaxSplitTicks) us = kMaxSplitTicks;
    const uint8_t level = mark ? 1 : 0;
    if (us > kMaxHalfTicks) {  // e.g. a 40 ms gap between AC bursts
      putHalf(w, level, us / 2);
      putHalf(w, level, us - us / 2);
    } else {
      putHalf(w, level, us);
    }
  }
  putHalf(w, 0, kTailSpaceTicks);
  if (w.secondHalf) putHalf(w, 0, kTailSpaceTicks);  // complete the last symbol
  return w.overflow ? 0 : w.symbols;
}

bool initTx() {
  if (!rmtInit(kTxPin, RMT_TX_MODE, RMT_MEM_NUM_BLOCKS_1, kRmtTickHz)) return false;
  // core 4.0.0 passes carrier_level straight into IDF's polarity_active_low,
  // so false = carrier modulated onto the HIGH (mark) level.
  if (!rmtSetCarrier(kTxPin, true, false, kCarrierHz, kCarrierDuty)) return false;
  return rmtSetEOT(kTxPin, LOW);  // LED off after the frame
}

}  // namespace

// ---- Public API ------------------------------------------------------------------
void begin() {
  if (gBegun) return;
  pinMode(kRxPin, INPUT_PULLUP);
  gTxReady = initTx();
  gPrefsOk = gPrefs.begin(kPrefsNamespace, false);
  for (uint8_t s = 0; s < kSlotCount; s++) loadSlot(s);
  resetCapture();
  attachInterrupt(digitalPinToInterrupt(kRxPin), onRxEdge, CHANGE);
  gBegun = true;
}

void startLearn(Slot slot) {
  if (!validSlot(slot)) return;
  gLearnSlot = slotIndex(slot);
  gLearning = true;
  gLearnStartMs = millis();
  resetCapture();
  pushEvent(Event::LearnStarted);
}

void cancelLearn() { closeLearn(); }

bool learning() { return gLearning; }

Event poll() {
  serviceMute();
  if (gLearning) serviceLearn();
  return popEvent();
}

bool send(Slot slot) {
  if (!validSlot(slot) || gLens[slotIndex(slot)] == 0) {
    pushEvent(Event::NothingStored);
    return false;
  }
  const uint8_t s = slotIndex(slot);
  if (!gTxReady) return false;
  const size_t symbols = buildSymbols(gCodes[s], gLens[s]);
  if (symbols == 0) return false;
  gMuted = true;
  resetCapture();  // disarm: our own light must not be learned
  const bool ok = rmtWrite(kTxPin, gTx, symbols, kSendTimeoutMs);
  gMuteUntilMs = millis() + kRxMuteAfterSendMs;
  if (ok) pushEvent(Event::Sent);
  return ok;
}

bool testFlash() {
  // Ten 20 ms bursts of plain 38 kHz light, 60 ms apart: easy to see through a
  // phone camera, and not a valid frame of any remote-control protocol.
  constexpr uint16_t kBurstUs = 20000;
  constexpr uint16_t kGapUs = 60000;
  constexpr uint16_t kBursts = 10;
  uint16_t pattern[2 * kBursts - 1];
  for (uint16_t i = 0; i < 2 * kBursts - 1; i++) pattern[i] = (i % 2 == 0) ? kBurstUs : kGapUs;
  if (!gTxReady) return false;
  const size_t symbols = buildSymbols(pattern, 2 * kBursts - 1);
  if (symbols == 0) return false;
  gMuted = true;
  resetCapture();
  const bool ok = rmtWrite(kTxPin, gTx, symbols, kSendTimeoutMs);
  gMuteUntilMs = millis() + kRxMuteAfterSendMs;
  return ok;
}

bool store(Slot slot, const uint16_t* durations, uint16_t n) {
  if (!validSlot(slot) || durations == nullptr || !validCode(durations, n)) return false;
  const uint8_t s = slotIndex(slot);
  memcpy(gCodes[s], durations, static_cast<size_t>(n) * sizeof(uint16_t));
  gLens[s] = n;
  saveSlot(s);
  return true;
}

uint32_t edgeCount() { return gEdgeCount; }

bool lineIdle() { return digitalRead(kRxPin) == HIGH; }

bool has(Slot slot) { return validSlot(slot) && gLens[slotIndex(slot)] > 0; }

uint16_t length(Slot slot) { return validSlot(slot) ? gLens[slotIndex(slot)] : 0; }

void clear(Slot slot) {
  if (!validSlot(slot)) return;
  const uint8_t s = slotIndex(slot);
  gLens[s] = 0;
  gSaved[s] = false;
  if (gPrefsOk && gPrefs.isKey(kSlotKeys[s])) gPrefs.remove(kSlotKeys[s]);
}

uint16_t duration(Slot slot, uint16_t index) {
  if (!validSlot(slot) || index >= gLens[slotIndex(slot)]) return 0;
  return gCodes[slotIndex(slot)][index];
}

bool saved(Slot slot) { return validSlot(slot) && gSaved[slotIndex(slot)]; }

Slot learnSlot() { return static_cast<Slot>(gLearnSlot); }

}  // namespace irremote
