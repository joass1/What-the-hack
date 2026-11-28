// ir_test.ino - bring-up sketch for the ir_remote module (ESP32-S3-DevKitC-1).
//
// Serial 115200, one command per line:
//   learn off | learn on | send off | send on | clear off | clear on
//   status | dump off | dump on | help
// BOOT button: tap = send OFF, hold 1.5 s = learn OFF, hold 4 s = learn ON
//   (the action happens when you let go; the LED shows which one you reached).
// LED: blue pulsing = learning, green = learned, red = timeout / nothing stored,
//   white = sent.
#include <ctype.h>
#include <stdio.h>
#include <string.h>

#include "ir_remote.h"

namespace {

constexpr uint32_t kBaud = 115200;
constexpr uint8_t kLedPin = 38;   // on-board RGB LED (DevKitC-1 v1.1)
constexpr uint8_t kBootPin = 0;   // BOOT button, active LOW
constexpr uint32_t kDebounceMs = 30;
constexpr uint32_t kHoldLearnOffMs = 1500;
constexpr uint32_t kHoldLearnOnMs = 4000;
constexpr uint32_t kFlashMs = 500;
constexpr uint32_t kLedFrameMs = 20;
constexpr uint32_t kPulsePeriodMs = 1200;
constexpr uint8_t kLedMax = 40;   // keep the LED comfortable to look at
constexpr uint8_t kLedMin = 2;
constexpr size_t kLineMax = 32;

using irremote::Event;
using irremote::Slot;

struct Rgb {
  uint8_t r, g, b;
  bool operator==(const Rgb& o) const { return r == o.r && g == o.g && b == o.b; }
};

constexpr Rgb kBlack{0, 0, 0};
constexpr Rgb kGreen{0, kLedMax, 0};
constexpr Rgb kRed{kLedMax, 0, 0};
constexpr Rgb kWhite{kLedMax, kLedMax, kLedMax};
constexpr Rgb kHintOff{0, 0, kLedMax};         // held past 1.5 s: release = learn OFF
constexpr Rgb kHintOn{0, kLedMax, kLedMax};    // held past 4 s: release = learn ON

struct Button {
  bool rawPressed;
  bool pressed;
  uint32_t changedMs;
  uint32_t pressedAtMs;
};

Button gButton{false, false, 0, 0};
Rgb gFlashColor = kBlack;
uint32_t gFlashUntilMs = 0;
uint32_t gLastLedMs = 0;
Rgb gLedShown{1, 1, 1};  // forces the first write
Slot gSendSlot = Slot::Off;
char gLine[kLineMax + 1];
size_t gLineLen = 0;
bool gLineTooLong = false;

const char* slotName(Slot s) { return s == Slot::On ? "on" : "off"; }

bool parseSlot(const char* text, Slot& out) {
  if (strcmp(text, "off") == 0) { out = Slot::Off; return true; }
  if (strcmp(text, "on") == 0) { out = Slot::On; return true; }
  return false;
}

void flash(const Rgb& c) {
  gFlashColor = c;
  gFlashUntilMs = millis() + kFlashMs;
}

// ---- JSON output -------------------------------------------------------------
void printEvent(const char* what, Slot s, bool withLen) {
  Serial.printf("{\"ev\":\"ir\",\"what\":\"%s\",\"slot\":\"%s\"", what, slotName(s));
  if (withLen) {
    Serial.printf(",\"len\":%u,\"saved\":%s", irremote::length(s), irremote::saved(s) ? "true" : "false");
  }
  Serial.println("}");
}

void printError(const char* msg) {
  Serial.printf("{\"ev\":\"ir\",\"what\":\"error\",\"msg\":\"%s\"}\n", msg);
}

void printStatus() {
  Serial.printf(
    "{\"ev\":\"ir\",\"what\":\"status\",\"off\":%u,\"off_saved\":%s,\"on\":%u,\"on_saved\":%s,"
    "\"learning\":%s,\"learn_slot\":\"%s\"}\n",
    irremote::length(Slot::Off), irremote::saved(Slot::Off) ? "true" : "false", irremote::length(Slot::On),
    irremote::saved(Slot::On) ? "true" : "false", irremote::learning() ? "true" : "false",
    slotName(irremote::learnSlot()));
}

void printDump(Slot s) {
  const uint16_t n = irremote::length(s);
  if (n == 0) {
    printEvent("nothing_stored", s, false);
    return;
  }
  for (uint16_t i = 0; i < n; i++) {
    if (i > 0) Serial.print(',');
    Serial.print(irremote::duration(s, i));
  }
  Serial.println();
}

void printHelp() {
  Serial.println("commands: learn off|on, send off|on, clear off|on, dump off|on, status, help");
  Serial.println("BOOT: tap = send off, hold 1.5 s = learn off, hold 4 s = learn on (act on release)");
}

// ---- Actions -----------------------------------------------------------------
void doSend(Slot s) {
  gSendSlot = s;
  const bool hadCode = irremote::has(s);
  if (!irremote::send(s) && hadCode) {
    printEvent("send_failed", s, false);  // stored, but the RMT transmitter refused
    flash(kRed);
  }
}

void doClear(Slot s) {
  irremote::clear(s);
  printEvent("cleared", s, false);
}

void handleSlotCommand(const char* verb, Slot s) {
  if (strcmp(verb, "learn") == 0) irremote::startLearn(s);
  else if (strcmp(verb, "send") == 0) doSend(s);
  else if (strcmp(verb, "clear") == 0) doClear(s);
  else if (strcmp(verb, "dump") == 0) printDump(s);
  else printError("unknown command, type help");
}

void handleCommand(const char* line) {
  char verb[8] = {0};
  char arg[8] = {0};
  const int fields = sscanf(line, "%7s %7s", verb, arg);
  if (fields < 1) return;
  if (strcmp(verb, "help") == 0) { printHelp(); return; }
  if (strcmp(verb, "status") == 0) { printStatus(); return; }
  Slot s;
  if (fields < 2 || !parseSlot(arg, s)) {
    printError("expected: <learn|send|clear|dump> <off|on>");
    return;
  }
  handleSlotCommand(verb, s);
}

// ---- Services (all non-blocking) ---------------------------------------------
void serviceSerial() {
  while (Serial.available() > 0) {
    const char c = static_cast<char>(Serial.read());
    if (c == '\r' || c == '\n') {
      gLine[gLineLen] = '\0';
      if (gLineTooLong) printError("line too long");
      else if (gLineLen > 0) handleCommand(gLine);
      gLineLen = 0;
      gLineTooLong = false;
    } else if (gLineLen < kLineMax) {
      gLine[gLineLen++] = static_cast<char>(tolower(static_cast<unsigned char>(c)));
    } else {
      gLineTooLong = true;
    }
  }
}

void onRelease(uint32_t heldMs) {
  if (heldMs >= kHoldLearnOnMs) irremote::startLearn(Slot::On);
  else if (heldMs >= kHoldLearnOffMs) irremote::startLearn(Slot::Off);
  else doSend(Slot::Off);
}

void serviceButton(uint32_t now) {
  const bool raw = digitalRead(kBootPin) == LOW;
  if (raw != gButton.rawPressed) {
    gButton.rawPressed = raw;
    gButton.changedMs = now;
  }
  if (raw == gButton.pressed || now - gButton.changedMs < kDebounceMs) return;
  gButton.pressed = raw;
  if (raw) {
    gButton.pressedAtMs = now;
  } else {
    onRelease(now - gButton.pressedAtMs);
  }
}

void serviceEvents() {
  const Event e = irremote::poll();
  const Slot learnSlot = irremote::learnSlot();
  switch (e) {
    case Event::LearnStarted: printEvent("learn_started", learnSlot, false); break;
    case Event::Learned: printEvent("learned", learnSlot, true); flash(kGreen); break;
    case Event::LearnTimeout: printEvent("learn_timeout", learnSlot, false); flash(kRed); break;
    case Event::Sent: printEvent("sent", gSendSlot, true); flash(kWhite); break;
    case Event::NothingStored: printEvent("nothing_stored", gSendSlot, false); flash(kRed); break;
    case Event::None: break;
  }
}

Rgb pulseBlue(uint32_t now) {
  const uint32_t half = kPulsePeriodMs / 2;
  const uint32_t phase = now % kPulsePeriodMs;
  const uint32_t ramp = phase < half ? phase : kPulsePeriodMs - phase;
  const uint8_t level = static_cast<uint8_t>(kLedMin + ramp * (kLedMax - kLedMin) / half);
  return Rgb{0, 0, level};
}

Rgb pickColor(uint32_t now) {
  if (static_cast<int32_t>(gFlashUntilMs - now) > 0) return gFlashColor;
  if (gButton.pressed) {
    const uint32_t held = now - gButton.pressedAtMs;
    if (held >= kHoldLearnOnMs) return kHintOn;
    if (held >= kHoldLearnOffMs) return kHintOff;
  }
  if (irremote::learning()) return pulseBlue(now);
  return kBlack;
}

void serviceLed(uint32_t now) {
  if (now - gLastLedMs < kLedFrameMs) return;
  gLastLedMs = now;
  const Rgb c = pickColor(now);
  if (c == gLedShown) return;
  rgbLedWrite(kLedPin, c.r, c.g, c.b);
  gLedShown = c;
}

}  // namespace

void setup() {
  Serial.begin(kBaud);
  pinMode(kBootPin, INPUT_PULLUP);
  irremote::begin();
  Serial.printf("{\"ev\":\"ir\",\"what\":\"boot\",\"off\":%u,\"on\":%u}\n", irremote::length(Slot::Off),
                irremote::length(Slot::On));
  printHelp();
}

void loop() {
  const uint32_t now = millis();
  serviceSerial();
  serviceButton(now);
  serviceEvents();
  serviceLed(now);
}
