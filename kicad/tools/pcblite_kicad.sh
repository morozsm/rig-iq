#!/bin/sh
# Lite daughterboard, the steps that need KiCad 10: fill zones, DRC (with schematic parity), ERC, renders, layer
# images, checks. Run after pcblite_gen.py (which needs only Python). Nothing here orders anything.
set -e
cd "$(dirname "$0")/.."
APP=/Applications/KiCad/KiCad.app/Contents
CLI=$APP/MacOS/kicad-cli
PY=$APP/Frameworks/Python.framework/Versions/Current/bin/python3
PRJ=rig-iq-lite
PCB=$PRJ/rig-iq-lite.kicad_pcb
$CLI pcb drc --severity-all --schematic-parity --refill-zones --save-board -o $PRJ/output/drc.txt $PCB
$CLI sch erc --severity-all -o $PRJ/output/erc.rpt $PRJ/rig-iq-lite.kicad_sch
for side in top bottom; do
    $CLI pcb render --side $side --width 1600 --height 1500 -o $PRJ/output/render-$side.png $PCB > /dev/null
done
python3 tools/pcblite_3d.py --render      # shield envelope models, renders with the cover on
python3 tools/pcblite_assembly.py       # assembly drawings (every designator), PDF + PNG; needs pdftoppm
# close-up of the top silk labels (zoomed render)
$CLI pcb render --side top --width 2100 --height 1700 --zoom 2 --pan 2,-1.5,0 -o $PRJ/output/render-top-labels.png $PCB > /dev/null
python3 tools/pcblite_layers.py
$PY tools/pcblite_probe.py
# Gerbers only after reading output/drc.txt:  python3 tools/fab_export.py lite
