#!/bin/sh
# Rebuild the rig-iq PCB: placement + spine, Freerouting, GND pours, DRC.
set -e
cd "$(dirname "$0")/.."
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
JAVA=${JAVA:-/opt/homebrew/opt/openjdk/bin/java}
FR=${FREEROUTING_JAR:-$HOME/.local/share/freerouting/freerouting-2.5.0.jar}
$PY tools/pcb_build.py
rm -f rig-iq/output/rig-iq.ses
$JAVA -Djava.awt.headless=true -jar "$FR" --gui.enabled=false \
    -de rig-iq/output/rig-iq.dsn -do rig-iq/output/rig-iq.ses --router.autorouter.max_passes=40
$PY tools/pcb_finish.py
$PY tools/pcb_cleanup.py
kicad-cli pcb drc --severity-all --schematic-parity -o rig-iq/output/drc.txt rig-iq/rig-iq.kicad_pcb
