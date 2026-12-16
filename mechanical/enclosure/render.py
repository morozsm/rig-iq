"""Quick shaded renders and a section drawing of the rig-iq enclosure STLs."""
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import trimesh
import pyvista as pv

pv.OFF_SCREEN = True

OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
COL = {
    'base': (0.30, 0.33, 0.38), 'lid': (0.42, 0.45, 0.50),
    'labels': (0.95, 0.95, 0.92), 'pcb': (0.12, 0.55, 0.25),
}


def load(name):
    return trimesh.load(os.path.join(OUT, f'rig-iq-{name}.stl'))


def pvmesh(mesh):
    faces = np.hstack([np.full((len(mesh.faces), 1), 3), mesh.faces]).ravel()
    return pv.PolyData(mesh.vertices.copy(), faces)


def moved(mesh, dz=0.0, flip=False):
    m = mesh.copy()
    if flip:
        m.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
    m.apply_translation([0, 0, dz])
    return m


def shot(parts, name, title, elev, azim, size=(1100, 850)):
    p = pv.Plotter(off_screen=True, window_size=size)
    p.set_background('white')
    allv = []
    for mesh, rgb in parts:
        p.add_mesh(pvmesh(mesh), color=rgb, smooth_shading=False,
                   specular=0.2, ambient=0.3, diffuse=0.7)
        allv.append(mesh.vertices)
    v = np.vstack(allv)
    c = (v.min(0) + v.max(0)) / 2
    el, az = np.radians(elev), np.radians(azim)
    d = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    p.camera_position = [tuple(c + 400 * d), tuple(c), (0, 0, 1)]
    p.enable_parallel_projection()
    p.reset_camera()
    p.camera.zoom(1.1)
    p.add_text(title, font_size=11, color='black')
    p.screenshot(os.path.join(OUT, name))
    p.close()


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=130, bbox_inches='tight',
                facecolor='white')
    plt.close(fig)


def main():
    base, lid, labels, pcb = (load(n) for n in ('base', 'lid', 'lid-labels', 'pcb-mock'))
    shot([(base, COL['base']), (moved(pcb, 16), COL['pcb']),
          (moved(lid, 38), COL['lid']), (moved(labels, 38), COL['labels'])],
         'render-exploded.png', 'Exploded: base, PCB mock, lid', 25, -60)
    shot([(base, COL['base']), (lid, COL['lid']), (labels, COL['labels'])],
         'render-closed-right.png', 'Closed, front-right (ANT / SDR / RX ANT side)', 28, -50)
    shot([(base, COL['base']), (lid, COL['lid']), (labels, COL['labels'])],
         'render-closed-left.png', 'Closed, front-left (RADIO / USB / LEDs side)', 22, -135)
    shot([(moved(lid, 0, flip=True), COL['lid'])], 'render-lid-inside.png',
         'Lid underside: clamp pillars, TX/PWR light-pipe tubes, BOOT guide tube', 40, -60)
    shot([(base, COL['base']), (pcb, COL['pcb'])], 'render-base-pcb.png',
         'Base with PCB mock in place', 40, -60)
    shot([(base, COL['base'])], 'render-base-web.png',
         'Base: standoffs and the support web under the PCB', 55, -60)
    shot([(moved(base, 0, flip=True), COL['base'])], 'render-base-bottom.png',
         'Base bottom: screw counterbores, feet recesses', 35, -60)

    # section through the RADIO/ANT axis and through the RX ANT/LED row
    fig, axes = plt.subplots(2, 1, figsize=(11, 8))
    for axs, y in zip(axes, (18.0, -22.0)):
        for mesh, rgb in ((base, COL['base']), (lid, COL['lid']), (pcb, COL['pcb'])):
            sec = mesh.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
            if sec is None:
                continue
            for ent in sec.discrete:
                axs.fill(ent[:, 0], ent[:, 2], color=rgb, alpha=0.85, lw=0.4,
                         edgecolor='k')
        axs.set_aspect('equal')
        axs.set_title(f'Section at Y = {y:+.0f} mm (X right, Z up)', fontsize=10)
        axs.grid(alpha=0.3)
    save(fig, 'section-xz.png')

    # close-up of the tubes on the lid underside
    lf = moved(lid, 0, flip=True)
    shot([(lf.slice_plane([10, 0, 0], [-1, 0, 0]).slice_plane([0, 12, 0], [0, 1, 0]),
           COL['lid'])], 'render-lid-tubes.png',
         'Lid underside close-up: TX/PWR light-pipe tubes (left), BOOT guide tube (right)', 50, -70)

    # sections through every tube with the PCB mock in place
    import pcbparse
    brd = pcbparse.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     '../../kicad/rig-iq/rig-iq.kicad_pcb'))
    x0, y0, x1, y1 = brd['outline']
    fp = {f['ref']: f for f in brd['footprints']}
    xl = fp['LED1']['x'] - (x0 + x1) / 2
    xb, yb = fp['SW1']['x'] - (x0 + x1) / 2, (y0 + y1) / 2 - fp['SW1']['y']
    cuts = [('TX + PWR tubes, section at X = %.1f (Y right, Z up)' % xl, [1, 0, 0], xl, 1, (-31, -18)),
            ('BOOT tube, section at Y = %.1f (X right, Z up)' % yb, [0, 1, 0], yb, 0, (xb - 9, xb + 9))]
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.5))
    for axs, (title, n, v, ax_i, lim) in zip(axes, cuts):
        for mesh, rgb in ((base, COL['base']), (lid, COL['lid']), (pcb, COL['pcb'])):
            sec = mesh.section(plane_origin=np.array(n) * v, plane_normal=n)
            if sec is None:
                continue
            for ent in sec.discrete:
                axs.fill(ent[:, ax_i], ent[:, 2], color=rgb, alpha=0.6, lw=0.6,
                         edgecolor='k')
        axs.set_xlim(*lim)
        axs.set_ylim(0, 28)
        axs.set_aspect('equal')
        axs.set_title(title, fontsize=10)
        axs.grid(alpha=0.3)
    save(fig, 'section-tubes.png')


if __name__ == '__main__':
    main()
