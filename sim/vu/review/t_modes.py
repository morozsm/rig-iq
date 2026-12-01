import sys, numpy as np, time
sys.path.insert(0, '/home/claude/rig-iq-vu/sim/vu')
from qs_indep import *
import fdsolver as fd
h, er = 0.2104, 4.4
print("== single line, t=0, no mask: HJ closed form vs own FV vs study FD")
for w in (0.30, 0.34, 0.40):
    z, e, _ = hj_single(w/h, er)
    m = modes_2d(w, 0, h, er, 0.0, None, single=True)['even']
    zs, es, _ = fd.ms_single(w, 0.2112, er, 0.0066)
    print(f"w={w}: HJ {z:.2f} {e:.3f} | own FV {m[0]:.2f} {m[1]:.3f} | study FD {zs:.2f} {es:.3f}")
print("== coupled, t=0, no mask, w=0.3375 gap=0.35")
w, s = 0.3375, 0.35
k = kj_coupled(w, s, h, er); print("KJ  Ze %.2f Zo %.2f ee_e %.3f ee_o %.3f" % (k['Ze'], k['Zo'], k['ee_e'], k['ee_o']))
t0 = time.time(); m = modes_2d(w, s, h, er, 0.0, None); print("own FV Ze %.2f Zo %.2f ee_e %.3f ee_o %.3f  (%.0fs)" % (m['even'][0], m['odd'][0], m['even'][1], m['odd'][1], time.time()-t0))
mm = fd.ms_modes(w, s, 0.2112, er, 0.0066)
print("study FD Ze %.2f Zo %.2f ee_e %.3f ee_o %.3f" % (mm['even'][0], mm['odd'][0], mm['even'][1], mm['odd'][1]))
