#!/usr/bin/env bash
# Copy a finished build into hardware/pcb and write the fabrication files.
#   ./export.sh BUILD_DIR
set -euo pipefail
cd "$(dirname "$0")"
B="$(realpath "$1")"
DEST="$(realpath ..)"
N=bark_carrier
cp "$B/$N.kicad_pcb" "$B/$N.kicad_pro" "$B/$N.kicad_sch" "$DEST/"
FAB="$DEST/fab"
rm -rf "$FAB"
mkdir -p "$FAB/gerbers"
kicad-cli pcb export gerbers -l F.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts \
  -o "$FAB/gerbers" "$DEST/$N.kicad_pcb" >/dev/null
kicad-cli pcb export drill --excellon-separate-th -o "$FAB/gerbers/" "$DEST/$N.kicad_pcb" >/dev/null
(cd "$FAB/gerbers" && rm -f ./*.gbrjob && python3 -m zipfile -c "../${N}_gerbers.zip" ./*)
rm -rf "$FAB/gerbers"
kicad-cli pcb export pos --format csv --units mm --side front --smd-only -o "$FAB/${N}_positions.csv" "$DEST/$N.kicad_pcb" >/dev/null
kicad-cli sch export pdf -o "$FAB/${N}_schematic.pdf" "$DEST/$N.kicad_sch" >/dev/null
python3 make_bom.py "$FAB/${N}_bom.csv"
for side in top:F bottom:B; do
  l="${side#*:}"
  kicad-cli pcb export svg --layers "$l.Cu,$l.Mask,Edge.Cuts,$l.SilkS" --page-size-mode 2 --exclude-drawing-sheet \
    -o "$B/$l.svg" "$DEST/$N.kicad_pcb" >/dev/null
  rsvg-convert -z 4 -b white "$B/$l.svg" -o "$FAB/${N}_${side%%:*}.png"
done
ls -la "$FAB"
