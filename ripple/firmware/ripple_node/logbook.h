// A minute-by-minute diary kept in the board's own flash, so a sensor left
// on a phone charger overnight can answer one question in the morning:
// "for how long was this room lit and cooled with nobody in it?"
//
// One 10-byte record per minute (a day is about 14 kB).
#pragma once

#include <Arduino.h>

namespace logbook {

constexpr int8_t TEMP_UNKNOWN = 127;

struct __attribute__((packed)) Record {
  uint16_t minute;       // minutes since logging was switched on
  uint8_t emptyS;        // seconds in each verdict during this minute
  uint8_t stillS;
  uint8_t movingS;
  uint8_t unknownS;
  int8_t tempC;          // TEMP_UNKNOWN when the room board was not heard
  uint8_t humidity;
  uint8_t light;         // light sensor reading / 16
  uint8_t roomOnS;       // seconds Ripple kept the room switched on
};

// Mounts the flash file system (formats it the first time). False on failure.
bool begin();
bool isOn();
void setOn(bool on);
// Call once a second with the current verdict (0 empty, 1 still, 2 moving, 3 unknown).
void tick(uint8_t label, bool roomOn, bool envValid, float tempC, uint8_t humidity, uint16_t light);
// Print every record as "L,minute,empty,still,moving,unknown,temp,hum,light,room_on".
void dump(Print &out);
bool clear();
uint32_t records();

}  // namespace logbook
