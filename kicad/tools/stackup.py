"""Board stackup and copper finish for rig-iq, as text in the .kicad_pcb (no pcbnew needed). Same as rig-deck hardware/rdkicad/stackup.py."""
import re

# 2-layer, 1.6 mm, 1 oz stackup written into (setup ...). The Python module cannot set the copper finish (BOARD_STACKUP
# is not wrapped), so the block goes in as text after the first save; KiCad keeps it on later loads and saves. The finish
# ends up in the Gerber job file ("Finish": "ENIG"). Owner's rule: ENIG (preferred) or leaded HASL ("HAL SnPb"); never
# OSP, never lead-free HASL.
COPPER_FINISH = "ENIG"
ALLOWED_FINISHES = ("ENIG", "HAL SnPb")
STACKUP = """\t\t(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))
\t\t\t(copper_finish "%s")
\t\t\t(dielectric_constraints no)
\t\t)
""" % COPPER_FINISH


# 4-layer JLC04161H-7628, 1.6 mm (rev 0.7). Prepreg 7628 0.2104 mm er 4.4, core 1.065 mm er 4.6
# (sim/vu/REVIEW-em3d-vs-qs.md section 2). Pick the stackup JLC04161H-7628 in the order form.
def _dielectric(n, kind, t, er):
    return ('\t\t\t(layer "dielectric %d" (type "%s") (thickness %s) (material "FR4") (epsilon_r %s) '
            '(loss_tangent 0.0168))\n' % (n, kind, t, er))


def _copper(name, t):
    return '\t\t\t(layer "%s" (type "copper") (thickness %s))\n' % (name, t)


STACKUP_4L = ('\t\t(stackup\n'
              '\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))\n'
              '\t\t\t(layer "F.Paste" (type "Top Solder Paste"))\n'
              '\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01524))\n'
              + _copper("F.Cu", 0.035) + _dielectric(1, "prepreg", 0.2104, 4.4)
              + _copper("In1.Cu", 0.0152) + _dielectric(2, "core", 1.065, 4.6)
              + _copper("In2.Cu", 0.0152) + _dielectric(3, "prepreg", 0.2104, 4.4)
              + _copper("B.Cu", 0.035) +
              '\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01524))\n'
              '\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))\n'
              '\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))\n'
              '\t\t\t(copper_finish "' + COPPER_FINISH + '")\n'
              '\t\t\t(dielectric_constraints yes)\n'
              '\t\t)\n')


def add_stackup(pcb_path):
    """Put the stackup with the copper finish into a saved .kicad_pcb, unless it already has one."""
    s = open(pcb_path).read()
    if "(stackup" in s:
        return
    if s.count("\t(setup\n") != 1:
        raise RuntimeError(f"{pcb_path}: no single (setup block for the stackup")
    open(pcb_path, "w").write(s.replace("\t(setup\n", "\t(setup\n" + STACKUP, 1))


def check_finish(pcb_path):
    """Refuse fab output for a board whose copper finish is not ENIG or leaded HASL."""
    m = re.search(r'\(copper_finish "([^"]*)"\)', open(pcb_path).read())
    finish = m.group(1) if m else None
    if finish not in ALLOWED_FINISHES:
        raise SystemExit(f"{pcb_path}: copper finish {finish!r}; only {ALLOWED_FINISHES} are allowed (never OSP, never lead-free HASL)")
