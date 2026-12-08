"""BAT15 worst case: VF(1 mA) = 0.32 V (datasheet max), RS 5.5 ohm.  -> data/s3b_bat15_maxVf.json"""
import json, models
from clamp import *
models.CHIP["BAT15max"] = dict(models.CHIP["BAT15"], IS=8.6e-9, RS=5.5); models.PKG["BAT15max"] = models.PKG["BAT15"]
out = {}
for n in (1, 2):
    for f in (1.8, 144, 450):
        r = large("BAT15max", "BAT15max", f * 1e6, 29, n=n, tag=f"bm{n}_{f}")
        out[f"n{n}_{f}"] = {k: round(float(v), 3) for k, v in r.items() if k in ("P_total_dBm", "Vpk", "Ipk_diode", "Iavg_diode", "Pdiss_pair_W")}
json.dump(out, open("data/s3b_bat15_maxVf.json", "w"), indent=1)
