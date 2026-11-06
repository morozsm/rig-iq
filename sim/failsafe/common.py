"""Shared helpers: run ngspice netlists in private temp dirs, parse wrdata output."""
import os, subprocess, tempfile, shutil, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "models_rigiq.lib")
WORK = os.path.join(HERE, "work")
os.makedirs(WORK, exist_ok=True)

OPTS = ".options reltol=1e-6 abstol=1e-13 vntol=1e-9 chgtol=1e-16 method=gear itl4=200"

def run_ngspice(netlist, outfile="out.txt"):
    """Run netlist (string, must write `outfile` with wrdata). Returns (array, stdout)."""
    d = tempfile.mkdtemp(dir=WORK)
    try:
        with open(os.path.join(d, "n.cir"), "w") as f:
            f.write(netlist.replace("@LIB@", LIB))
        r = subprocess.run(["ngspice", "-b", "n.cir"], cwd=d, capture_output=True, text=True)
        p = os.path.join(d, outfile)
        arr = np.loadtxt(p) if os.path.exists(p) else None
        return arr, r.stdout + r.stderr
    finally:
        shutil.rmtree(d, ignore_errors=True)

def dbm_to_emf_peak(pdbm, rs=50.0):
    pav = 10 ** (pdbm / 10) / 1000
    return 2 * math.sqrt(2 * rs * pav)

def lim_branches(model, lead_nh=1.0, node="a", tag=""):
    """Two antiparallel diodes, each with series lead inductance and a 0 V current sensor."""
    L = f"{lead_nh}n"
    return f"""Vi1{tag} {node} n1{tag} 0
L1{tag} n1{tag} n2{tag} {L}
D1{tag} n2{tag} 0 {model}
Vi2{tag} {node} n3{tag} 0
L2{tag} n3{tag} n4{tag} {L}
D2{tag} 0 n4{tag} {model}
"""

def fund(t, v, f, ncyc):
    """Fundamental amplitude/phase over the last ncyc integer cycles of a uniform series."""
    dt = t[1] - t[0]
    n = int(round(ncyc / f / dt))
    tt, vv = t[-n:], v[-n:]
    z = 2 / n * np.sum(vv * np.exp(-2j * np.pi * f * tt))
    return abs(z), vv

def p_dbm_from_peak(a, rl=50.0):
    return 10 * np.log10(a * a / 2 / rl * 1000 + 1e-30)
