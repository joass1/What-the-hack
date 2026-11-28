// room_internal.h - private interfaces between the room_*.cpp files. Not for sketches.
#pragma once
#include "room_io.h"

namespace room {
namespace detail {

struct Rgb {
  float r, g, b;  // perceptual 0..1, gamma is applied at the output
};

enum class Scene : uint8_t { Off, Warm, Breathe, BluePulse, Solid };

// Everything the outputs should show this instant. Built from a Command, or by the self-test.
struct Frame {
  Scene scene;
  Rgb solid;        // used when scene == Solid
  float breathBpm;
  bool louvreOpen;
  float gauge;      // 0..1
  bool pirLamp;
  bool pirBlink;
  bool rippleLamp;
  bool relay;
};

struct Note {
  uint16_t hz;  // 0 = rest
  uint16_t ms;
};

void addFault(uint16_t bit);

// room_servo.cpp
void servoBegin();
void servoSetTargets(bool louvreOpen, float gaugeLevel);
void servoUpdate(uint32_t nowMs);

// room_light.cpp
void lightBegin();
void lightSetScene(Scene scene, const Rgb &solid, float breathBpm);
void lightUpdate(uint32_t nowMs);
Rgb lightCurrent();

// room_buzzer.cpp
void buzzerBegin();
void buzzerPlay(const Note *notes, uint8_t count);  // replaces anything playing
void buzzerSetMuted(bool muted);
void buzzerUpdate(uint32_t nowMs);

// room_inputs.cpp (encoder, button, photoresistor)
void inputsBegin();
void inputsUpdate(uint32_t nowMs);
void inputsCollect(Inputs &out);

// room_dht.cpp
void dhtBegin();
void dhtUpdate(uint32_t nowMs);
void dhtCollect(Inputs &out, uint32_t nowMs);

// room_selftest.cpp
void selfTestStart(uint32_t nowMs);
bool selfTestFrame(uint32_t nowMs, Frame &out);  // false when no test is running
bool selfTestActive();

}  // namespace detail
}  // namespace room
