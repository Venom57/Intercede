"""Write bark_carrier.kicad_sch from design.py.

    python3 make_schematic.py OUTDIR

Every pin gets a net label, so the drawing needs no wires and the connections
are exactly the ones in design.py.
"""

from __future__ import annotations

import math
import sys
import uuid
from pathlib import Path

import design as D
import symlib
from sexpr import Q, dump

NAME = "bark_carrier"
ROOT = str(uuid.uuid5(uuid.NAMESPACE_URL, "bark-carrier/root"))

BLOCKS = [  # title, x0, y0, x1, y1
    ("12 V input and protection", 12, 26, 128, 86),
    ("5 V buck converter (2 A)", 134, 26, 288, 86),
    ("Transducer H-bridge", 12, 96, 128, 186),
    ("Status LED", 134, 96, 210, 172),
    ("Microphone, button", 216, 96, 288, 186),
    ("Supply sense, 1:6", 134, 178, 210, 222),
    ("Lonely Binary ESP32-S3 dev board", 296, 26, 408, 160),
    ("Expansion and wire mode", 296, 166, 408, 212),
    ("Mounting holes", 296, 216, 408, 240),
]
NOTES = [
    ("Pin order from Lonely Binary's drawing. Wire a board with another pinout to J9.", 298, 156),
    ("F1 limits fault current, D1 blocks a reversed supply, D2 clamps surges near 39 V.", 14, 83),
    ("R1 enables U1 automatically. Fit R2 only to set a higher start voltage.", 136, 83),
    ("R11/R13 keep both inputs low during reset. R6 limits the current into the piezo.", 14, 183),
    ("D4 lowers the LED supply so its data input accepts 3.3 V.", 136, 169),
    ("GPIO1 reads (VIN / 6): 12 V gives 2.0 V. Bursts stop above 14.5 V.", 136, 219),
]


def uid(*parts) -> list:
    return ["uuid", str(uuid.uuid5(uuid.NAMESPACE_URL, "bark-carrier/" + "/".join(map(str, parts))))]


def effects(size=1.27, hide=False, justify=None):
    e = ["effects", ["font", ["size", size, size]]]
    if justify:
        e.append(["justify", *justify])
    if hide:
        e.append("hide")
    return e


def pin_at(px, py, pa, X, Y, rot):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return round(X + px * c - py * s, 4), round(Y - (px * s + py * c), 4), (pa + rot) % 360


