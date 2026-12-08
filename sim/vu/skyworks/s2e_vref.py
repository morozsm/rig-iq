"""Trip power with the schematic's fixed V_REF = 64.8 mV (spec 7/8.4): which candidate is a resistor-for-resistor drop-in?"""
import json, numpy as np
from concurrent.futures import ProcessPoolExecutor
from s2_detector import *
VREF = 64.8e-3
if __name__ == "__main__":
    names = list(CFG); ex = ProcessPoolExecutor(2); out = {"VREF_mV": 64.8, "VU": {}, "HF": {}}
    pick = [names[0]] + [[x for x in names if x.startswith(n + " ")][0] for n in ("S3", "S4", "S1", "S2", "I1")]
    for name in pick:
        for rs in (2200.0, 2400.0, 2700.0):
            cur = {f: curve(ex, name, f, C, rs, Ps=(0.1, 0.2, 0.3, 0.5, 0.75, 1, 2, 5), tag="vr") for f, C in FREQ.items()}
            tr = {f: (trip_from_curve(*cur[f], VREF) if cur[f][1].max() > VREF > cur[f][1].min() else None) for f in cur}
            out["VU"][f"{name}|Rser={int(rs)}"] = tr
            print("VU", name[:3], int(rs), {f: (None if v is None else round(v, 3)) for f, v in tr.items()}, flush=True)
        for r2 in (510.0, 470.0, 430.0):
            Ps = (0.1, 0.2, 0.3, 0.5, 0.75, 1, 2, 5)
            c = curve(ex, name, 14, CHF, 2200.0, r2, Ps=Ps, tag="hr")
            tr = trip_from_curve(*c, VREF) if c[1].max() > VREF > c[1].min() else None
            out["HF"][f"{name}|R2={int(r2)}"] = tr
            print("HF", name[:3], int(r2), None if tr is None else round(tr, 3), flush=True)
    json.dump(out, open("data/s2e_vref.json", "w"), indent=1, default=float)
