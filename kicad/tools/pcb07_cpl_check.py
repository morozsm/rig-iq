"""Compare the generated CPL files with KiCad's own position export, and check the Gerber set is not empty.

    kicad-cli pcb export pos --format csv --units mm --side front --use-drill-file-origin \
        -o kicad/rig-iq-rev07/output/kicad-pos.csv kicad/rig-iq-rev07/rig-iq-rev07.kicad_pcb
    python3 kicad/tools/pcb07_cpl_check.py
"""
import csv
import re
import sys

import pcb07_kio as K
import pcb07_model as M
import rev07_design as D


def main():
    pos = {r['Ref']: r for r in csv.DictReader(open(M.PRJ / 'output' / 'kicad-pos.csv'))}
    errors = 0
    for variant in D.VARIANTS:
        rows = list(csv.DictReader(open(M.PRJ / 'fab' / f'rig-iq-rev07-{variant}-cpl-jlc.csv')))
        bad = []
        for r in rows:
            a = pos[r['Designator']]
            fix = next((d for p, d in K.ROT_FIX if re.match(p, a['Package'])), 0)
            if (abs(float(r['Mid X'][:-2]) - float(a['PosX'])) > 0.002 or
                    abs(float(r['Mid Y'][:-2]) - float(a['PosY'])) > 0.002 or
                    (float(a['Rot']) + fix - float(r['Rotation'])) % 360 > 0.01):
                bad.append(r['Designator'])
        print(f'{variant}: {len(rows)} rows, differing from KiCad: {len(bad)} {bad[:10]}')
        errors += len(bad)
    gerbers = sorted((M.PRJ / 'fab' / 'gerbers').iterdir())
    empty = [f.name for f in gerbers if f.stat().st_size == 0]
    print(f'gerber/drill files: {len(gerbers)}, empty: {empty}')
    for f in gerbers:
        print(f'  {f.stat().st_size:8d}  {f.name}')
    sys.exit(1 if errors or empty else 0)


if __name__ == '__main__':
    main()
