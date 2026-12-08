"""HF detector (R1 2.2k + R2 shunt) at 1.8-54 MHz, R2 retune, and temperature drift of the VU trip point."""
import json, numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.optimize import brentq
from s2_detector import *

if __name__ == "__main__":
    vu = json.load(open("data/s2_vu.json")); ex = ProcessPoolExecutor(2)
    base_thr = vu["VU"][list(CFG)[0]]["thr_own_mV"] * 1e-3
    import sys, os
    out = json.load(open('data/s2_hf_temp.json')) if 'temp_only' in sys.argv else {"base_thr_mV": base_thr * 1e3, "HF": {}, "temp": {}}
    names = [n for n in CFG if not n.startswith("I2")]
    for name in ([] if 'temp_only' in sys.argv else names):
        rs = 2200.0
        hf = lambda P, f, r2, rser=rs: vo_at((name, f, P, CHF, rser, r2, 27.0, "hf"))
        rec = {}
        # (1) as in rev07 spec: R1 2.2k, R2 510
        rec["spec_R2_510"] = {"Vout_mV": {P: hf(P, 14, 510.0) * 1e3 for P in (0.2, 0.5, 1, 5, 100)},
                              "flat_0.5W_mV": {f: hf(0.5, f, 510.0) * 1e3 for f in (1.8, 14, 28, 54)}}
        # (2) retune R2 for the same 0.5 W threshold as the HSMS baseline VU (V_REF unchanged)
        try:
            r2 = brentq(lambda r: hf(0.5, 14, r) - base_thr, 100.0, 20000.0, xtol=1.0)
            rec["R2_for_equal_thr"] = r2
            rec["retuned"] = {"Vout_mV": {P: hf(P, 14, r2) * 1e3 for P in (0.2, 0.5, 1, 5, 100)},
                              "flat_0.5W_mV": {f: hf(0.5, f, r2) * 1e3 for f in (1.8, 14, 28, 54)}}
            v100 = hf(100, 14, r2); rec["retuned"]["Vrev_D1_100W"] = stress(name, 14, 100, CHF, rs, v100, r2)[0]
        except Exception as e:
            rec["R2_for_equal_thr"] = None
        out["HF"][name] = rec; print("HF", name, rec["spec_R2_510"]["Vout_mV"][0.5], rec.get("R2_for_equal_thr"), flush=True)
    # temperature drift of the VU detector (Is(T) via EG/XTI only; Rs, Cj, BV fixed) - threshold fixed at the 27 C value
    rt = vu["retune_VU"]; TS = (-20, 0, 27, 45, 60); Pg = (0.03, 0.06, 0.12, 0.25, 0.5, 1, 2, 4, 8, 16, 32, 100)
    out["temp"] = {}
    for name in [n for n in names if n[:2] in ("B0", "S2", "S3", "S4", "I1", "S1")]:
        rs = 2200.0 if name == names[0] else (rt[name]["Rser_ohm"] or 2200.0)
        cur = {T: np.array([vo_at((name, 144, P, C144, rs, None, T, f"T{T}")) for P in Pg]) for T in TS}
        thr27 = float(np.interp(0.5, Pg, cur[27]))
        def trip(v):
            if v.max() < thr27: return None
            k = np.argmax(v >= thr27)
            if k == 0: return float(Pg[0])
            return float(np.exp(np.interp(np.log(thr27), np.log(np.maximum(v[k-1:k+1], 1e-9)), np.log(np.array(Pg)[k-1:k+1]))))
        out["temp"][name] = {"Rser": rs, "thr27_mV": thr27 * 1e3, "Vout_0.5W_mV": {T: float(np.interp(0.5, Pg, cur[T]) * 1e3) for T in TS},
                             "Vout_2W_mV": {T: float(np.interp(2, Pg, cur[T]) * 1e3) for T in TS},
                             "trip_W_fixed_VREF": {T: trip(cur[T]) for T in TS}}
        print("temp", name, out["temp"][name]["Vout_0.5W_mV"], out["temp"][name]["trip_W_fixed_VREF"], flush=True)
    json.dump(out, open("data/s2_hf_temp.json", "w"), indent=1, default=float)
