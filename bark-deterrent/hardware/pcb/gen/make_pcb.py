"""Build the carrier board with KiCad's pcbnew API.

    python3 make_pcb.py place  OUTDIR   # parts, outline, zones -> .kicad_pcb + .dsn
    python3 make_pcb.py finish OUTDIR   # import routed .ses, add vias/silk, fill, DRC

Routing between the two steps is done by Freerouting (see route.sh).
"""

from __future__ import annotations

import math
import re
import sys
import uuid
from pathlib import Path

import pcbnew

import design as D
from sexpr import find, find_all, parse

FPDIR = "/usr/share/kicad/footprints"
OX, OY = 100.0, 100.0  # where the board sits on the KiCad page
NAME = "bark_carrier"
mm = pcbnew.FromMM


def P(x: float, y: float) -> pcbnew.VECTOR2I:
    """Board coordinates (y up, origin bottom-left) to KiCad (y down)."""
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + D.BOARD_H - y))


def sym_uuid(ref: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"bark-carrier/{ref}"))


def all_nets() -> list[str]:
    names = {"GND"}
    for p in D.PARTS:
        names.update(n for n in p.nets.values() if n)
    return sorted(names)


# --------------------------------------------------------------------- place
def place(out: Path) -> None:
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    ds = board.GetDesignSettings()
    ds.m_MinClearance = mm(0.2)
    ds.m_TrackMinWidth = mm(0.2)
    ds.m_ViasMinSize = mm(0.6)
    ds.m_MinThroughDrill = mm(0.3)
    ds.m_CopperEdgeClearance = mm(0.3)
    ds.m_HoleToHoleMin = mm(0.25)
    dc = ds.m_NetSettings.m_DefaultNetClass
    dc.SetClearance(mm(0.2))
    dc.SetTrackWidth(mm(D.SIGNAL_W))
    dc.SetViaDiameter(mm(0.7))
    dc.SetViaDrill(mm(0.35))

    nets = {}
    for name in all_nets():
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni

    for part in D.PARTS:
        if part.pcb is None:
            continue
        lib, fpname = part.footprint.split(":")
        fp = pcbnew.FootprintLoad(f"{FPDIR}/{lib}.pretty", fpname)
        if fp is None:
            raise SystemExit(f"footprint not found: {part.footprint}")
        fp.SetFPID(pcbnew.LIB_ID(lib, fpname))
        fp.SetReference(part.ref)
        fp.SetValue(part.value)
        fp.SetPath(pcbnew.KIID_PATH(f"/{sym_uuid(part.ref)}"))
        if part.mpn:
            fp.SetProperty("MPN", part.mpn)
        if part.dnp:
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        board.Add(fp)
        x, y, rot = part.pcb
        fp.SetPosition(P(x, y))
        fp.SetOrientationDegrees(rot)
        for pad in fp.Pads():
            net = part.nets.get(pad.GetNumber(), "")
            if net:
                pad.SetNet(nets[net])
        # Keep reference text small and readable.
        ref = fp.Reference()
        ref.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        ref.SetTextThickness(mm(0.12))

    _outline(board)
    _zones(board, nets["GND"])
    _ground_fanout(board, nets["GND"])
    pcb = out / f"{NAME}.kicad_pcb"
    board.Save(str(pcb))
    dsn = out / f"{NAME}.dsn"
    if not pcbnew.ExportSpecctraDSN(board, str(dsn)):
        raise SystemExit("DSN export failed")
    _add_power_class(dsn)
    print(f"placed {len(board.GetFootprints())} footprints, {len(nets)} nets -> {pcb}")


def _outline(board) -> None:
    w, h, r = D.BOARD_W, D.BOARD_H, D.CORNER_R

    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(*a))
        s.SetEnd(P(*b))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        board.Add(s)

    def arc(c, a0):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        pts = [(c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a)))
               for a in (a0, a0 + 45, a0 + 90)]
        s.SetArcGeometry(P(*pts[0]), P(*pts[1]), P(*pts[2]))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        board.Add(s)

    seg((r, 0), (w - r, 0))
    seg((w, r), (w, h - r))
    seg((w - r, h), (r, h))
    seg((0, h - r), (0, r))
    arc((w - r, r), 270)
    arc((w - r, h - r), 0)
    arc((r, h - r), 90)
    arc((r, r), 180)


