"""Does a larger detector load RL flatten the temperature response?  (VU, 144 MHz, R_ser = value that restores the HSMS 0.5 W level)"""
import json, numpy as np
from concurrent.futures import ProcessPoolExecutor
from s2_detector import *

def job(a):
    name, rs, RL_, T, P = a
    d1, cl = CFG[name]
    return vout_dc(144e6, tap_vpk(P, C144), rs, d1, cl, RL=RL_, temp=T, tag=f"tr_{slug(name)}_{int(RL_)}_{T}_{P}")

if __name__ == "__main__":
    vu = json.load(open("data/s2_vu.json")); names = list(CFG)
    sel = {names[0]: 2200.0}
    for n in ("S3", "S4", "I1"):
        k = [x for x in names if x.startswith(n + " ")][0]; sel[k] = vu["retune_VU"][k]["Rser_ohm"]
    Pg = (0.12, 0.25, 0.5, 1, 2, 4, 8, 16); TS = (-20, 0, 27, 45, 60); ex = ProcessPoolExecutor(2); out = {}
    for name, rs in sel.items():
        for RL_ in (100e3, 330e3, 1e6):
            cur = {T: np.array(list(ex.map(job, [(name, rs, RL_, T, P) for P in Pg]))) for T in TS}
            # RL changes the absolute level; re-reference to own 27 C level at 0.5 W
            thr = float(np.interp(0.5, Pg, cur[27]))
            def trip(v):
                if v.max() < thr: return None
                k = int(np.argmax(v >= thr))
                if k == 0: return float(Pg[0])
                return float(np.exp(np.interp(np.log(thr), np.log(np.maximum(v[k-1:k+1], 1e-9)), np.log(np.array(Pg)[k-1:k+1]))))
            out[f"{name}|RL={int(RL_/1e3)}k"] = dict(Rser=rs, thr27_mV=thr * 1e3, trip_W={T: trip(cur[T]) for T in TS},
                                                       Vout_0p5W_mV={T: float(np.interp(0.5, Pg, cur[T]) * 1e3) for T in TS})
            print(name[:3], int(RL_ / 1e3), "k thr27=%.1f mV" % (thr * 1e3), {T: (None if v is None else round(v, 2)) for T, v in out[f"{name}|RL={int(RL_/1e3)}k"]["trip_W"].items()}, flush=True)
    json.dump(out, open("data/s2c_temp_RL.json", "w"), indent=1, default=float)
