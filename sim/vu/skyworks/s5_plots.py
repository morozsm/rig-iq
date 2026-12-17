import json, numpy as np
from reference import TRIP
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
v = json.load(open("data/s2_vu.json")); c = json.load(open("data/s3_clamp.json")); t = json.load(open("data/s2_hf_temp.json")); tr = json.load(open("data/s2c_temp_RL.json"))
th = json.load(open("data/s2d_hf_temp.json"))
col = {"B0": "k", "S1": "tab:red", "S2": "tab:brown", "S3": "tab:blue", "S4": "tab:green", "I1": "tab:orange", "I2": "tab:gray", "X1": "tab:purple", "S1b": "tab:pink"}
# ---- detector
fig, ax = plt.subplots(1, 3, figsize=(16, 4.8), dpi=100)
for k, r in v["VU"].items():
    key = k.split()[0]
    if key in ("S1b", "X1"): continue
    P = r["P_grid"]
    ax[0].loglog(P, r["Vout_mV"]["144"], color=col[key], label=k[:34]); ax[0].loglog(P, r["Vout_mV"]["450"], "--", color=col[key])
ax[0].axhline(TRIP*1e3, color="m", ls=":"); ax[0].axvline(0.5, color="gray", ls=":"); ax[0].set_xlabel("TX power [W]"); ax[0].set_ylabel("Vout [mV] (RL 100k)")
ax[0].set_title("VU detector, R_ser 2.2k as drawn (solid 144, dashed 450 MHz)\nmagenta = RX comparator pin"); ax[0].legend(fontsize=6)
for k in t["temp"]:
    key = k.split()[0]; T = sorted(int(x) for x in t["temp"][k]["Vout_0.5W_mV"])
    ax[1].plot(T, [t["temp"][k]["Vout_0.5W_mV"][str(x)] for x in T], "o-", color=col[key], label=f"{key} Rser {t['temp'][k]['Rser']:.0f}")
ax[1].set_xlabel("temperature [C]"); ax[1].set_ylabel("Vout at 0.5 W / 144 MHz [mV]"); ax[1].set_title("VU detector vs temperature (Is(T) only)"); ax[1].legend(fontsize=7)
for k, r in th.items():
    key = k.split()[0]; T = sorted(int(x) for x in r["Vout_0p5W_mV"])
    ax[2].plot(T, [r["Vout_0p5W_mV"][str(x)] for x in T], "o-", color=col[key], label=f"HF {key}")
ax[2].set_xlabel("temperature [C]"); ax[2].set_ylabel("Vout at 0.5 W (HF, R2 510) [mV]"); ax[2].set_title("HF detector vs temperature"); ax[2].legend(fontsize=7)
for a in ax: a.grid(True, which="both", alpha=.3)
plt.tight_layout(); plt.savefig("plots/s2_detector.png"); plt.close()
# ---- clamp
PW = c["powers"]; fig, ax = plt.subplots(1, 3, figsize=(16, 4.8), dpi=100)
cc = {"HSMS-2860 pair (baseline)": "k", "SMS7630-005LF pair": "tab:red", "SMS7621-005LF pair": "tab:blue", "SMS7621-005LF 2 pairs parallel": "tab:cyan", "SMS7621-005LF 3 pairs parallel": "tab:purple", "BAT15-03W pair": "tab:green", "BAT15-03W 2 pairs parallel": "tab:orange", "BAT62 pair": "tab:gray"}
for k, colr in cc.items():
    for a, fm in ((ax[0], "144"), (ax[1], "450")):
        r = c["large"][k + "|None"][fm]; a.plot(PW, [r[str(p)]["P_total_dBm"] for p in PW], color=colr, label=k)
for a, fm in ((ax[0], "144"), (ax[1], "450")):
    a.plot(PW, PW, "k:", lw=.7); a.axhline(20, color="r", ls="--", lw=1); a.set_xlim(-10, 30); a.set_ylim(-10, 30); a.set_xlabel("available input [dBm]"); a.set_ylabel("power into 50 ohm load [dBm]")
    a.set_title(f"Clamp output at {fm} MHz (red = +20 dBm PE42540 limit)")
ax[0].legend(fontsize=6)
for k, colr in cc.items():
    cv = c["ss"][k]["curve"]; ax[2].semilogx(cv["f_MHz"], cv["IL"], color=colr, label=k)
ax[2].set_xlim(1, 1000); ax[2].set_xlabel("MHz"); ax[2].set_ylabel("insertion loss [dB]"); ax[2].set_title("RX insertion loss of the clamp (small signal)"); ax[2].set_yscale("log"); ax[2].set_ylim(1e-4, 1)
for a in ax: a.grid(True, which="both", alpha=.3)
plt.tight_layout(); plt.savefig("plots/s3_clamp.png"); plt.close()
print("plots ok")
