# bark-deterrent

ESP32-S3 firmware that listens for barking with an I2S MEMS mic, scores it
with a small ML model, and answers a bark episode with a short ultrasonic
burst. The onboard NeoPixel shows what it's hearing and deciding.

Built for the **Lonely Binary ESP32-S3 (N16R8)** with an **INMP441** mic and
a **DRV8871** H-bridge driving a piezo transducer. All pins live in
[`include/config.h`](include/config.h).

> **Starter project.** The decision logic is unit tested on a PC, but the
> firmware hasn't been run on real hardware yet. Expect to adjust pins, mic
> gain and thresholds. It ships in **dry-run mode**: it logs and flashes
> "would fire" but only makes ultrasound if you arm it or run a test burst.
>
> **Read [Using it safely](#using-it-safely) before you power it or put it up.**

## How it works

```
INMP441 ──I2S──▶ audio task ──250 ms slices──▶ detector ──score──▶ trigger policy ──▶ burst / LED / log
 (16 kHz)          │                          (Edge Impulse          (k of n slices,
                   └──loud sounds──▶ 1 s WAV    model, or a           cooldown,
                       clips to your PC         placeholder)          hourly cap)
```

- **Detector:** an Edge Impulse model if you've put one in `lib/`, otherwise
  a *placeholder* that reacts to any short, loud sound in the bark band
  (400 Hz–4 kHz). The placeholder is for testing the hardware. It can't tell
  a bark from a clap or a shout.
- **Trigger policy:** fires only when *k* of the last *n* slices score above
  the threshold (default 2 of 4, so about 1 s). It then waits out a cooldown
  (default 5 s) and never fires more than the hourly cap (default 12).
- **Ultrasonic:** MCPWM drives the H-bridge with two opposite square waves
  sweeping 23–27 kHz. The output is hard-limited to 23–40 kHz and 2 s per
  burst, whatever the settings say. Both bridge inputs are held low whenever
  it isn't bursting.

## Hardware

| Part | Notes |
|---|---|
| Lonely Binary ESP32-S3 N16R8 (DevKitC-1 Gold Edition) | 16 MB flash, 8 MB PSRAM, WS2812 on GPIO48, two USB-C ports: use the left one, **UART** |
| INMP441 I2S microphone breakout | The round 14 mm board with 2 × 3 pins fits the case. ICS-43434 also works (same wiring) |
| DRV8871 H-bridge breakout | 6.5–45 V, handles 25 kHz PWM |
| 25 kHz ultrasonic transmitter | The case is sized for the Pro-Wave **250ET250**: 25.0 mm across, 11.9 mm deep, sealed for outdoor use ([choices](#choosing-the-transducer)). **Not** a regular speaker (they stop at ~20 kHz), and not a 40 kHz distance sensor |
| 22 Ω resistor | In series with the piezo, to tame the current spikes at each edge |
| 12 V adapter | Safety-certified, 12 V DC, 1–2 A, marked Class 2 or LPS. For the bridge; power the ESP32 from USB or a 5 V buck converter |

There are two ways to put it together:

- **Breadboard**, with the breakouts above and the wiring below. Start here.
- **Carrier board** ([`hardware/pcb`](hardware/pcb/README.md)): one 12 V supply
  powers everything, and the mic, transducer and button plug in. Build with
  `pio run -e carrier`.

### Breadboard wiring

| From | To |
|---|---|
| INMP441 VDD | 3V3 |
| INMP441 GND | GND |
| INMP441 L/R | GND (left channel) |
| INMP441 SCK | GPIO4 |
| INMP441 WS | GPIO5 |
| INMP441 SD | GPIO6 |
| DRV8871 IN1 | GPIO12 |
| DRV8871 IN2 | GPIO13 |
| DRV8871 VM / GND | 12 V supply + / − |
| DRV8871 GND | ESP32 GND (**grounds must be shared**) |
| DRV8871 OUT1 → 22 Ω → piezo → OUT2 | |

Keep the mic away from the piezo and the bridge wiring. Point the
transducer at where the dog actually barks: ultrasound fades fast and is
blocked by fences and walls.

### Choosing the transducer

Sizes and ratings are from the maker's [catalogue](https://www.prowave.com.tw/pdf/txall.pdf).
The sound level is the guaranteed minimum at 30 cm with 10 Vrms.

| Pro-Wave part | Diameter × depth | Level | Beam | Max drive | Outdoors |
|---|---|---|---|---|---|
| **250ET250** (sealed) | 25.0 × 11.9 mm | 113 dB | 40° | 15 Vrms | Yes: [IP67](https://www.prowave.com.tw/english/products/ut/enclosed/250e250.htm), but not for use under water |
| 250ST160 (open mesh) | 16.2 × 12.2 mm | 112 dB | 85° | 20 Vrms | Needs shelter |
| 250ST240 (open mesh) | 24.0 × 14.0 mm | 115 dB | 55° | 20 Vrms | Needs shelter |

- **Order the transmitter.** `ET` and `ST` parts transmit; `ER` and `SR` are receivers.
- **Availability:** Mouser marks the 250ET250 obsolete and lists the 250ET25F as
  similar. A [distributor](https://www.tecnosens.it/en/ultrasonic) gives that one as 25 mm
  across. Its depth isn't confirmed here: check the drawing before buying.
  Up to about 12.5 mm deep fits the case as printed.
- **Use only a 12 V supply.** That drives it at about 11.6 Vrms. An 18 V supply would
  exceed the 250ET250's limit. The carrier board blocks bursts above 14.5 V; a breadboard
  build can't check.
- **Narrow the sweep.** These parts are only loud within about 1 kHz of their centre,
  which can be anywhere from 24 to 26 kHz. Send `set freq 24000 26000` once.

## Build and flash

Install [PlatformIO](https://platformio.org/install) (VS Code extension or
`pip install platformio`), then from this folder:

```sh
pio run -t upload
pio device monitor        # 921600 baud; type `help`
```

On the carrier board, use `pio run -e carrier -t upload`. It also measures the 12 V
supply on GPIO1 and won't fire while that is missing or below 7 V.

`platformio.ini` uses the [pioarduino](https://github.com/pioarduino/platform-espressif32)
platform (Arduino-ESP32 core 3.x), because the code uses the ESP-IDF 5.x I2S
and MCPWM drivers.

## Status LED

| Colour | Meaning |
|---|---|
| Blue pulse | Booting / learning the background noise level |
| Teal breathing | Listening, **dry run** (never emits) |
| Green breathing | Listening, **armed** |
| Purple | Capture/record mode (sending clips to the PC) |
| Slow orange blink | Carrier board: the supply is too high, or it's armed and the 12 V supply is missing or low |
| Fast red blink | Hardware error, see the serial log |
| Dim white blip | Loud sound heard |
| Yellow | Bark-positive slice |
| Magenta | Dry run: it **would** have fired |
| Red and white blinking | Test burst counting down: step away, or press to cancel |
| Red, solid | Ultrasonic burst in progress |
| Fast orange blink | Refused: no trained model to arm, or a test is blocked |
| Orange flash | Bark episode, but blocked by cooldown, hourly cap or the supply |
| Cyan blip | Training clip sent |

**BOOT button:** press to toggle armed / dry run. Hold for 2 s to start a **10-second
countdown** to a 500 ms test burst; press again to cancel. It won't arm until you've
loaded a trained bark model.

## Serial console

```
status                 settings, counters, noise floor
arm | disarm           enable bursts | dry run (log only)
arm force              arm without a bark model, until the next restart
set threshold 0.8      bark score needed per slice (0.05-0.99)
set k 2 / set n 4      k positive slices within the last n (250 ms each)
set spell 30           seconds of barking before it responds (0-600, 0 = at once)
set cooldown 5000      ms between bursts
set maxhour 12         bursts allowed per rolling hour
set burst 800          burst length, ms (100-2000)
set freq 23000 27000   sweep range, Hz (23000-40000)
set sweep 120          sweep period, ms
defaults               restore default settings (also disarms)
test [ms]              fire one burst after a 10 s countdown, even in dry run
stop                   cancel a test countdown
capture on|off         send loud sounds to the PC as 1 s clips
rec <seconds>          send continuous audio to the PC as 1 s clips
scores on|off          print every slice score
level [seconds]        print mic level (check gain/clipping)
reboot
```

Settings are saved to flash and survive a reboot. Each event is one CSV-style
line, so you can log the serial port to a file and graph it later:

```
EVT,<uptime_ms>,<bark|would_fire|burst|burst_busy|cooldown|hourly_cap|low_supply|high_supply>,<score>,<bursts_last_hour>
SPELL,<start_ms>,<length_s>,<bark_slices>
STAT,<uptime_ms>,floor=-61.8,slices=...,barks=...,bursts=...,would_fire=...,suppressed=...,overruns=...
```

A `SPELL` line sums up each run of barking of 5 s or more, once it has been quiet for 10 s.
With the carrier build, `STAT` lines also end with `supply=<volts>`.

## Getting it working, step by step

### 1. Bring-up

1. Flash it and open the monitor. You should see `I bark-deterrent starting`
   and the LED should go from blue to teal.
2. Run `level 20` and talk or clap. RMS should sit well below 0 dBFS and the
   peak should never hit `CLIPPING`. If it does, raise `kMicShift` in
   `config.h`. If even loud sounds barely move the bar, lower it.
3. Clear the area of people and pets, point the piezo away from you, run `test 1000`
   and step at least 2.5 m back during the countdown. You may not hear it even though
   it's loud. Check it with a cheap **bat detector**, or an oscilloscope across the piezo.
4. Run `set spell 0` so it responds at once, then play a dog-barking video near the
   mic. The placeholder detector should flash yellow, then magenta ("would fire").
   Clapping, footsteps, laughing and coughing can set it off too. Run `set spell 30`
   when you're done.

### 2. Collect training data

```sh
pip install -r tools/requirements.txt
python tools/capture_clips.py /dev/ttyUSB0            # every loud sound -> dataset/unlabeled/*.wav
python tools/capture_clips.py /dev/ttyUSB0 --rec 600  # 10 min of background -> noise class
```

Leave the device **where it will be deployed**: matching the real mic and
location matters more than anything else. Listen to the clips and sort them
into `bark/` and `noise/` folders. Put voices, doors, birds, cars and TV in
`noise/` (or their own classes). Aim for at least a few hundred clips per
class. Public data helps fill gaps: UrbanSound8K's `dog_bark` class,
AudioSet's "Bark" label, ESC-50's `dog` class.

### 3. Train in Edge Impulse

1. Create a project named **`bark_detector`** at [edgeimpulse.com](https://edgeimpulse.com).
2. *Data acquisition:* upload the WAVs, labelled `bark` / `noise` (the
   firmware looks for a class called exactly `bark`; change `BARK_LABEL` in
   `config.h` otherwise).
3. *Impulse design:* time-series input at **16000 Hz**, **1000 ms window**,
   **Audio (MFE)** processing, **Classification** learning block.
4. Generate features, train, and check the confusion matrix on the test set.
   False positives on `noise` matter more than missed barks.
5. *Deployment:* **Arduino library**, quantized (int8), EON compiler on.

### 4. Deploy the model

Unzip the downloaded library into `lib/` (you should get
`lib/bark_detector_inferencing/`), then `pio run -t upload`. `status` should
now say `detector: edge-impulse`. Use `scores on` to watch live scores.

### 5. Dry run, then arm

Leave it in dry run for a few days with the serial output logged to a file. This adds
the time of day to each line and saves it:

```sh
pio device monitor --filter time --filter log2file
```

Count the `would_fire` events against what actually happened. Raise
`threshold` or `k` if it fires on the wrong things. Once you're happy, `arm`.

It refuses to arm on the placeholder detector, which would punish your dog for any
loud sound. `arm force` overrides that until the next restart. It's meant for short
bench tests with no animals nearby.

## Tests

```sh
make -C test/host                          # C++ logic: policy, burst limits, sound gate, sweep, settings, supply
python -m unittest discover -s tools       # serial clip parser
```

## Layout

```
include/config.h          pins and compile-time constants
src/main.cpp              tasks, console commands, button
src/audio_input.*         INMP441 over I2S (std mode, 32-bit slots -> 16-bit PCM)
src/detector.*            Edge Impulse model or placeholder
src/ultrasonic.*          MCPWM complementary sweep -> H-bridge
src/status_led.*          NeoPixel feedback
src/console.*             serial logging + clip framing
src/settings_store.*      NVS persistence
lib/bark_logic/           board-independent logic (host-tested)
tools/capture_clips.py    saves streamed clips as WAV
test/host/                host unit tests (make)
hardware/pcb/             carrier board: KiCad files, Gerbers, parts list
hardware/case/            3D-printed case: STL files, STEP model, print guide
```

## Using it safely

Nothing here has been built or tested yet. Have someone qualified check it before you use it.

**Power**

- Use a safety-certified **12 V DC, 1–2 A** adapter marked **Class 2** or **LPS**, with a
  5.5 × 2.1 mm plug, centre positive. Laptop adapters can share this plug at 19–24 V:
  don't use one.
- Keep the adapter indoors, or use an outdoor-rated one in a weatherproof cover. Plug it
  into a GFCI (RCD) outlet, and run only the 12 V cable outside.
- Keep every cable out of a dog's reach.

**Where to put it**

- Mount it **at least 2.2 m up**, out of children's reach and above head height: the roof
  stands well out from the wall.
- Keep it **at least 2.5 m** from where people sit or play, and from where the dog rests.
- Check the wall for hidden cables and pipes before you drill.

**Sound**

You may not hear it, but it's loud. These are estimates for the 250ET250 straight ahead
at 12 V, from the maker's typical curve:

| Distance | Loudest moment of the sweep |
|---|---|
| 0.3 m | about 120 dB |
| 1 m | about 109 dB |
| 2.5 m | about 100 dB |

- Some children and young adults can hear these frequencies. If anyone notices pain,
  pressure, ringing or a headache, switch it off.
- Never run a test burst with a person or pet within 2.5 m in front.

**Animals**

- Never aim it at a dog that is tied up, crated or kennelled, or at hutches, cages or
  aviaries. The dog must always be able to walk away.
- It reaches every animal in range, including cats, rabbits and rodents, and dogs that
  weren't barking.
- Stop using it if the dog cowers, hides, shakes or barks more.

**A neighbour's dog**

- Leave it in dry run first. A dated log of `SPELL` lines gives you something to show the
  neighbour, or whoever handles noise complaints.
- Don't arm it without the owner's agreement. You can't see how the dog reacts, or
  whether it can get away. Long spells often mean a dog is alone, bored or anxious, and
  an unpleasant sound can make that worse.
- Don't expect much through a fence. Walls, solid fences and hedges block most
  ultrasound, and it fades quickly with distance.
- Recording training clips can pick up people's voices. Check your local rules, and
  delete any clip with speech in it.

**The law**

Some places restrict devices that train animals with unpleasant sounds, and noise or
nuisance rules can apply next to neighbours. Check yours first.

## Things to keep in mind

- **Results vary.** Many dogs get used to ultrasonic deterrents, and deaf or
  older dogs won't react. It works best alongside reward-based training. Use
  the logs to see whether barking is actually going down.
- The cooldown and hourly cap also cover test bursts. They are there to stop a mistake
  becoming continuous output, so keep them.

## Troubleshooting

| Symptom | Check |
|---|---|
| No serial output | You're on the native USB port: uncomment `ARDUINO_USB_CDC_ON_BOOT` in `platformio.ini`, or use the UART port |
| LED never lights | Your board revision may use another pin: change `kPinStatusLed` (some S3 boards use GPIO38) |
| `level` shows about -90 dBFS and never moves | Mic wiring. L/R must go to GND, and SCK/WS/SD to the right pins |
| Placeholder fires on everything | Expected: train a model. Meanwhile, raise `k` |
| `overruns` keeps rising | The model is too slow for 250 ms slices. Use a smaller model or enable EON |
| `E model has no class named 'bark'` | Rename the class in Edge Impulse or change `BARK_LABEL` |
