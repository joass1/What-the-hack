#include "detect.h"

#include <math.h>
#include <string.h>

namespace detect {

// ---------- Link ----------

void Link::reset() {
  head_ = 0;
  count_ = 0;
  nsub_ = 0;
  accRssi_ = 0;
  accCount_ = 0;
  hasSlot_ = false;
}

int Link::addFrame(uint32_t ms, const float *amplitude, int nsub, int rssi) {
  if (nsub <= 0 || nsub > MAX_SUB) return 0;
  float mean = 0;
  for (int k = 0; k < nsub; k++) mean += amplitude[k];
  mean /= nsub;
  if (mean < 1.0f) return 0;                 // blank frame
  if (nsub != nsub_) { reset(); nsub_ = nsub; }

  int closed = 0;
  uint32_t slot = ms / (uint32_t)(1000.0f * BIN_S);
  if (!hasSlot_) {
    slot_ = slot;
    hasSlot_ = true;
  } else if (slot != slot_) {
    uint32_t gap = slot - slot_ - 1;         // skipped slots: repeat the last bin
    closeSlot();
    closed = 1;
    if (gap > (uint32_t)HISTORY_BINS) gap = HISTORY_BINS;
    if (count_ > 0) {
      for (uint32_t i = 0; i < gap; i++) {
        pushBin(bin(0), latestRssi());
        closed++;
      }
    }
    slot_ = slot;
  }
  if (accCount_ == 0) memset(acc_, 0, sizeof(acc_));
  for (int k = 0; k < nsub; k++) acc_[k] += amplitude[k] / mean;
  accRssi_ += rssi;
  accCount_++;
  return closed;
}

void Link::closeSlot() {
  if (accCount_ == 0) return;
  float shape[MAX_SUB];
  for (int k = 0; k < nsub_; k++) shape[k] = acc_[k] / accCount_;
  pushBin(shape, accRssi_ / accCount_);
  accRssi_ = 0;
  accCount_ = 0;
}

void Link::pushBin(const float *shape, float rssi) {
  float copy[MAX_SUB];
  memcpy(copy, shape, sizeof(float) * nsub_);   // shape may point into bins_
  memcpy(bins_[head_], copy, sizeof(float) * nsub_);
  rssi_[head_] = rssi;
  head_ = (head_ + 1) % HISTORY_BINS;
  if (count_ < HISTORY_BINS) count_++;
}

const float *Link::bin(int ago) const {
  int index = (head_ - 1 - ago + 2 * HISTORY_BINS) % HISTORY_BINS;
  return bins_[index];
}

float Link::latestRssi() const {
  if (count_ == 0) return 0;
  return rssi_[(head_ - 1 + HISTORY_BINS) % HISTORY_BINS];
}

// Spread over time of each sub-carrier after removing a straight-line drift,
// averaged over sub-carriers. Window is bins [startAgo+n-1 .. startAgo] ago.
float Link::windowMotion(int startAgo, int n) const {
  if (n < 4) return 0;
  const float xMean = (n - 1) / 2.0f;
  float sxx = 0;
  for (int i = 0; i < n; i++) sxx += (i - xMean) * (i - xMean);
  float total = 0;
  for (int k = 0; k < nsub_; k++) {
    float yMean = 0;
    for (int i = 0; i < n; i++) yMean += bin(startAgo + n - 1 - i)[k];
    yMean /= n;
    float sxy = 0;
    for (int i = 0; i < n; i++) sxy += (i - xMean) * (bin(startAgo + n - 1 - i)[k] - yMean);
    const float slope = sxy / sxx;
    float ss = 0;
    for (int i = 0; i < n; i++) {
      const float r = bin(startAgo + n - 1 - i)[k] - yMean - slope * (i - xMean);
      ss += r * r;
    }
    total += sqrtf(ss / n);
  }
  return total / nsub_;
}

float Link::motionLevel() const {
  if (count_ < MOTION_BINS) return 0;
  return windowMotion(0, MOTION_BINS);
}

float Link::windowShadow(int startAgo, int n, const Baseline &b) const {
  float sum = 0;
  float rssi = 0;
  for (int k = 0; k < nsub_; k++) {
    float mean = 0;
    for (int i = 0; i < n; i++) mean += bin(startAgo + i)[k];
    mean /= n;
    const float z = (mean - b.shape[k]) / b.sigma[k];
    sum += z * z;
  }
  for (int i = 0; i < n; i++) {
    rssi += rssi_[(head_ - 1 - startAgo - i + 2 * HISTORY_BINS) % HISTORY_BINS];
  }
  rssi /= n;
  const float shapeTerm = sqrtf(sum / nsub_);
  const float rssiTerm = fabsf(rssi - b.rssi) / b.rssiSigma;
  return sqrtf(shapeTerm * shapeTerm + rssiTerm * rssiTerm);
}

float Link::shadowDistance(const Baseline &baseline) const {
  if (!baseline.valid || baseline.nsub != nsub_ || count_ < PRESENCE_BINS) return -1.0f;
  return windowShadow(0, PRESENCE_BINS, baseline);
}

static float percentile95(float *values, int n) {
  for (int i = 1; i < n; i++) {            // insertion sort: n is tiny
    float v = values[i];
    int j = i - 1;
    while (j >= 0 && values[j] > v) { values[j + 1] = values[j]; j--; }
    values[j + 1] = v;
  }
  const float pos = 0.95f * (n - 1);
  const int lo = (int)pos;
  const int hi = lo + 1 < n ? lo + 1 : lo;
  return values[lo] + (values[hi] - values[lo]) * (pos - lo);
}

bool Link::buildBaseline(Baseline &out) const {
  if (count_ < CAL_BINS || nsub_ == 0) return false;
  const int windows = CAL_BINS / PRESENCE_BINS;          // 6
  // The Python version uses the earliest windows*PRESENCE_BINS bins of the stretch.
  const int offset = CAL_BINS - windows * PRESENCE_BINS; // newest bins left out
  Baseline b;
  b.nsub = (uint8_t)nsub_;

  float rssiAll = 0;
  for (int i = 0; i < CAL_BINS; i++) rssiAll += rssi_[(head_ - 1 - i + 2 * HISTORY_BINS) % HISTORY_BINS];
  b.rssi = rssiAll / CAL_BINS;

  float rssiMeans[CAL_BINS / PRESENCE_BINS];
  for (int w = 0; w < windows; w++) {
    float r = 0;
    for (int i = 0; i < PRESENCE_BINS; i++) {
      r += rssi_[(head_ - 1 - (offset + w * PRESENCE_BINS + i) + 2 * HISTORY_BINS) % HISTORY_BINS];
    }
    rssiMeans[w] = r / PRESENCE_BINS;
  }
  float rMean = 0, rVar = 0;
  for (int w = 0; w < windows; w++) rMean += rssiMeans[w];
  rMean /= windows;
  for (int w = 0; w < windows; w++) rVar += (rssiMeans[w] - rMean) * (rssiMeans[w] - rMean);
  b.rssiSigma = fmaxf(sqrtf(rVar / windows), MIN_RSSI_SIGMA);

  for (int k = 0; k < nsub_; k++) {
    float all = 0;
    for (int i = 0; i < CAL_BINS; i++) all += bin(i)[k];
    b.shape[k] = all / CAL_BINS;
    float means[CAL_BINS / PRESENCE_BINS];
    float m = 0;
    for (int w = 0; w < windows; w++) {
      float s = 0;
      for (int i = 0; i < PRESENCE_BINS; i++) s += bin(offset + w * PRESENCE_BINS + i)[k];
      means[w] = s / PRESENCE_BINS;
      m += means[w];
    }
    m /= windows;
    float var = 0;
    for (int w = 0; w < windows; w++) var += (means[w] - m) * (means[w] - m);
    b.sigma[k] = fmaxf(sqrtf(var / windows), MIN_SIGMA);
  }

  const int hop = MOTION_BINS / 2;
  int motionCount = 0;
  float mSum = 0, mSq = 0;
  for (int start = 0; start + MOTION_BINS <= CAL_BINS; start += hop) {
    const float v = windowMotion(start, MOTION_BINS);
    mSum += v;
    mSq += v * v;
    motionCount++;
  }
  b.motionMean = mSum / motionCount;
  b.motionSigma = sqrtf(fmaxf(mSq / motionCount - b.motionMean * b.motionMean, 0.0f));

  b.valid = true;                          // windowShadow needs shape and sigma set
  float distances[CAL_BINS / PRESENCE_BINS];
  for (int w = 0; w < windows; w++) {
    distances[w] = windowShadow(offset + w * PRESENCE_BINS, PRESENCE_BINS, b);
  }
  b.shadowScale = fmaxf(percentile95(distances, windows), MIN_SHADOW_SCALE);
  out = b;
  return true;
}

// ---------- thresholds ----------

float motionThreshold(const Baseline &b, const Config &c) {
  return c.motionFactor * b.motionMean + c.motionSigmas * b.motionSigma;
}

float shadowThreshold(const Baseline &b, const Config &c) {
  return c.shadowFactor * b.shadowScale;
}

// ---------- state machine ----------

static Label nextLabel(const State &s, float motion, float presence, float dt, const Config &c,
                       State &timers) {
  timers.aboveS = motion >= 1.0f ? s.aboveS + dt : 0.0f;
  timers.belowS = motion < c.motionExitRatio ? s.belowS + dt : 0.0f;
  const float exitAt = s.label == STILL ? c.shadowExitRatio : 1.0f;
  const bool present = presence >= exitAt;
  timers.clearS = present ? 0.0f : s.clearS + dt;

  if (s.label == MOVING) {
    if (timers.belowS < c.movingExitS) return MOVING;
    return present ? STILL : EMPTY;
  }
  if (timers.aboveS >= c.movingEnterS) return MOVING;
  if (present) return STILL;
  if (s.label == STILL && timers.clearS < c.stillExitS) return STILL;
  return EMPTY;
}

State step(const State &s, bool haveInputs, float motion, float presence, float dt,
           const Config &c) {
  State n = s;
  if (!haveInputs) {
    n.sinceS = s.label == UNKNOWN ? s.sinceS + dt : 0.0f;
    n.label = UNKNOWN;
    return n;
  }
  n.label = nextLabel(s, motion, presence, dt, c, n);
  n.sinceS = n.label == s.label ? s.sinceS + dt : 0.0f;

  // the room: switch off only after the room has been empty for a while
  if (n.label != EMPTY) {
    n.roomOn = true;
    n.emptyForS = 0;
  } else {
    n.emptyForS = s.emptyForS + dt;
    n.roomOn = n.emptyForS < c.roomReleaseS;
  }

  // a motion-only sensor: any motion restarts its timer; it never sees stillness
  if (motion >= 1.0f) {
    n.pirOn = true;
    n.pirRemainingS = c.pirTimeoutS;
    n.pirWrong = false;
  } else {
    n.pirRemainingS = fmaxf(s.pirRemainingS - dt, 0.0f);
    n.pirOn = n.pirRemainingS > 0.0f;
    n.pirWrong = !n.pirOn && n.label == STILL;
  }

  // ledger
  if (n.roomOn) n.occupiedS += dt; else n.emptyS += dt;
  if (n.pirOn && !n.roomOn) n.pirWasteS += dt;
  if (n.pirWrong && !s.pirWrong) n.falseOffs++;
  return n;
}

}  // namespace detect
