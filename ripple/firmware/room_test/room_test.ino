// room_test.ino - bring-up tool for the Ripple model room.
// Serial Monitor: 115200 baud, line ending "Newline". Type `help`.
// Prints one JSON status line per second and one JSON line per knob/button event.
// Knob: turning moves the gauge needle (5% per click). Short press: tick sound.
// Long press (1.5 s): self-test sweep.
#include "room_io.h"

namespace {

constexpr uint32_t STATUS_MS = 1000;
constexpr uint8_t CMD_LINE_MAX = 48;
constexpr float RIPPLE_PER_STEP = 0.05f;

room::Command cmd{room::Presence::Empty, false, false, false, 0.0f, 0.0f};
char line[CMD_LINE_MAX + 1];
uint8_t lineLen = 0;
bool lineOverflow = false;
long encPos = 0;
unsigned long btnCount = 0;
unsigned long longCount = 0;
uint32_t lastStatusMs = 0;

const char *presenceName(room::Presence p) {
  switch (p) {
    case room::Presence::Empty:  return "empty";
    case room::Presence::Still:  return "still";
    case room::Presence::Moving: return "moving";
    default:                     return "unknown";
  }
}

void printHelp() {
  Serial.println(F("# commands (end each with Enter):"));
  Serial.println(F("#   empty | still | moving | unknown   set presence (empty=room off, others=room on)"));
  Serial.println(F("#   room 0|1      lights + air-con + relay + Ripple lamp"));
  Serial.println(F("#   pir 0|1       PIR lamp       wrong 0|1  PIR lamp fast blink"));
  Serial.println(F("#   ripple 0-100  gauge needle   bpm <n>    breathing rate for 'still' (0 = 4 s)"));
  Serial.println(F("#   test          self-test sweep of every output   mute 0|1   buzzer"));
  Serial.println(F("#   help          this text"));
}

void printStatus(const room::Inputs &in) {
  Serial.print(F("{\"temp\":"));
  if (in.envValid) Serial.print(in.tempC, 1); else Serial.print(F("null"));
  Serial.print(F(",\"hum\":"));
  if (in.envValid) Serial.print(in.humidity, 1); else Serial.print(F("null"));
  Serial.printf(",\"light\":%u,\"enc\":%ld,\"btn\":%lu,\"long\":%lu", in.light, encPos, btnCount, longCount);
  Serial.printf(",\"presence\":\"%s\",\"room\":%d,\"pir\":%d,\"wrong\":%d,\"ripple\":%d,\"bpm\":%.1f",
                presenceName(cmd.presence), cmd.roomOn, cmd.pirOn, cmd.pirWrong,
                (int)(cmd.ripple * 100.0f + 0.5f), cmd.breathBpm);
  Serial.printf(",\"test\":%d,\"faults\":%u}\n", room::selfTestRunning(), room::faults());
}

void handleInputs(const room::Inputs &in) {
  if (in.encoderSteps != 0) {
    encPos += in.encoderSteps;
    cmd.ripple = constrain(cmd.ripple + in.encoderSteps * RIPPLE_PER_STEP, 0.0f, 1.0f);
    room::apply(cmd);
    Serial.printf("{\"event\":\"enc\",\"steps\":%d,\"enc\":%ld,\"ripple\":%d}\n", in.encoderSteps, encPos,
                  (int)(cmd.ripple * 100.0f + 0.5f));
  }
  if (in.buttonPressed) {
    btnCount++;
    room::chirpCalibration();
    Serial.printf("{\"event\":\"btn\",\"btn\":%lu}\n", btnCount);
  }
  if (in.buttonLongPressed) {
    longCount++;
    room::selfTest();
    Serial.printf("{\"event\":\"long\",\"long\":%lu}\n", longCount);
  }
}

// Parses "0" or "1" only. Returns false for anything else.
bool parseBool(const char *arg, bool &out) {
  if (arg == nullptr || arg[1] != '\0' || (arg[0] != '0' && arg[0] != '1')) return false;
  out = arg[0] == '1';
  return true;
}

// Parses a whole decimal number in [lo, hi].
bool parseNumber(const char *arg, float lo, float hi, float &out) {
  if (arg == nullptr || *arg == '\0') return false;
  char *end = nullptr;
  const float v = strtof(arg, &end);
  if (end == arg || *end != '\0' || !(v >= lo && v <= hi)) return false;
  out = v;
  return true;
}

bool setPresence(const char *word) {
  static const room::Presence ALL[] = {room::Presence::Empty, room::Presence::Still, room::Presence::Moving,
                                       room::Presence::Unknown};
  for (room::Presence p : ALL) {
    if (strcmp(word, presenceName(p)) != 0) continue;
    cmd.presence = p;
    cmd.roomOn = p != room::Presence::Empty;  // unknown keeps the room on (fail safe)
    return true;
  }
  return false;
}

bool setFlag(const char *word, const char *arg) {
  bool v = false;
  if (!parseBool(arg, v)) return false;
  if (strcmp(word, "room") == 0) cmd.roomOn = v;
  else if (strcmp(word, "pir") == 0) cmd.pirOn = v;
  else if (strcmp(word, "wrong") == 0) cmd.pirWrong = v;
  else if (strcmp(word, "mute") == 0) room::setMuted(v);
  else return false;
  return true;
}

// Returns false if the command was not understood or its argument was invalid.
bool runCommand(const char *word, const char *arg) {
  float v = 0.0f;
  if (arg == nullptr && setPresence(word)) return true;
  if (strcmp(word, "help") == 0) { printHelp(); return true; }
  if (strcmp(word, "test") == 0) { room::selfTest(); return true; }
  if (strcmp(word, "ripple") == 0) {
    if (!parseNumber(arg, 0.0f, 100.0f, v)) return false;
    cmd.ripple = v / 100.0f;
    return true;
  }
  if (strcmp(word, "bpm") == 0) {
    if (!parseNumber(arg, 0.0f, 60.0f, v)) return false;
    cmd.breathBpm = v;
    return true;
  }
  return setFlag(word, arg);
}

void handleLine(char *text) {
  char *word = strtok(text, " \t");
  if (word == nullptr) return;  // blank line
  char *arg = strtok(nullptr, " \t");
  for (char *p = word; *p; p++) *p = (char)tolower((unsigned char)*p);
  if (strtok(nullptr, " \t") != nullptr || !runCommand(word, arg)) {
    Serial.printf("{\"error\":\"bad command '%s' - type help\"}\n", word);
    return;
  }
  room::apply(cmd);
  Serial.printf("{\"ok\":\"%s%s%s\"}\n", word, arg ? " " : "", arg ? arg : "");
}

// Non-blocking: consumes only the bytes already received.
void readSerial() {
  while (Serial.available() > 0) {
    const char ch = (char)Serial.read();
    if (ch == '\r' || ch == '\n') {
      line[lineLen] = '\0';
      if (lineOverflow) Serial.println(F("{\"error\":\"line too long\"}"));
      else if (lineLen > 0) handleLine(line);
      lineLen = 0;
      lineOverflow = false;
    } else if (lineLen < CMD_LINE_MAX) {
      line[lineLen++] = ch;
    } else {
      lineOverflow = true;
    }
  }
}

}  // namespace

void setup() {
  Serial.begin(115200);
  room::begin();
  room::apply(cmd);
  Serial.println(F("# Ripple room_test ready"));
  if (room::faults() != 0) Serial.printf("{\"error\":\"peripheral attach faults 0x%02x\"}\n", room::faults());
  printHelp();
}

void loop() {
  const room::Inputs in = room::poll();
  handleInputs(in);
  readSerial();
  if (millis() - lastStatusMs >= STATUS_MS) {
    lastStatusMs = millis();
    printStatus(in);
  }
}
