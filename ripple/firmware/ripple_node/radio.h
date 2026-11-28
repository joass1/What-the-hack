// Wi-Fi side of a Ripple node: ESP-NOW beacons out, CSI frames in.
#pragma once

#include <Arduino.h>

namespace radio {

constexpr int MAX_PEERS = 6;
constexpr uint16_t CSI_MAX_LEN = 256;      // L-LTF + HT-LTF at 20 MHz
constexpr uint8_t CSI_SHIFT_MIN = 1;
constexpr uint8_t CSI_SHIFT_MAX = 4;

enum Role : uint8_t { ROLE_BEACON = 0, ROLE_SENSOR = 1, ROLE_ROOM = 2 };

// Flags in Packet::flags
constexpr uint8_t FLAG_ROOM_ON = 1 << 0;
constexpr uint8_t FLAG_PIR_ON = 1 << 1;
constexpr uint8_t FLAG_PIR_WRONG = 1 << 2;
constexpr uint8_t FLAG_CALIBRATING = 1 << 3;
constexpr uint8_t FLAG_CALIBRATED = 1 << 4;
constexpr uint8_t FLAG_ENV_VALID = 1 << 5;
constexpr uint8_t FLAG_FOLLOW_PIR = 1 << 6;   // room node: the room obeys the motion-only sensor

// What every node broadcasts. Sensor nodes fill the verdict fields; the room
// node fills the knob, button and environment fields.
struct __attribute__((packed)) Packet {
  char magic[4];          // "RPL2"
  uint8_t node[2];        // last two bytes of the sender's MAC
  uint8_t role;
  uint8_t group;
  uint16_t seq;
  // from the sensor node
  uint8_t state;          // detect::Label
  uint8_t flags;
  uint8_t ripple;         // 0..255, needle level
  uint8_t breathBpm;      // 0 = unknown
  uint16_t pirRemainingS;
  uint16_t pirTimeoutS;
  // from the room node
  uint16_t knobTimeoutS;  // 0 = no request
  uint8_t calRequest;     // goes up by one for each "teach the empty room" press
  int16_t tempC10;
  uint8_t humidity;
  uint16_t light;
  uint8_t rivals;         // low 3 bits: rival sensor lamps on; bits 4-6: just triggered
};

struct CsiFrame {
  uint8_t mac[6];
  int8_t rssi;
  bool ambient;           // from an ordinary access point, not a Ripple node
  uint16_t len;
  uint16_t seq;
  uint32_t ms;
  int8_t buf[CSI_MAX_LEN];
};

struct Peer {
  uint8_t mac[6];
  bool used;
  uint8_t role;
  uint32_t frames;        // CSI frames since the last stats line
  int32_t rssiSum;
  uint16_t hz;            // frames per second over the last stats period
  int8_t rssi;
  uint32_t lastSeenMs;
};

struct Settings {
  uint8_t channel = 11;
  uint16_t txRateHz = 100;
  uint8_t group = 1;
  Role role = ROLE_SENSOR;
  bool sniff = false;
  bool ambient = false;
  uint8_t ambientMac4 = 0;     // match MAC byte 4 exactly
  uint8_t ambientMac5 = 0;     // match the high nibble of MAC byte 5
  uint8_t csiShift = 3;
};

struct Counters {
  uint32_t csiAll;
  uint32_t txOk;
  uint32_t txFail;
  uint32_t dropped;
};

bool begin(const Settings &settings);
void setChannel(uint8_t channel);
void setTxRate(uint16_t hz);
void setSniff(bool on);
void setAmbient(bool on, uint8_t mac4, uint8_t mac5);
void setCsiShift(uint8_t shift);
void setRole(Role role, uint8_t group);

const uint8_t *mac();
Peer *peers();
int findPeer(const uint8_t *macAddress);
void clearPeers();
Counters counters();

// Next received CSI frame, if any.
bool popFrame(CsiFrame &out);
// Fields to broadcast (magic, node, role, group and seq are filled in here).
void setOutgoing(const Packet &packet);
// Most recent packet heard from a node with this role. False if none yet.
bool latestFrom(Role role, Packet &out, uint32_t &ageMs);

}  // namespace radio
