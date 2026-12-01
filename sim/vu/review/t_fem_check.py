import sys, time; sys.path.insert(0,'/home/claude/rig-iq-vu/sim/vu'); import numpy as np
from fem2d import modes
from qs_indep import hj_single, kj_coupled
h, er = 0.2104, 4.4
for w in (0.34, 4.0):
    t0=time.time(); m=modes(w,0,h,er,0.0,None,single=True); print('single w',w,'FEM',m['even'],'HJ',hj_single(w/h,er)[:2],'n',m['n'],'%.1fs'%(time.time()-t0))
