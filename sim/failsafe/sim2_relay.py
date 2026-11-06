"""2: NC relay shunt on the SDR line (closed = short to GND via R+L, open = small C to GND),
alone and combined with the diode limiter; plus coupler-model check of a shorted TAP."""
import numpy as np, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import *

FREQS = [1.8, 14, 28, 54]

def ac_net(shunt_netlist, fmin=1e6, fmax=60e6, pts=80):
    return f"""* relay AC
.include @LIB@
{OPTS}
Vs src 0 dc 0 ac 1
Rs src a 50
Rl a 0 50
{shunt_netlist}
.ac dec {pts} {fmin} {fmax}
.control
set noaskquit
run
wrdata out.txt v(a)
.endc
.end
"""

def sparams(shunt):
    d, _ = run_ngspice(ac_net(shunt))
    f = d[:, 0]; va = d[:, 1] + 1j * d[:, 2]
    s21 = 2 * va; s11 = 2 * va - 1
    # relative level of a high-impedance (current-source-like) leak: load voltage with / without shunt
    zp = va / (1 - va) * 50          # impedance seen looking into node a from the source side: v = Vs*Zp/(Zp+50)
    return f, s21, s11, zp

def closed(L_nh, Rx=0.0, Rc=0.05):
    return f"Rc a r1 {Rc}\nRx r1 r2 {Rx if Rx > 0 else 1e-6}\nLc r2 0 {L_nh}n\n"

def opened(C_pf, L_nh=10):
    return f"Lo a o1 {L_nh}n\nCo o1 0 {C_pf}p\n"

def at(f, x, fm): return x[int(np.argmin(abs(f - fm * 1e6)))]

