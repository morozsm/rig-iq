"""Stage 1: all ngspice transient jobs.  Writes _work/spice.json (cached, resumable).
Run:  python3 run_spice.py            (about 10-15 min on 2 cores)"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
from qsdlib import *

F = 7.1e6
OUT = os.path.join(WORK, "spice.json")
DELTAS = [1e3, 2e3, 3e3, 5e3, 7e3, 10e3, 15e3, 20e3, 30e3, 50e3, 70e3, 100e3, 150e3, 200e3, 300e3]
FILT = dict(kind="lpf5", L=[1.5e-6, 1.5e-6], C=[220e-12, 680e-12, 220e-12])  # ~9 MHz Butterworth, 50 ohm

def cx(z):
    return [float(np.real(z)), float(np.imag(z))]

def phases(n):
    return [np.pi * i * i / n for i in range(n)]

def job(spec):
    name, kind, kw = spec
    t0 = time.time()
    if kind == "dc":
        r = run_spice(name, tones=[], tstop=400e-6, tmax=5e-9, save=("outi", "outq", "a", "b1", "b2", "b3", "b4", "vref"), **kw)
        t = r["t"]; m = t > 200e-6
        res = {k: [float(np.mean(r[k][m])), float(np.ptp(r[k][m]))] for k in r if k != "t"}
    elif kind == "multitone":
        # kw: tones list of (f, amp), win=(t0,t1), tstop, tmax, extra circuit kwargs
        tones = kw.pop("tones"); win = kw.pop("win"); fl = phases(len(tones))
        r = run_spice(name, tones=[(f, a, p) for (f, a), p in zip(tones, fl)], **kw)
        t = r["t"]
        res = {"tones": []}
        for (f, a) in tones:
            n = round(f / F); fbb = abs(f - n * F)
            zi = lockin(t, r["outi"], fbb, *win); zq = lockin(t, r["outq"], fbb, *win)
            res["tones"].append(dict(f=f, amp=a, fbb=f - n * F, i=cx(zi), q=cx(zq)))
    elif kind == "zin":
        f, a = kw.pop("f"), kw.pop("amp")
        r = run_spice(name, tones=[(f, a, 0.0)], tstop=220e-6, tmax=5e-9, save=("outi", "outq", "m", "isense"), **kw)
        t = r["t"]
        vm = lockin(t, r["m"], f, 120e-6, 220e-6); im = lockin(t, r["isense"], f, 120e-6, 220e-6)
        res = dict(f=f, z=cx(vm / im), vm=cx(vm), im=cx(im))
    elif kind == "level":
        f, p = kw.pop("f"), kw.pop("pdbm")
        a = float(vp_from_dbm(p))
        r = run_spice(name, tones=[(f, a, 0.0)], tstop=300e-6, tmax=5e-9, save=("outi", "outq", "a"), **kw)
        t = r["t"]; fb = f - round(f / F) * F
        res = dict(f=f, pdbm=p, vp=a, harm={})
        for h in (1, 2, 3, 4, 5):
            res["harm"][h] = dict(i=cx(lockin(t, r["outi"], h * fb, 100e-6, 300e-6)),
                                 q=cx(lockin(t, r["outq"], h * fb, 100e-6, 300e-6)))
        res["dc_i"] = float(np.mean(r["outi"][t > 100e-6])); res["pk_i"] = float(np.max(np.abs(r["outi"][t > 100e-6] - 2.5)))
        res["pk_q"] = float(np.max(np.abs(r["outq"][t > 100e-6] - 2.5)))
        res["a_pp"] = float(np.ptp(r["a"][t > 100e-6]))
    res["secs"] = time.time() - t0
    return name, res

def specs():
    S = []
    S.append(("dc", "dc", {}))
    for cn in (10, 15, 22):
        tones = [(F + d, 0.4e-3) for d in DELTAS]
        S.append((f"sweep_C{cn}", "multitone", dict(tones=tones, win=(150e-6, 2.15e-3), tstop=2.15e-3, tmax=5e-9, C=cn * 1e-9)))
    S.append(("sideband", "multitone", dict(tones=[(F + 50e3, 2e-3), (F - 70e3, 2e-3)], win=(100e-6, 400e-6), tstop=400e-6, tmax=5e-9)))
    for f, tag in ((F - 50e3, "lo"), (F, "mid"), (F + 50e3, "hi")):
        S.append((f"zin_{tag}", "zin", dict(f=f, amp=2e-3)))
    for p in (-90, -70, -50, -30, -20, -15, -12, -10, -8, -6, -3, 0, 3):
        S.append((f"level_{p}", "level", dict(f=F + 10e3, pdbm=p)))
    # harmonic study: in-band tones (0.4 mV) + 3F/5F/7F tones (4 mV), no filter / LPF
    inb = [(F + d, 0.4e-3) for d in (10e3, 20e3, 30e3, 40e3, 50e3, 60e3, 70e3, 100e3, 150e3, 200e3, 300e3)]
    harm = [(3 * F + 25e3, 4e-3), (5 * F + 35e3, 4e-3), (7 * F + 45e3, 4e-3)]
    for tag, filt in (("nofilt", None), ("lpf9", FILT)):
        S.append((f"harm2_{tag}", "multitone", dict(tones=inb + harm, win=(150e-6, 350e-6), tstop=350e-6, tmax=1e-9, rtol=(1e-6 if filt is None else 1e-5), filt=filt)))
    return S

if __name__ == "__main__":
    cache = json.load(open(OUT)) if os.path.exists(OUT) else {}
    todo = [s for s in specs() if s[0] not in cache]
    print(len(todo), "jobs", flush=True)
    with Pool(2) as p:
        for name, res in p.imap_unordered(job, todo):
            cache[name] = res
            json.dump(cache, open(OUT, "w"))
            print(name, "done %.0fs" % res["secs"], flush=True)
