"""Task 4: fail-safe at the SDR SMA: relay shunt + antiparallel Schottky clamp, 1.8-450 MHz."""
import numpy as np, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from t3_detector import DIODES, idiode, VT

Z0 = 50.0
f = np.geomspace(1e6, 1000e6, 500)
w = 2 * np.pi * f
S21 = lambda Y: np.abs(2 / (2 + Z0 * Y))
db = lambda x: 20 * np.log10(x)

# ------------------------------------------------ small-signal IL of antiparallel pair
# pair = both diodes in parallel (opposite polarity): C = 2*Cj0(0 V), series lead/pad L
LS = 0.6e-9
pairs = {"BAT85": 2 * 13e-12, "BAS70": 2 * 1.6e-12, "HSMS-2860": 2 * 0.25e-12, "SMS7630": 2 * 0.14e-12, "HSMS-2850": 2 * 0.18e-12}
res = {"IL_pair": {}, "relay": {}}
fig, ax = plt.subplots(1, 3, figsize=(15, 4.6), dpi=100)
for name, C in pairs.items():
    Cb = C + 0.1e-12                      # + pad
    Y = 1 / (1j * w * LS + 1 / (1j * w * Cb) + 1e-3) + DIODES[name]["Is"] * 2 / (DIODES[name]["n"] * VT)   # + zero-bias conductance
    il = -db(S21(Y))
    ax[0].semilogx(f / 1e6, il, label=f"{name} pair ({Cb*1e12:.1f} pF)")
    res["IL_pair"][name] = {fm: float(np.interp(fm * 1e6, f, il)) for fm in (1.8, 54, 144, 450)}
    res["IL_pair"][name]["C_pF"] = Cb * 1e12
ax[0].set_ylim(0, 8); ax[0].set_title("RX insertion loss added by clamp pair (L_s=0.6 nH)"); ax[0].set_ylabel("dB"); ax[0].legend(fontsize=7)
# RX-state relay: open-contact C 0.4 pF in series 5 nH to ground
Yr = 1 / (1j * w * 5e-9 + 1 / (1j * w * 0.4e-12))
res["relay"]["RX_IL"] = {fm: float(-db(S21(Yr))[np.argmin(abs(f - fm * 1e6))]) for fm in (54, 144, 450)}
# protect state: shunt L to ground
for Lr in (3e-9, 5e-9, 8e-9):
    Zs = 1j * w * Lr + 0.05
    att = db(S21(1 / Zs))
    ax[1].semilogx(f / 1e6, att, label=f"relay shunt path {Lr*1e9:.0f} nH")
    res["relay"][f"{Lr*1e9:.0f}nH"] = {fm: float(np.interp(fm * 1e6, f, att)) for fm in (1.8, 54, 144, 450)}
ax[1].set_title("Relay closed (NC shunt): S21 of SDR path [dB]"); ax[1].legend(fontsize=7); ax[1].set_ylim(-70, 0)

# ------------------------------------------------ large-signal clamp
def clamp_response(Pin_dBm, d, nsamp=256):
    P = 10 ** (Pin_dBm / 10) * 1e-3
    Vt = np.sqrt(2 * Z0 * P)
    th = (np.arange(nsamp) + 0.5) / nsamp * 2 * np.pi
    vs = Vt * np.sin(th)
    # (2vs - vn)/50 = vn/50 + icl(vn)   (Thevenin 50 ohm source EMF 2*vs, load 50 ohm SDR)
    lo = np.full_like(vs, -2 * Vt - 1); hi = -lo
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        icl = idiode(mid, d) - idiode(-mid, d)
        g = (2 * vs - mid) / Z0 - mid / Z0 - icl
        lo = np.where(g > 0, mid, lo); hi = np.where(g > 0, hi, mid)
    vn = 0.5 * (lo + hi)
    icl = idiode(vn, d) - idiode(-vn, d)
    v1 = (vn * np.sin(th)).mean() * 2
    return dict(IL=-20 * np.log10(max(v1 / Vt, 1e-9)), Pout_dBm=10 * np.log10(max(v1, 1e-9) ** 2 / (2 * Z0)) + 30,
                Ipk=np.abs(icl).max(), Pdiss=(vn * icl).mean(), Vpk=np.abs(vn).max())