def _rect_zone(board, x0, y0, x1, y1):
    z = pcbnew.ZONE(board)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        p = P(x, y)
        ol.Append(p.x, p.y)
    return z


def _zones(board, gnd) -> None:
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = _rect_zone(board, 0.3, 0.3, D.BOARD_W - 0.3, D.BOARD_H - 0.3)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetLocalClearance(mm(0.3))
        z.SetMinThickness(mm(0.25))
        z.SetThermalReliefGap(mm(0.4))
        z.SetThermalReliefSpokeWidth(mm(0.5))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetZoneName(f"GND_{'top' if layer == pcbnew.F_Cu else 'bottom'}")
        board.Add(z)
    lx, ly, _ = next(p.pcb for p in D.PARTS if p.ref == "L1")
    _keepout(board, "antenna_keepout", D.ANTENNA_KEEPOUT, (pcbnew.F_Cu, pcbnew.B_Cu), pour=False)
    # No signals between the switching inductor's pads.
    _keepout(board, "inductor_keepout", (lx - 0.8, ly - 2.9, lx + 0.8, ly + 2.9), (pcbnew.F_Cu,), pour=True)


def _keepout(board, name, rect, layers, pour) -> None:
    k = _rect_zone(board, *rect)
    k.SetIsRuleArea(True)
    ls = pcbnew.LSET()
    for layer in layers:
        ls.AddLayer(layer)
    k.SetLayerSet(ls)
    k.SetDoNotAllowCopperPour(not pour)
    k.SetDoNotAllowTracks(True)
    k.SetDoNotAllowVias(True)
    k.SetDoNotAllowPads(False)
    k.SetDoNotAllowFootprints(False)
    k.SetZoneName(name)
    board.Add(k)


def _track(board, a, b, width, net):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(a)
    t.SetEnd(b)
    t.SetWidth(mm(width))
    t.SetLayer(pcbnew.F_Cu)
    t.SetNet(net)
    board.Add(t)


