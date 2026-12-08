#!/usr/bin/env python3
"""Checks for rig-iq rev 0.7: footprints vs pins, KiCad variant DNP vs design table.

Run after gen_rev07_sch.py:  python3 kicad/tools/check_rev07.py
"""
import csv
import io
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_rev07_sch as G  # noqa: E402
import rev07_design as D  # noqa: E402

CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
parts = [p for s in D.SHEETS for _, ps in s.groups for p in ps]
bad = 0

# 1. every footprint exists and its pad numbers equal the symbol pin numbers
for p in parts:
    lib, name = p.fp.split(':')
    base = G.PRJ / 'footprints' if lib == 'rig-iq' else G.SHARE / 'footprints'
    f = base / (lib + '.pretty') / (name + '.kicad_mod')
    if not f.exists():
        print('missing footprint', p.ref, p.fp)
        bad += 1
        continue
    pads = set(re.findall(r'\(pad\s+"?([^"\s()]*)"?(?=\s)', f.read_text())) - {''}
    pins = set(p.pins)
    if pads != pins:
        print('pad/pin differ %s %s: only pads %s, only pins %s' % (p.ref, name, sorted(pads - pins), sorted(pins - pads)))
        bad += 1

# 2. KiCad's own variant evaluation matches the design table
for v in [None] + list(D.VARIANTS):
    args = [CLI, 'sch', 'export', 'bom', '--fields', 'Reference,${DNP}', '--labels', 'Ref,DNP',
            '--ref-range-delimiter', '', '-o', '/dev/stdout', str(G.PRJ / (G.NAME + '.kicad_sch'))]
    if v:
        args[-1:-1] = ['--variant', v]
    out = subprocess.run(args, capture_output=True, text=True).stdout
    got = {r['Ref']: bool(r['DNP']) for r in csv.DictReader(io.StringIO(out)) if r.get('Ref')}
    want = {p.ref: not D.fitted(p, v or D.BASE_VARIANT) for p in parts if p.bom}
    diff = sorted(r for r in want if got.get(r) != want[r])
    print('variant %-8s fitted %3d, DNP %3d, mismatches %d %s' % (
        v or '(base)', sum(not x for x in got.values()), sum(got.values()), len(diff), diff[:8]))
    bad += len(diff)

print('FAIL' if bad else 'OK', bad)
sys.exit(1 if bad else 0)
