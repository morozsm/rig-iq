#!/bin/sh
# Lite daughterboard after a change of values / LCSC numbers / MPNs (no copper change):
# schematic, netlist and variant BOMs, fab BOM + CPL, the committed (KiCad-saved) board gets only the
# Value / LCSC / MPN / Note fields patched, then ERC and DRC with schematic parity.
# Use pcblite_kicad.sh and a full layout run instead when copper or placement changes.
set -e
cd "$(dirname "$0")"
python3 lite_sch_gen.py | tail -1
F='Reference,Value,Footprint,MPN,LCSC,Variants,Spec,SpecRef,${QUANTITY},${DNP}'
L='Refs,Value,Footprint,MPN,LCSC,Variant,Spec,SpecRef,Qty,DNP'
G='Value,Footprint,MPN,LCSC,${DNP}'
S=../rig-iq-lite/rig-iq-lite.kicad_sch
O=../rig-iq-lite/output
kicad-cli sch export bom --fields "$F" --labels "$L" --group-by "$G" --ref-range-delimiter '-' --exclude-dnp -o $O/bom-lite.csv $S > /dev/null 2>&1
kicad-cli sch export bom --fields "$F" --labels "$L" --group-by "$G" --ref-range-delimiter '-' --exclude-dnp --variant Lite-Wide -o $O/bom-lite-wide.csv $S > /dev/null 2>&1
kicad-cli sch export netlist -o $O/rig-iq-lite.net $S > /dev/null 2>&1
python3 pcblite_mech.py
python3 pcblite_gen.py | tail -3          # replays the cached routing; writes a fresh unfilled board that we discard
git checkout ../rig-iq-lite/rig-iq-lite.kicad_pcb
python3 pcb_fields_patch.py lite
kicad-cli sch erc --severity-all -o $O/erc.rpt $S 2>&1 | grep Found
kicad-cli pcb drc --severity-all --schematic-parity -o $O/drc.txt ../rig-iq-lite/rig-iq-lite.kicad_pcb 2>&1 | grep Found
