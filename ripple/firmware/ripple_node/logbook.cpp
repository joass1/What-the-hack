#include "logbook.h"

#include <LittleFS.h>

namespace logbook {

namespace {

constexpr char PATH[] = "/ripple_log.bin";
constexpr uint8_t SECONDS_PER_MINUTE = 60;
constexpr uint8_t LABELS = 4;

bool gMounted = false;
bool gOn = false;
uint16_t gMinute = 0;
uint8_t gSecond = 0;
uint8_t gLabelSeconds[LABELS] = {};
uint8_t gRoomOnSeconds = 0;
bool gEnvSeen = false;
float gTempSum = 0;
uint32_t gHumiditySum = 0;
uint32_t gLightSum = 0;
uint8_t gEnvCount = 0;

void resetMinute() {
  memset(gLabelSeconds, 0, sizeof(gLabelSeconds));
  gRoomOnSeconds = 0;
  gSecond = 0;
  gEnvSeen = false;
  gTempSum = 0;
  gHumiditySum = 0;
  gLightSum = 0;
  gEnvCount = 0;
}

bool append(const Record &record) {
  File file = LittleFS.open(PATH, FILE_APPEND);
  if (!file) return false;
  const size_t written = file.write((const uint8_t *)&record, sizeof(record));
  file.close();
  return written == sizeof(record);
}

Record buildRecord() {
  Record r = {};
  r.minute = gMinute;
  r.emptyS = gLabelSeconds[0];
  r.stillS = gLabelSeconds[1];
  r.movingS = gLabelSeconds[2];
  r.unknownS = gLabelSeconds[3];
  r.roomOnS = gRoomOnSeconds;
  r.tempC = gEnvCount ? (int8_t)lroundf(gTempSum / gEnvCount) : TEMP_UNKNOWN;
  r.humidity = gEnvCount ? (uint8_t)(gHumiditySum / gEnvCount) : 0;
  r.light = gEnvCount ? (uint8_t)min((uint32_t)255, gLightSum / gEnvCount / 16) : 0;
  return r;
}

}  // namespace

bool begin() {
  if (!gMounted) gMounted = LittleFS.begin(true);     // true: format if it has never been used
  return gMounted;
}

bool isOn() { return gOn; }

void setOn(bool on) {
  if (on && !begin()) return;
  if (on && !gOn) {
    gMinute = (uint16_t)records();                    // carry on after a power cut
    resetMinute();
  }
  gOn = on;
}

void tick(uint8_t label, bool roomOn, bool envValid, float tempC, uint8_t humidity, uint16_t light) {
  if (!gOn) return;
  gLabelSeconds[label < LABELS ? label : LABELS - 1]++;
  if (roomOn) gRoomOnSeconds++;
  if (envValid) {
    gTempSum += tempC;
    gHumiditySum += humidity;
    gLightSum += light;
    gEnvCount++;
  }
  if (++gSecond < SECONDS_PER_MINUTE) return;
  append(buildRecord());
  gMinute++;
  resetMinute();
}

void dump(Print &out) {
  if (!begin()) return;
  File file = LittleFS.open(PATH, FILE_READ);
  if (!file) return;
  Record r;
  while (file.read((uint8_t *)&r, sizeof(r)) == sizeof(r)) {
    out.printf("L,%u,%u,%u,%u,%u,%d,%u,%u,%u\n", r.minute, r.emptyS, r.stillS, r.movingS, r.unknownS,
               r.tempC, r.humidity, r.light * 16, r.roomOnS);
  }
  file.close();
}

bool clear() {
  if (!begin()) return false;
  gMinute = 0;
  resetMinute();
  return !LittleFS.exists(PATH) || LittleFS.remove(PATH);
}

uint32_t records() {
  if (!begin()) return 0;
  File file = LittleFS.open(PATH, FILE_READ);
  if (!file) return 0;
  const uint32_t count = file.size() / sizeof(Record);
  file.close();
  return count;
}

}  // namespace logbook
