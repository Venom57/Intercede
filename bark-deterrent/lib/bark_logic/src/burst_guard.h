// Last checks before the transducer makes any sound, shared by automatic and
// test bursts.
//
// Pure C++ with caller-supplied timestamps so it can be unit tested on a PC.
#pragma once

#include <cstdint>

#include "trigger_policy.h"

namespace bark {

// Counts every real burst, automatic or test, against one cooldown and one
// hourly cap. Dry-run "would fire" events don't count: they make no sound.
class BurstLimiter {
 public:
  // Would a burst be allowed now? kTrigger = yes.
  Decision check(uint64_t now_ms, uint32_t cooldown_ms, uint16_t max_per_hour) const {
    if (count_ > 0 && now_ms - times_[count_ - 1] < cooldown_ms) return Decision::kSuppressedCooldown;
    const uint16_t cap = max_per_hour < kMax ? max_per_hour : kMax;
    if (inLastHour(now_ms) >= cap) return Decision::kSuppressedHourlyCap;
    return Decision::kTrigger;
  }

  // Same check, and records the burst if it is allowed.
  Decision claim(uint64_t now_ms, uint32_t cooldown_ms, uint16_t max_per_hour) {
    const Decision d = check(now_ms, cooldown_ms, max_per_hour);
    if (d != Decision::kTrigger) return d;
    if (count_ == kMax) {  // full: the oldest is over an hour old, or check() would have refused
      for (uint16_t i = 1; i < kMax; ++i) times_[i - 1] = times_[i];
      --count_;
    }
    times_[count_++] = now_ms;
    return d;
  }

  uint16_t inLastHour(uint64_t now_ms) const {
    uint16_t n = 0;
    for (uint16_t i = 0; i < count_; ++i) n += now_ms - times_[i] < TriggerPolicy::kHourMs ? 1 : 0;
    return n;
  }

 private:
  static constexpr uint16_t kMax = TriggerPolicy::kMaxPerHourLimit;
  uint64_t times_[kMax] = {};  // oldest first
  uint16_t count_ = 0;
};

// Gives people time to step away before a test burst.
constexpr uint32_t kTestCountdownMs = 10000;

class TestCountdown {
 public:
  // Returns false if one is already running.
  bool start(uint64_t now_ms, uint16_t burst_ms) {
    if (active_) return false;
    active_ = true;
    due_ms_ = now_ms + kTestCountdownMs;
    burst_ms_ = burst_ms;
    return true;
  }

  // Returns true if there was one to cancel.
  bool cancel() {
    const bool was_active = active_;
    active_ = false;
    return was_active;
  }

  // Returns true once, when the time is up.
  bool poll(uint64_t now_ms) {
    if (!active_ || now_ms < due_ms_) return false;
    active_ = false;
    return true;
  }

  bool active() const { return active_; }
  uint16_t burstMs() const { return burst_ms_; }

 private:
  bool active_ = false;
  uint64_t due_ms_ = 0;
  uint16_t burst_ms_ = 0;
};

}  // namespace bark
