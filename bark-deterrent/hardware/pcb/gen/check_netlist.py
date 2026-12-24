"""Compare the netlist KiCad extracts from the schematic with the pads on the board.

    python3 check_netlist.py OUTDIR
"""

import subprocess
import sys
from pathlib import Path

import pcbnew

from sexpr import find, find_all, parse

NAME = "bark_carrier"
out = Path(sys.argv[1])
net = out / "schematic.net"
subprocess.run(["kicad-cli", "sch", "export", "netlist", "-o", str(net), str(out / f"{NAME}.kicad_sch")],
               check=True, stdout=subprocess.DEVNULL)
sch: dict[tuple[str, str], str] = {}
for n in find_all(find(parse(net.read_text()), "nets"), "net"):
    name = str(find(n, "name")[1]).lstrip("/")
    for node in find_all(n, "node"):
        ref, pin = str(find(node, "ref")[1]), str(find(node, "pin")[1])
        sch[ref, pin] = "" if name.startswith("unconnected-") else name
pcb: dict[tuple[str, str], str] = {}
for fp in pcbnew.LoadBoard(str(out / f"{NAME}.kicad_pcb")).GetFootprints():
    for pad in fp.Pads():
        if pad.GetNumber():
            key = (fp.GetReference(), pad.GetNumber())
            assert pcb.setdefault(key, pad.GetNetname()) == pad.GetNetname(), key
diff = sorted(k for k in sch.keys() | pcb.keys() if sch.get(k) != pcb.get(k))
for k in diff:
    print("MISMATCH", k, "schematic:", sch.get(k), "board:", pcb.get(k))
print(f"{len(sch)} schematic pins, {len(pcb)} board pads, {len(diff)} mismatches")
sys.exit(bool(diff))
