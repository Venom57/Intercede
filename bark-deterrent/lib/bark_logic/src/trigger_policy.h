// Decides when a run of bark scores should turn into an ultrasonic burst.
//
// The detector produces one score (0..1) per audio slice (~250 ms). This class
// applies the safety rules on top of it:
//   * k-of-n smoothing: fire only if k of the last n slices were positive,
//     so one noisy slice can't set it off.
//   * spell: fire only once the barking has gone on for long enough, so a few
//     barks at a passer-by are ignored.
//   * cooldown: minimum time between bursts.
//   * hourly cap: at most N bursts in any rolling 60 minutes.
//
// Pure C++ with caller-supplied timestamps so it can be unit tested on a PC.
#pragma once

#include <cstdint>

namespace bark {

enum class Decision : uint8_t {
  kIdle,                 // slice was not a bark
  kBark,                 // bark-positive slice, but not enough of them (or too short a spell) to fire
  kTrigger,              // fire now (or log "would fire" in dry-run mode)
  kSuppressedCooldown,   // would fire, but still inside the cooldown
  kSuppressedHourlyCap,  // would fire, but the hourly cap is used up
};

const char* decisionName(Decision d);

struct PolicyConfig {
  float threshold = 0.80f;      // score >= threshold counts as a positive slice
  uint8_t k = 2;                // positives needed...
  uint8_t n = 4;                // ...within the last n slices
  uint32_t cooldown_ms = 5000;  // minimum gap between triggers
  uint16_t max_per_hour = 12;   // triggers allowed in any rolling hour
  uint32_t min_spell_ms = 0;    // barking must have gone on this long (0 = respond at once)
};

// A run of bark-positive slices with no gap longer than TriggerPolicy::kSpellGapMs.
struct BarkSpell {
  uint64_t start_ms = 0;
  uint64_t last_ms = 0;
  uint32_t positives = 0;  // bark-positive slices in it

  uint32_t durationMs() const { return static_cast<uint32_t>(last_ms - start_ms); }
};

class TriggerPolicy {
 public:
  static constexpr uint8_t kMaxWindow = 8;
  static constexpr uint16_t kMaxPerHourLimit = 60;
  static constexpr uint64_t kHourMs = 60ull * 60ull * 1000ull;
  static constexpr uint32_t kSpellGapMs = 10000;  // this long without a bark ends a spell

  TriggerPolicy() { configure(PolicyConfig()); }
  explicit TriggerPolicy(const PolicyConfig& cfg) { configure(cfg); }

  // Applies new settings. Clears the k-of-n window but keeps the trigger
  // history, so changing settings can't be used to dodge the hourly cap.
  void configure(const PolicyConfig& cfg);

  // Feed one slice score. now_ms must not go backwards.
  Decision update(uint64_t now_ms, float score);

  // Returns true once for each spell that has ended, and copies it to *out.
  bool takeEndedSpell(BarkSpell* out);

  uint16_t triggersInLastHour(uint64_t now_ms) const;
  const PolicyConfig& config() const { return cfg_; }

 private:
  void prune(uint64_t now_ms);
  uint8_t positivesInWindow() const;
  void clearWindow();
  void trackSpell(uint64_t now_ms, bool positive);

  PolicyConfig cfg_;
  bool window_[kMaxWindow] = {};
  uint8_t win_pos_ = 0;
  BarkSpell spell_;  // positives == 0 means no spell is running
  BarkSpell ended_;
  bool has_ended_ = false;
  bool has_last_trigger_ = false;
  uint64_t last_trigger_ms_ = 0;
  uint64_t history_[kMaxPerHourLimit] = {};  // trigger times, oldest first
  uint16_t history_count_ = 0;
};

}  // namespace bark
