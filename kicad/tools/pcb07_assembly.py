"""Assembly drawings of the rev 0.7 main board: Fab layers with EVERY reference designator, as PDF and PNG.

    python3 kicad/tools/pcb07_assembly.py        (after pcb07_kicad.sh; needs kicad-cli and pdftoppm)

Plots a temporary copy of the board in which each footprint carries one designator on F.Fab, centred on the part and
sized to fit it. The board file itself is not touched. Writes output/assembly-{top,bottom}.{pdf,png}.
"""
import subprocess
import tempfile
from pathlib import Path

import gen_rev07_sch as G
import pcb07_kio as K
import pcb07_model as M
import pcb07_refs as REFS

OUT = M.PRJ / 'output'
Q = G.q


def bare(v):
    return str(v).strip('"')


def on_layer(node, name):
    layer = G.kid(node, 'layer')
    return bool(layer) and bare(layer[1]) == name


def label(node, comp, ref):
    """put the one designator of this footprint on F.Fab, over the part"""
    x0, y0, x1, y1 = REFS.extent(ref, comp)
    if ref.startswith(('J', 'T', 'K')) and not ref.startswith(('TP', 'TH', 'TL')):
        x0, y0, x1, y1 = REFS.fab_box(comp)
    if ref in ('T301', 'T302'):                     # their Fab drawing is only a line
        x0, y0, x1, y1 = comp.crtyd()
    x0, y0, x1, y1 = max(x0, 0.0), max(y0, 0.0), min(x1, 100.0), min(y1, 100.0)      # edge SMA: the part on the board
    w, h = x1 - x0, y1 - y0
    angle = 90 if h > w * 1.2 else 0
    long, short = (h, w) if angle else (w, h)
    size = round(min(1.2, short * 0.7, long / (len(ref) * 0.95)), 3)
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    if 'SharedPad' in comp.fpid:                    # lies on the pads of another part: move its name aside
        x, y = (x, y - h * 0.75) if not angle else (x - w * 0.75, y)
    if ref in ('R306', 'R307', 'R308', 'R309'):     # selector pairs share a pad: each name toward its own free end
        x += 0.8 if ref in ('R307', 'R309') else 0.0
        y += {'R306': 0.8, 'R308': -0.8}.get(ref, 0.0)
        size = min(size, 0.55)
    if ref.startswith(('H', 'TH')):                 # below the hole, not over it
        y, size = (y1 + 0.6 if y1 < 98.0 else y0 - 0.6), 0.8
    lx, ly = M.rot(x - comp.x, y - comp.y, -comp.angle)
    for c in node[1:]:
        if isinstance(c, list) and str(c[0]) == 'property' and bare(c[1]) == 'Reference':
            node[node.index(c)] = ['property', c[1], c[2], ['at', K.n(lx), K.n(ly), str(angle)],
                                   ['layer', Q('F.Fab')], G.kid(c, 'uuid'),
                                   ['effects', ['font', ['size', K.n(size), K.n(size)],
                                                ['thickness', K.n(size * 0.13)]]]]


def board():
    tree = G.parse((M.PRJ / 'rig-iq-rev07.kicad_pcb').read_text())
    count = 0
    for node in G.kids(tree, 'footprint'):
        at = G.kid(node, 'at')
        ref = next(bare(c[2]) for c in G.kids(node, 'property') if bare(c[1]) == 'Reference')
        comp = M.Comp(ref, bare(node[1]), '', float(str(at[1])) - K.OX, float(str(at[2])) - K.OY,
                      float(str(at[3])) if len(at) > 3 else 0.0)
        node[:] = [c for c in node if not (isinstance(c, list) and str(c[0]) == 'fp_text' and on_layer(c, 'F.Fab'))]
        label(node, comp, ref)
        count += 1
        if not any(isinstance(c, list) and str(c[0]).startswith('fp_') and on_layer(c, 'F.Fab') for c in node):
            if ref != 'TL401':                      # custom footprints without a body drawing: their pads' box
                boxes = [M.bbox(comp.pad_shape(p)) for p in comp.fp.pads]
                corner = (min(b[0] for b in boxes), min(b[1] for b in boxes),
                          max(b[2] for b in boxes), max(b[3] for b in boxes))
                pts = [M.rot(px - comp.x, py - comp.y, -comp.angle) for px, py in (corner[:2], corner[2:])]
                node.append(['fp_rect', ['start', K.n(pts[0][0]), K.n(pts[0][1])],
                             ['end', K.n(pts[1][0]), K.n(pts[1][1])],
                             ['stroke', ['width', '0.05'], ['type', 'solid']], ['fill', 'no'], ['layer', Q('F.Fab')]])
    for side, text, mirror in (('F', 'rig-iq rev 0.7  ASSEMBLY  TOP', False),
                               ('B', 'rig-iq rev 0.7  ASSEMBLY  BOTTOM (seen from below): no parts on this side',
                                True)):
        effects = ['effects', ['font', ['size', '1.4', '1.4'], ['thickness', '0.2']]]
        if mirror:
            effects.append(['justify', 'mirror'])
        tree.append(['gr_text', Q(text), ['at', K.n(K.OX + 50), K.n(K.OY - 2), '0'], ['layer', Q(side + '.Fab')],
                     K.uid('asm', side), effects])
    return tree, count


def main():
    tree, count = board()
    with tempfile.TemporaryDirectory() as tmp:
        pcb = Path(tmp) / 'assembly.kicad_pcb'
        pcb.write_text(G.dump(tree) + '\n')
        for name, layer, extra in (('top', 'F.Fab', []), ('bottom', 'B.Fab', ['--mirror'])):
            pdf = OUT / f'assembly-{name}.pdf'
            subprocess.run(['kicad-cli', 'pcb', 'export', 'pdf', '--mode-single', '--layers', f'{layer},Edge.Cuts',
                            '--black-and-white', '--exclude-value', '--drill-shape-opt', '0',
'--scale', '0', *extra, '-o', str(pdf), str(pcb)],
                           check=True, capture_output=True)
            subprocess.run(['pdftoppm', '-png', '-singlefile', '-r', '600' if name == 'top' else '150', str(pdf),
                            str(pdf.with_suffix(''))], check=True)
            print(pdf.name, 'written')
    print(count, 'footprints, each with its designator')


if __name__ == '__main__':
    main()
