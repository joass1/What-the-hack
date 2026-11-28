// ir_remote.h - learn one infrared remote button per slot, replay it later.
//
// Records the raw mark/space timings of any 38 kHz remote (no brand decoding),
// keeps them in flash (Preferences), and replays them with the RMT transmitter
// and a 38 kHz carrier. Nothing is ever transmitted that was not learned.
//
// Target: ESP32-S3, arduino-esp32 core 4.0.0. No third-party libraries.
// Receiver: KY-022 (VS1838B-type, idles HIGH, LOW while 38 kHz light is seen).
// Emitter:  KY-005 IR LED, driven HIGH = LED on (carrier applied by RMT).
//
// Identical copies live in firmware/ir_test and firmware/ripple_node.
#pragma once

#include <stdint.h>

namespace irremote {

// ---- Pins ------------------------------------------------------------------
constexpr uint8_t kRxPin = 42;  // KY-022 "S"
constexpr uint8_t kTxPin = 47;  // KY-005 "S"

// ---- Carrier ---------------------------------------------------------------
constexpr uint32_t kCarrierHz = 38000;
constexpr float kCarrierDuty = 0.33f;

// ---- Capture limits --------------------------------------------------------
constexpr uint16_t kMaxDurations = 1200;      // stored mark/space durations (us)
constexpr uint16_t kMinEdges = 16;            // fewer edges = noise, ignored
constexpr uint32_t kFrameEndIdleUs = 120000;  // idle this long = frame over
constexpr uint32_t kMaxFrameUs = 1500000;     // whole frame cap, keeps send() < 2 s
constexpr uint32_t kLearnWindowMs = 10000;    // capture window after startLearn()
constexpr uint32_t kRxMuteAfterSendMs = 150;  // ignore our own echo after sending

// Demodulators stretch marks and shorten spaces by roughly this much; replay
// subtracts it from marks and adds it to spaces. Set to 0 to replay as captured.
constexpr uint16_t kMarkExcessUs = 50;

// ---- Flash -----------------------------------------------------------------
constexpr char kPrefsNamespace[] = "irremote";  // <= 15 chars
constexpr char kKeyOff[] = "off_v1";            // <= 15 chars
constexpr char kKeyOn[] = "on_v1";              // <= 15 chars

enum class Slot : uint8_t { Off = 0, On = 1 };
enum class Event : uint8_t { None, LearnStarted, Learned, LearnTimeout, Sent, NothingStored };

void begin();                // pins, interrupt, loads stored codes from flash
void startLearn(Slot slot);  // opens a capture window (kLearnWindowMs); non-blocking
void cancelLearn();
bool learning();
Event poll();          // call every loop(); returns each event once
bool send(Slot slot);  // replays the stored code once; blocks until sent; false if nothing stored
bool testFlash();      // ten plain 20 ms bursts for the phone-camera check (not a remote code)
bool store(Slot slot, const uint16_t* durations, uint16_t n);  // as if learned (same timing convention)
uint32_t edgeCount();   // edges seen on the receiver pin since power-on (wiring check)
bool lineIdle();        // receiver pin HIGH = no infrared light right now
bool has(Slot slot);
uint16_t length(Slot slot);  // number of stored durations (0 if none)
void clear(Slot slot);

// Extras beyond the core API (used by the bring-up sketch):
uint16_t duration(Slot slot, uint16_t index);  // stored duration in us, 0 if out of range
bool saved(Slot slot);                         // true if the stored code is also in flash
Slot learnSlot();                              // slot of the current / last learn window

}  // namespace irremote
