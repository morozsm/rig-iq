#!/usr/bin/env python3
"""Export rig-iq rev 0.7 outputs: ERC report, netlist, PDF and one BOM per assembly variant.

Run after gen_rev07_sch.py:  python3 kicad/tools/export_rev07.py
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_rev07_sch as G  # noqa: E402
import rev07_design as D  # noqa: E402

CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
SCH = G.PRJ / (G.NAME + '.kicad_sch')
OUT = G.PRJ / 'output'
BOM = ['sch', 'export', 'bom', '--fields', 'Reference,Value,Footprint,MPN,LCSC,${QUANTITY},Variants,Option,Note,${DNP}',
       '--labels', 'Ref,Value,Footprint,MPN,LCSC,Qty,Variants,Option,Note,DNP', '--group-by', 'Value,Footprint,MPN,LCSC,${DNP}',
       '--ref-range-delimiter', '']


def run(*args):
    r = subprocess.run([CLI, *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    return r.stdout


print(run('sch', 'erc', '--severity-all', '-o', OUT / 'erc.rpt', SCH).strip())
run('sch', 'export', 'netlist', '-o', OUT / (G.NAME + '.net'), SCH)
run('sch', 'export', 'pdf', '-o', OUT / (G.NAME + '.pdf'), SCH)
# bom-base.csv: every part of the board with its DNP flag; bom-<variant>.csv: fitted parts only
run(*BOM, '-o', OUT / 'bom-base.csv', SCH)
for v in D.VARIANTS:
    run(*BOM, '--exclude-dnp', '--variant', v, '-o', OUT / ('bom-%s.csv' % v), SCH)
print('exported ERC, netlist, PDF and %d variant BOMs' % len(D.VARIANTS))
sys.exit(G.check_netlist(OUT / (G.NAME + '.net')))
