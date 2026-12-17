"""(b) RF3 clamp and (c) fail-safe SDR-port clamp: same electrical problem (50 ohm source, shunt antiparallel pair, 50 ohm load).
Large-signal sweep to +29 dBm available, small-signal IL, IM3 at -40 dBm tones, relay branch for the fail-safe."""
import json, numpy as np
from concurrent.futures import ProcessPoolExecutor
from clamp import *

OPT = {
 "HSMS-2860 pair (baseline)":           ("HSMS-2860", "HSMS-2860", 1),
 "SMS7630-005LF pair":                  ("SMS7630", "SMS7630", 1),
 "SMS7630-061 0201 pair":               ("SMS7630", "SMS7630-061", 1),
 "SMS7621-005LF pair":                  ("SMS7621", "SMS7621", 1),
 "SMS7621-005LF 2 pairs parallel":      ("SMS7621", "SMS7621", 2),
 "SMS7621-005LF 3 pairs parallel":      ("SMS7621", "SMS7621", 3),
 "BAT15-03W pair":                      ("BAT15", "BAT15", 1),
 "BAT15-03W 2 pairs parallel":          ("BAT15", "BAT15", 2),
 "BAT62 pair":                          ("BAT62", "BAT62", 1),
}
FREQS = [1.8, 28, 54, 144, 450]
PW = sorted(set([-40, -30, -20] + list(range(-10, 31, 2)) + [29]))
slug = lambda s: "".join(c if c.isalnum() else "_" for c in s)[:20]

def job(a):
    k, fm, p, relay = a
    chip, pkg, n = OPT[k]
    r = large(chip, pkg, fm * 1e6, p, n=n, relay=relay, tag=f"L_{slug(k)}_{fm}_{p}_{relay}")
    return (k, fm, p, relay, r)

def imjob(a):
    k, fm, pt = a; chip, pkg, n = OPT[k]
    return (k, fm, pt, im3(chip, pkg, fm * 1e6, pt, n=n, tag=f"I_{slug(k)}_{fm}_{pt}"))

if __name__ == "__main__":
    ex = ProcessPoolExecutor(2); out = {"freqs": FREQS, "powers": PW, "large": {}, "ss": {}, "im3": {}, "relay": {}}
    # ---- large signal, no relay (RF3 clamp case = fail-safe with relay open) and with relay closed (unpowered fail-safe)
    jobs = [(k, fm, p, None) for k in OPT for fm in FREQS for p in PW]
    jobs += [(k, fm, p, "closed") for k in ("HSMS-2860 pair (baseline)", "SMS7621-005LF pair", "SMS7621-005LF 2 pairs parallel", "SMS7621-005LF 3 pairs parallel", "BAT15-03W pair", "BAT15-03W 2 pairs parallel", "SMS7630-005LF pair") for fm in FREQS for p in (20, 26, 28, 29)]
    for k, fm, p, relay, r in ex.map(job, jobs, chunksize=4):
        out["large"].setdefault(f"{k}|{relay}", {}).setdefault(str(fm), {})[str(p)] = r
    # ---- small signal IL (RX state): clamp alone, clamp + relay open contact, relay alone
    f_ = None
    for k, (chip, pkg, n) in OPT.items():
        f, s = small_signal(chip, pkg, n, None, tag="ss_" + slug(k))
        f2, s2 = small_signal(chip, pkg, n, "open", tag="ssr_" + slug(k))
        il = lambda ss, fm: float(-20 * np.log10(np.interp(fm * 1e6, f, np.abs(ss))))
        out["ss"][k] = {str(fm): dict(IL_pair=il(s, fm), IL_pair_plus_relay_open=il(s2, fm)) for fm in FREQS}
        out["ss"][k]["curve"] = dict(f_MHz=(f[::4] / 1e6).tolist(), IL=(-20 * np.log10(np.abs(s[::4]))).tolist(), IL_relay=(-20 * np.log10(np.abs(s2[::4]))).tolist())
    # relay open contact alone
    f3, s3 = small_signal("HSMS-2860", "HSMS-2860", 1, "open", tag="ssr_only", nopair=True)
    out["relay"]["open_only_IL"] = {str(fm): float(-20 * np.log10(np.interp(fm * 1e6, f3, np.abs(s3)))) for fm in FREQS}
    # ---- IM3 at -40 dBm per tone (and -20 for reference)
    ij = [(k, fm, pt) for k in OPT for fm in (144, 450) for pt in (-40, -20)]
    for k, fm, pt, r in ex.map(imjob, ij):
        out["im3"].setdefault(k, {}).setdefault(str(fm), {})[str(pt)] = r
        print("IM3", k, fm, pt, round(r["IM3_dBc"], 1), flush=True)
    json.dump(out, open("data/s3_clamp.json", "w"), indent=1, default=float)
    print("done")
