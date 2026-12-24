# 3D-printed case

An outdoor wall or post box for the [carrier board](../pcb/README.md), the Lonely Binary
ESP32-S3 and one ultrasonic transducer. Outside size is about 94 × 112 mm, and it stands
77 mm off the wall including the transducer tube.

> Nothing here has been printed or weather-tested yet. Have someone qualified check the
> design before you use it, and print the ring, lid and retainer first to test the fits.

`bark-deterrent-enclosure.step` holds the whole assembly for editing in other CAD software.

## Measure these before printing

| Part | The case expects |
|---|---|
| Transducer | **25.0 mm** across and 11.9 mm deep without its pins (Pro-Wave 250ET250). The ring's pocket is 25.6 mm across, and it takes a can up to about **12.5 mm** deep |
| INMP441 board | **Round, 14 mm**, two rows of three pins, sound hole in the centre. Some sellers ship a rectangular board, which won't fit |
| Dev board | Lonely Binary Gold Edition, two USB-C ports on the bottom edge |
| 12 V plug | 5.5 × 2.1 mm, straight, body no more than 12 mm across |

A different transducer needs only a new `adapter.stl` and `grille.stl`. The model takes
15–51 mm across and 8–30 mm deep.

## What to print

Each STL is already laid flat. None should need supports. Use PETG or ASA outdoors;
PLA softens in the sun.

| File | Part | Material | Walls / infill |
|---|---|---|---|
| `base.stl` | Box | PETG or ASA | 4 / 25% |
| `lid.stl` | Lid with hood | PETG or ASA | 3 / 25% |
| `eye.stl` | Transducer tube | PETG or ASA | 3 / 30% |
| `adapter.stl` | Transducer ring | PETG or ASA | 3 / 20% |
| `grille.stl` | Grille | PETG or ASA | 2 / 100% |
| `retainer.stl` | Microphone clamp | PETG or ASA | 3 / 100% |
| `light_pipe.stl` | Status light pipe | Clear PETG | 2 / 100% |
| `gasket.stl` | Lid gasket | TPU 95A | 2 / 100% |
| `seal.stl` | Tube gasket | TPU 95A | 2 / 100% |
| `usb_plug.stl` | USB slot plug | TPU 95A | 2 / 100% |

## Hardware

| Qty | Item | Where |
|---|---|---|
| 11 | M3 heat-set insert, 5.7 mm long, for a 4.0 mm hole | 8 in the base, 3 in the ring |
| 4 | M3 × 10 countersunk screw, stainless | Lid |
| 3 | M3 × 12 countersunk screw, stainless | Transducer tube |
| 4 | M3 × 6 button-head screw | Circuit board |
| 2 | M2 × 5 self-tapping screw for plastic | Microphone clamp |
| 1 | 12 mm momentary push button, IP67 | Lid |
| 1 | Acoustic mesh or vent membrane disc, 4 mm | Behind the mic port |
| 1 | Neutral-cure silicone sealant | Transducer and ring |
| 2 | 4 × 30 mm screws with wall plugs, or hose clamps up to 14 mm wide | Mounting |

## Things to get right

- **Transducer wiring:** its metal can is joined to one pin. Heat-shrink both joints and
  don't let the can touch other metal.
- **Sealing:** run neutral-cure silicone around the can, never on its face, which has to
  vibrate. The face sits 0.6 mm behind the grille bars.
- **Microphone:** the bare side faces the port, with the pin rows above and below it. The
  solder joints sit in the two slots.
- **Gland hole:** leave the knockout in the bottom closed unless you hard-wire 12 V.
- **Rain:** the gaskets and silicone are meant to keep rain out, but the case has no
  tested waterproof rating. Mount it hood up, and leave the drain hole clear.