def _ground_fanout(board, gnd) -> None:
    """Tie each surface-mount GND pad to the bottom ground plane with its own via."""
    pads = [p for fp in board.GetFootprints() for p in fp.Pads()]
    u2 = board.FindFootprintByReference("U2")
    ep = next(p for p in u2.Pads() if p.GetNumber() == "9").GetParent().GetPosition()
    for p in u2.Pads():
        if p.GetNumber() in ("1", "7"):  # ground pins run straight into the thermal pad
            c = p.GetPosition()
            _track(board, c, pcbnew.VECTOR2I(ep.x + (mm(1.0) if c.x > ep.x else mm(-1.0)), c.y), 0.5, gnd)
    placed = []
    for p in pads:
        if (p.GetNetname() != "GND" or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD
                or p.GetParent().GetReference() == "U2"):
            continue
        c, bb = p.GetPosition(), p.GetBoundingBox()
        # Prefer the side facing away from the part's centre.
        fc = p.GetParent().GetPosition()
        away = math.atan2(c.y - fc.y, c.x - fc.x)
        best = None
        for step in range(16):
            ang = away + math.radians(22.5) * ((step + 1) // 2) * (1 if step % 2 else -1)
            ux, uy = math.cos(ang), math.sin(ang)
            reach = min((bb.GetWidth() / 2 / abs(ux)) if abs(ux) > 1e-6 else 1e12,
                        (bb.GetHeight() / 2 / abs(uy)) if abs(uy) > 1e-6 else 1e12)
            for extra in (0.6, 0.9, 1.2):
                v = pcbnew.VECTOR2I(int(c.x + ux * (reach + mm(extra))), int(c.y + uy * (reach + mm(extra))))
                ok = all(_rect_gap(v, q.GetBoundingBox()) > mm(0.4 + (0.25 if q.GetNetname() != "GND" else 0.0))
                         for q in pads if q is not p)
                ok = ok and all(math.hypot(v.x - w.x, v.y - w.y) > mm(1.0) for w in placed)
                if ok:
                    best = v
                    break
            if best:
                break
        if best is None:
            raise SystemExit(f"no room for a ground via at {p.GetParent().GetReference()}-{p.GetNumber()}")
        placed.append(best)
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(best)
        via.SetWidth(mm(0.7))
        via.SetDrill(mm(0.35))
        via.SetNet(gnd)
        board.Add(via)
        _track(board, c, best, 0.5, gnd)
    # J9's two ground pins would otherwise be fenced in by the signals around them.
    j9 = board.FindFootprintByReference("J9")
    g2, g4 = (j9.FindPadByNumber(n).GetPosition() for n in ("2", "4"))
    out = pcbnew.VECTOR2I(g2.x + mm(2.2), g2.y - mm(2.2))
    _track(board, g2, g4, 0.5, gnd)
    _track(board, g2, out, 0.5, gnd)
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(out)
    via.SetWidth(mm(0.7))
    via.SetDrill(mm(0.35))
    via.SetNet(gnd)
    board.Add(via)
    print(f"ground vias at pads: {len(placed)}")


def _rect_gap(p, bb) -> float:
    dx = max(bb.GetLeft() - p.x, 0, p.x - bb.GetRight())
    dy = max(bb.GetTop() - p.y, 0, p.y - bb.GetBottom())
    return math.hypot(dx, dy)


def _add_power_class(dsn: Path) -> None:
    """Give power nets wider tracks in the Specctra file Freerouting reads."""
    text = dsn.read_text()
    head = '(class kicad_default ""'
    i = text.index(head) + len(head)
    j = text.index("(circuit", i)
    members = [n for n in text[i:j].split() if n not in D.NET_WIDTH]
    text = text[:i] + " " + " ".join(members) + "\n      " + text[j:]
    classes: dict[float, list[str]] = {}
    for net, w in D.NET_WIDTH.items():
        classes.setdefault(w, []).append(net)
    blocks = "".join(
        f"    (class power_{int(w * 1000)}um {' '.join(nets)}\n"
        f"      (circuit (use_via \"Via[0-1]_800:400_um\"))\n"
        f"      (rule (width {int(w * 1000)}) (clearance 250))\n"
        f"    )\n" for w, nets in sorted(classes.items()))
    padstack = ("    (padstack \"Via[0-1]_800:400_um\"\n"
                "      (shape (circle F.Cu 800 0 0))\n"
                "      (shape (circle B.Cu 800 0 0))\n"
                "      (attach off)\n"
                "    )\n")
    k = text.index("    (padstack \"Via[0-1]_700:350_um\"")
    text = text[:k] + padstack + text[k:]
    text = text.replace('(via "Via[0-1]_700:350_um")', '(via "Via[0-1]_700:350_um" "Via[0-1]_800:400_um")', 1)
    w = text.rindex("  (wiring")
    net_end = text.rindex(")", 0, w)
    text = text[:net_end] + blocks.lstrip() + "  " + text[net_end:]
    dsn.write_text(text)


# -------------------------------------------------------------------- finish
SILK = [
    # text, x, y, size, rotation
    ("BARK DETERRENT v1", 31.5, 87.6, 1.2, 0),
    ("12V ONLY", 4.4, 14.9, 0.9, 0),
    ("CENTRE +", 4.4, 13.5, 0.8, 0),
    ("+", 24.04, 11.4, 1.2, 0),
    ("-", 29.12, 11.4, 1.2, 0),
    ("TRANSDUCER", 25.5, 84.5, 0.9, 0),
    ("USB END", 58.0, 2.5, 1.0, 0),
    ("ANTENNA END: KEEP METAL AWAY", 58.0, 75.0, 0.9, 0),
    ("UART", 52.3, 5.2, 0.9, 0),
    ("USB", 63.8, 5.2, 0.9, 0),
    ("LONELY BINARY ESP32-S3", 58.0, 33.0, 1.2, 90),
    ("OTHER BOARDS: CHECK PINOUT FIRST", 61.0, 33.0, 0.9, 90),
]
# Reference designators moved off pads and neighbours: (dx, dy) from the part's centre.
REF_AT = {
    "R5": (-3.9, 0), "R11": (-3.9, 0), "R13": (-3.9, 0), "C3": (-3.6, 0), "C4": (-3.0, 0),
    "R1": (0, 2.7), "R2": (0, -2.7), "C9": (0, -2.7), "C10": (0.2, -3.2), "R9": (-2.9, 0),
    "R10": (-3.3, 0), "C12": (-3.3, 0), "U1": (-0.6, 2.6), "D5": (0, 3.7),
}
# Pin labels: (part, pin, text, dx, dy)
PIN_LABELS = (
    [("J4", str(i + 1), t, 2.2, 0) for i, t in enumerate(["3V", "G", "LR", "WS", "CK", "SD"])]
    + [("J8", str(i + 1), t, 2.3, 0) for i, t in enumerate(["3V", "7", "15", "16", "G"])]
    + [("J9", str(i + 1), t, -2.2 if i % 2 == 0 else 2.2, 0)
       for i, t in enumerate(["5V", "G", "3V", "G", "4", "5", "6", "12", "13", "1", "48", "0"])]
    + [("J6", str(i + 1), t, 2.75, 0) for i, t in enumerate(D.J1_PINS)]
    + [("J7", str(i + 1), t, -2.75, 0) for i, t in enumerate(D.J3_PINS)]
    + [("J5", "2", "G", 1.9, 0)]
)


def finish(out: Path) -> None:
    pcb = out / f"{NAME}.kicad_pcb"
    board = pcbnew.LoadBoard(str(pcb))
    ses = out / f"{NAME}.ses"
    if ses.exists():
        _import_ses(board, ses)
    _stitch(board)
    _silk(board)
    # One 0.5 mm spoke per layer is plenty for the header ground pins and easier to solder.
    board.GetDesignSettings().m_MinResolvedSpokes = 1
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    board.Save(str(pcb))
    rpt = out / "drc_report.txt"
    pcbnew.WriteDRCReport(board, str(rpt), pcbnew.EDA_UNITS_MILLIMETRES, True)
    print(rpt.read_text()[-1500:])


def _import_ses(board, ses: Path) -> None:
    """Read Freerouting's session file (pcbnew's importer needs the GUI)."""
    routes = find(parse(ses.read_text()), "routes")
    per_mm = int(find(routes, "resolution")[2]) * 1000
    layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}

    def pt(x, y):
        return pcbnew.VECTOR2I(mm(float(x) / per_mm), mm(-float(y) / per_mm))

    n_seg = n_via = 0
    have = {(t.GetStart().x, t.GetStart().y) for t in board.GetTracks() if t.GetClass() == "PCB_VIA"}
    for net in find_all(find(routes, "network_out"), "net"):
        ni = board.FindNet(str(net[1]))
        for wire in find_all(net, "wire"):
            path = find(wire, "path")
            layer, width, xy = layers[path[1]], float(path[2]) / per_mm, path[3:]
            pts = [pt(xy[i], xy[i + 1]) for i in range(0, len(xy), 2)]
            for a, b in zip(pts, pts[1:]):
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(a)
                t.SetEnd(b)
                t.SetWidth(mm(width))
                t.SetLayer(layer)
                t.SetNet(ni)
                board.Add(t)
                n_seg += 1
        for via in find_all(net, "via"):
            at = pt(via[2], via[3])
            if any(math.hypot(at.x - x, at.y - y) < mm(0.05) for x, y in have):
                continue
            size, drill = (int(v) / 1000 for v in re.search(r"_(\d+):(\d+)_um", via[1]).groups())
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(at)
            v.SetWidth(mm(size))
            v.SetDrill(mm(drill))
            v.SetNet(ni)
            board.Add(v)
            n_via += 1
    print(f"imported {n_seg} track segments, {n_via} vias")


