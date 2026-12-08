"""Outputs of the rev 0.7 layout generator: previews, check report (the KiCad files are added below)."""
import pcb07_model as M
import pcb07_render as P

OUT = M.PRJ / 'output'


def previews(b):
    """placement map with designators (layer images with zone fills come from pcb07_layers.py)"""
    P.render(b, OUT / 'layout-top.png', [M.F], title='PLACEMENT AND L1 TRACKS  TOP VIEW')


def write_all(b, clear, court, unconnected):
    import pcb07_gen as GEN
    import pcb07_kio as K
    OUT.mkdir(exist_ok=True)
    previews(b)
    P.render(b, OUT / 'layout-rf-core.png', [M.F], scale=28, region=(0, 36, 50, 76), title='RF CORE')
    P.render(b, OUT / 'layout-vu.png', [M.F], scale=28, region=(36, 80, 95, 98), title='VU COUPLER')
    K.write_board(b)
    K.write_project(b, GEN.HV, GEN.RF, GEN.POWER)
    K.write_bom_cpl(b)
    lines = ['rig-iq rev 0.7 layout: generator checks (NOT KiCad DRC)', '',
             f'clearance violations: {len(clear)}'] + ['  ' + c for c in clear]
    lines += [f'courtyard overlaps: {len(court)}'] + ['  ' + c for c in court]
    lines += [f'unconnected nets: {len(unconnected)}'] + ['  ' + c for c in unconnected]
    lines += [f'router failures: {len(b.failures)}'] + ['  ' + c for c in b.failures]
    (OUT / 'layout-checks.txt').write_text('\n'.join(lines) + '\n')
