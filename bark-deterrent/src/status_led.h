// Onboard WS2812 status feedback.
//
// Background (what mode the device is in):
//   blue, slow pulse ........ booting / learning the noise floor
//   teal, slow breathe ...... listening, DRY RUN (never emits ultrasound)
//   green, slow breathe ..... listening, ARMED
//   purple, steady .......... capture/record mode (streaming clips to the PC)
//   orange, slow blink ...... 12 V supply too high, or ARMED with it missing or low
//   red, fast blink ......... hardware error (see serial log)
//
// Flashes on top (highest priority wins):
//   red, solid .............. ultrasonic burst in progress
//   red/white, blinking ..... test burst counting down: step away, or press to cancel
//   orange, fast blink ...... refused (no trained model to arm, or test blocked)
//   magenta ................. dry run: it WOULD have fired
//   orange .................. bark episode, but blocked by cooldown, hourly cap or low supply
//   yellow .................. bark-positive slice
//   cyan blip ............... training clip saved
//   dim white blip .......... loud sound (not necessarily a bark)
//   white double blink ...... button press acknowledged
#pragma once

#include <cstdint>

enum class LedMode : uint8_t { kBooting, kDryRun, kArmed, kSupplyFault, kCapture, kError };

enum class LedFlash : uint8_t {
  kSound,
  kClip,
  kBark,
  kSuppressed,
  kWouldFire,
  kFiring,
  kCountdown,
  kRefused,
  kButton,
  kCount,
};

void ledBegin();
void ledSetMode(LedMode mode);
LedMode ledMode();
// Shows `flash` for `duration_ms` (0 = the flash's default length).
void ledFlash(LedFlash flash, uint32_t duration_ms = 0);
