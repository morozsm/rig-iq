"""Assembly drawings of the Lite daughterboard: Fab layers + Edge.Cuts with EVERY reference designator, PDF and PNG.

    python3 kicad/tools/pcblite_assembly.py        (after pcblite_kicad.sh; needs KiCad 10 and pdftoppm)

Plots a temporary copy of the board in which each footprint carries one designator on its Fab layer, centred on the
part and sized to fit it. The board file itself is not touched. The bottom drawing is mirrored (seen from below).
"""
import shutil
import subprocess
import tempfile
from pathlib import Path

import gen_rev07_sch as G
import pcb07_kio as K
import pcb07_model as M
import pcb07_refs as REFS
import pcblite_model as LM

Q = G.q
CLI = shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'


def bare(v):
    return str(v).strip('"')


def label(node, comp, ref, fab):
    """the one designator of this footprint on its Fab layer, over the part"""
    x0, y0, x1, y1 = REFS.extent(ref, comp)
    if ref.startswith('J'):
        x0, y0, x1, y1 = REFS.fab_box(comp)
    x0, y0, x1, y1 = max(x0, 0.0), max(y0, 0.0), min(x1, 59.0), min(y1, 54.7)
    w, h = x1 - x0, y1 - y0
    angle = 90 if h > w * 1.2 else 0
    long, short = (h, w) if angle else (w, h)
    size = round(min(1.2, short * 0.7, long / (len(ref) * 0.95)), 3)
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    if ref.startswith('H'):                                     # below (or above) the hole, not over it
        y, size = (y1 + 0.6 if y1 < 52.0 else y0 - 0.6), 0.8
    lx, ly = M.rot(x - comp.x, y - comp.y, -comp.angle)
    effects = ['effects', ['font', ['size', K.n(size), K.n(size)], ['thickness', K.n(size * 0.13)]]]
    if fab == 'B.Fab':
        effects.append(['justify', 'mirror'])
    for k, c in enumerate(node):
        if isinstance(c, list) and str(c[0]) == 'property' and bare(c[1]) == 'Reference':
            node[k] = ['property', c[1], c[2], ['at', K.n(lx), K.n(ly), str(angle)], ['layer', Q(fab)],
                       G.kid(c, 'uuid'), effects]


def board():
    tree = G.parse((LM.PRJ / f'{LM.NAME}.kicad_pcb').read_text())
    parts, _, _ = LM.read_netlist()
    counts = {'F': 0, 'B': 0}
    for node in G.kids(tree, 'footprint'):
        at = G.kid(node, 'at')
        ref = next(bare(c[2]) for c in G.kids(node, 'property') if bare(c[1]) == 'Reference')
        if ref == 'SH1':
            continue
        side = 'B' if bare(G.kid(node, 'layer')[1]) == 'B.Cu' else 'F'
        fab = side + '.Fab'
        cls = LM.BComp if side == 'B' else M.Comp
        fpid = bare(node[1])
        comp = cls(ref, fpid, '', float(str(at[1])) - K.OX, float(str(at[2])) - K.OY,
                   float(str(at[3])) if len(at) > 3 else 0.0, parts.get(ref))
        node[:] = [c for c in node if not (isinstance(c, list) and str(c[0]) == 'fp_text'
                                           and bare(G.kid(c, 'layer')[1]) == fab)]
        label(node, comp, ref, fab)
        counts[side] += 1
    for side, text, mirror in (('F', 'rig-iq Lite  ASSEMBLY  TOP', False),
                               ('B', 'rig-iq Lite  ASSEMBLY  BOTTOM (seen from below)', True)):
        effects = ['effects', ['font', ['size', '1.4', '1.4'], ['thickness', '0.2']]]
        if mirror:
            effects.append(['justify', 'mirror'])
        tree.append(['gr_text', Q(text), ['at', K.n(K.OX + 29.5), K.n(K.OY - 2), '0'], ['layer', Q(side + '.Fab')],
                     K.uid('asm', side), effects])
    # review 2 N3: assembly note at the foot of the top drawing
    for k, text in enumerate(('J1: hand solder from this side. Pins 1 / 2 (+5V_L) sit beside the grounded shield frame:',
                              'use a fine tip, and measure J1 pin 1 to GND before the first power-up.')):
        tree.append(['gr_text', Q(text), ['at', K.n(K.OX + 29.5), K.n(K.OY + 57.0 + 1.6 * k), '0'],
                     ['layer', Q('F.Fab')], K.uid('asm-j1', k),
                     ['effects', ['font', ['size', '1', '1'], ['thickness', '0.15']]]])
    return tree, counts


def main():
    tree, counts = board()
    with tempfile.TemporaryDirectory() as tmp:
        pcb = Path(tmp) / 'assembly.kicad_pcb'
        pcb.write_text(G.dump(tree) + '\n')
        for name, layer, extra in (('top', 'F.Fab', []), ('bottom', 'B.Fab', ['--mirror'])):
            pdf = LM.OUT / f'assembly-{name}.pdf'
            subprocess.run([CLI, 'pcb', 'export', 'pdf', '--mode-single', '--layers', f'{layer},Edge.Cuts',
                            '--black-and-white', '--exclude-value', '--drill-shape-opt', '0', '--scale', '0', *extra,
                            '-o', str(pdf), str(pcb)], check=True, capture_output=True)
            subprocess.run(['pdftoppm', '-png', '-singlefile', '-r', '600', str(pdf), str(pdf.with_suffix(''))],
                           check=True)
            print(pdf.name, 'written')
    print(f"designators: {counts['F']} top, {counts['B']} bottom")


if __name__ == '__main__':
    main()
