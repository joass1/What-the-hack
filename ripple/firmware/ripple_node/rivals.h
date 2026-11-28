// Rival presence sensors on the model room, for the head-to-head.
//
// Three ordinary kit sensors each try to answer "is someone here?" the only
// way they can: by waiting for the person to DO something. Each has its own
// lamp, which stays lit for the same timeout as the motion sensor and then
// gives up. A still, quiet person a metre away triggers none of them.
//
//   SOUND  KY-037 / KY-038 microphone module, digital pin D0
//   SHAKE  KY-002 shock (or KY-031 tap) module on the desk or chair
//   NEAR   KY-032 infrared proximity ("Avoid") module, about 2 to 30 cm
#pragma once

#include <Arduino.h>

namespace rivals {

constexpr uint8_t COUNT = 3;
constexpr uint8_t PIN_INPUT[COUNT] = {7, 15, 16};     // SOUND D0, SHAKE S, NEAR out
constexpr uint8_t PIN_LAMP[COUNT] = {13, 40, 41};     // one LED each, via 220 ohm
constexpr bool LAMP_ACTIVE_HIGH = true;
constexpr uint32_t FLASH_MS = 300;                     // how long "just triggered" lasts
constexpr uint32_t SETTLE_MS = 1500;                   // ignore inputs right after power-on

const char *name(uint8_t index);

void begin();
// Call every loop. timeoutS is how long a lamp stays on after its last trigger.
void poll(uint32_t nowMs, uint16_t timeoutS);
// Bit i set: rival i currently believes the room is occupied.
uint8_t occupiedBits();
// Bit i set: rival i was triggered within the last FLASH_MS.
uint8_t triggeredBits();

}  // namespace rivals
