"""Temperature response of the HF detector branch (R1 2.2k, R2 retuned/510, stiffer source than the VU branch)."""
import json, numpy as np
from concurrent.futures import ProcessPoolExecutor
from s2_detector import *
def job(a):
    name, r2, T, P = a; d1, cl = CFG[name]
    return vout_dc(14e6, tap_vpk(P, CHF), 2200.0, d1, cl, r2=r2, temp=T, tag=f"th_{slug(name)}_{T}_{P}")
if __name__ == "__main__":
    names = list(CFG); sel = [names[0]] + [[x for x in names if x.startswith(n + " ")][0] for n in ("S3", "S4", "I1")]
    Pg = (0.12, 0.25, 0.5, 1, 2, 4, 8, 16); TS = (-20, 0, 27, 45, 60); ex = ProcessPoolExecutor(2); out = {}
    for name in sel:
        r2 = 510.0 if name != names[3] else 510.0
        cur = {T: np.array(list(ex.map(job, [(name, r2, T, P) for P in Pg]))) for T in TS}
        thr = float(np.interp(0.5, Pg, cur[27]))
        def trip(v):
            if v.max() < thr: return None
            k = int(np.argmax(v >= thr))
            if k == 0: return float(Pg[0])
            return float(np.exp(np.interp(np.log(thr), np.log(np.maximum(v[k-1:k+1], 1e-9)), np.log(np.array(Pg)[k-1:k+1]))))
        out[name] = dict(R2=r2, thr27_mV=thr * 1e3, trip_W={T: trip(cur[T]) for T in TS}, Vout_0p5W_mV={T: float(np.interp(0.5, Pg, cur[T]) * 1e3) for T in TS})
        print(name[:3], "thr27=%.1f" % (thr * 1e3), {T: (None if v is None else round(v, 2)) for T, v in out[name]["trip_W"].items()}, flush=True)
    json.dump(out, open("data/s2d_hf_temp.json", "w"), indent=1, default=float)