pins = np.arange(-40, 31, 2.0)
res["clamp"] = {}
for name in ("BAT85", "BAS70", "HSMS-2860", "SMS7630", "HSMS-2850"):
    d = DIODES[name]
    r = [clamp_response(p, d) for p in pins]
    il = np.array([x["IL"] for x in r]); po = np.array([x["Pout_dBm"] for x in r])
    ax[2].plot(pins, po, label=name)
    p1db = float(np.interp(1.0, il, pins)) if il.max() > 1 else None
    at = lambda p: r[int(np.argmin(abs(pins - p)))]
    res["clamp"][name] = dict(P1dB_in_dBm=p1db, Pout_at_20dBm=at(20)["Pout_dBm"], Pout_at_29dBm=at(28)["Pout_dBm"],
                              Ipk_at_29dBm=at(28)["Ipk"], Pdiss_at_29dBm=at(28)["Pdiss"], Ipk_at_20dBm=at(20)["Ipk"], Pdiss_at_20dBm=at(20)["Pdiss"],
                              IL_at_minus20dBm=at(-20)["IL"], IL_at_minus10dBm=at(-10)["IL"], Vpk_at_28dBm=at(28)["Vpk"])
    print(name, {k: (round(v, 3) if v is not None else None) for k, v in res["clamp"][name].items()})
ax[2].plot(pins, pins, "k:", lw=.8); ax[2].set_ylim(-45, 30); ax[2].set_title("Fundamental output vs available input power [dBm]"); ax[2].legend(fontsize=7)
for a in ax: a.grid(True, which="both", alpha=.3)
ax[0].set_xlabel("MHz"); ax[1].set_xlabel("MHz"); ax[2].set_xlabel("P_in (available, dBm)")
plt.tight_layout(); plt.savefig("plots/t4_failsafe.png"); plt.close()

# IM3 estimate for small-signal region (two tones, each -20 dBm available), 50 ohm source/load
def imd3(d, ptone_dbm=-20, N=4096):
    P = 10 ** (ptone_dbm / 10) * 1e-3; Vt = np.sqrt(2 * Z0 * P)
    t = np.arange(N) / N; f1, f2 = 101, 113           # coprime integer cycles
    vs = Vt * (np.sin(2 * np.pi * f1 * t) + np.sin(2 * np.pi * f2 * t))
    lo = np.full_like(vs, -4 * Vt - 1); hi = -lo
    for _ in range(60):
        mid = 0.5 * (lo + hi); icl = idiode(mid, d) - idiode(-mid, d)
        g = (2 * vs - mid) / Z0 - mid / Z0 - icl
        lo = np.where(g > 0, mid, lo); hi = np.where(g > 0, hi, mid)
    vn = 0.5 * (lo + hi); F = np.abs(np.fft.rfft(vn)) / N * 2
    im = 2 * f1 - f2; im2 = 2 * f2 - f1
    return 20 * np.log10(F[f1] / F[im]), 20 * np.log10(F[f1] / F[im2])
res["IM3_dBc_at_-20dBm_tones"] = {n: float(min(imd3(DIODES[n]))) for n in ("BAT85", "BAS70", "HSMS-2860", "SMS7630", "HSMS-2850")}
print("IM3 dBc (two tones at -20 dBm available):", {k: round(v, 1) for k, v in res["IM3_dBc_at_-20dBm_tones"].items()})
print("pairs IL:", {k: {a: round(b, 2) for a, b in v.items()} for k, v in res["IL_pair"].items()})
print("relay:", res["relay"])
# TX leak / reflected-wave levels that can reach the SDR port (dBm, available)
coup = json.load(open("data/t1_final.json"))
lv = {}
for fm, P, Cdb in ((144, 100, coup["C144_dB"]), (450, 75, coup["C450_dB"]), ("HF", 100, -21.0)):
    r = {}
    for lab, g in (("VSWR3", 0.5), ("open/short", 1.0)):
        r[lab] = 10 * np.log10(P * g ** 2 * 1e3) + Cdb
    r["TX_leak_D20"] = 10 * np.log10(P * 1e3) + Cdb - 20
    lv[str(fm)] = r
res["levels_dBm_at_SDR_port"] = lv; print(lv)
json.dump(res, open("data/t4_failsafe.json", "w"), indent=1, default=float)
