// Compile-only check (core 4.0.0, ESP32-S3) of the calls and serial contract in the build plan.
// Not uploaded, not run. Pins: light 4,5,6,7; fin servos 11,12,13,14; button 16; on-board light 38.
#include <Arduino.h>
#include <Preferences.h>
#include "esp_system.h"

const uint8_t N = 4;
const uint8_t LIGHT_PIN[N] = {4, 5, 6, 7};
const uint8_t SERVO_PIN[N] = {11, 12, 13, 14};
const uint8_t BTN_PIN = 16, RGB_PIN = 38;
bool fitted[N] = {true, false, false, false};  // zones with a servo fitted; start with zone 1 (the test bay)

Preferences prefs;
int shutUs[N] = {1000, 1000, 1000, 1000}, openUs[N] = {2000, 2000, 2000, 2000};
int rawDark[N] = {300, 300, 300, 300}, rawBright[N] = {3000, 3000, 3000, 3000};
int rawNow[N], lightNow[N];
float fin[N] = {0, 0, 0, 0}, manTarget[N] = {0, 0, 0, 0};
char mode_[N] = {'o', 'o', 'o', 'o'};          // o = occ, e = empty, m = man
const char *state[N] = {"off", "off", "off", "off"};
int lastDir[N] = {0, 0, 0, 0};
uint32_t holdUntil[N] = {0, 0, 0, 0};
int bandLo = 35, bandHi = 65;
bool btnRest = HIGH, btnHeld = false;
uint32_t lastModeCmd = 0, lastReport = 0, lastSlot = 0;
uint8_t slot = 0;
char line[64];
uint8_t lineLen = 0;

uint32_t usToDuty(int us) { return (uint32_t)constrain(us, 500, 2400) * 16384UL / 20000UL; }  // 1000 -> 819, 2000 -> 1638
void writeFin(uint8_t i) { ledcWrite(SERVO_PIN[i], usToDuty(shutUs[i] + (int)((openUs[i] - shutUs[i]) * fin[i] / 100.0f))); }
const char *modeName(char m) { return m == 'e' ? "empty" : m == 'm' ? "man" : "occ"; }

int readRaw(uint8_t pin) { uint32_t s = 0; for (int k = 0; k < 16; k++) s += analogRead(pin); return s / 16; }

void loadSaved() {
  prefs.begin("fins", false);
  bandLo = prefs.getInt("lo", bandLo); bandHi = prefs.getInt("hi", bandHi);
  prefs.getBytes("shut", shutUs, sizeof(shutUs)); prefs.getBytes("open", openUs, sizeof(openUs));
  prefs.getBytes("dark", rawDark, sizeof(rawDark)); prefs.getBytes("bright", rawBright, sizeof(rawBright));
}
void saveAll() {
  prefs.putInt("lo", bandLo); prefs.putInt("hi", bandHi);
  prefs.putBytes("shut", shutUs, sizeof(shutUs)); prefs.putBytes("open", openUs, sizeof(openUs));
  prefs.putBytes("dark", rawDark, sizeof(rawDark)); prefs.putBytes("bright", rawBright, sizeof(rawBright));
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  pinMode(BTN_PIN, INPUT_PULLUP);
  loadSaved();
  for (uint8_t i = 0; i < N; i++) {
    analogSetPinAttenuation(LIGHT_PIN[i], ADC_11db);
    if (fitted[i]) { ledcAttach(SERVO_PIN[i], 50, 14); writeFin(i); delay(300); }  // start servos one at a time (delay is fine in setup)
  }
  btnRest = digitalRead(BTN_PIN);               // resting level, so either button polarity works
  rgbLedWrite(RGB_PIN, 0, 20, 0);
  Serial.printf("{\"ev\":\"boot\",\"fw\":\"fins-1\",\"reason\":%d}\n", (int)esp_reset_reason());
}

void reply(bool ok, const char *cmd) { Serial.printf("{\"ev\":\"%s\",\"cmd\":\"%s\"}\n", ok ? "ack" : "err", cmd); }

