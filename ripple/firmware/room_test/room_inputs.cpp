// room_inputs.cpp - KY-040 encoder + button (sampled at 1 kHz on an esp_timer task callback)
// and the KY-018 photoresistor (averaged ADC, read from poll()).
#include <atomic>
#include <esp_timer.h>
#include "room_internal.h"

namespace room {
namespace detail {
namespace {

// Full-step quadrature state table (Ben Buxton). Invalid / bouncing sequences never emit a step,
// so it is self-debouncing. Emits once per detent on a KY-040 (one full cycle per click).
constexpr uint8_t R_START = 0x0, R_CW_FINAL = 0x1, R_CW_BEGIN = 0x2, R_CW_NEXT = 0x3;
constexpr uint8_t R_CCW_BEGIN = 0x4, R_CCW_FINAL = 0x5, R_CCW_NEXT = 0x6;
constexpr uint8_t DIR_CW = 0x10, DIR_CCW = 0x20;
const uint8_t QUAD_TABLE[7][4] = {
  {R_START, R_CW_BEGIN, R_CCW_BEGIN, R_START},
  {R_CW_NEXT, R_START, R_CW_FINAL, R_START | DIR_CW},
  {R_CW_NEXT, R_CW_BEGIN, R_START, R_START},
  {R_CW_NEXT, R_CW_BEGIN, R_CW_FINAL, R_START},
  {R_CCW_NEXT, R_START, R_CCW_BEGIN, R_START},
  {R_CCW_NEXT, R_CCW_FINAL, R_START, R_START | DIR_CCW},
  {R_CCW_NEXT, R_CCW_FINAL, R_CCW_BEGIN, R_START},
};

// Written by the sampler (esp_timer task, core 0), read by poll() (loop task, core 1).
std::atomic<int32_t> encoderSteps{0};
std::atomic<uint32_t> shortPresses{0};
std::atomic<uint32_t> longPresses{0};

// Sampler-private state.
uint8_t quadState = R_START;
bool btnRaw = false;
bool btnStable = false;
bool longFired = false;
uint32_t btnChangeMs = 0;
uint32_t btnDownMs = 0;

esp_timer_handle_t sampler = nullptr;
bool samplerRunning = false;
uint32_t lastFallbackUs = 0;

uint16_t lightLevel = 0;
uint32_t lastLdrMs = 0;

void sampleEncoder() {
  // CLK leads DT when turning clockwise on a KY-040, which the table calls CW in this order.
  const uint8_t pins = (gpio_get_level((gpio_num_t)PIN_ENC_CLK) << 1) |
                       gpio_get_level((gpio_num_t)PIN_ENC_DT);
  quadState = QUAD_TABLE[quadState & 0x0F][pins];
  const uint8_t dir = quadState & 0x30;
  if (dir == 0) return;
  const bool cw = (dir == DIR_CW) != ENCODER_REVERSE;
  encoderSteps.fetch_add(cw ? 1 : -1);
}

void sampleButton(uint32_t nowMs) {
  const bool raw = gpio_get_level((gpio_num_t)PIN_ENC_SW) == 0;  // active low
  if (raw != btnRaw) {
    btnRaw = raw;
    btnChangeMs = nowMs;
  } else if (raw != btnStable && nowMs - btnChangeMs >= BUTTON_DEBOUNCE_MS) {
    btnStable = raw;
    if (raw) {
      btnDownMs = nowMs;
      longFired = false;
    } else if (!longFired) {
      shortPresses.fetch_add(1);
    }
  }
  if (btnStable && !longFired && nowMs - btnDownMs >= BUTTON_LONG_MS) {
    longFired = true;
    longPresses.fetch_add(1);
  }
}

void sampleTick(void *) {
  sampleEncoder();
  sampleButton(millis());
}

void startSampler() {
  esp_timer_create_args_t args = {};
  args.callback = &sampleTick;
  args.arg = nullptr;
  args.dispatch_method = ESP_TIMER_TASK;
  args.name = "room_enc";
  args.skip_unhandled_events = true;
  samplerRunning = esp_timer_create(&args, &sampler) == ESP_OK &&
                   esp_timer_start_periodic(sampler, ENCODER_SAMPLE_US) == ESP_OK;
  if (!samplerRunning) addFault(FAULT_ENCODER_TIMER);
}

uint16_t readLight() {
  uint32_t sum = 0;
  for (uint8_t i = 0; i < LDR_SAMPLES; i++) sum += analogRead(PIN_LDR);
  return static_cast<uint16_t>(sum / LDR_SAMPLES);
}

}  // namespace

void inputsBegin() {
  pinMode(PIN_ENC_CLK, INPUT_PULLUP);
  pinMode(PIN_ENC_DT, INPUT_PULLUP);
  pinMode(PIN_ENC_SW, INPUT_PULLUP);
  analogReadResolution(12);
  lightLevel = readLight();
  lastLdrMs = millis();
  startSampler();
}

void inputsUpdate(uint32_t nowMs) {
  if (!samplerRunning) {  // fallback: sample from poll(), at most once per ENCODER_SAMPLE_US
    const uint32_t nowUs = micros();
    if (nowUs - lastFallbackUs >= ENCODER_SAMPLE_US) {
      lastFallbackUs = nowUs;
      sampleTick(nullptr);
    }
  }
  if (nowMs - lastLdrMs >= LDR_INTERVAL_MS) {
    lastLdrMs = nowMs;
    lightLevel = readLight();
  }
}

void inputsCollect(Inputs &out) {
  int32_t steps = encoderSteps.exchange(0);
  if (steps > INT8_MAX || steps < INT8_MIN) {  // keep the overflow for the next poll
    const int32_t clipped = steps > 0 ? INT8_MAX : INT8_MIN;
    encoderSteps.fetch_add(steps - clipped);
    steps = clipped;
  }
  out.encoderSteps = static_cast<int8_t>(steps);
  out.buttonPressed = shortPresses.exchange(0) > 0;
  out.buttonLongPressed = longPresses.exchange(0) > 0;
  out.light = lightLevel;
}

}  // namespace detail
}  // namespace room