def symbol(ref, lib_id, value, footprint, X, Y, rot, nets, extra=(), dnp=False, on_board=True):
    out = ["symbol", ["lib_id", Q(lib_id)], ["at", X, Y, rot], ["unit", "1"],
           ["in_bom", "no" if dnp or ref.startswith(("#", "H", "TP")) else "yes"], ["on_board", "yes" if on_board else "no"],
           ["dnp", "yes" if dnp else "no"], uid(ref)]
    pins = symlib.pins(lib_id)
    small = lib_id.startswith("Device:") or lib_id.startswith("Diode:")
    if small:
        vertical = (rot % 180 == 0) == (abs(next(iter(pins.values()))[1]) > 1)
        if vertical:
            rp, vp, just = (X + 2.54, Y - 1.27), (X + 2.54, Y + 1.27), ("left",)
        else:
            rp, vp, just = (X, Y - 3.81), (X, Y + 3.81), None
    else:
        top = max(abs(p[1]) for p in pins.values())
        if lib_id.startswith("Connector_Generic:") or "Screw" in lib_id:
            ys = [-p[1] for p in pins.values()]
            rp, vp, just = (X, Y + min(ys) - 5.08), (X, Y + min(ys) - 2.54), None
            if rot == 180:
                rp, vp = (X, Y - max(ys) - 5.08), (X, Y - max(ys) - 2.54)
        elif "MountingHole" in lib_id or "TestPoint" in lib_id or "PWR_FLAG" in lib_id:
            rp, vp, just = (X, Y - 7.62), (X, Y - 5.08), None
        else:
            rp, vp, just = (X + 3.81, Y - top - 1.27), (X + 3.81, Y - top + 1.27), ("left",)
    hidden = ref.startswith("#")
    fa = 90 if rot in (90, 270) else 0  # field angles are relative to the symbol
    out += [
        ["property", Q("Reference"), Q(ref), ["at", *rp, fa], effects(hide=hidden, justify=just)],
        ["property", Q("Value"), Q(value), ["at", *vp, fa], effects(hide=hidden, justify=just)],
        ["property", Q("Footprint"), Q(footprint), ["at", X, Y, 0], effects(hide=True)],
        ["property", Q("Datasheet"), Q("~"), ["at", X, Y, 0], effects(hide=True)],
    ]
    for k, v in extra:
        if v:
            out.append(["property", Q(k), Q(v), ["at", X, Y, 0], effects(hide=True)])
    for num in pins:
        out.append(["pin", Q(num), uid(ref, "pin", num)])
    out.append(["instances", ["project", Q(NAME), ["path", Q("/" + ROOT), ["reference", Q(ref)], ["unit", "1"]]]])

    labels = []
    seen = set()
    for num, (px, py, pa, _name, _type) in pins.items():
        x, y, a = pin_at(px, py, pa, X, Y, rot)
        if (x, y) in seen:
            continue  # stacked pins (the DRV8871's grounds)
        seen.add((x, y))
        net = nets.get(num, "")
        if not net:
            labels.append(["no_connect", ["at", x, y], uid(ref, "nc", num)])
            continue
        ang = int((a + 180) % 360)
        just = {0: ("left", "bottom"), 90: ("left", "bottom"), 180: ("right", "bottom"), 270: ("right", "bottom")}[ang]
        labels.append(["label", Q(net), ["at", x, y, ang], effects(justify=just), uid(ref, "label", num)])
    return out, labels


def main(out: Path) -> None:
    libs, items = {}, []
    todo = [(p.ref, p.lib_id, p.value, p.footprint, *p.sch, p.nets,
             (("MPN", p.mpn), ("Note", p.note)), p.dnp, True) for p in D.PARTS]
    for i, (net, (x, y)) in enumerate(D.PWR_FLAGS):
        todo.append((f"#FLG{i + 1}", "power:PWR_FLAG", "PWR_FLAG", "", x, y, 0, {"1": net}, (), False, True))
    pos = set()
    for ref, lib_id, value, fp, X, Y, rot, nets, extra, dnp, on_board in todo:
        libs.setdefault(lib_id, symlib.load(lib_id))
        s, labels = symbol(ref, lib_id, value, fp, X, Y, rot, nets, extra, dnp, on_board)
        items.append(s)
        items += labels
        for lb in labels:
            at = lb[2] if lb[0] == "label" else lb[1]
            key = (at[1], at[2])
            if key in pos:
                raise SystemExit(f"two pins share the point {key} near {ref}")
            pos.add(key)
    for title, x0, y0, x1, y1 in BLOCKS:
        items.append(["rectangle", ["start", x0, y0], ["end", x1, y1],
                      ["stroke", ["width", 0.15], ["type", "dash"]], ["fill", ["type", "none"]], uid("block", title)])
        items.append(["text", Q(title), ["at", x0 + 1.5, y0 - 1.0, 0], effects(2.0, justify=("left", "bottom")), uid("title", title)])
    for text, x, y in NOTES:
        items.append(["text", Q(text), ["at", x, y, 0], effects(1.27, justify=("left", "bottom")), uid("note", text)])
    sch = ["kicad_sch", ["version", "20230121"], ["generator", "eeschema"], ["uuid", ROOT], ["paper", Q("A3")],
           ["title_block", ["title", Q("Bark deterrent carrier board")], ["rev", Q("1")],
            ["comment", "1", Q("Generated from gen/design.py")]],
           ["lib_symbols", *libs.values()], *items,
           ["sheet_instances", ["path", Q("/"), ["page", Q("1")]]]]
    path = out / f"{NAME}.kicad_sch"
    path.write_text(dump(sch) + "\n")
    print(f"{path}: {len(D.PARTS)} parts")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
