"""Write the bill of materials from design.py:  python3 make_bom.py OUT.csv"""

import csv
import re
import sys

import design as D

groups: dict[tuple, list[str]] = {}
for p in D.PARTS:
    if p.dnp or p.ref.startswith(("H", "TP")):
        continue
    groups.setdefault((p.value, p.footprint, p.mpn), []).append(p.ref)
notes = {p.ref: p.note for p in D.PARTS}


def natural(ref):
    return re.match(r"\D+", ref).group(0), int(re.search(r"\d+", ref).group(0))


with open(sys.argv[1], "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["Comment", "Designator", "Footprint", "Quantity", "Suggested part", "Notes"])
    for (value, fp, mpn), refs in sorted(groups.items(), key=lambda g: natural(min(g[1], key=natural))):
        refs.sort(key=natural)
        note = "; ".join(dict.fromkeys(notes[r] for r in refs if notes[r]))
        w.writerow([value, ",".join(refs), fp.split(":")[1], len(refs), mpn, note])
