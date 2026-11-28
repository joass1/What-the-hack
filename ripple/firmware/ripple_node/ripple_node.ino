// Ripple node: turns the ESP32-S3's own Wi-Fi radio into a presence sensor.
//
// Every board runs this sketch. A saved "role" decides what it does:
//   beacon  sends 100 small packets a second. Nothing else.
//   sensor  reads how each packet from the beacon was bent by the room
//           (Channel State Information), decides empty / still / moving on
//           the chip, and broadcasts the verdict.
//   room    the model room: obeys the sensor's verdict with servos, lights,
//           relay and buzzer, and sends back its knob and room readings.
//
// Core: arduino-esp32 4.0.0 (ESP-IDF 6.1). Board: ESP32-S3-DevKitC-1, UART port.
//   arduino-cli compile --fqbn esp32:esp32:esp32s3 ripple/firmware/ripple_node
// Serial: 921600 baud. Type "help".

#include <Preferences.h>

#include "detect.h"
#include "ir_remote.h"
#include "logbook.h"
#include "radio.h"
#if __has_include("room_io.h")
#include "rivals.h"
#include "room_io.h"
#define HAVE_ROOM_IO 1
#else
#define HAVE_ROOM_IO 0
#endif

static const char *FW_VERSION = "ripple-0.7";
static const uint8_t LED_PIN = 38;                 // on-board RGB LED (v1.1 board)
static const uint32_t SERIAL_BAUD = 921600;
static const uint16_t TX_HZ_BEACON = 100;
static const uint16_t TX_HZ_OTHER = 25;
static const uint16_t MIN_LINK_HZ = 20;            // a link slower than this is not used
static const uint32_t LINK_SILENT_MS = 1500;
static const uint8_t LINK_BAD_SECONDS = 3;         // drop a link only after this many slow seconds
static const uint32_t PEER_PACKET_FRESH_MS = 3000;
static const uint32_t DET_PERIOD_MS = 100;         // verdict line at 10 Hz
static const float RIPPLE_FULL_SCALE = 2.5f;       // motion ratio that pins the needle
static const uint8_t CLIP_LEVEL = 127;
static const uint16_t PIR_TIMEOUTS_S[] = {5, 10, 20, 30, 60, 120, 300, 600, 900, 1800};
static const uint8_t PIR_TIMEOUT_COUNT = sizeof(PIR_TIMEOUTS_S) / sizeof(PIR_TIMEOUTS_S[0]);

enum CalState : uint8_t { CAL_NEEDED = 0, CAL_RUNNING = 1, CAL_DONE = 2 };
enum LinkKind : uint8_t { LINK_NONE = 0, LINK_PEER = 1, LINK_AMBIENT = 2 };

// ---- settings (kept across power-off with "save") ----
static radio::Settings gRadio;
static bool gRaw = true;
static bool gLogOn = false;               // keep the minute-by-minute diary in flash
static bool gIrAuto = true;               // replay learned remote codes when the room changes
static const uint8_t IR_REPEAT_MAX = 3;
static const uint32_t IR_REPEAT_GAP_MS = 1500;
static uint8_t gIrRepeat[2] = {1, 1};     // times to send OFF, ON (Epson projectors: OFF twice)
static irremote::Slot gIrPendingSlot = irremote::Slot::Off;
static uint8_t gIrPendingLeft = 0;
static uint32_t gIrPendingAt = 0;
static int8_t gIrLastRoom = -1;           // room on (1) / off (0) last time; -1 not seen yet
static bool gTxRateAuto = true;
static detect::Config gConfig;

// ---- detection state ----
static detect::Link gLink;
static detect::Baseline gBaseline;
static detect::State gState;
static CalState gCal = CAL_NEEDED;
static int gCalBinsLeft = 0;
static LinkKind gLinkKind = LINK_NONE;
static uint8_t gLinkMac[6] = {};
static uint32_t gLinkLastMs = 0;
static uint8_t gLinkBadSeconds = 0;
static uint32_t gAmbientFrames = 0;
static float gMotion = 0, gPresence = 0, gMotionRaw = 0, gShadowRaw = 0;
static bool gHaveInputs = false;
static uint32_t gClipped = 0, gFramesForRange = 0;
static uint8_t gPeakForRange = 0;
static uint8_t gBreathBpm = 0;            // told to us by the laptop, passed on to the room

// ---- room node inputs ----
static uint8_t gKnobIndex = 1;            // index into PIR_TIMEOUTS_S
static uint8_t gCalRequest = 0;
static bool gRoomFollowsPir = false;      // room obeys the motion-only sensor instead of Ripple
static uint8_t gSeenCalRequest = 0;
static bool gSeenRoom = false;
static uint16_t gSeenKnobS = 0;

static Preferences prefs;
static char gCmd[64];
static uint8_t gCmdLen = 0;

