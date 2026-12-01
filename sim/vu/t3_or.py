"""Task 3b: variant detectors, diode-OR (shared hold node) feasibility, and 50-ohm termination parasitics."""
import numpy as np, json
from scipy.optimize import brentq
from t3_detector import *

coup = json.load(open("data/t1_final.json"))
C144, C430, C450 = coup["C144_dB"], coup["C430_dB"], coup["C450_dB"]
HF_C = -21.0   # rev 0.6 measured coupling (SDR port) ; assumed equal at HF detector tap
res = {}

def nodec(d1, clamp):
    return 0.1e-12 + DIODES[d1]["Cj0"] + (2 * DIODES[clamp]["Cj0"] if clamp else 0)

def vo(P, Cdb, fmhz, d1, rser, clamp, RL=100e3):
    Vt = tap_vpk(P, Cdb); w = 2 * np.pi * fmhz * 1e6
    vth = Vt / np.sqrt(1 + (w * rser * nodec(d1, clamp)) ** 2) if rser else Vt
    return vout_dc(vth, DIODES[d1], rser, DIODES[clamp] if clamp else None, RL)

# --- VU detector variants: trip spread, Vout, reverse stress
for tag, d1, rser, cl in (("E  HSMS-2850 + 1k + HSMS-2860 clamp", "HSMS-2850", 1000., "HSMS-2860"),
                          ("F  HSMS-2860 + 1k + HSMS-2860 clamp", "HSMS-2860", 1000., "HSMS-2860"),
                          ("G  HSMS-2850 + 470R + HSMS-2860 clamp", "HSMS-2850", 470., "HSMS-2860"),
                          ("H  HSMS-2850 + 2.2k + HSMS-2860 clamp", "HSMS-2850", 2200., "HSMS-2860")):
    thr = vo(0.5, C144, 144, d1, rser, cl)[0]
    trips = {}
    for fm, Cd in ((144, C144), (430, C430), (450, C450)):
        trips[fm] = brentq(lambda lp: vo(10 ** lp, Cd, fm, d1, rser, cl)[0] - thr, -2.5, 1.0, xtol=1e-3)
        trips[fm] = 10 ** trips[fm]
    v100 = vo(100, C144, 144, d1, rser, cl); v75 = vo(75, C450, 450, d1, rser, cl)
    res[tag] = dict(thr_mV=thr * 1e3, trip_430=trips[430], trip_450=trips[450], Vout_100W_144_mV=v100[0] * 1e3, Vout_75W_450_mV=v75[0] * 1e3,
                    Vrev_100W=v100[0] - v100[2], Vrev_75W_450=v75[0] - v75[2], node_pk=v100[1])
    print(tag, {k: round(float(v), 3) for k, v in res[tag].items()})

# --- HF detector sized to the same Vout at 0.5 W (R_ser,HF); frequency independent (<=54 MHz, node RC negligible)
d1, cl = "HSMS-2850", "HSMS-2860"
target = res["E  HSMS-2850 + 1k + HSMS-2860 clamp"]["thr_mV"] * 1e-3
f_hf = lambda rs: vo(0.5, HF_C, 14, d1, rs, cl)[0] - target
rs_grid = np.array([0, 50, 100, 200, 330, 470, 680, 1000])
print("HF det Vout(0.5W) vs Rser:", [(r, round(vo(0.5, HF_C, 14, d1, r, cl)[0] * 1e3, 1)) for r in rs_grid])
# without R_ser the HF tap (0.63 V pk) gives a higher output; find R_ser giving equal output
try:
    rs_hf = brentq(lambda r: f_hf(r), 1.0, 20000.0)
except Exception as e:
    rs_hf = None