def _stitch(board) -> None:
    """A grid of GND vias tying the two pours together, kept clear of everything."""
    gnd = board.FindNet("GND")
    obstacles = []
    for fp in board.GetFootprints():
        bb = fp.GetBoundingBox(False, False)
        obstacles.append((bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
    tracks = [t for t in board.GetTracks()]
    kx0, ky0, kx1, ky1 = D.ANTENNA_KEEPOUT
    clear = mm(0.9)
    added = 0
    for gx in range(6, int(D.BOARD_W) - 3, 5):
        for gy in range(6, int(D.BOARD_H) - 3, 5):
            if kx0 - 1 <= gx <= kx1 + 1 and gy >= ky0 - 1:
                continue
            p = P(gx, gy)
            if any(l - clear < p.x < r + clear and t - clear < p.y < b + clear for l, t, r, b in obstacles):
                continue
            if any(_dist_to_track(p, t) < clear + t.GetWidth() / 2 for t in tracks):
                continue
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(p)
            v.SetWidth(mm(0.7))
            v.SetDrill(mm(0.35))
            v.SetNet(gnd)
            board.Add(v)
            added += 1
    print(f"stitching vias: {added}")


def _dist_to_track(p, t) -> float:
    a, b = t.GetStart(), t.GetEnd()
    if t.GetClass() == "PCB_VIA":
        return math.hypot(p.x - a.x, p.y - a.y)
    dx, dy = b.x - a.x, b.y - a.y
    L2 = dx * dx + dy * dy
    u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p.x - a.x) * dx + (p.y - a.y) * dy) / L2))
    return math.hypot(p.x - (a.x + u * dx), p.y - (a.y + u * dy))