// ---------- small helpers ----------
static size_t base64Encode(const uint8_t *in, size_t n, char *out) {
  static const char T[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  size_t o = 0;
  for (size_t i = 0; i < n; i += 3) {
    uint32_t v = (uint32_t)in[i] << 16;
    if (i + 1 < n) v |= (uint32_t)in[i + 1] << 8;
    if (i + 2 < n) v |= in[i + 2];
    out[o++] = T[(v >> 18) & 63];
    out[o++] = T[(v >> 12) & 63];
    out[o++] = (i + 1 < n) ? T[(v >> 6) & 63] : '=';
    out[o++] = (i + 2 < n) ? T[v & 63] : '=';
  }
  out[o] = 0;
  return o;
}

static const char *roleName(uint8_t role) {
  switch (role) {
    case radio::ROLE_BEACON: return "beacon";
    case radio::ROLE_SENSOR: return "sensor";
    case radio::ROLE_ROOM: return "room";
  }
  return "?";
}

static void applyTxRate() {
  if (gTxRateAuto) gRadio.txRateHz = gRadio.role == radio::ROLE_BEACON ? TX_HZ_BEACON : TX_HZ_OTHER;
  radio::setTxRate(gRadio.txRateHz);
}

// ---------- saved settings ----------
static void saveSettings() {
  prefs.begin("ripple", false);
  prefs.putUChar("ch", gRadio.channel);
  prefs.putUChar("role", gRadio.role);
  prefs.putUChar("group", gRadio.group);
  prefs.putBool("rauto", gTxRateAuto);
  prefs.putUShort("rate", gRadio.txRateHz);
  prefs.putBool("raw", gRaw);
  prefs.putBool("log", gLogOn);
  prefs.putBool("irauto", gIrAuto);
  prefs.putUChar("irrep0", gIrRepeat[0]);
  prefs.putUChar("irrep1", gIrRepeat[1]);
  prefs.putBool("amb", gRadio.ambient);
  prefs.putUChar("amb4", gRadio.ambientMac4);
  prefs.putUChar("amb5", gRadio.ambientMac5);
  prefs.putFloat("pir", gConfig.pirTimeoutS);
  prefs.putFloat("mf", gConfig.motionFactor);
  prefs.putFloat("sf", gConfig.shadowFactor);
  prefs.putFloat("rel", gConfig.roomReleaseS);
  prefs.end();
}

static void loadSettings() {
  prefs.begin("ripple", true);
  gRadio.channel = prefs.getUChar("ch", gRadio.channel);
  gRadio.role = (radio::Role)prefs.getUChar("role", gRadio.role);
  gRadio.group = prefs.getUChar("group", gRadio.group);
  gTxRateAuto = prefs.getBool("rauto", true);
  gRadio.txRateHz = prefs.getUShort("rate", gRadio.txRateHz);
  gRaw = prefs.getBool("raw", gRaw);
  gLogOn = prefs.getBool("log", false);
  gIrAuto = prefs.getBool("irauto", true);
  gIrRepeat[0] = constrain(prefs.getUChar("irrep0", 1), 1, IR_REPEAT_MAX);
  gIrRepeat[1] = constrain(prefs.getUChar("irrep1", 1), 1, IR_REPEAT_MAX);
  gRadio.ambient = prefs.getBool("amb", false);
  gRadio.ambientMac4 = prefs.getUChar("amb4", 0);
  gRadio.ambientMac5 = prefs.getUChar("amb5", 0);
  gConfig.pirTimeoutS = prefs.getFloat("pir", gConfig.pirTimeoutS);
  gConfig.motionFactor = prefs.getFloat("mf", gConfig.motionFactor);
  gConfig.shadowFactor = prefs.getFloat("sf", gConfig.shadowFactor);
  gConfig.roomReleaseS = prefs.getFloat("rel", gConfig.roomReleaseS);
  prefs.end();
  if (gTxRateAuto) gRadio.txRateHz = gRadio.role == radio::ROLE_BEACON ? TX_HZ_BEACON : TX_HZ_OTHER;
}

// The calibrated empty room survives power-off, tagged with the link it belongs to.
static void saveBaseline() {
  prefs.begin("ripple", false);
  prefs.putBytes("base", &gBaseline, sizeof(gBaseline));
  prefs.putBytes("basemac", gLinkMac, 6);
  prefs.end();
}

static bool loadBaselineFor(const uint8_t *linkMac) {
  uint8_t savedMac[6] = {};
  detect::Baseline saved;
  prefs.begin("ripple", true);
  const size_t n = prefs.getBytes("base", &saved, sizeof(saved));
  prefs.getBytes("basemac", savedMac, 6);
  prefs.end();
  if (n != sizeof(saved) || !saved.valid || memcmp(savedMac, linkMac, 6) != 0) return false;
  gBaseline = saved;
  return true;
}

// ---------- detection ----------
static void startCalibration() {
  gCal = CAL_RUNNING;
  gCalBinsLeft = detect::CAL_BINS;
  Serial.println("{\"ev\":\"cal\",\"state\":\"running\"}");
}

// Amplitudes of the sub-carriers that carry signal, in ascending frequency.
// Returns the count (56 for our HT beacons, 51 for access-point beacons, 0 if unusable).
static int amplitudesOf(const radio::CsiFrame &f, float *amp) {
  const int8_t *field;
  int firstNeg, firstPos, lastPos;
  if (f.len >= 256) { field = f.buf + 128; firstNeg = 36; firstPos = 1; lastPos = 28; }
  else if (f.len == 128) { field = f.buf; firstNeg = 38; firstPos = 2; lastPos = 26; }
  else return 0;
  int n = 0;
  uint8_t peak = 0;
  for (int pass = 0; pass < 2; pass++) {
    const int from = pass == 0 ? firstNeg : firstPos;
    const int to = pass == 0 ? 63 : lastPos;
    for (int slot = from; slot <= to; slot++) {
      const int a = field[2 * slot], b = field[2 * slot + 1];
      amp[n++] = sqrtf((float)(a * a + b * b));
      const uint8_t m = max(abs(a), abs(b));
      if (m > peak) peak = m;
    }
  }
  gFramesForRange++;
  if (peak >= CLIP_LEVEL) gClipped++;
  if (peak > gPeakForRange) gPeakForRange = peak;
  return n;
}

static void finishCalibration() {
  detect::Baseline built;
  if (!gLink.buildBaseline(built)) {
    gCal = CAL_NEEDED;
    Serial.println("{\"ev\":\"cal\",\"state\":\"failed\"}");
    return;
  }
  gBaseline = built;
  gCal = CAL_DONE;
  saveBaseline();
  Serial.printf("{\"ev\":\"cal\",\"state\":\"done\",\"motion\":%.4f,\"msig\":%.4f,\"shadow\":%.2f}\n",
                built.motionMean, built.motionSigma, built.shadowScale);
#if HAVE_ROOM_IO
  if (gRadio.role == radio::ROLE_ROOM) room::chirpCalibration();
#endif
}

// Called once per closed 50 ms bin of the primary link.
static void detectTick(int closedBins) {
  const float dt = min(closedBins * detect::BIN_S, 0.5f);
  if (gCal == CAL_RUNNING && (gCalBinsLeft -= closedBins) <= 0) finishCalibration();
  if (!gBaseline.valid && gCal == CAL_NEEDED && gLink.binsHeld() >= detect::CAL_BINS) {
    gLink.buildBaseline(gBaseline);          // provisional: first 10 s stand in for "empty"
  }
  gMotionRaw = gLink.motionLevel();
  gShadowRaw = gLink.shadowDistance(gBaseline);
  gHaveInputs = gBaseline.valid && gShadowRaw >= 0 && gCal != CAL_RUNNING;
  if (gHaveInputs) {
    gMotion = gMotionRaw / max(detect::motionThreshold(gBaseline, gConfig), 1e-6f);
    gPresence = gShadowRaw / max(detect::shadowThreshold(gBaseline, gConfig), 1e-6f);
  }
  gState = detect::step(gState, gHaveInputs, gMotion, gPresence, dt, gConfig);
}

static void printDet() {
  radio::Packet rp;
  uint32_t age = 0;
  const bool room = radio::latestFrom(radio::ROLE_ROOM, rp, age) && age < PEER_PACKET_FRESH_MS;
  const float calProgress = gCal == CAL_RUNNING
      ? 1.0f - (float)gCalBinsLeft / detect::CAL_BINS : (gCal == CAL_DONE ? 1.0f : 0.0f);
  Serial.printf("{\"ev\":\"det\",\"st\":%u,\"since\":%.1f,\"m\":%.3f,\"p\":%.3f,\"room\":%d,\"pir\":%d,"
                "\"pr\":%.1f,\"pw\":%d,\"tmo\":%.0f,\"cal\":%u,\"cp\":%.2f,\"es\":%.0f,\"os\":%.0f,"
                "\"fo\":%lu,\"pws\":%.0f,\"mr\":%.4f,\"sr\":%.2f,\"link\":\"%02x%02x\"",
                gState.label, gState.sinceS, gHaveInputs ? gMotion : 0.0f,
                gHaveInputs ? gPresence : 0.0f, gState.roomOn, gState.pirOn,
                gState.pirRemainingS, gState.pirWrong, gConfig.pirTimeoutS, gCal, calProgress,
                gState.emptyS, gState.occupiedS, (unsigned long)gState.falseOffs,
                gState.pirWasteS, gMotionRaw, gShadowRaw, gLinkMac[4], gLinkMac[5]);
  if (room && (rp.flags & radio::FLAG_ENV_VALID)) {
    Serial.printf(",\"tc\":%.1f,\"hu\":%u,\"li\":%u", rp.tempC10 / 10.0f, rp.humidity, rp.light);
  }
  if (room) Serial.printf(",\"rv\":%u,\"fol\":%d", rp.rivals, (rp.flags & radio::FLAG_FOLLOW_PIR) ? 1 : 0);
  Serial.println("}");
}

static void printFrame(const radio::CsiFrame &f) {
  static char b64[(radio::CSI_MAX_LEN / 3 + 1) * 4 + 4];
  base64Encode((const uint8_t *)f.buf, f.len, b64);
  Serial.printf("%c,%02x%02x,%u,%lu,%d,0,%u,%s\n", f.ambient ? 'A' : 'C', f.mac[4], f.mac[5],
                f.seq, (unsigned long)f.ms, f.rssi, f.len, b64);
}

static bool isPrimary(const radio::CsiFrame &f) {
  if (gLinkKind == LINK_PEER) return !f.ambient && memcmp(f.mac, gLinkMac, 6) == 0;
  if (gLinkKind == LINK_AMBIENT) return f.ambient;
  return false;
}

static void processFrame(const radio::CsiFrame &f) {
  if (f.ambient) {
    gAmbientFrames++;
  } else {
    const int idx = radio::findPeer(f.mac);
    if (idx >= 0) {
      radio::Peer &p = radio::peers()[idx];
      p.frames++;
      p.rssiSum += f.rssi;
      p.lastSeenMs = f.ms;
    }
  }
  if (gRadio.role == radio::ROLE_SENSOR && isPrimary(f)) {
    float amp[detect::MAX_SUB];
    const int nsub = amplitudesOf(f, amp);
    if (nsub > 0) {
      gLinkLastMs = f.ms;
      const int closed = gLink.addFrame(f.ms, amp, nsub, f.rssi);
      if (closed > 0) detectTick(closed);
    }
  }
  if (gRaw && !gRadio.sniff && Serial.availableForWrite() > 700) printFrame(f);
}

// Pick which radio link the verdict is based on: a beacon node if one is
// heard, else any Ripple node, else the chosen access point.
static void choosePrimaryLink(uint32_t ambientHz) {
  radio::Peer *peers = radio::peers();
  if (gLinkKind == LINK_PEER) {
    const int idx = radio::findPeer(gLinkMac);
    const bool healthy = idx >= 0 && peers[idx].hz >= MIN_LINK_HZ;
    gLinkBadSeconds = healthy ? 0 : gLinkBadSeconds + 1;
    if (healthy || gLinkBadSeconds < LINK_BAD_SECONDS) return;  // ride out a short stutter
  }
  int best = -1;
  for (int i = 0; i < radio::MAX_PEERS; i++) {
    if (!peers[i].used || peers[i].hz < MIN_LINK_HZ) continue;
    const bool better = best < 0
        || (peers[i].role == radio::ROLE_BEACON && peers[best].role != radio::ROLE_BEACON)
        || (peers[i].role == peers[best].role && peers[i].hz > peers[best].hz);
    if (better) best = i;
  }
  LinkKind kind = best >= 0 ? LINK_PEER : (ambientHz >= MIN_LINK_HZ ? LINK_AMBIENT : LINK_NONE);
  uint8_t mac[6] = {0, 0, 0, 0, gRadio.ambientMac4, gRadio.ambientMac5};
  if (best >= 0) memcpy(mac, peers[best].mac, 6);
  if (kind == gLinkKind && memcmp(mac, gLinkMac, 6) == 0) return;
  gLinkKind = kind;
  memcpy(gLinkMac, mac, 6);
  gLink.reset();
  gBaseline = detect::Baseline();
  loadBaselineFor(gLinkMac);      // a head start only: the boards may have moved since
  gCal = CAL_NEEDED;
  gLinkBadSeconds = 0;
  Serial.printf("{\"ev\":\"link\",\"kind\":%u,\"id\":\"%02x%02x\",\"cal\":%u}\n", kind, mac[4], mac[5], gCal);
}

// Keep the CSI numbers large enough to be precise but short of clipping.
static void autoRange() {
  if (gRadio.role != radio::ROLE_SENSOR || gFramesForRange < 20) return;
  const bool clipping = gClipped * 50 > gFramesForRange;       // more than 2 %
  if (clipping && gRadio.csiShift > radio::CSI_SHIFT_MIN) {
    radio::setCsiShift(--gRadio.csiShift);
  } else if (!clipping && gPeakForRange < 45 && gRadio.csiShift < radio::CSI_SHIFT_MAX
             && gCal != CAL_DONE) {
    radio::setCsiShift(++gRadio.csiShift);
  }
  gClipped = 0;
  gFramesForRange = 0;
  gPeakForRange = 0;
}

static void printStats() {
  static radio::Counters last = {};
  const radio::Counters now = radio::counters();
  const uint32_t ambientHz = gAmbientFrames;
  gAmbientFrames = 0;
  Serial.printf("{\"ev\":\"stat\",\"ms\":%lu,\"role\":\"%s\",\"ch\":%u,\"csi_all\":%lu,\"tx_ok\":%lu,"
                "\"tx_fail\":%lu,\"drop\":%lu,\"shift\":%u,\"amb_hz\":%lu,\"peers\":[",
                (unsigned long)millis(), roleName(gRadio.role), gRadio.channel,
                (unsigned long)(now.csiAll - last.csiAll), (unsigned long)(now.txOk - last.txOk),
                (unsigned long)(now.txFail - last.txFail), (unsigned long)now.dropped,
                gRadio.csiShift, (unsigned long)ambientHz);
  last = now;
  radio::Peer *peers = radio::peers();
  bool first = true;
  for (int i = 0; i < radio::MAX_PEERS; i++) {
    radio::Peer &p = peers[i];
    if (!p.used) continue;
    p.hz = (uint16_t)p.frames;
    p.rssi = p.frames ? (int8_t)(p.rssiSum / (int32_t)p.frames) : 0;
    Serial.printf("%s{\"id\":\"%02x%02x\",\"role\":\"%s\",\"hz\":%u,\"rssi\":%d}", first ? "" : ",",
                  p.mac[4], p.mac[5], roleName(p.role), p.hz, p.rssi);
    first = false;
    p.frames = 0;
    p.rssiSum = 0;
  }
  Serial.println("]}");
  if (gRadio.role == radio::ROLE_SENSOR) {
    choosePrimaryLink(ambientHz);
    autoRange();
  }
}

// ---------- what this node broadcasts ----------
static uint8_t rippleLevel() {
  if (!gHaveInputs) return 0;
  const float level = powf(constrain(gMotion / RIPPLE_FULL_SCALE, 0.0f, 1.0f), 0.6f);
  return (uint8_t)(255.0f * level);
}

static void fillSensorFields(radio::Packet &p) {
  p.state = gState.label;
  p.flags = (gState.roomOn ? radio::FLAG_ROOM_ON : 0) | (gState.pirOn ? radio::FLAG_PIR_ON : 0)
          | (gState.pirWrong ? radio::FLAG_PIR_WRONG : 0)
          | (gCal == CAL_RUNNING ? radio::FLAG_CALIBRATING : 0)
          | (gCal == CAL_DONE ? radio::FLAG_CALIBRATED : 0);
  p.ripple = rippleLevel();
  p.breathBpm = gBreathBpm;
  p.pirRemainingS = (uint16_t)gState.pirRemainingS;
  p.pirTimeoutS = (uint16_t)gConfig.pirTimeoutS;
}

// The sensor obeys the room node's knob (timeout) and button (teach the empty room).
static void sensorHearRoom() {
  radio::Packet rp;
  uint32_t age = 0;
  if (!radio::latestFrom(radio::ROLE_ROOM, rp, age) || age > PEER_PACKET_FRESH_MS) return;
  if (!gSeenRoom) {
    gSeenRoom = true;
    gSeenCalRequest = rp.calRequest;
  }
  if (rp.knobTimeoutS >= 2 && rp.knobTimeoutS != gSeenKnobS) {
    gSeenKnobS = rp.knobTimeoutS;                    // only a turn of the knob changes the timeout
    gConfig.pirTimeoutS = rp.knobTimeoutS;
  }
  if (rp.calRequest != gSeenCalRequest) {
    gSeenCalRequest = rp.calRequest;
    startCalibration();
  }
}

static void statusLed() {
  static uint32_t last = 0;
  if (millis() - last < 100) return;
  last = millis();
  radio::Packet sp;
  uint32_t age = 0;
  uint8_t label = gState.label;
  bool calibrating = gCal == CAL_RUNNING;
  if (gRadio.role != radio::ROLE_SENSOR) {
    const bool heard = radio::latestFrom(radio::ROLE_SENSOR, sp, age) && age < PEER_PACKET_FRESH_MS;
    label = heard ? sp.state : (uint8_t)detect::UNKNOWN;
    calibrating = heard && (sp.flags & radio::FLAG_CALIBRATING);
  }
  if (calibrating) { rgbLedWrite(LED_PIN, (millis() / 250) % 2 ? 24 : 0, 0, 24); return; }
  switch (label) {
    case detect::EMPTY: rgbLedWrite(LED_PIN, 0, 10, 2); break;
    case detect::STILL: rgbLedWrite(LED_PIN, 30, 14, 0); break;
    case detect::MOVING: rgbLedWrite(LED_PIN, 40, 30, 16); break;
    default: rgbLedWrite(LED_PIN, 0, 0, 12); break;
  }
}

// ---------- room role ----------
#if HAVE_ROOM_IO
static void roomLoop() {
  const room::Inputs in = room::poll();
  if (in.encoderSteps != 0) {
    gKnobIndex = (uint8_t)constrain((int)gKnobIndex + in.encoderSteps, 0, PIR_TIMEOUT_COUNT - 1);
    Serial.printf("{\"ev\":\"knob\",\"timeout_s\":%u}\n", PIR_TIMEOUTS_S[gKnobIndex]);
  }
  if (in.buttonLongPressed) {
    gCalRequest++;
    room::chirpCalibration();
    Serial.println("{\"ev\":\"button\",\"action\":\"teach\"}");
  }
  if (in.buttonPressed) {
    // A short press hands the room (relay, lights, louvre) to the motion-only
    // sensor, or back to Ripple, so a still visitor can feel the difference.
    gRoomFollowsPir = !gRoomFollowsPir;
    room::chirpCalibration();
    Serial.printf("{\"ev\":\"button\",\"action\":\"follow\",\"who\":\"%s\"}\n",
                  gRoomFollowsPir ? "motion" : "ripple");
  }
  radio::Packet sp;
  uint32_t age = 0;
  const bool heard = radio::latestFrom(radio::ROLE_SENSOR, sp, age) && age < PEER_PACKET_FRESH_MS;
  const uint8_t roomFlag = gRoomFollowsPir ? radio::FLAG_PIR_ON : radio::FLAG_ROOM_ON;
  room::Command cmd = {};
  cmd.presence = heard ? (room::Presence)(sp.state & 3) : room::Presence::Unknown;
  cmd.roomOn = heard ? (sp.flags & roomFlag) : true;
  cmd.pirOn = heard ? (sp.flags & radio::FLAG_PIR_ON) : false;
  cmd.pirWrong = heard && (sp.flags & radio::FLAG_PIR_WRONG);
  cmd.ripple = heard ? sp.ripple / 255.0f : 0.0f;
  cmd.breathBpm = heard ? sp.breathBpm : 0;
  room::apply(cmd);

  static uint8_t lastTriggered = 0;
  rivals::poll(millis(), PIR_TIMEOUTS_S[gKnobIndex]);
  const uint8_t triggered = rivals::triggeredBits();
  for (uint8_t i = 0; i < rivals::COUNT; i++) {
    if ((triggered & ~lastTriggered) & (1 << i)) {
      Serial.printf("{\"ev\":\"rival\",\"name\":\"%s\"}\n", rivals::name(i));
    }
  }
  lastTriggered = triggered;

  radio::Packet out = {};
  out.rivals = rivals::occupiedBits() | (triggered << 4);
  out.knobTimeoutS = PIR_TIMEOUTS_S[gKnobIndex];
  out.calRequest = gCalRequest;
  out.flags = (in.envValid ? radio::FLAG_ENV_VALID : 0)
            | (gRoomFollowsPir ? radio::FLAG_FOLLOW_PIR : 0);
  out.tempC10 = (int16_t)(in.tempC * 10.0f);
  out.humidity = (uint8_t)in.humidity;
  out.light = in.light;
  radio::setOutgoing(out);
}
#endif

// ---------- commands ----------
static void printId() {
  const uint8_t *m = radio::mac();
  Serial.printf("{\"ev\":\"id\",\"fw\":\"%s\",\"mac\":\"%02x:%02x:%02x:%02x:%02x:%02x\",\"node\":\"%02x%02x\","
                "\"role\":\"%s\",\"group\":%u,\"ch\":%u,\"rate\":%u,\"raw\":%d,\"sniff\":%d,\"amb\":%d,"
                "\"room_io\":%d,\"pir\":%.0f,\"mf\":%.2f,\"sf\":%.2f,\"rel\":%.1f}\n",
                FW_VERSION, m[0], m[1], m[2], m[3], m[4], m[5], m[4], m[5], roleName(gRadio.role),
                gRadio.group, gRadio.channel, gRadio.txRateHz, gRaw, gRadio.sniff, gRadio.ambient,
                HAVE_ROOM_IO, gConfig.pirTimeoutS, gConfig.motionFactor, gConfig.shadowFactor,
                gConfig.roomReleaseS);
}

static bool setRoleByName(const char *name) {
  for (uint8_t r = 0; r <= radio::ROLE_ROOM; r++) {
    if (strcmp(name, roleName(r)) != 0) continue;
    gRadio.role = (radio::Role)r;
    radio::setRole(gRadio.role, gRadio.group);
    applyTxRate();
    return true;
  }
  return false;
}

// Commands that take one whole number.
static bool numberCommand(const char *line) {
  int v = 0;
  if (sscanf(line, "ch %d", &v) == 1 && v >= 1 && v <= 13) { gRadio.channel = v; radio::setChannel(v); }
  else if (sscanf(line, "rate %d", &v) == 1 && v >= 0 && v <= 200) { gTxRateAuto = false; gRadio.txRateHz = v; radio::setTxRate(v); }
  else if (sscanf(line, "group %d", &v) == 1 && v >= 0 && v <= 255) { gRadio.group = v; radio::setRole(gRadio.role, v); }
  else if (sscanf(line, "raw %d", &v) == 1) gRaw = v != 0;
  else if (sscanf(line, "sniff %d", &v) == 1) { gRadio.sniff = v != 0; radio::setSniff(gRadio.sniff); }
  else if (sscanf(line, "pir %d", &v) == 1 && v >= 2 && v <= 3600) gConfig.pirTimeoutS = v;
  else if (sscanf(line, "bpm %d", &v) == 1 && v >= 0 && v <= 60) gBreathBpm = v;
  else if (sscanf(line, "ledger %d", &v) == 1) { gState.emptyS = gState.occupiedS = gState.pirWasteS = 0; gState.falseOffs = 0; }
  else return false;
  return true;
}

// Tuning: "set mf 2.2", "set sf 3.0", "set rel 4".
static bool tuningCommand(const char *line) {
  char name[8];
  float value = 0;
  if (sscanf(line, "set %7s %f", name, &value) != 2) return false;
  if (strcmp(name, "mf") == 0) gConfig.motionFactor = value;
  else if (strcmp(name, "sf") == 0) gConfig.shadowFactor = value;
  else if (strcmp(name, "rel") == 0) gConfig.roomReleaseS = value;
  else if (strcmp(name, "ms") == 0) gConfig.motionSigmas = value;
  else return false;
  return true;
}

static bool ambientCommand(const char *line) {
  unsigned int hex = 0;
  if (strcmp(line, "amb off") == 0) { gRadio.ambient = false; }
  else if (sscanf(line, "amb %4x", &hex) == 1) {
    gRadio.ambient = true;
    gRadio.ambientMac4 = (hex >> 8) & 0xFF;
    gRadio.ambientMac5 = hex & 0xFF;
  } else return false;
  radio::setAmbient(gRadio.ambient, gRadio.ambientMac4, gRadio.ambientMac5);
  return true;
}

// ---------- real appliances by infrared ----------
// Any board with the KY-022 receiver (GPIO42) and KY-005 emitter (GPIO47)
// can learn an appliance remote's OFF and ON buttons and replay them when
// the room is released or taken back. It only ever sends what it was taught.

static const char *irSlotName(irremote::Slot slot) {
  return slot == irremote::Slot::Off ? "off" : "on";
}

static void printIrStatus() {
  Serial.printf("{\"ev\":\"ir\",\"what\":\"status\",\"auto\":%d,\"off\":%u,\"on\":%u,\"learning\":%d,"
                "\"edges\":%lu,\"idle\":%d,\"rep_off\":%u,\"rep_on\":%u}\n",
                gIrAuto, irremote::length(irremote::Slot::Off), irremote::length(irremote::Slot::On),
                irremote::learning(), (unsigned long)irremote::edgeCount(), irremote::lineIdle(),
                gIrRepeat[0], gIrRepeat[1]);
}

static uint8_t irSlotIndex(irremote::Slot slot) { return slot == irremote::Slot::Off ? 0 : 1; }

static void irSendOnce(irremote::Slot slot, const char *why) {
  const bool ok = irremote::send(slot);
  Serial.printf("{\"ev\":\"ir\",\"what\":\"%s\",\"slot\":\"%s\",\"why\":\"%s\"}\n",
                ok ? "sent" : "send_failed", irSlotName(slot), why);
}

// Send a button as many times as that slot is set to, IR_REPEAT_GAP_MS apart
// (an Epson projector, for example, asks for its power button twice to switch off).
static void irSend(irremote::Slot slot, const char *why) {
  irSendOnce(slot, why);
  const uint8_t more = gIrRepeat[irSlotIndex(slot)] > 1 ? gIrRepeat[irSlotIndex(slot)] - 1 : 0;
  gIrPendingSlot = slot;
  gIrPendingLeft = more;
  gIrPendingAt = millis() + IR_REPEAT_GAP_MS;
}

static void irServiceRepeats() {
  if (gIrPendingLeft == 0 || (int32_t)(millis() - gIrPendingAt) < 0) return;
  irSendOnce(gIrPendingSlot, "repeat");
  gIrPendingLeft--;
  gIrPendingAt = millis() + IR_REPEAT_GAP_MS;
}

// Store an NEC-format button (used by Epson, NEC and many TV and projector remotes)
// typed in by hand, for when the remote itself is missing. Bytes are hex, sent
// in the order given: address low, address high, command; ~command follows.
// Timings are stored the way a learned code is, so replay compensation cancels out.
static bool irStoreNec(irremote::Slot slot, uint8_t addrLo, uint8_t addrHi, uint8_t cmd) {
  const uint16_t kMark = 563 + irremote::kMarkExcessUs;
  const uint16_t kZero = 563 - irremote::kMarkExcessUs;
  const uint16_t kOne = 1688 - irremote::kMarkExcessUs;
  const uint8_t bytes[4] = {addrLo, addrHi, cmd, (uint8_t)~cmd};
  uint16_t d[2 + 64 + 1];
  uint16_t n = 0;
  d[n++] = 9000 + irremote::kMarkExcessUs;      // leader mark
  d[n++] = 4500 - irremote::kMarkExcessUs;      // leader space
  for (uint8_t b = 0; b < 4; b++) {
    for (uint8_t bit = 0; bit < 8; bit++) {      // least significant bit first
      d[n++] = kMark;
      d[n++] = (bytes[b] >> bit) & 1 ? kOne : kZero;
    }
  }
  d[n++] = kMark;                                // stop bit
  return irremote::store(slot, d, n);
}

// "ir", "ir flash", "ir learn off|on", "ir send off|on", "ir clear off|on", "ir auto 0|1",
// "ir rep off|on <1-3>", "ir nec off|on <addr lo> <addr hi> <cmd>" (hex bytes).
static bool irCommand(const char *line) {
  char verb[8] = {}, arg[4] = {};
  int times = 0;
  if (strcmp(line, "ir") == 0) { printIrStatus(); return true; }
  if (strcmp(line, "ir flash") == 0) {
    const bool ok = irremote::testFlash();
    Serial.printf("{\"ev\":\"ir\",\"what\":\"%s\"}\n", ok ? "flashed" : "flash_failed");
    return true;
  }
  unsigned int a0 = 0, a1 = 0, c = 0;
  if (sscanf(line, "ir nec %3s %x %x %x", arg, &a0, &a1, &c) == 4 && a0 <= 0xFF && a1 <= 0xFF
      && c <= 0xFF && (strcmp(arg, "off") == 0 || strcmp(arg, "on") == 0)) {
    const irremote::Slot slot = strcmp(arg, "off") == 0 ? irremote::Slot::Off : irremote::Slot::On;
    const bool ok = irStoreNec(slot, (uint8_t)a0, (uint8_t)a1, (uint8_t)c);
    Serial.printf("{\"ev\":\"ir\",\"what\":\"%s\",\"slot\":\"%s\",\"len\":%u,\"saved\":%d}\n",
                  ok ? "stored" : "store_failed", arg, irremote::length(slot), irremote::saved(slot));
    return true;
  }
  if (sscanf(line, "ir rep %3s %d", arg, &times) == 2 && times >= 1 && times <= IR_REPEAT_MAX
      && (strcmp(arg, "off") == 0 || strcmp(arg, "on") == 0)) {
    gIrRepeat[strcmp(arg, "off") == 0 ? 0 : 1] = (uint8_t)times;
    printIrStatus();
    return true;
  }
  if (sscanf(line, "ir %7s %3s", verb, arg) != 2) return false;
  if (strcmp(verb, "auto") == 0) { gIrAuto = atoi(arg) != 0; printIrStatus(); return true; }
  if (strcmp(arg, "off") != 0 && strcmp(arg, "on") != 0) return false;
  const irremote::Slot slot = strcmp(arg, "off") == 0 ? irremote::Slot::Off : irremote::Slot::On;
  if (strcmp(verb, "learn") == 0) irremote::startLearn(slot);
  else if (strcmp(verb, "send") == 0) irSend(slot, "manual");
  else if (strcmp(verb, "clear") == 0) { irremote::clear(slot); printIrStatus(); }
  else return false;
  return true;
}

static void printIrEvent(irremote::Event event) {
  const char *what = nullptr;
  switch (event) {
    case irremote::Event::LearnStarted: what = "learning"; break;
    case irremote::Event::Learned: what = "learned"; break;
    case irremote::Event::LearnTimeout: what = "learn_timeout"; break;
    default: return;                       // sends are reported by irSend
  }
  const irremote::Slot slot = irremote::learnSlot();
  Serial.printf("{\"ev\":\"ir\",\"what\":\"%s\",\"slot\":\"%s\",\"len\":%u,\"saved\":%d}\n", what,
                irSlotName(slot), irremote::length(slot), irremote::saved(slot));
}

// Is the room switched on right now, as far as this board knows? Follows the
// motion sensor instead of Ripple while the model room is handed to it.
static bool irRoomOn(bool &known) {
  radio::Packet sp, rp;
  uint32_t sensorAge = 0, roomAge = 0;
  const bool room = radio::latestFrom(radio::ROLE_ROOM, rp, roomAge) && roomAge < PEER_PACKET_FRESH_MS;
  const bool followPir = room && (rp.flags & radio::FLAG_FOLLOW_PIR);
  if (gRadio.role == radio::ROLE_SENSOR) {
    known = gHaveInputs;
    return followPir ? gState.pirOn : gState.roomOn;
  }
  known = radio::latestFrom(radio::ROLE_SENSOR, sp, sensorAge) && sensorAge < PEER_PACKET_FRESH_MS
          && sp.state != detect::UNKNOWN;
  return sp.flags & (followPir ? radio::FLAG_PIR_ON : radio::FLAG_ROOM_ON);
}

// Replay OFF when the room is released and ON when someone comes back.
// Edge-triggered: the first verdict after power-on is only remembered.
static void irLoop() {
  printIrEvent(irremote::poll());
  irServiceRepeats();
  bool known = false;
  const bool on = irRoomOn(known);
  if (!known || irremote::learning()) return;
  const int8_t now = on ? 1 : 0;
  if (gIrLastRoom >= 0 && now != gIrLastRoom && gIrAuto) {
    const irremote::Slot slot = on ? irremote::Slot::On : irremote::Slot::Off;
    if (irremote::has(slot)) irSend(slot, on ? "room_on" : "room_off");
  }
  gIrLastRoom = now;
}

// The diary: "log on", "log off", "log dump", "log clear", or "log" for its size.
static bool logCommand(const char *line) {
  if (strcmp(line, "log on") == 0) { gLogOn = true; logbook::setOn(true); }
  else if (strcmp(line, "log off") == 0) { gLogOn = false; logbook::setOn(false); }
  else if (strcmp(line, "log clear") == 0) return logbook::clear();
  else if (strcmp(line, "log dump") == 0) {
    logbook::dump(Serial);
    Serial.println("L,end");
  } else if (strcmp(line, "log") != 0) return false;
  Serial.printf("{\"ev\":\"log\",\"on\":%d,\"minutes\":%lu}\n", logbook::isOn(), (unsigned long)logbook::records());
  return true;
}

// Once a second, add the current verdict and room readings to the diary.
static void logTick(uint32_t now) {
  static uint32_t last = 0;
  if (!gLogOn || now - last < 1000) return;
  last = now;
  radio::Packet rp;
  uint32_t age = 0;
  const bool env = radio::latestFrom(radio::ROLE_ROOM, rp, age) && age < PEER_PACKET_FRESH_MS
                   && (rp.flags & radio::FLAG_ENV_VALID);
  logbook::tick(gState.label, gState.roomOn, env, env ? rp.tempC10 / 10.0f : 0.0f,
                env ? rp.humidity : 0, env ? rp.light : 0);
}

static void handleCommand(char *line) {
  bool ok = true;
  if (strcmp(line, "id") == 0) { printId(); return; }
  if (strcmp(line, "help") == 0) {
    Serial.println("# id | role <beacon|sensor|room> | group <n> | ch <1-13> | rate <0-200> | raw <0|1>");
    Serial.println("# sniff <0|1> | amb <mac hex4|off> | cal | pir <s> | ledger 0 | bpm <n>");
    Serial.println("# set <mf|sf|rel|ms> <value> | clearbase | log [on|off|dump|clear] | save | reboot");
    Serial.println("# ir | ir learn <off|on> | ir send <off|on> | ir clear <off|on> | ir auto <0|1> | ir rep <off|on> <1-3> | ir flash");
    return;
  }
  if (strcmp(line, "save") == 0) saveSettings();
  else if (strcmp(line, "reboot") == 0) ESP.restart();
  else if (strncmp(line, "log", 3) == 0) ok = logCommand(line);
  else if (strncmp(line, "ir", 2) == 0) ok = irCommand(line);
  else if (strcmp(line, "cal") == 0) startCalibration();
  else if (strcmp(line, "clearbase") == 0) { gBaseline = detect::Baseline(); gCal = CAL_NEEDED; gLink.reset(); }
  else if (strncmp(line, "role ", 5) == 0) ok = setRoleByName(line + 5);
  else ok = numberCommand(line) || tuningCommand(line) || ambientCommand(line);
  Serial.printf("{\"ev\":\"%s\",\"cmd\":\"%s\"}\n", ok ? "ack" : "err", line);
}

static void readSerial() {
  while (Serial.available() > 0) {
    const char c = (char)Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      gCmd[gCmdLen] = 0;
      if (gCmdLen > 0) handleCommand(gCmd);
      gCmdLen = 0;
    } else if (gCmdLen < sizeof(gCmd) - 1) {
      gCmd[gCmdLen++] = c;
    }
  }
}

