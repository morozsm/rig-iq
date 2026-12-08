#!/bin/sh
# rev 0.7 layout, the steps that need KiCad 10: fill zones, DRC (with schematic parity), renders, Gerbers.
# Run after pcb07_gen.py (which needs only Python). Nothing here orders anything.
set -e
cd "$(dirname "$0")/.."
PRJ=rig-iq-rev07
PCB=$PRJ/rig-iq-rev07.kicad_pcb
kicad-cli pcb drc --severity-all --schematic-parity --refill-zones --save-board -o $PRJ/output/drc.txt $PCB
for side in top bottom; do
    kicad-cli pcb render --side $side --width 1600 --height 1600 -o $PRJ/output/render-$side.png $PCB > /dev/null
done
python3 tools/pcb07_assembly.py        # assembly drawings (every designator), PDF + PNG; needs pdftoppm
python3 tools/pcb07_layers.py          # one PNG per copper layer, with the zone fills
python3 tools/pcb07_check.py           # drill spacing, edges, plane continuity, net parity
kicad-cli pcb export pos --format csv --units mm --side front --use-drill-file-origin -o $PRJ/output/kicad-pos.csv $PCB
python3 tools/pcb07_cpl_check.py       # CPL files against KiCad's positions
# planes under RF, crossings, stubs per variant, USB lengths (shapely: KiCad's own Python)
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 tools/pcb07_probe.py
# Gerbers only after reading output/drc.txt:  python3 tools/fab_export.py rev07
