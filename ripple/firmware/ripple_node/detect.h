// On-chip presence detection. Same maths and constants as the laptop's
// ripple/app/ripple/{features,pipeline,detector}.py, so both agree.
//
//   shape    one packet's sub-carrier amplitudes divided by their mean
//            (cancels the receiver's automatic gain)
//   bin      shapes averaged into 50 ms slots
//   motion   how much the bins wobble over the last second
//   shadow   how far the settled pattern is from the calibrated empty room
#pragma once

#include <stddef.h>
#include <stdint.h>

namespace detect {

constexpr int MAX_SUB = 56;
constexpr float BIN_HZ = 20.0f;
constexpr float BIN_S = 1.0f / BIN_HZ;
constexpr int MOTION_BINS = 20;        // 1.0 s
constexpr int PRESENCE_BINS = 30;      // 1.5 s
constexpr int CAL_BINS = 200;          // 10 s
constexpr int HISTORY_BINS = CAL_BINS;
constexpr float MIN_SIGMA = 0.004f;
constexpr float MIN_RSSI_SIGMA = 0.6f;
constexpr float MIN_SHADOW_SCALE = 0.5f;

enum Label : uint8_t { EMPTY = 0, STILL = 1, MOVING = 2, UNKNOWN = 3 };

struct Config {
  float motionFactor = 2.2f;
  float motionSigmas = 5.0f;
  float shadowFactor = 3.0f;
  float motionExitRatio = 0.65f;
  float shadowExitRatio = 0.7f;
  float movingEnterS = 0.15f;
  float movingExitS = 0.7f;
  float stillExitS = 2.5f;
  float roomReleaseS = 4.0f;
  float pirTimeoutS = 60.0f;
};

struct Baseline {
  bool valid = false;
  uint8_t nsub = 0;
  float shape[MAX_SUB] = {};
  float sigma[MAX_SUB] = {};
  float rssi = 0;
  float rssiSigma = MIN_RSSI_SIGMA;
  float motionMean = 0;
  float motionSigma = 0;
  float shadowScale = MIN_SHADOW_SCALE;
};

struct State {
  Label label = UNKNOWN;
  float sinceS = 0;
  float aboveS = 0;
  float belowS = 0;
  float clearS = 0;
  bool roomOn = true;
  float emptyForS = 0;
  bool pirOn = true;
  float pirRemainingS = 60.0f;
  bool pirWrong = false;
  // ledger
  float emptyS = 0;       // time the room was switched off
  float occupiedS = 0;
  float pirWasteS = 0;    // motion sensor still on while the room was empty
  uint32_t falseOffs = 0; // motion sensor switched off on a person
};

// Recent history of one radio link, in 50 ms bins.
class Link {
 public:
  void reset();
  // Add one packet. Returns how many bins closed (0 most of the time).
  int addFrame(uint32_t ms, const float *amplitude, int nsub, int rssi);
  int binsHeld() const { return count_; }
  int nsub() const { return nsub_; }
  float latestRssi() const;
  float motionLevel() const;
  float shadowDistance(const Baseline &baseline) const;
  bool buildBaseline(Baseline &out) const;
  // Latest bin's deviation from the baseline, scaled to -1..1 per sub-carrier.
  const float *bin(int ago) const;

 private:
  void closeSlot();
  void pushBin(const float *shape, float rssi);
  float windowMotion(int startAgo, int n) const;
  float windowShadow(int startAgo, int n, const Baseline &b) const;

  float bins_[HISTORY_BINS][MAX_SUB];
  float rssi_[HISTORY_BINS];
  int head_ = 0;      // next write position
  int count_ = 0;
  int nsub_ = 0;
  float acc_[MAX_SUB];
  float accRssi_ = 0;
  int accCount_ = 0;
  uint32_t slot_ = 0;
  bool hasSlot_ = false;
};

float motionThreshold(const Baseline &b, const Config &c);
float shadowThreshold(const Baseline &b, const Config &c);

// Advance the state machine by dt seconds. With haveInputs == false the
// label becomes UNKNOWN and nothing else changes.
State step(const State &s, bool haveInputs, float motion, float presence, float dt,
           const Config &c);

}  // namespace detect