print("R_ser,HF to equalise 0.5 W output:", rs_hf)
if rs_hf:
    v100 = vo(100, HF_C, 14, d1, rs_hf, cl); 
    res["HF_match"] = dict(Rser_ohm=float(rs_hf), Vout_100W_mV=v100[0] * 1e3, Vrev_100W=v100[0] - v100[2],
                           trip_W_for_same_thr=float(10 ** brentq(lambda lp: vo(10 ** lp, HF_C, 14, d1, rs_hf, cl)[0] - target, -2.5, 1.0, xtol=1e-3)))
    print(res["HF_match"])
# shared hold node: worst case reverse on the idle D1 = V_out(shared, active detector at 100 W) + idle node swing (idle node ~0 V RF, clamp -0.4 V)
# idle D1 anode sits at DC 0 V -> reverse = Vout_shared.  Active D1 reverse already computed.
res["OR_idle_reverse_V"] = float(max(res["E  HSMS-2850 + 1k + HSMS-2860 clamp"]["Vout_100W_144_mV"], res["E  HSMS-2850 + 1k + HSMS-2860 clamp"]["Vout_75W_450_mV"], res.get("HF_match", {}).get("Vout_100W_mV", 0)) / 1e3)

# --- 50-ohm termination parasitics (thick-film chips), with / without L2 cut-out under pads
def term_gamma(f, R, Ls, Cp_body, Cpad):
    w = 2 * np.pi * f
    Z = 1 / (1 / (R + 1j * w * Ls) + 1j * w * Cp_body)
    Y = 1 / Z + 1j * w * Cpad            # pad capacitance to the L2 plane at the node
    Zt = 1 / Y
    return (Zt - 50) / (Zt + 50)

opts = {  # name: (R_eq, Ls_eq[nH], body C [pF], pad C node [pF] with L2 plane, with cut-out, rated power [W] nominal 70C)
    "1x 50R 0603 (0.1 W)":         (50.0, 0.7, 0.05, 0.12, 0.03, 0.1),
    "1x 50R 1206 (0.25 W)":        (50.0, 1.1, 0.10, 0.35, 0.06, 0.25),
    "1x 50R 2512 (1 W)":           (50.0, 1.6, 0.25, 1.2, 0.15, 1.0),
    "2x100R 2512 parallel (2 W)":  (50.0, 1.0, 0.45, 2.4, 0.30, 2.0),
    "4x200R 1206 (2x2, 1 W)":      (50.0, 0.8, 0.30, 1.4, 0.25, 1.0),
}
res["term"] = {}
for k, (R, Ls, Cb, Cpl, Cco, Pw) in opts.items():
    r = {}
    for fm in (144, 450):
        r[f"RL{fm}_plane"] = float(-20 * np.log10(abs(term_gamma(fm * 1e6, R, Ls * 1e-9, Cb * 1e-12, Cpl * 1e-12))))
        r[f"RL{fm}_cutout"] = float(-20 * np.log10(abs(term_gamma(fm * 1e6, R, Ls * 1e-9, Cb * 1e-12, Cco * 1e-12))))
    r["P_rated"] = Pw
    res["term"][k] = r; print(k, {a: round(b, 1) for a, b in r.items()})
P450 = 75 * 10 ** (C450 / 10); P144 = 100 * 10 ** (C144 / 10)
res["term_power"] = dict(P_144_W=P144, P_450_W=P450, P_450_at_100W_if_allowed=100 * 10 ** (C450 / 10))
print("tap power into termination: 144 MHz/100 W = %.3f W ; 450 MHz/75 W = %.3f W" % (P144, P450))
# effective directivity limited by termination return loss (worst-case phase)
for rl in (15, 20, 25, 30):
    g = 10 ** (-rl / 20)
    for D in (30, 20):
        res.setdefault("Deff", {})[f"RLterm{rl}_Dcoup{D}"] = float(-20 * np.log10(g + 10 ** (-D / 20)))
print("Deff:", {k: round(v, 1) for k, v in res["Deff"].items()})
json.dump(res, open("data/t3_variants.json", "w"), indent=1, default=float)
