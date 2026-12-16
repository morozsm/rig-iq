"""3D envelope models of the shield frame and cover, and the render with the cover on.

    python3 kicad/tools/pcblite_3d.py            # footprints/shield-{frame,cover}.wrl
    python3 kicad/tools/pcblite_3d.py --render   # also output/render-top-cover.png and render-cover.png (needs KiCad)

The models are plain boxes drawn from the datasheet outline dimensions, not the manufacturer's STEP: no pick-up
bridge, dimples or corner radii.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

import pcblite_can as CAN

PRJ = pathlib.Path(__file__).resolve().parent.parent / 'rig-iq-lite'
UNIT = 2.54                       # KiCad reads VRML in units of 0.1 inch
FACES = '0 3 2 1 -1 4 5 6 7 -1 0 1 5 4 -1 1 2 6 5 -1 2 3 7 6 -1 3 0 4 7 -1'


def box(x0, y0, z0, x1, y1, z1, colour):
    pts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1),
           (x0, y1, z1)]
    coords = ', '.join('%.4f %.4f %.4f' % tuple(v / UNIT for v in p) for p in pts)
    return ('Shape { appearance Appearance { material Material { diffuseColor %s specularColor 0.4 0.4 0.4 } }\n'
            '  geometry IndexedFaceSet { coord Coordinate { point [ %s ] } coordIndex [ %s ] } }\n'
            % (colour, coords, FACES))


def ring(w, h, t, z0, z1, colour):
    x, y = w / 2, h / 2
    return (box(-x, -y, z0, x, -y + t, z1, colour) + box(-x, y - t, z0, x, y, z1, colour) +
            box(-x, -y + t, z0, -x + t, y - t, z1, colour) + box(x - t, -y + t, z0, x, y - t, z1, colour))


def write():
    lib = PRJ / 'footprints'
    lib.mkdir(exist_ok=True)
    fl, fw, fh = CAN.FRAME
    cl, cw, ch = CAN.COVER
    frame = ring(fl, fw, CAN.WALL, 0.0, fh - 0.3, '0.72 0.72 0.70') + ring(fl, fw, 1.5, fh - 0.5, fh - 0.3,
                                                                        '0.72 0.72 0.70')
    cover = ring(cl, cw, CAN.WALL, fh - ch, fh, '0.80 0.80 0.78') + box(-cl / 2, -cw / 2, fh - 0.3, cl / 2, cw / 2, fh,
                                                                      '0.80 0.80 0.78')
    for name, body in (('shield-frame', frame), ('shield-cover', cover)):
        (lib / f'{name}.wrl').write_text('#VRML V2.0 utf8\n# envelope model, made by pcblite_3d.py\n' + body)


def render():
    cli = shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
    text = (PRJ / 'rig-iq-lite.kicad_pcb').read_text()
    i = text.index('shield-frame.wrl')
    start = text.rindex('(model', 0, i)
    depth, j = 0, start
    while True:
        depth += {'(': 1, ')': -1}.get(text[j], 0)
        j += 1
        if depth == 0:
            break
    cover = text[start:j].replace('shield-frame.wrl', 'shield-cover.wrl').replace('${KIPRJMOD}', str(PRJ))
    copy = text[:j] + '\n' + cover + text[j:]
    with tempfile.TemporaryDirectory() as tmp:
        pcb = pathlib.Path(tmp) / 'rig-iq-lite.kicad_pcb'
        pcb.write_text(copy.replace('${KIPRJMOD}', str(PRJ)))
        for name, args in (('render-top-cover', ['--side', 'top']),
                           ('render-cover', ['--side', 'top', '--rotate', '-35,0,25', '--zoom', '0.85',
                                             '--perspective'])):
            subprocess.run([cli, 'pcb', 'render', *args, '--width', '1600', '--height', '1500', '-o',
                            str(PRJ / 'output' / f'{name}.png'), str(pcb)], check=True, capture_output=True)
            print(name, 'written')


if __name__ == '__main__':
    write()
    if '--render' in sys.argv:
        render()
