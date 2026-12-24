// Watches the 12 V supply through the carrier board's divider and decides
// whether there is enough voltage to drive the transducer bridge.
#pragma once

namespace bark {

struct SupplyConfig {
  float divider = 6.0f;     // supply volts per volt at the pin (100k over 20k)
  float low_volts = 7.0f;   // below this, stop firing (the DRV8871 needs 6.5 V)
  float ok_volts = 7.5f;    // must rise above this to fire again
  float smoothing = 0.25f;  // weight of each new reading (1 = no smoothing)
};

class SupplyMonitor {
 public:
  explicit SupplyMonitor(const SupplyConfig& config = SupplyConfig()) : config_(config) {}

  // Feed one ADC reading in millivolts. Returns true if low() changed.
  bool update(float pin_millivolts) {
    const float v = pin_millivolts * 0.001f * config_.divider;
    volts_ = started_ ? volts_ + config_.smoothing * (v - volts_) : v;
    started_ = true;
    const bool was_low = low_;
    low_ = low_ ? volts_ < config_.ok_volts : volts_ < config_.low_volts;
    return low_ != was_low;
  }

  float volts() const { return volts_; }
  // Starts out true, so nothing fires before the first good reading.
  bool low() const { return low_; }

 private:
  SupplyConfig config_;
  float volts_ = 0.0f;
  bool started_ = false;
  bool low_ = true;
};

}  // namespace bark