void handle(char *cmd) {
  char who[8], what[8]; int a, b, c; bool ok = false;
  if (sscanf(cmd, "mode %7s %7s", who, what) == 2) {
    char m = !strcmp(what, "occ") ? 'o' : !strcmp(what, "empty") ? 'e' : !strcmp(what, "man") ? 'm' : 0;
    int z = atoi(who);
    if (m && (!strcmp(who, "all") || (z >= 1 && z <= N))) {
      for (uint8_t i = 0; i < N; i++) if (z == 0 || z == i + 1) { mode_[i] = m; manTarget[i] = fin[i]; }
      lastModeCmd = millis(); ok = true;
    }
  } else if (sscanf(cmd, "fin %7s %d", who, &a) == 2) {
    int z = atoi(who);
    if (!strcmp(who, "all") || (z >= 1 && z <= N)) {
      for (uint8_t i = 0; i < N; i++) if (z == 0 || z == i + 1) { mode_[i] = 'm'; manTarget[i] = constrain(a, 0, 100); }
      ok = true;
    }
  } else if (!strcmp(cmd, "cal dark")) { for (uint8_t i = 0; i < N; i++) rawDark[i] = rawNow[i]; ok = true; }
  else if (sscanf(cmd, "cal bright %d", &a) == 1 && a >= 1 && a <= N) { rawBright[a - 1] = rawNow[a - 1]; ok = true; }
  else if (sscanf(cmd, "trim %d %d %d", &a, &b, &c) == 3 && a >= 1 && a <= N) { shutUs[a - 1] = b; openUs[a - 1] = c; writeFin(a - 1); ok = true; }
  else if (sscanf(cmd, "band %d %d", &a, &b) == 2 && a < b) { bandLo = a; bandHi = b; ok = true; }
  else if (!strcmp(cmd, "save")) { saveAll(); ok = true; }
  reply(ok, cmd);
}

void stepFin(uint8_t i) {                        // one fin per 75 ms slot: each fin decides every 300 ms
  rawNow[i] = readRaw(LIGHT_PIN[i]);
  int span = rawBright[i] - rawDark[i]; if (span == 0) span = 1;
  lightNow[i] = constrain(100L * (rawNow[i] - rawDark[i]) / span, 0, 100);
  if (!fitted[i]) { state[i] = "off"; return; }
  float before = fin[i];
  if (btnHeld) { fin[i] = 100; state[i] = "open"; }
  else if (mode_[i] == 'e') { fin[i] = max(0.0f, fin[i] - 10); state[i] = fin[i] > 0 ? "move" : "shut"; }
  else if (mode_[i] == 'm') { fin[i] += constrain(manTarget[i] - fin[i], -10.0f, 10.0f); state[i] = "man"; }
  else {
    int dir = lightNow[i] > bandHi ? -1 : lightNow[i] < bandLo ? 1 : 0;
    int far = dir < 0 ? lightNow[i] - bandHi : bandLo - lightNow[i];
    if (dir == 0) state[i] = "in";
    else if (millis() < holdUntil[i]) state[i] = "move";
    else {
      if (lastDir[i] != 0 && dir != lastDir[i]) { holdUntil[i] = millis() + 600; lastDir[i] = dir; return; }
      lastDir[i] = dir;
      fin[i] = constrain(fin[i] + dir * (far > 15 ? 5 : 2), 0.0f, 100.0f);
      state[i] = (fin[i] == before) ? (dir < 0 ? "high" : "low") : "move";
    }
  }
  if (fin[i] != before) writeFin(i);
}

void loop() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n' || ch == '\r') { if (lineLen) { line[lineLen] = 0; handle(line); lineLen = 0; } }
    else if (lineLen < sizeof(line) - 1) line[lineLen++] = ch;
  }
  btnHeld = (digitalRead(BTN_PIN) != btnRest);
  uint32_t now = millis();
  if (now - lastModeCmd > 10000) for (uint8_t i = 0; i < N; i++) if (mode_[i] == 'e') mode_[i] = 'o';  // laptop silent: reopen
  if (now - lastSlot >= 75) { lastSlot = now; stepFin(slot); slot = (slot + 1) % N; }
  if (now - lastReport >= 200) {
    lastReport = now;
    Serial.printf("{\"t\":%lu,\"light\":[%d,%d,%d,%d],\"raw\":[%d,%d,%d,%d],\"fin\":[%d,%d,%d,%d],"
                  "\"mode\":[\"%s\",\"%s\",\"%s\",\"%s\"],\"state\":[\"%s\",\"%s\",\"%s\",\"%s\"],\"lo\":%d,\"hi\":%d,\"btn\":%d}\n",
                  (unsigned long)now, lightNow[0], lightNow[1], lightNow[2], lightNow[3], rawNow[0], rawNow[1], rawNow[2], rawNow[3],
                  (int)fin[0], (int)fin[1], (int)fin[2], (int)fin[3],
                  modeName(mode_[0]), modeName(mode_[1]), modeName(mode_[2]), modeName(mode_[3]),
                  state[0], state[1], state[2], state[3], bandLo, bandHi, btnHeld ? 1 : 0);
  }
}
