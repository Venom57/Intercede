# Carrier board

An 80 × 90 mm two-layer board. One 12 V supply powers everything, and the
ESP32-S3 dev board, microphone, transducer and button plug into it.

> **Not built or tested yet.** The design passes KiCad's layout checks and the
> board matches the schematic pin for pin, but nobody has made one. Have someone
> with electronics experience look over the schematic before you order, and
> order the smallest batch first.

![Top of the board](fab/bark_carrier_top.png)

## Before you order

1. **Check you have the same dev board.** J6/J7 fit the Lonely Binary **ESP32-S3
   DevKitC-1 Gold Edition**: two USB-C ports on the bottom edge (UART left, USB right)
   and 22 pins per side, 22.86 mm apart. Pin order and size come from Lonely Binary's
   [drawing and 3D model](https://github.com/Lonely-Binary/cad/releases/tag/esp32-s3-gold-male-pin-v1.6),
   and the printed labels match on all 44 pins. It needs its **male pins** soldered on;
   the version sold without them needs that done first.
   For any other board, compare every pin. If one differs, leave J6/J7 empty and wire the
   board to **J9**, which carries every signal it needs.
2. **Check the transducer.** The bridge puts the supply voltage across it in both
   directions: about 24 V peak to peak, or 11.6 Vrms, from a 12 V supply. Its rating must
   allow that. The Pro-Wave 250ET250 the case is sized for takes 15 Vrms.
3. **Check part stock and footprints** against the parts list, above all U1, U2, L1 and J1.

## What's on it

| Block | Parts | What it does |
|---|---|---|
| 12 V input | J1 (5.5/2.1 mm jack, centre positive) or J2 (screw terminal) | Use one, not both |
| Protection | F1, D1, D2 | 1.1 A resettable fuse, reversed-supply blocking, surge clamp (SMAJ24A) |
| 5 V supply | U1 AP63205 | 2 A buck converter for the ESP32, mic and LED |
| Transducer driver | U2 DRV8871 | H-bridge on GPIO12/13, current limit about 1.9 A. R11/R13 hold it off while the ESP32 boots |
| Supply sense | R7, R8 | GPIO1 reads the 12 V rail divided by 6 |
| Status LED | D5 | Repeats the dev board's GPIO48 LED under the case's light pipe |

Use a safety-certified **12 V DC, 1–2 A** adapter marked **Class 2** or **LPS**, centre
positive. The fuse sits after both power inputs, so the adapter itself has to limit a short
at the jack: don't use a bigger one. Laptop adapters can share this plug at 19–24 V; the
firmware blocks bursts above 14.5 V, but don't rely on that. Keep the adapter indoors or
in a weatherproof cover, on a GFCI (RCD) outlet.

D3 keeps USB power out of the 5 V converter, so you can have USB plugged in for the serial
console while 12 V is on.

## Connectors

| Ref | Pins | For |
|---|---|---|
| J3 | 2-way screw terminal | Transducer (either way round) |
| J4 | 3V, G, LR, WS, CK, SD | INMP441 mic. Match the **names**, since breakouts order their pins differently |
| J5 | button, G | Panel button, same job as BOOT |
| J8 | 3V, GPIO7, 15, 16, G | Spare pins for add-ons (3.3 V only) |
| J9 | every dev board signal | Wiring a dev board with a different pinout |
| TP1–TP3 | 12 V, 5 V, GND | Test points |

## Files

| File | For |
|---|---|
| `fab/bark_carrier_gerbers.zip` | Board order: 2 layers, 1.6 mm, 1 oz copper |
| `fab/bark_carrier_bom.csv` | Parts list |
| `fab/bark_carrier_positions.csv` | Assembly placement, surface-mount parts only. Check rotations in the assembler's preview |
| `fab/bark_carrier_schematic.pdf` | Schematic |
| `bark_carrier.kicad_pcb`, `.kicad_sch` | KiCad 7 or later |
| `mechanical.json` | Dimensions the case is built around |

U1 and U2 are hard to solder by hand (U2 has a pad underneath), so ordering the
surface-mount parts assembled is the easier route.

## First power-up

Do this **without** the dev board, mic or transducer fitted, using a bench supply
limited to about 100 mA if you have one.

1. With power off, check that TP1–TP3 and TP2–TP3 aren't shorted.
2. Apply 12 V. TP1 should read a little under 12 V and TP2 **5.0 V**. If anything gets hot or
   TP2 is off, stop.
3. Power off, fit the dev board (antenna end towards "ANTENNA END"), power on and
   check that its 3V3 pin reads 3.3 V.
4. Flash the carrier build: `pio run -e carrier -t upload`. `status` should report a
   12 V supply close to TP1.
5. Add the mic and check it with `level 20`. Add the transducer last. Then clear people and pets
   from in front of it, run `test 500`, and step 2.5 m back during the 10 s countdown.

If the supply is missing or drops below 7 V, the firmware blocks bursts, logs
`low_supply`, and blinks the LED orange while armed. Above 14.5 V it blocks bursts, logs
`high_supply` and blinks orange all the time.

## Changing the design

`gen/design.py` holds the parts, connections and positions. The schematic and the
board are both generated from it, so edits made in KiCad are lost the next time you
run these:

```sh
cd gen                                             # needs KiCad 7, Java, xvfb, rsvg-convert
FREEROUTING_JAR=freerouting-1.9.0.jar ./route.sh /tmp/board   # place, autoroute, check
python3 make_schematic.py /tmp/board
python3 check_netlist.py /tmp/board                # schematic and board must agree
./export.sh /tmp/board                             # copies the results here
```