if __name__ == "__main__":
    out = {"closed": {}, "open": {}, "combo": {}}
    # ---- closed
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.8))
    print("CLOSED: attenuation S21 (dB, 50-ohm source) / [extra for current-source leak: ref=load voltage w/o shunt]")
    for Rx in (0, 10, 22, 51):
        for L in (5, 10, 20):
            f, s21, s11, zp = sparams(closed(L, Rx))
            att = -20 * np.log10(abs(s21))
            rl = -20 * np.log10(abs(s11))
            att_hz = -20 * np.log10(abs(zp) / 50)                     # high-Z source: V_load/V_noshunt = |Zp|/50
            key = f"Rx={Rx},L={L}"
            out["closed"][key] = {fm: dict(att=float(at(f, att, fm)), att_hiz=float(at(f, att_hz, fm)), rl=float(at(f, rl, fm))) for fm in FREQS}
            print(f"Rx={Rx:2d} L={L:2d}nH: " + "  ".join(f"{fm}MHz {at(f,att,fm):5.1f}/{at(f,att_hz,fm):5.1f}" for fm in FREQS) + f" | RL@54 {at(f,rl,54):4.1f} dB")
            if Rx in (0, 22, 51):
                ax[0 if Rx == 0 else 1].semilogx(f / 1e6, att, label=f"L={L} nH" + (f", Rx={Rx}" if Rx else ""))
    for a_, ttl in zip(ax, ("Relay closed, Rx = 0 (50 mOhm + L)", "with series resistor Rx = 51 ohm in the shunt path")):
        a_.axhline(40, color="r", ls=":", lw=.8); a_.set_xlabel("MHz"); a_.set_ylabel("Attenuation of SDR port (dB)"); a_.set_title(ttl)
        a_.grid(alpha=.3, which="both"); a_.legend(fontsize=8); a_.axvline(54, color="k", lw=.6, ls=":")
    ax[1].cla()
    for Rx in (0, 10, 22, 51):
        f, s21, s11, zp = sparams(closed(10, Rx))
        ax[1].semilogx(f / 1e6, -20 * np.log10(abs(s21)), label=f"L=10 nH, Rx={Rx}")
    ax[1].axhline(40, color="r", ls=":", lw=.8); ax[1].set_xlabel("MHz"); ax[1].set_ylabel("Attenuation (dB)"); ax[1].set_title("Series resistor in shunt path (L=10 nH)")
    ax[1].grid(alpha=.3, which="both"); ax[1].legend(fontsize=8)
    plt.tight_layout(); plt.savefig("plot_2_relay_closed.png", dpi=130)

    # ---- open
    print("\nOPEN relay (C to GND via 10 nH): IL / RL")
    figo, axo = plt.subplots(1, 2, figsize=(12, 4.6))
    cases = {"none": "", "relay 1 pF": opened(1), "relay 2 pF": opened(2),
             "BAT85": lim_branches("BAT85"), "1N5711": lim_branches("D1N5711"), "1N4148": lim_branches("D1N4148"),
             "1N5711 + relay 2 pF": lim_branches("D1N5711") + opened(2),
             "BAT85 + relay 2 pF": lim_branches("BAT85") + opened(2),
             "1N4148 + relay 2 pF": lim_branches("D1N4148") + opened(2)}
    for name, net in cases.items():
        f, s21, s11, zp = sparams(net)
        il = -20 * np.log10(abs(s21)); rl = -20 * np.log10(abs(s11) + 1e-12)
        out["open"][name] = {fm: dict(il=float(at(f, il, fm)), rl=float(at(f, rl, fm))) for fm in FREQS}
        print(f"{name:22s}" + "  ".join(f"{fm}MHz IL {at(f,il,fm):.3f} RL {at(f,rl,fm):4.1f}" for fm in (14, 54)))
        if name != "none":
            axo[0].semilogx(f / 1e6, il, label=name); axo[1].semilogx(f / 1e6, rl, label=name)
    axo[0].set_ylabel("Insertion loss (dB)"); axo[1].set_ylabel("Return loss (dB)")
    for a_ in axo: a_.set_xlabel("MHz"); a_.grid(alpha=.3, which="both"); a_.legend(fontsize=7); a_.axvline(54, color="k", lw=.6, ls=":")
    axo[0].set_title("Relay open / limiter, S21"); axo[1].set_title("S11 at SDR SMA")
    plt.tight_layout(); plt.savefig("plot_2_relay_open_combo.png", dpi=130)
    json.dump(out, open("sim2_results.json", "w"), indent=1)

    # ---- coupler with shorted / loaded TAP (tandem_match model, ideal cores, k=0.995, N=10, AL=440n)
    # TX direction: radio at j1 (50 ohm EMF source), line load RL at j2 (matched, SWR 3 high, SWR 3 low).
    print("\nCOUPLER (TX dir): TAP termination vs input match, FWD coupling, TAP-port power relative to incident (available) power")
    cres = {}
    for rl_name, rl in (("matched", 50), ("SWR3 hi", 150), ("SWR3 lo", 50 / 3)):
        for name, tapnet in {"TAP 50 ohm": "Ra a tp 50\nVtp tp 0 0", "TAP shorted (50mOhm+10nH)": "Ra a ra 0.05\nLra ra tp 10n\nVtp tp 0 0",
                             "TAP short + 51 ohm": "Ra a ra 51\nLra ra tp 10n\nVtp tp 0 0"}.items():
            net = f"""* coupler tap termination
{OPTS}
.param N=10 AL=440n
.param LONE={{AL}} LNT={{AL*N*N}}
Vs src 0 dc 0 ac 1
Rs src j1 50
L1p j1 j2 {{LONE}}
L1s 0 a {{LNT}}
K1 L1p L1s 0.995
L2p j1 0 {{LNT}}
L2s a b {{LONE}}
K2 L2p L2s 0.995
{tapnet}
Rb b 0 50
Rl j2 0 {rl}
.ac dec 20 1.8e6 54e6
.control
set noaskquit
run
wrdata out.txt v(j1) v(b) i(Vtp) v(a)
.endc
.end
"""
            d, _ = run_ngspice(net)
            f = d[:, 0]; j1 = d[:, 1] + 1j * d[:, 2]; b = d[:, 4] + 1j * d[:, 5]; itp = d[:, 7] + 1j * d[:, 8]; va = d[:, 10] + 1j * d[:, 11]
            zin = 50 * j1 / (1 - j1); gam = abs((zin - 50) / (zin + 50))
            rlin = -20 * np.log10(gam + 1e-12)
            pav = 1 / (8 * 50)
            ptap = abs(itp) ** 2 * (50 if "50 ohm" == name[-6:] else (0.05 if "shorted" in name else 51)) / 2
            # for the termination chain, power dissipated = |I|^2 * Rtotal / 2 (Rtotal includes 50 mOhm / 51 ohm)
            ptap_db = 10 * np.log10(ptap / pav + 1e-30)
            fwd = 20 * np.log10(abs(b / j1) * 1)  # b relative to j1 (j1 = Vs*..., just a trend)
            cres[f"{rl_name}|{name}"] = {fm: dict(rl_in=float(at(f, rlin, fm)), fwd=float(at(f, fwd, fm)), itap_ma_per_w=float(at(f, abs(itp), fm) / np.sqrt(pav * 2 / 50) * 0 + at(f, abs(itp), fm) * 1e3), ptap_db=float(at(f, ptap_db, fm))) for fm in FREQS}
            print(f"{rl_name:8s} {name:27s}" + "  ".join(f"{fm}MHz: Zin RL {at(f,rlin,fm):5.1f} dB, TAP pwr {at(f,ptap_db,fm):6.1f} dB, FWD {at(f,fwd,fm):6.2f}" for fm in (1.8, 14, 54)))
    json.dump(cres, open("sim2_coupler.json", "w"), indent=1)
