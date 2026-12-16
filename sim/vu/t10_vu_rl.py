"""Return and insertion loss of the VU through path J401 .. J402 (PCB part), before / after round 4. numpy only.

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 sim/vu/t10_vu_rl.py

Cascaded ABCD model as in t8_hf_wide.py (every section is a lossy line with the Z0, eps_eff and loss of its own 2-D
cross-section, conductor + dielectric), plus the coupled section as one 41.2 mm line of Z = sqrt(Ze Zo) = 49.75 ohm
(REVIEW / LAYOUT-REPORT section 4: Ze 54.93, Zo 45.03 with the 1.05 mm pour) with the TAP_VU and FWD_VU ports
terminated in 50 ohm (a matched coupler passes the through port with no reflection of its own; the tap loading
adds about 0.04 dB). The coupled section is identical before and after (w 0.337, gap 0.350, 41.2 mm, pour 1.05 mm):
nothing in it is edited in round 4, so its directivity cannot change.

Geometry (x, mm; y = 94 mm). Before: J401 launch pad 0.3 .. 5.1 (1.2 mm), 0.34 mm line 5.1 .. 42, coupler 42 .. 83.2,
0.34 mm 83.2 .. 89.5, R309 (1206 0R, 0.9 nH + 0.25 pF [EST]) 89.5 .. 92.4, 0.34 mm to the J402 launch pad 94.9 .. 99.7.
After: the same, with 2.0 mm over the L2 void (L3 reference) from 7.1 to 39.2 and from 85.8 to 89.5, 1.0 mm steps of
0.8 mm length at the coupled section, 0.34 mm for 2.0 mm / 1.8 mm next to the coupler, the steps 1.5 / 1.8 mm at the
launch pads, 1.5 mm from the selector to the J402 launch.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t8_hf_wide as t8

GAP = 1.05
VOID = 2.3
F = np.array([54e6, 144e6, 300e6, 430e6, 450e6])
FF = np.linspace(20e6, 450e6, 87)
_c = {}


def seg(f, w, length, void=VOID, gap=GAP, z_override=None):
    k = (w, gap, void)
    if k not in _c:
        _c[k] = t8.line(w, gap, void, fine=0.012)
    r = _c[k]
    a = np.array([t8.losses(r, x)[0] + t8.losses(r, x)[1] for x in f])
    z0 = r['z0'] if z_override is None else z_override
    g = a * length * 1e-3 + 1j * 2 * np.pi * f * np.sqrt(r['eeff']) * length * 1e-3 / t8.C0
    m = np.zeros((len(f), 2, 2), complex)
    m[:, 0, 0] = m[:, 1, 1] = np.cosh(g)
    m[:, 0, 1] = z0 * np.sinh(g)
    m[:, 1, 0] = np.sinh(g) / z0
    return m


def path(f, new, end_step=True, pad_c=0.35e-12):
    w = 2 * np.pi * f
    launch = seg(f, 1.2, 4.8, void=5.0, gap=1.35)
    coupler = seg(f, 0.337, 41.2, void=None, z_override=49.75)
    sel = t8.abcd_series(1j * w * 0.9e-9, f) @ t8.abcd_shunt(1j * w * 0.25e-12, f)
    junction = t8.abcd_shunt(1j * w * 0.1e-12, f)
    if new:
        left = [launch, seg(f, 1.5, 1.0, gap=1.2), seg(f, 1.8, 1.0), seg(f, 2.0, 39.2 - 7.1)]
        left += ([seg(f, 1.0, 0.8)] if end_step else []) + [seg(f, 0.34, 2.0 + (0 if end_step else 0.8), void=None)]
        right = [seg(f, 0.34, 1.8, void=None)] + ([seg(f, 1.0, 0.8)] if end_step else []) + \
                [seg(f, 2.0, 89.5 - 85.8 + (0 if end_step else 0.8))]
        tail = [seg(f, 1.5, 94.9 - 93.3), launch]
    else:
        left = [launch, seg(f, 0.34, 42.0 - 5.1, void=None)]
        right = [seg(f, 0.34, 89.5 - 83.2, void=None)]
        tail = [seg(f, 0.34, 94.9 - 93.3, void=None), launch]
    parts = left + [coupler] + right + [junction, sel] + tail
    return t8.cascade(parts)


def rl_il(f, **kw):
    s11, s21 = t8.s11(path(f, **kw))
    return -20 * np.log10(abs(s11)), -20 * np.log10(abs(s21))


def main():
    lines = []

    def say(s=''):
        print(s)
        lines.append(s)
    say('VU through path J401 .. J402, PCB part, cascaded model [EST parasitics]. RL / IL in dB')
    say('  f MHz                ' + ''.join('%9.0f' % (x / 1e6) for x in F))
    for lab, kw in (('before (0.34 mm all along)', dict(new=False)),
                    ('after, with 1.0 mm end steps', dict(new=True, end_step=True)),
                    ('after, direct step, no 1.0 mm', dict(new=True, end_step=False))):
        rl, il = rl_il(F, **kw)
        say('  RL %-26s' % lab + ''.join('%9.1f' % v for v in rl))
        say('  IL %-26s' % '' + ''.join('%9.3f' % v for v in il))
    for lab, kw in (('before', dict(new=False)), ('after', dict(new=True))):
        rl, il = rl_il(FF, **kw)
        i = int(np.argmin(rl))
        say('  worst RL 20 .. 450 MHz, %-7s %.1f dB at %.0f MHz' % (lab, rl[i], FF[i] / 1e6))
    say()
    say('contribution of single elements to RL at 450 MHz (after, each one alone in an otherwise ideal 50 ohm line):')
    f = np.array([450e6])
    for name, m in (('launch pad 1.2 mm x 4.8 mm', seg(f, 1.2, 4.8, void=5.0, gap=1.35)),
                    ('steps 1.5 / 1.8 mm', seg(f, 1.5, 1.0, gap=1.2) @ seg(f, 1.8, 1.0)),
                    ('1.0 mm step + 0.34 mm x 2.0 mm (left of the coupler)', seg(f, 1.0, 0.8) @ seg(f, 0.34, 2.0, void=None)),
                    ('1206 selector 0.9 nH + 0.25 pF', t8.abcd_series(1j * 2 * np.pi * f * 0.9e-9, f) @ t8.abcd_shunt(1j * 2 * np.pi * f * 0.25e-12, f)),
                    ('1.5 mm x 1.6 mm selector to launch', seg(f, 1.5, 1.6))):
        s11_, _ = t8.s11(name and m)
        say('   %-58s %.1f dB' % (name, -20 * np.log10(abs(s11_[0]))))
    return lines


if __name__ == '__main__':
    out = main()
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 't10_vu_rl.txt'), 'w') as fh:
        fh.write('\n'.join(out) + '\n')
