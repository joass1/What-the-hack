// room_io.h - hardware I/O for the Ripple model room (ESP32-S3-DevKitC-1, arduino-esp32 4.0.0).
// Every pin and tuning value is a constexpr below, so a wiring change is a one-line edit.
// Nothing in this module blocks for more than ~6 ms (DHT11 frame read, once per 2.5 s),
// allocates memory after begin(), or prints to Serial.
#pragma once
#include <Arduino.h>

namespace room {

// ---------------------------------------------------------------- pins
constexpr uint8_t PIN_SERVO_LOUVRE = 11;  // SG90 air-con flap
constexpr uint8_t PIN_SERVO_GAUGE = 12;   // SG90 "radio ripple" needle
constexpr uint8_t PIN_LIGHT_R = 4;        // KY-016 R (all modules in parallel)
constexpr uint8_t PIN_LIGHT_G = 5;        // KY-016 G
constexpr uint8_t PIN_LIGHT_B = 6;        // KY-016 B
constexpr uint8_t PIN_LAMP_PIR = 17;      // "PIR" lamp LED
constexpr uint8_t PIN_LAMP_RIPPLE = 18;   // "Ripple" lamp LED
constexpr uint8_t PIN_RELAY = 21;         // KY-019 S
constexpr uint8_t PIN_BUZZER = 14;        // KY-006 passive buzzer S
constexpr uint8_t PIN_ENC_CLK = 8;        // KY-040 CLK
constexpr uint8_t PIN_ENC_DT = 9;         // KY-040 DT
constexpr uint8_t PIN_ENC_SW = 10;        // KY-040 SW (push button, active low)
constexpr uint8_t PIN_DHT = 1;            // DHT11 data
constexpr uint8_t PIN_LDR = 2;            // KY-018 S (ADC1)
constexpr uint8_t PIN_ONBOARD_RGB = 38;   // DevKitC-1 v1.1 WS2812. v1.0 boards: 48

// ---------------------------------------------------------------- polarity
constexpr bool RELAY_ACTIVE_HIGH = true;  // false if your relay module is active-low
constexpr bool LAMP_ACTIVE_HIGH = true;   // LED anode on GPIO via 220 R, cathode to GND
constexpr bool LIGHT_INVERT = false;      // true for a common-ANODE RGB module
constexpr bool ENCODER_REVERSE = false;   // flip if clockwise counts negative
constexpr bool GAUGE_REVERSE = true;      // flip if the needle moves the wrong way

// ---------------------------------------------------------------- servos
constexpr uint32_t SERVO_FREQ_HZ = 50;
constexpr uint8_t SERVO_RES_BITS = 14;
constexpr uint32_t SERVO_PERIOD_US = 20000;
constexpr uint16_t SERVO_MIN_US = 500;    // pulse at 0 deg; never commanded below
constexpr uint16_t SERVO_MAX_US = 2400;   // pulse at 180 deg; never commanded above
constexpr float SERVO_RANGE_DEG = 180.0f;
constexpr float LOUVRE_CLOSED_DEG = 20.0f;
constexpr float LOUVRE_OPEN_DEG = 110.0f;
constexpr float LOUVRE_SLEW_DEG_S = 120.0f;
constexpr float GAUGE_ZERO_DEG = 28.0f;   // needle angle at ripple = 0
constexpr float GAUGE_SPAN_DEG = 124.0f;  // travel from ripple 0 to ripple 1
constexpr float GAUGE_SLEW_DEG_S = 400.0f;
constexpr float GAUGE_FILTER_TAU_S = 0.05f;  // light low-pass: keeps visible twitches
constexpr uint32_t SERVO_UPDATE_MS = 10;

// ---------------------------------------------------------------- room light
constexpr uint32_t LIGHT_PWM_HZ = 5000;
constexpr uint8_t LIGHT_RES_BITS = 10;
constexpr float LIGHT_GAMMA = 2.2f;
constexpr float LIGHT_MAX_LEVEL = 1.0f;   // global brightness cap 0..1
constexpr uint32_t LIGHT_FADE_MS = 400;
constexpr uint32_t LIGHT_UPDATE_MS = 10;
constexpr float WARM_R = 1.00f;           // warm white, perceptual 0..1 (pre-gamma)
constexpr float WARM_G = 0.62f;
constexpr float WARM_B = 0.25f;
constexpr float BREATH_DEFAULT_PERIOD_S = 4.0f;
constexpr float BREATH_MIN_PERIOD_S = 1.5f;
constexpr float BREATH_MAX_PERIOD_S = 15.0f;
constexpr float BREATH_DEPTH = 0.35f;     // still: swells between 65% and 100%
constexpr float UNKNOWN_BLUE_MIN = 0.08f;
constexpr float UNKNOWN_BLUE_MAX = 0.35f;
constexpr float UNKNOWN_PULSE_PERIOD_S = 2.0f;
constexpr uint8_t ONBOARD_RGB_MAX = 24;   // 0..255, keep it dim
constexpr uint32_t ONBOARD_UPDATE_MS = 40;

// ---------------------------------------------------------------- lamps
constexpr uint32_t PIR_WRONG_TOGGLE_MS = 125;  // 4 Hz blink

// ---------------------------------------------------------------- buzzer
// Must differ from LIGHT_PWM_HZ / SERVO_FREQ_HZ: the LEDC driver shares a timer between
// pins attached with the same freq+resolution, and ledcWriteTone() retunes that timer.
constexpr uint32_t BUZZER_ATTACH_HZ = 2100;
constexpr uint8_t BUZZER_RES_BITS = 10;
constexpr uint16_t CHIRP_LOW_HZ = 1319;   // E6
constexpr uint16_t CHIRP_HIGH_HZ = 1760;  // A6
constexpr uint16_t CHIRP_NOTE_MS = 90;
constexpr uint16_t CHIRP_GAP_MS = 25;
constexpr uint16_t TICK_HZ = 2637;        // E7
constexpr uint16_t TICK_MS = 18;

// ---------------------------------------------------------------- encoder / button
constexpr uint32_t ENCODER_SAMPLE_US = 1000;  // 1 kHz sampling on an esp_timer
constexpr uint32_t BUTTON_DEBOUNCE_MS = 25;
constexpr uint32_t BUTTON_LONG_MS = 1500;

// ---------------------------------------------------------------- sensors
constexpr uint32_t DHT_INTERVAL_MS = 2500;   // DHT11 must not be read faster than this
constexpr uint32_t DHT_FIRST_READ_MS = 1500; // sensor needs ~1 s after power-up
constexpr uint32_t DHT_START_LOW_MS = 20;    // host start pulse (>= 18 ms), non-blocking
constexpr uint32_t DHT_MAX_BUSY_US = 5800;   // hard cap on the busy-wait frame read
constexpr uint32_t DHT_ONE_THRESHOLD_US = 48;// high pulse longer than this = 1 bit
constexpr uint32_t DHT_STALE_MS = 12000;     // envValid drops if no good frame for this long
constexpr uint32_t LDR_INTERVAL_MS = 100;
constexpr uint8_t LDR_SAMPLES = 8;

// ---------------------------------------------------------------- fault bits (faults())
constexpr uint16_t FAULT_SERVO_ATTACH = 1u << 0;
constexpr uint16_t FAULT_LIGHT_ATTACH = 1u << 1;
constexpr uint16_t FAULT_BUZZER_ATTACH = 1u << 2;
constexpr uint16_t FAULT_ENCODER_TIMER = 1u << 3;  // fell back to polling from poll()

// ---------------------------------------------------------------- API
enum class Presence : uint8_t { Empty = 0, Still = 1, Moving = 2, Unknown = 3 };

struct Command {            // what to show; call apply() whenever it changes or every loop
  Presence presence;
  bool roomOn;              // lights + air-con on
  bool pirOn;               // the simulated motion-only sensor's lamp
  bool pirWrong;            // it switched off on a person
  float ripple;             // 0..1 needle level
  float breathBpm;          // 0 if unknown
};

struct Inputs {             // returned by poll()
  int8_t encoderSteps;      // detent steps since last poll (+ clockwise)
  bool buttonPressed;       // short press event since last poll
  bool buttonLongPressed;   // long press event since last poll
  bool envValid;            // DHT11 has produced a good reading (recently)
  float tempC;
  float humidity;
  uint16_t light;           // 0..4095 averaged ADC
};

void begin();
void apply(const Command &cmd);
Inputs poll();              // call every loop(); services servos, fades, buzzer, encoder, sensors
void chirpCalibration();
void setMuted(bool muted);
void selfTest();            // starts a non-blocking sweep of every output (advanced inside poll())
bool selfTestRunning();
uint16_t faults();          // FAULT_* bits; 0 = all peripherals attached

}  // namespace room
