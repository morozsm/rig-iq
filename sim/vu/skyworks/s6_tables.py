"""Generate markdown tables from data/*.json -> data/tables.md"""
import json, numpy as np
from models import CHIP, PKG
v = json.load(open("data/s2_vu.json")); h = json.load(open("data/s2_hf_temp.json")); e = json.load(open("data/s2e_vref.json"))
c = json.load(open("data/s3_clamp.json")); tr = json.load(open("data/s2c_temp_RL.json")); th = json.load(open("data/s2d_hf_temp.json"))
L = []; w = L.append
f1 = lambda x: "-" if x is None else f"{x:.1f}"; f2 = lambda x: "-" if x is None else f"{x:.2f}"; f3 = lambda x: "-" if x is None else f"{x:.3f}"
# ---- params
w("### T1 SPICE parameters used (per junction)\n")
w("| Part | IS [A] | N | RS [ohm] | CJO [pF] | VJ [V] | M | BV [V] | IBV [A] | TT [s] | Cpkg/junction [pF] | L pkg [nH] | Source |"); w("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for k, p in CHIP.items():
    pk = PKG[k]; w(f"| {k} | {p['IS']:.3g} | {p['N']} | {p['RS']} | {p['CJO']*1e12:.2f} | {p['VJ']} | {p['M']} | {p['BV']} | {p['IBV']:.0e} | {p['TT']:.0e} | {pk['Cp']*1e12:.2f} | {pk['L']*1e9:.1f} | {p['src']} |")
# ---- VU
w("\n### T2 VU detector, drawn values (R_ser 2.2k, R_L 100k, 100 pF); ngspice with packages\n")
w("| Config | Vout 0.5 W/144 [mV] | Vout 0.2/0.5/1/5/100 W @144 [mV] | trip with own 0.5 W/144 level: 430 / 450 MHz [W] | trip at RX pin = " + f"{e['trip_pin_mV']:.2f}" + " mV: 144 / 430 / 450 [W] | D1 reverse peak 100 W/144, 75 W/450 [V] | node swing +/- [V] |"); w("|---|---|---|---|---|---|---|")
for k, r in v["VU"].items():
    key = f"{k}|Rser=2200"; vr = e["VU"].get(key)
    vs = "(not run)" if vr is None else " / ".join(f2(vr[f]) if vr[f] else "-" for f in ("144", "430", "450"))
    w(f"| {k} | {r['thr_own_mV']:.1f} | {' / '.join(str(round(r['Vout_mV']['144'][i])) for i in (1,3,5,7,9))} | {r['trip_own_W']['430']:.2f} / {r['trip_own_W']['450']:.2f} | {vs} | {r['Vrev_D1_100W_144']:.2f} / {r['Vrev_D1_75W_450']:.2f} | {r['Vnode_max']:.2f} |")
w("\n### T3 R_ser retune so that Vout(0.5 W, 144) equals the HSMS baseline level (56 mV in this engine) - normalized comparison only\n")
w("| Config | R_ser [ohm] | trip 144 / 430 / 450 [W] | Vout 0.2/0.5/1/5/100 W @144 [mV] | @450 [mV] | D1 reverse peak [V] |"); w("|---|---|---|---|---|---|")
for k, r in v["retune_VU"].items():
    if r.get("Rser_ohm"): w(f"| {k} | {r['Rser_ohm']:.0f} | {' / '.join(f3(r['trip_W'][f]) for f in ('144','430','450'))} | {' / '.join(str(round(x)) for x in r['Vout_mV']['144'])} | {' / '.join(str(round(x)) for x in r['Vout_mV']['450'])} | {r['Vrev_D1_100W_144']:.2f} / {r['Vrev_D1_75W_450']:.2f} |")
    else: w(f"| {k} | no solution in 0.3-60 k | | | | |")
w("\n### T4 trip at the fixed RX pin = " + f"{e['trip_pin_mV']:.2f}" + " mV for E24 resistor choices\n")
w("| Config | R_ser 2.2k: 144 / 430 / 450 W | R_ser 2.4k | R_ser 2.7k | HF R2 510 | HF R2 470 | HF R2 430 |"); w("|---|---|---|---|---|---|---|")
names = sorted({k.split("|")[0] for k in e["VU"]})
for n in names:
    cells = []
    for rs in (2200, 2400, 2700):
        t = e["VU"][f"{n}|Rser={rs}"]; cells.append(" / ".join(f2(t[f]) if t[f] else "-" for f in ("144", "430", "450")))
    cells += [f2(e["HF"][f"{n}|R2={r}"]) if e["HF"][f"{n}|R2={r}"] else "-" for r in (510, 470, 430)]
    w(f"| {n} | " + " | ".join(cells) + " |")
w("\n### T5 HF detector (R1 2.2k; as drawn R2 = 510 ohm), 1.8-54 MHz\n")
w("| Config | Vout 0.2/0.5/1/5/100 W @14 MHz [mV] | 0.5 W at 1.8 / 14 / 28 / 54 MHz [mV] | R2 giving 56 mV (= HSMS VU level) | Vrev D1 100 W [V] |"); w("|---|---|---|---|---|")
for k, r in h["HF"].items():
    s = r["spec_R2_510"]; w(f"| {k} | {' / '.join(f1(x) for x in s['Vout_mV'].values())} | {' / '.join(f1(x) for x in s['flat_0.5W_mV'].values())} | {('%.0f' % r['R2_for_equal_thr']) if r.get('R2_for_equal_thr') else '-'} | {f2(r.get('retuned', {}).get('Vrev_D1_100W'))} |")
w("\n### T6 temperature (indicative): trip power normalized to each circuit at 27 C, -20 / 0 / 27 / 45 / 60 C [W]\n")
w("| Config | VU 100k | VU 330k | VU 1M | HF (R2 510, 100k) |"); w("|---|---|---|---|---|")
def trs(d): return " / ".join(f2(d['trip_W'][t]) if d['trip_W'][t] else ">16" for t in ("-20", "0", "27", "45", "60"))
for n in ("B0", "S3", "S4", "I1"):
    ks = [k for k in tr if k.startswith(n + " ")]
    row = [trs(tr[f"{k.split('|')[0]}|RL={x}k"]) for k in ks[:1] for x in (100, 330, 1000)]
    hk = [k for k in th if k.startswith(n + " ")][0]
    w(f"| {n} (R_ser {tr[ks[0]]['Rser']:.0f}) | {row[0]} | {row[1]} | {row[2]} | {trs(th[hk])} |")
# ---- clamp
FQ = ["1.8", "28", "54", "144", "450"]
w("\n### T7 clamp: power into the 50 ohm load [dBm] (total incl. harmonics) for +20 / +26 / +29 dBm available; limit +20 dBm\n")
w("| Clamp (antiparallel) | " + " | ".join(f"{f} MHz" for f in FQ) + " | Vpk@+29 (max over f) [V] | Branch absolute peak / positive mean @+29 [A] | pair dissipation @+29 [W] |"); w("|---|---|---|---|---|---|---|---|---|")
for k in [k for k in c["large"] if k.endswith("|None")]:
    r = c["large"][k]; name = k.split("|")[0]
    cells = [" / ".join(f1(r[f][p]["P_total_dBm"]) for p in ("20", "26", "29")) for f in FQ]
    vp = max(r[f]["29"]["Vpk"] for f in FQ); ip = max(r[f]["29"]["Ipk_diode"] for f in FQ); ia = max(r[f]["29"]["Iavg_diode"] for f in FQ); pd = max(r[f]["29"]["Pdiss_pair_W"] for f in FQ)
    w(f"| {name} | " + " | ".join(cells) + f" | {vp:.2f} | {ip:.3f} / {ia:.3f} | {pd:.3f} (per pair) |")
w("\n### T8 clamp: RX insertion loss [dB] (small signal, -40 dBm) and IM3 (two tones -40 dBm each, 0.5 MHz apart)\n")
w("| Clamp | IL 1.8 / 54 / 144 / 450 MHz [dB] | + fail-safe relay open contact (0.4 pF via 5 nH) 450 MHz [dB] | IM3 144 / 450 MHz at -40 dBm/tone [dBc] | IM3 at -20 dBm/tone [dBc] |"); w("|---|---|---|---|---|")
for k in c["ss"]:
    s = c["ss"][k]; im = c["im3"][k]
    w(f"| {k} | {' / '.join(f3(s[f]['IL_pair']) for f in ('1.8','54','144','450'))} | {f3(s['450']['IL_pair_plus_relay_open'])} | {im['144']['-40']['IM3_dBc']:.0f} / {im['450']['-40']['IM3_dBc']:.0f} | {im['144']['-20']['IM3_dBc']:.0f} / {im['450']['-20']['IM3_dBc']:.0f} |")
w(f"\nRelay open contact alone, 450 MHz: {c['relay']['open_only_IL']['450']:.4f} dB.\n")
w("### T9 fail-safe, unpowered state: NC relay closed (5 nH, 50 mohm) in parallel with the pair; power into the SDR [dBm] for +20 / +26 / +29 dBm\n")
w("| Clamp | " + " | ".join(f"{f} MHz" for f in FQ) + " |"); w("|---|---|---|---|---|---|")
for k in [k for k in c["large"] if k.endswith("|closed")]:
    r = c["large"][k]; w(f"| {k.split('|')[0]} | " + " | ".join(" / ".join(f1(r[f][p]["P_total_dBm"]) for p in ("20", "26", "29")) for f in FQ) + " |")
open("data/tables.md", "w").write("\n".join(L)); print("\n".join(L))
