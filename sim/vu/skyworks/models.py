"""Diode SPICE models, package parasitics and ngspice helpers for the Skyworks/Infineon replacement study.

Every parameter row carries its source.  'DS' = read from the datasheet (files in ref/),
'FIT' = fitted by me to datasheet VF/CT points (no SPICE table published),
'ASSUMED' = my assumption, flagged.
"""
import os, re, subprocess, tempfile, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
# Private per-process files prevent collisions across concurrent sweeps.
_scratch = tempfile.TemporaryDirectory(prefix="rig-iq-")
WORK = _scratch.name

# chip-level SPICE (per junction) -------------------------------------------------------------
CHIP = {
 "HSMS-2850": dict(IS=3e-6, N=1.06, RS=25.0, CJO=0.18e-12, VJ=0.35, M=0.5, EG=0.69, XTI=2, BV=3.8, IBV=3e-4, TT=0,
                   src="DS: Avago/Broadcom HSMS-285x datasheet (ref/hsms285x.pdf, SPICE table); abs max PIV = 2.0 V (!), SPICE BV 3.8 V"),
 "HSMS-2860": dict(IS=5e-8, N=1.08, RS=6.0, CJO=0.18e-12, VJ=0.65, M=0.5, EG=0.69, XTI=2, BV=7.0, IBV=1e-5, TT=0,
                   src="DS: Avago/Broadcom HSMS-286x datasheet (../../ref/hsms2.pdf, SPICE table); abs max PIV 4.0 V"),
 "SMS7630":   dict(IS=5e-6, N=1.05, RS=20.0, CJO=0.14e-12, VJ=0.34, M=0.40, EG=0.69, XTI=2, BV=2.0, IBV=1e-4, TT=1e-11,
                   src="DS: Skyworks SMS7630-061 DS 201295H Table 3 and 200041AB Table 5 (identical); min VB = 1 V @100 uA"),
 "SMS7621":   dict(IS=4e-8, N=1.05, RS=12.0, CJO=0.10e-12, VJ=0.51, M=0.35, EG=0.69, XTI=2, BV=3.0, IBV=1e-5, TT=1e-11,
                   src="DS: Skyworks 200041AB Table 5; min VB = 2 V @10 uA"),
 "BAT15":     dict(IS=2.4e-7, N=1.05, RS=3.5, CJO=0.25e-12, VJ=0.35, M=0.40, EG=0.69, XTI=2, BV=4.0, IBV=1e-4, TT=0,
                   src="Legacy fit for comparison only. See s8_rev07 for BAT15-03W. VF 0.23 V@1 mA, 0.32 V@10 mA (typ), RF 5.5 ohm @10/50 mA, CT<=0.35 pF@0V incl. package; VJ/M assumed"),
 "BAT62":     dict(IS=1.5e-8, N=1.10, RS=120.0, CJO=0.25e-12, VJ=0.5, M=0.2, EG=0.69, XTI=2, BV=40.0, IBV=1e-5, TT=0,
                   src="FIT (low confidence): Infineon BAT62 DS has no SPICE table. Fit to curve IF(VF) 25C (~0.42 V@1 mA, VF typ 0.58 V@2 mA) and CT curve 0.35 pF@0V -> 0.24 pF@3 V"),
}
# packaged: Cpkg per junction (added across the junction) so that CT(0V) matches the datasheet CT, lead L per branch [H]
PKG = {
 "HSMS-2850": dict(Cp=0.12e-12, L=1.5e-9, Rth=500, src="CT 0.30 pF (DS, SOT-23); L assumed = SOT-23 value of Skyworks DS (1.5 nH); theta_jc 500 K/W (DS)"),
 "HSMS-2860": dict(Cp=0.12e-12, L=1.5e-9, Rth=500, src="CT 0.30 pF (DS, SOT-23/143); L assumed 1.5 nH; theta 500 K/W (DS)"),
 "SMS7630":   dict(Cp=0.15e-12, L=1.5e-9, Rth=500, src="SOT-23 series pair -005LF: CT 0.3 pF @0.15 V (DS), LS 1.5 nH (DS); theta not given -> 500 K/W assumed"),
 "SMS7630-079": dict(Cp=0.15e-12, L=0.7e-9, Rth=500, src="SC-79 single, LS from Skyworks 200041AH, Cp and theta estimates as for -005LF"),
 "SMS7630-061": dict(Cp=0.08e-12, L=0.2e-9, Rth=500, src="0201 single: CT 0.2 pF, LS 0.2 nH (DS 201295H); theta assumed 500 K/W"),
 "SMS7621":   dict(Cp=0.15e-12, L=1.5e-9, Rth=500, src="SOT-23 series pair -005LF: CT 0.25 pF @0V (DS), LS 1.5 nH (DS); theta assumed 500 K/W"),
 "BAT15":     dict(Cp=0.05e-12, L=1.8e-9, Rth=690, src="SOD-323 -03W: CT<=0.35 pF @0V incl. pkg (DS), LS 1.8 nH (DS), RthJS<=690 K/W (old DS, RthJA<=770)"),
 "BAT62":     dict(Cp=0.10e-12, L=2.0e-9, Rth=450, src="SOT-143: CT 0.35 pF typ; LS ~2 nH (SOT-143 value of BAT15-099 DS; BAT62 DS lists SOD323 1.8, SOT343 1.8); RthJS<=470"),
}
LBOARD = 0.3e-9      # via + pad to ground, common to the clamp pair [assumed]


def model_card(name, tag=None, temp_scale=1.0):
    c = CHIP[name]
    tag = tag or name.replace("-", "")
    return (f".model {tag} D(TNOM={c.get('TNOM', 27)} IS={c['IS']:.4g} N={c['N']} RS={c['RS']} CJO={c['CJO']:.4g} VJ={c['VJ']} M={c['M']} "
            f"EG={c['EG']} XTI={c['XTI']} FC=0.5 BV={c['BV']} IBV={c['IBV']:.4g} TT={c['TT']:.3g})")


def run_ngspice(net, tag, timeout=600):
    p = os.path.join(WORK, tag + ".cir"); lg = os.path.join(WORK, tag + ".log")
    with open(p, "w") as deck:
        deck.write(net)
    for path in (lg, os.path.join(WORK, tag + ".txt")):
        if os.path.exists(path):
            os.unlink(path)
    proc = subprocess.run(["ngspice", "-n", "-b", "-o", lg, p], capture_output=True, timeout=timeout)
    with open(lg, errors="ignore") as log:
        result = log.read()
    if proc.returncode or re.search(r"(?im)^\s*error:|simulation\(s\) aborted|timestep too small", result):
        raise RuntimeError(f"{tag}: ngspice failed, see {lg}\n{result[-700:]}")
    return result


def read_wrdata(path):
    return np.loadtxt(path)
