#!/usr/bin/env bash
# Rebuild the board from design.py: place, autoroute, pour, check.
# Needs KiCad 7 (python3 pcbnew), Java 17+, xvfb and Freerouting 1.9.0:
#   https://github.com/freerouting/freerouting/releases/tag/v1.9.0
set -euo pipefail
cd "$(dirname "$0")"
OUT="$(realpath -m "${1:-build}")"
JAR="${FREEROUTING_JAR:?set FREEROUTING_JAR to freerouting-1.9.0.jar}"
JAR="$(realpath "$JAR")"
python3 make_pcb.py place "$OUT"
rm -f "$OUT/bark_carrier.ses"
(cd "$OUT" && xvfb-run -a java -jar "$JAR" -de bark_carrier.dsn -do bark_carrier.ses -mp 60 -da >freerouting.log 2>&1)
python3 make_pcb.py finish "$OUT"