// ---------- Arduino entry points ----------
void setup() {
  Serial.setTxBufferSize(16384);
  Serial.begin(SERIAL_BAUD);
  delay(300);
  rgbLedWrite(LED_PIN, 0, 0, 20);
  loadSettings();
  gState.pirRemainingS = gConfig.pirTimeoutS;
  Serial.printf("\n{\"ev\":\"boot\",\"fw\":\"%s\",\"reason\":%d}\n", FW_VERSION, (int)esp_reset_reason());
#if HAVE_ROOM_IO
  if (gRadio.role == radio::ROLE_ROOM) {
    room::begin();
    rivals::begin();
  }
#endif
  if (gLogOn) logbook::setOn(true);
  irremote::begin();
  const bool ok = radio::begin(gRadio);
  Serial.printf("{\"ev\":\"radio\",\"ok\":%d}\n", ok);
  printId();
}

void loop() {
  readSerial();

  radio::CsiFrame frame;
  while (radio::popFrame(frame)) processFrame(frame);

  const uint32_t now = millis();
  if (gRadio.role == radio::ROLE_SENSOR) {
    if (gLinkKind != LINK_NONE && now - gLinkLastMs > LINK_SILENT_MS) {
      gHaveInputs = false;                                  // the link went quiet: do not guess
      gState = detect::step(gState, false, 0, 0, 0.001f, gConfig);
    }
    sensorHearRoom();
    logTick(now);
    static uint32_t lastDet = 0;
    if (now - lastDet >= DET_PERIOD_MS) {
      lastDet = now;
      printDet();
    }
    radio::Packet out = {};
    fillSensorFields(out);
    radio::setOutgoing(out);
  }
#if HAVE_ROOM_IO
  if (gRadio.role == radio::ROLE_ROOM) roomLoop();
#endif
  irLoop();
  if (!(HAVE_ROOM_IO && gRadio.role == radio::ROLE_ROOM)) statusLed();

  static uint32_t lastStat = 0;
  if (now - lastStat >= 1000) {
    lastStat = now;
    printStats();
  }
  delay(1);
}
