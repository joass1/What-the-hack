// room_dht.cpp - minimal DHT11 reader, no library.
// The 20 ms start pulse is non-blocking (state machine across poll() calls). Only the 40-bit
// frame itself is read with micros() busy-waits inside a short critical section, hard-capped
// at DHT_MAX_BUSY_US (< 6 ms), with a per-edge timeout so a missing sensor can never hang.
#include "room_internal.h"

namespace room {
namespace detail {
namespace {

enum class DhtState : uint8_t { Idle, StartLow };

constexpr uint32_t EDGE_TIMEOUT_US = 120;  // longest legal DHT11 level is ~80 us
constexpr float TEMP_MIN_C = -20.0f, TEMP_MAX_C = 60.0f;

DhtState state = DhtState::Idle;
uint32_t nextReadMs = 0;
uint32_t startLowMs = 0;
uint32_t lastGoodMs = 0;
bool haveReading = false;
float tempC = 0.0f;
float humidity = 0.0f;
portMUX_TYPE dhtMux = portMUX_INITIALIZER_UNLOCKED;

inline int level() { return gpio_get_level((gpio_num_t)PIN_DHT); }

// Waits while the line is at `lvl`. Returns the time spent, or -1 on timeout / overall deadline.
int32_t waitWhile(int lvl, uint32_t deadlineUs) {
  const uint32_t start = micros();
  while (level() == lvl) {
    const uint32_t now = micros();
    if (now - start > EDGE_TIMEOUT_US || static_cast<int32_t>(now - deadlineUs) > 0) return -1;
  }
  return static_cast<int32_t>(micros() - start);
}

// Called with the start pulse already held low for >= 18 ms. Releases the line and clocks in
// the response + 40 data bits. Returns false on any timeout.
bool readFrame(uint8_t data[5]) {
  const uint32_t deadline = micros() + DHT_MAX_BUSY_US;
  bool ok = true;
  portENTER_CRITICAL(&dhtMux);
  gpio_set_level((gpio_num_t)PIN_DHT, 1);  // release: open-drain + pull-up takes it high
  delayMicroseconds(5);                    // let the line rise before looking for the response
  ok = waitWhile(1, deadline) >= 0        // host release -> sensor pulls low (20-40 us)
       && waitWhile(0, deadline) >= 0      // sensor response low (80 us)
       && waitWhile(1, deadline) >= 0;     // sensor response high (80 us)
  for (uint8_t bit = 0; ok && bit < 40; bit++) {
    ok = waitWhile(0, deadline) >= 0;      // 50 us low before every bit
    const int32_t high = ok ? waitWhile(1, deadline) : -1;  // 26-28 us = 0, 70 us = 1
    ok = ok && high >= 0;
    data[bit / 8] = static_cast<uint8_t>((data[bit / 8] << 1) | (high > (int32_t)DHT_ONE_THRESHOLD_US ? 1 : 0));
  }
  portEXIT_CRITICAL(&dhtMux);
  return ok;
}

bool decode(const uint8_t d[5], float &t, float &h) {
  const uint8_t sum = static_cast<uint8_t>(d[0] + d[1] + d[2] + d[3]);
  if (sum != d[4]) return false;
  h = d[0] + d[1] * 0.1f;
  t = d[2] + (d[3] & 0x7F) * 0.1f;
  if (d[3] & 0x80) t = -t;  // newer DHT11 revisions flag negative temperatures here
  return h >= 0.0f && h <= 100.0f && t >= TEMP_MIN_C && t <= TEMP_MAX_C;
}

void finishRead(uint32_t nowMs) {
  uint8_t data[5] = {0, 0, 0, 0, 0};
  float t = 0.0f, h = 0.0f;
  if (readFrame(data) && decode(data, t, h)) {
    tempC = t;
    humidity = h;
    haveReading = true;
    lastGoodMs = nowMs;
  }
  gpio_set_level((gpio_num_t)PIN_DHT, 1);  // leave the bus released
  state = DhtState::Idle;
  nextReadMs = nowMs + DHT_INTERVAL_MS;
}

}  // namespace

void dhtBegin() {
  pinMode(PIN_DHT, OUTPUT_OPEN_DRAIN | PULLUP);  // input stays enabled in this mode
  digitalWrite(PIN_DHT, HIGH);
  nextReadMs = millis() + DHT_FIRST_READ_MS;
  state = DhtState::Idle;
}

void dhtUpdate(uint32_t nowMs) {
  if (state == DhtState::Idle) {
    if (static_cast<int32_t>(nowMs - nextReadMs) < 0) return;
    gpio_set_level((gpio_num_t)PIN_DHT, 0);  // start pulse; finished on a later poll
    startLowMs = nowMs;
    state = DhtState::StartLow;
    return;
  }
  if (nowMs - startLowMs >= DHT_START_LOW_MS) finishRead(nowMs);
}

void dhtCollect(Inputs &out, uint32_t nowMs) {
  out.envValid = haveReading && (nowMs - lastGoodMs) < DHT_STALE_MS;
  out.tempC = tempC;
  out.humidity = humidity;
}

}  // namespace detail
}  // namespace room
