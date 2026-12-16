#!/usr/bin/env python3
"""Copy Value / LCSC / MPN of every part from the exported netlist into the footprints of a saved .kicad_pcb.

The layout generators write a fresh, unfilled board; the committed boards are the KiCad-saved ones (zones filled,
DRC-clean).  When only part data changed (values, LCSC numbers, MPNs) and no copper, this edits those three
text fields in place and leaves everything else of the board byte for byte as it was.

    python3 kicad/tools/pcb_fields_patch.py rev07|lite
"""
import re
import sys
from pathlib import Path

import gen_rev07_sch as G

ROOT = Path(__file__).resolve().parents[1]
BOARDS = {
    'rev07': (ROOT / 'rig-iq-rev07' / 'rig-iq-rev07.kicad_pcb', ROOT / 'rig-iq-rev07' / 'output' / 'rig-iq-rev07.net'),
    'lite': (ROOT / 'rig-iq-lite' / 'rig-iq-lite.kicad_pcb', ROOT / 'rig-iq-lite' / 'output' / 'rig-iq-lite.net'),
}


def read_parts(net):
    tree = G.parse(net.read_text())
    out = {}
    for c in G.kids(G.kid(tree, 'components'), 'comp'):
        ref = str(G.kid(c, 'ref')[1])
        fl = G.kid(c, 'fields')
        fields = {str(G.kid(f, 'name')[1]): next((str(v).replace('\\"', '"') for v in f[1:]
                                                  if not isinstance(v, list)), '')
                  for f in G.kids(fl, 'field')} if fl else {}
        out[ref] = {'Value': str(G.kid(c, 'value')[1]), 'LCSC': fields.get('LCSC'), 'MPN': fields.get('MPN'),
                    'Note': fields.get('Note'), 'Spec': fields.get('Spec')}
    return out


def patch(pcb, parts):
    text = pcb.read_text()
    chunks = re.split(r'(?=\n\t\(footprint )', text)
    changed = 0
    for i, ch in enumerate(chunks):
        m = re.search(r'\(property "Reference" "([^"]+)"', ch)
        if not m or m.group(1) not in parts:
            continue
        new = ch
        for name, val in parts[m.group(1)].items():
            if val is None:
                continue
            new = re.sub(r'(\(property "%s" )"(?:[^"\\]|\\.)*"' % name, lambda mm: mm.group(1) + '"' + val.replace('"', '\\"') + '"',
                         new, count=1)
        if new != ch:
            chunks[i] = new
            changed += 1
    pcb.write_text(''.join(chunks))
    return changed


if __name__ == '__main__':
    pcb, net = BOARDS[sys.argv[1]]
    print(sys.argv[1], ': fields updated on', patch(pcb, read_parts(net)), 'footprints')