def _silk(board) -> None:
    for text, x, y, size, rot in SILK:
        t = pcbnew.PCB_TEXT(board)
        t.SetText(text)
        t.SetPosition(P(x, y))
        t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(max(0.12, size * 0.15)))
        t.SetTextAngleDegrees(rot)
        board.Add(t)
    for ref, (dx, dy) in REF_AT.items():
        fp = board.FindFootprintByReference(ref)
        c = fp.GetPosition()
        fp.Reference().SetPosition(pcbnew.VECTOR2I(c.x + mm(dx), c.y - mm(dy)))
        fp.Reference().SetTextAngleDegrees(0)
        fp.Reference().SetKeepUpright(True)
    for i in range(len(D.HOLES)):
        board.FindFootprintByReference(f"H{i + 1}").Reference().SetVisible(False)
    for ref, num, text, dx, dy in PIN_LABELS:
        pad = board.FindFootprintByReference(ref).FindPadByNumber(num)
        t = pcbnew.PCB_TEXT(board)
        t.SetText(text.replace("IO", ""))
        c = pad.GetPosition()
        t.SetPosition(pcbnew.VECTOR2I(c.x + mm(dx), c.y - mm(dy)))
        t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        t.SetTextThickness(mm(0.12))
        board.Add(t)
    # Dev board outline, antenna and USB sockets, from Lonely Binary's drawing (see design.py).
    left, pin1 = D.ROW_J1_X, D.PIN1_Y
    bx, by = left - 1.27, pin1 + 1.27 - 62.74  # the dev board's bottom-left corner
    boxes = [(bx, by, bx + 25.40, by + 62.74), (bx + 3.70, by + 62.74, bx + 21.70, by + 68.78),
             (bx + 2.41, by - 1.27, bx + 11.56, by + 6.2), (bx + 14.07, by - 1.18, bx + 23.01, by + 6.12)]
    edges = [e for x0, y0, x1, y1 in boxes
             for e in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)))]
    for a, b in edges:
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(*a))
        s.SetEnd(P(*b))
        s.SetLayer(pcbnew.F_Fab)
        s.SetWidth(mm(0.15))
        board.Add(s)


if __name__ == "__main__":
    cmd, outdir = sys.argv[1], Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)
    {"place": place, "finish": finish}[cmd](outdir)
