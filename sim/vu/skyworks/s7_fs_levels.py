"""Fail-safe SDR port: level at the SMA for the unprotected levels of main spec 10.2 (HF +29, 144 MHz +20, 450 MHz +27.5 dBm), recommended parts."""
import json
from clamp import *
OPT = {"HSMS-2860 pair (baseline)": ("HSMS-2860", "HSMS-2860", 1), "BAT15-03W 2 pairs": ("BAT15", "BAT15", 2),
       "SMS7621-005LF 3 pairs": ("SMS7621", "SMS7621", 3), "SMS7621-005LF 2 pairs": ("SMS7621", "SMS7621", 2)}
CASES = [(1.8, 29), (54, 29), (144, 20), (450, 27.5)]
out = {}
for k, (chip, pkg, n) in OPT.items():
    for relay in ("open", "closed"):
        for f, p in CASES:
            r = large(chip, pkg, f * 1e6, p, n=n, relay=relay, tag="fs"); out[f"{k}|{relay}|{f}|{p}"] = r["P_total_dBm"]
    print(k, {c: (round(out[f"{k}|open|{c[0]}|{c[1]}"], 1), round(out[f"{k}|closed|{c[0]}|{c[1]}"], 1)) for c in CASES})
json.dump(out, open("data/s7_fs_levels.json", "w"), indent=1)
