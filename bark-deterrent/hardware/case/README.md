# 3D-printed case

An outdoor wall or post box for the [carrier board](../pcb/README.md), the Lonely Binary
ESP32-S3 and one ultrasonic transducer. With the roof and mounting ears it is about
118 mm wide and 168 mm tall, and it stands 113 mm off the wall.

> **Read [Using it safely](../../README.md#using-it-safely) first:** it covers the power
> adapter, mounting height, and distances from people and animals.
>
> Nothing here has been printed or weather-tested yet. Have someone qualified check the
> design before you use it, and print the ring, lid and retainer first to test the fits.

`bark-deterrent-enclosure.step` holds the whole assembly for editing in other CAD software.

## Measure these before printing

| Part | The case expects |
|---|---|
| Transducer | **25.0 mm** across and 11.9 mm deep without its pins (Pro-Wave 250ET250). The ring's pocket is 25.6 mm across, and it takes a can up to about **12.5 mm** deep |
| INMP441 board | **Round, 14 mm**, two rows of three pins, sound hole in the centre. Some sellers ship a rectangular board, which won't fit |
| Dev board | Lonely Binary Gold Edition, two USB-C ports on the bottom edge |
| 12 V plug | 5.5 × 2.1 mm, straight, body no more than 12 mm across, on a certified 12 V, 1–2 A adapter marked Class 2 or LPS |

A different transducer needs only a new `adapter.stl` and `grille.stl`. The model takes
15–51 mm across and 8–30 mm deep.

## What to print

Each STL is already laid flat. None should need supports. Use PETG or ASA outdoors;
PLA softens in the sun. The base is the big one: 118 × 168 mm on the bed, 113 mm tall and
about 224 g.

| File | Part | Material | Walls / infill |
|---|---|---|---|
| `base.stl` | Box with roof | PETG or ASA | 4 / 25% |
| `lid.stl` | Front lid | PETG or ASA | 3 / 25% |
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
- **Where to mount it:** at least 2.2 m up and out of children's reach, and at least 2.5 m
  from where people sit or play and from where the dog rests. Check the wall for hidden
  cables and pipes before you drill.
- **Mounting:** drive the top screw into the wall first (head 7–9 mm across), hang the box on
  its keyhole, then add the bottom screw. The two screws sit about 153 mm apart.
- **Top lid screws:** they are under the roof. Use a 2 mm hex driver with a shaft of 60 mm
  or longer.
- **Rain:** the roof is meant to keep off rain slanting up to about 65° from straight down at
  the mic and button, 47° at the status light, and 31° at the top of the transducer's face.
  Those angles are calculated, not tested, and the case has no tested waterproof rating.
  Mount it roof up, and leave the drain hole clear.

## Roof size

The roof reaches 48 mm past the lid and 12 mm past each side. In the model, `roof_reach` can
be 20–65 mm, `roof_side` 9–20 mm and `roof_slope` 5–10°. Only `base.stl` changes.
