#!/usr/bin/env python3
"""Generate the rig-iq Lite / Lite-Wide receiver daughterboard schematic.

Source of truth: docs/spec/lite-daughterboard-schematic-spec.md (with the
coordinator box).  Deviations are listed in kicad/rig-iq-lite/SCHEMATIC-REPORT.md.

Run from anywhere:  python3 kicad/tools/lite_sch_gen.py
It rewrites the .kicad_sch files, the symbol library and the .kicad_pro.
"""
import json
from pathlib import Path

import lite_sch_lib as L
from lite_lcsc import LITE_PARTS
from lite_sch_lib import WIDE, box_symbol, dual_opamp_symbol

NAME = "rig-iq-lite"
OUT = Path(__file__).resolve().parents[1] / NAME

P = L.Project(NAME, NAME)
S = lambda lib_id: P.sym(lib_id)  # noqa: E731
my = lambda n: P.sym(f"{NAME}:{n}")  # noqa: E731

# ------------------------------------------------------------------ footprints
FP_R = {"0402": "Resistor_SMD:R_0402_1005Metric", "0603": "Resistor_SMD:R_0603_1608Metric"}
FP_C = {"0402": "Capacitor_SMD:C_0402_1005Metric", "0603": "Capacitor_SMD:C_0603_1608Metric",
        "0805": "Capacitor_SMD:C_0805_2012Metric", "1206": "Capacitor_SMD:C_1206_3216Metric",
        "1210": "Capacitor_SMD:C_1210_3225Metric"}
FP_L = {"0603": "Inductor_SMD:L_0603_1608Metric", "0805": "Inductor_SMD:L_0805_2012Metric",
        "1008": "Inductor_SMD:L_1008_2520Metric"}
SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
TSSOP16 = "Package_SO:TSSOP-16_4.4x5mm_P0.65mm"
SOT235 = "Package_TO_SOT_SMD:SOT-23-5"

# LCSC numbers carried over from the rev 0.6 BOM (kicad/rig-iq/fab): same value, same 0603 package
REV06 = {("C", "100nF", "0603"): "C14663", ("C", "1uF", "0603"): "C15849", ("C", "1nF", "0603"): "C1588",
         ("R", "100k", "0603"): "C25803", ("R", "22k", "0603"): "C31850", ("R", "2.2k", "0603"): "C4190",
         ("R", "1k", "0603"): "C22548", ("R", "5.1k", "0603"): "C23186"}


def fields(variant, spec="", mpn="TBD", lcsc="TBD", specref="", ds="", desc=""):
    label = {"both": "Lite + Lite-Wide", "lite": "Lite only", "wide": "Lite-Wide only",
             "option": "DNP (option)"}[variant]
    d = {"MPN": mpn, "LCSC": lcsc, "Variant": label}
    if spec:
        d["Spec"] = spec
    if specref:
        d["SpecRef"] = specref
    if ds:
        d["Datasheet"] = ds
    if desc:
        d["Description"] = desc
    return d


def passive(kind, sh, ref, x, y, value, pkg, conns=None, rot=0, spec="", specref="", variant="both",
            wide=None, mpn="TBD", lcsc=None, fp=None):
    lib = {"R": "Device:R", "C": "Device:C", "CP": "Device:C_Polarized", "L": "Device:L",
           "FB": "Device:FerriteBead"}[kind]
    if fp is None:
        fp = {"R": FP_R, "C": FP_C, "L": FP_L, "FB": FP_L}[kind][pkg]
    if lcsc is None:
        lcsc = REV06.get((kind, value, pkg), "TBD")
    return sh.place(ref, S(lib), x, y, rot, value=value, fp=fp, variant=variant, wide=wide,
                    props=fields(variant, spec, mpn, lcsc, specref), conns=conns)


def R(*a, **k):
    return passive("R", *a, **k)


def C(*a, **k):
    if a[4] == "10uF":  # several sit on 5 V rails
        k["spec"] = "X5R 10 V"
    return passive("C", *a, **k)


def polymer(sh, ref, x, y, conns, variant, spec, specref=""):
    """100 uF 10 V polymer tantalum, B case (pin 1 = +)."""
    return passive("CP", sh, ref, x, y, "100uF 10V", "B", conns, variant=variant, spec=spec, specref=specref,
                   fp="Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B")


def ic(sh, ref, sym, x, y, value, fp, conns=None, variant="both", wide=None, unit=1, **f):
    return sh.place(ref, my(sym), x, y, unit=unit, value=value, fp=fp, variant=variant, wide=wide,
                    props=fields(variant, **f), conns=conns)


def tp(sh, ref, x, y, net, name=None):
    p = sh.place(ref, S("Connector:TestPoint"), x, y, value=name or net,
                 fp="TestPoint:TestPoint_Pad_D1.0mm", in_bom=False,
                 props=fields("both", mpn="-", lcsc="-"))
    sh.wire((x, y), (x, y + 2))
    if net == "GND":
        sh.gnd(x, y + 2)
    else:
        sh.label(x, y + 2, net, (0, 1))
    return p


def bus(sh, part, pins, net, length=3):
    """Join adjacent pins of one side to a single label or ground symbol."""
    pts = [part.pin(n) for n in pins]
    dx = pts[0][2][0]
    bx = pts[0][0] + dx * length
    ys = sorted(p[1] for p in pts)
    for x, y, _ in pts:
        sh.wire((x, y), (bx, y))
    if len(ys) > 1:
        sh.wire(*[(bx, y) for y in ys])
        for y in ys[1:-1]:
            sh.junction(bx, y)
    if net == "GND":
        sh.wire((bx, ys[-1]), (bx, ys[-1] + 2))
        if len(ys) > 1:
            sh.junction(bx, ys[-1])
        sh.gnd(bx, ys[-1] + 2)
    else:
        sh.label(bx, ys[0], net, (dx, 0))


# ------------------------------------------------------------------ custom symbols
def sym(name, left, right):
    P.add_custom(box_symbol(name, left, right))


i, o, p, pi, po, b = "input", "output", "passive", "power_in", "power_out", "bidirectional"

sym("CBTLV3253",
    [("7", "1A", p), ("6", "1B1", p), ("5", "1B2", p), ("4", "1B3", p), ("3", "1B4", p), None,
     ("9", "2A", p), ("10", "2B1", p), ("11", "2B2", p), ("12", "2B3", p), ("13", "2B4", p)],
    [("16", "VCC", pi), ("8", "GND", pi), None, ("14", "S0", i), ("2", "S1", i),
     ("1", "~{1OE}", i), ("15", "~{2OE}", i)])
P.add_custom(dual_opamp_symbol("OPA_Dual_SOIC8"))
sym("AK5552VN",
    [("47", "AIN1P", i), ("48", "AIN1N", i), ("5", "AIN2P", i), ("4", "AIN2N", i), None,
     ("6", "AVDD", pi), ("3", "VREFH1", p), ("17", "TVDD", pi), ("19", "VDD18", po), None,
     ("2", "VREFL1", p), ("7", "AVSS", pi), ("49", "EP", p), ("18", "DVSS", pi), None,
     ("1", "NC", p), ("8", "TESTIN1", p), ("9", "TESTIN2", p), ("10", "TESTIN3", p),
     ("11", "TESTIN4", p), ("12", "NC", p), ("13", "TESTIN5", p), ("14", "TESTIN6", p),
     ("15", "TEST", i)],
    [("16", "MCLK", i), ("25", "BICK", b), ("26", "LRCK", b), ("28", "SDTO1", o),
     ("27", "TDMIN/DSDOR1", i), ("29", "TESTO1", o), ("30", "OVF", o), ("20", "PDN", i), None,
     ("31", "SDA/CKS0", b), ("33", "SCL/CKS2", i), ("32", "CAD0/CKS1", i), ("34", "CAD1/CKS3", i),
     None, ("21", "PW0", i), ("22", "PW1", i), ("23", "PW2", i), ("24", "MSN", i),
     ("35", "SLOW", i), ("36", "SD", i), ("37", "DIF0", i), ("38", "DIF1", i), ("39", "TDM0", i),
     ("40", "TDM1", i), ("41", "PSN", i), ("42", "I2C", i), ("43", "DP", i), ("44", "HPFE", i),
     ("45", "LDOE", i), ("46", "ODP", i)])
sym("AD7380",
    [("8", "AINA+", i), ("7", "AINA-", i), ("6", "AINB+", i), ("5", "AINB-", i), None,
     ("9", "REFCAP", p), ("11", "REFIO", p), ("3", "REGCAP", p), None,
     ("1", "GND", pi), ("10", "GND", pi), ("17", "EP", p)],
    [("4", "VCC", pi), ("2", "VLOGIC", pi), None, ("12", "~{CS}", i), ("16", "SCLK", i),
     ("15", "SDI", i), ("13", "SDOA", o), ("14", "SDOB/ALERT", o)])
sym("Si5351A-B-GT",
    [("2", "XA", i), ("3", "XB", p), None, ("4", "SCL", i), ("5", "SDA", b), None, ("8", "GND", pi)],
    [("1", "VDD", pi), ("7", "VDDO", pi), None, ("10", "CLK0", o), ("9", "CLK1", o), ("6", "CLK2", o)])
sym("SN74AUC2G79",
    [("1", "1CLK", i), ("2", "1D", i), None, ("5", "2CLK", i), ("6", "2D", i)],
    [("8", "VCC", pi), ("7", "1Q", o), ("3", "2Q", o), None, ("4", "GND", pi)])
sym("SN74AUC1G04", [("2", "A", i), ("1", "NC", p), None], [("5", "VCC", pi), ("4", "Y", o), ("3", "GND", pi)])
sym("SN74LVC157A",
    [("2", "1A", i), ("3", "1B", i), ("5", "2A", i), ("6", "2B", i), ("11", "3A", i), ("10", "3B", i),
     ("14", "4A", i), ("13", "4B", i), None, ("1", "~{A}/B", i), ("15", "~{G}", i)],
    [("16", "VCC", pi), None, ("4", "1Y", o), ("7", "2Y", o), ("9", "3Y", o), ("12", "4Y", o), None,
     ("8", "GND", pi)])
sym("SN74LVC1G66", [("1", "A", p), ("4", "C", i)], [("5", "VCC", pi), ("2", "B", p), ("3", "GND", pi)])
sym("PCA9536", [("6", "SCL", i), ("7", "SDA", b)],
    [("8", "VCC", pi), ("1", "P0", b), ("2", "P1", b), ("3", "P2", b), ("5", "P3", b), ("4", "GND", pi)])
sym("TPS61023", [("3", "VIN", pi), ("2", "EN", i), ("4", "GND", pi)],
    [("5", "SW", p), ("6", "VOUT", po), ("1", "FB", i)])
sym("TPS7A20_DBV", [("1", "IN", pi), ("3", "EN", i), ("2", "GND", pi)], [("5", "OUT", po), ("4", "NC", p)])
sym("XO_4pin", [("1", "EN", i), ("2", "GND", pi)], [("4", "VDD", pi), ("3", "OUT", o)])
sym("SMS7621-005LF", [("1", "A1", p), ("2", "K2", p)], [("3", "K1/A2", p)])

# ================================================================== sheet 1: interface
sh = P.sheet("interface", "interface.kicad_sch", "Interface: J1 header, J2 LITE_RF, ID")
J1 = {1: "+5V_L", 2: "+5V_L", 3: "GND", 4: "GND", 5: "3V3A", 6: "3V3A", 7: "3V3D", 8: "GND",
      9: "ADC_CLK", 10: "GND", 11: "ADC_D0", 12: "GND", 13: "ADC_D1", 14: "ADC_CS", 15: "I2C_SCL",
      16: "I2C_SDA", 17: "LPF_S0", 18: "LPF_S1", 19: "NC", 20: "LO_DIRECT", 21: "CAL_EN",
      22: "ADC_PDN", 23: "LITE_ID", 24: "GND"}
sh.place("J1", S("Connector_Generic:Conn_02x12_Odd_Even"), 80, 70, value="LITE 2x12 header, BOTTOM",
         fp="Connector_PinHeader_2.54mm:PinHeader_2x12_P2.54mm_Vertical",
         props={**fields("both", "2x12 2.54 mm MALE pin header on the BOTTOM side; mates the 2x12 female socket "
                         "on the main board top side"), "Side": "BOTTOM"},
         conns={str(k): v for k, v in J1.items()}, stub=6)
sh.text(48, 96, "Pin table = docs/spec/lite-header-pinout.md.  J1 is placed on the BOTTOM side (flip the footprint).\n"
        "Boards stack face up: seen from the top, J1 pin n sits over socket pin n; pin 2 is at -2.54 mm in X\n"
        "from pin 1 and the pin numbers rise towards +Y, the pad pattern of PinSocket_2x12 on the main board.\n"
        "Pin 19 LNA_EN_LITE is not used here.  3V3D is a reference only (I2C pull-ups on the main board).")
sh.place("J2", S("Connector:Conn_Coaxial"), 160, 56, value="U.FL LITE_RF",
         fp="Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical",
         props=fields("both", mpn="U.FL-R-SMT-1(80)", lcsc="C88374",
                      desc="1.13 mm micro-coax from main board J_LITE_RF"),
         conns={"1": "LITE_RF", "2": "GND"}, stub=4)
R(sh, "R101", 160, 90, "10k", "0603", {"1": "LITE_ID", "2": "GND"}, spec="1%", specref="R_ID",
  wide={"Value": "22k", "LCSC": "C31850"})
sh.text(168, 86, "LITE_ID (main PC2): 10k = Lite (AK5552),\n22k = Lite-Wide (AD7380), open = absent.")
for n, (ref, net) in enumerate((("R102", "LPF_S0"), ("R103", "LPF_S1"), ("R104", "LO_DIRECT"), ("R105", "CAL_EN"))):
    R(sh, ref, 60 + 18 * n, 130, "100k", "0603", {"1": net, "2": "GND"}, spec="pull-down, defined level")
sh.text(54, 142, "Pull-downs: selects are defined if the header is open or the MCU is not programmed.")
tp(sh, "TP101", 160, 124, "3V3D")
for n in range(3):
    tp(sh, f"TP{102 + n}", 178 + 12 * n, 124, "GND")

# ================================================================== sheet 2: power
sh = P.sheet("power", "power.kicad_sch", "Power: rails, 5 V analog, 2.5 V, bias")
for n, (fb, rail, c1, c2) in enumerate((("FB201", "3V3_QSD", "C201", "C202"), ("FB202", "3V3_LO", "C203", "C204"),
                                         ("FB203", "3V3_ADC", "C205", "C206"))):
    y = 30 + 28 * n
    passive("FB", sh, fb, 30, y, "600R@100MHz", "0603", {"1": "3V3A", "2": rail}, rot=90,
            mpn="BLM18KG601SN1D", lcsc="C85833", specref=f"FB{n + 1}")
    C(sh, c1, 52, y, "10uF", "0805", {"1": rail, "2": "GND"}, spec="X5R 10 V")
    C(sh, c2, 62, y, "100nF", "0603", {"1": rail, "2": "GND"})
    sh.flag(74, y - 4, rail)
sh.text(20, 112, "3V3_QSD: U1, U15, U2.   3V3_LO: U7, U10, U11, U14, U16.   3V3_ADC: U5 TVDD / U6, X2, X1 option.")

# boost + LDO (option A)
passive("L", sh, "L201", 128, 24, "1uH", "1008", {"1": "+5V_L", "2": "BOOST_SW"}, rot=90, variant="lite",
        spec="Isat >= 3 A, low DCR, 2.5x2.0 mm", specref="L12")
C(sh, "C207", 100, 46, "10uF", "0805", {"1": "+5V_L", "2": "GND"}, variant="lite", spec="X5R 10 V", specref="C_B_IN")
R(sh, "R201", 112, 46, "100k", "0603", {"1": "+5V_L", "2": "BOOST_EN"}, variant="lite", specref="R_EN")
ic(sh, "U12", "TPS61023", 142, 46, "TPS61023DRL", "Package_TO_SOT_SMD:SOT-563", variant="lite",
   conns={"3": "+5V_L", "2": "BOOST_EN", "4": "GND", "5": "BOOST_SW", "6": "V_BOOST", "1": "BOOST_FB"},
   mpn="TPS61023DRLR", spec="SOT-563 (DRL) 1.2x1.6 mm body")
R(sh, "R202", 174, 32, "806k", "0402", {"1": "V_BOOST", "2": "BOOST_FB"}, variant="lite", spec="1%", specref="R_FB1")
R(sh, "R203", 174, 60, "100k", "0402", {"1": "BOOST_FB", "2": "GND"}, variant="lite", spec="1%", specref="R_FB2")
C(sh, "C208", 184, 46, "10uF", "0805", {"1": "V_BOOST", "2": "GND"}, variant="lite", spec="X5R 10 V", specref="C_B_OUT")
C(sh, "C209", 194, 46, "10uF", "0805", {"1": "V_BOOST", "2": "GND"}, variant="lite", spec="X5R 10 V", specref="C_B_OUT")
C(sh, "C210", 208, 46, "10uF", "0805", {"1": "V_BOOST", "2": "GND"}, variant="lite", spec="X5R, LDO input", specref="C_L5")
ic(sh, "U13", "TPS7A20_DBV", 236, 46, "TPS7A2050", SOT235, variant="lite",
   conns={"1": "V_BOOST", "3": "V_BOOST", "2": "GND", "5": "V5_PRE", "4": "NC"},
   mpn="TPS7A2050PDBVR", spec="SOT-23-5 (DBV) 1.6 mm body")
C(sh, "C211", 266, 46, "10uF", "0805", {"1": "V5_PRE", "2": "GND"}, variant="lite", spec="X5R", specref="C_L5")
passive("FB", sh, "FB204", 286, 24, "600R@100MHz", "0603", {"1": "V5_PRE", "2": "AVDD_A"}, rot=90,
        mpn="BLM18KG601SN1D", lcsc="C85833", variant="lite", specref="FB4")
C(sh, "C212", 284, 46, "10uF", "0805", {"1": "AVDD_A", "2": "GND"}, variant="lite", spec="X5R")
C(sh, "C213", 294, 46, "100nF", "0603", {"1": "AVDD_A", "2": "GND"}, variant="lite")
polymer(sh, "C214", 308, 46, {"1": "AVDD_A", "2": "GND"}, "option", "polymer tantalum 10 V, option B only")
R(sh, "R204", 266, 74, "0R", "0603", {"1": "+5V_L", "2": "V5_PRE"}, variant="option", specref="R_5V_LINK")
sh.flag(310, 20, "AVDD_A")
sh.flag(96, 20, "+5V_L")
sh.text(96, 84, "Option A (fitted on Lite): U12 boost to 5.39 V -> U13 LDO 5.0 V -> FB204 -> AVDD_A.\n"
        "Option B: DNP U12, L201, U13; fit R204 (0R) and C214.  Never fit R204 together with U13.\n"
        "Lite-Wide: none of this is fitted (AVDD_A unused).")

# 2.5 V
ic(sh, "U14", "TPS7A20_DBV", 44, 146, "TPS7A2025", SOT235,
   conns={"1": "3V3_LO", "3": "3V3_LO", "2": "GND", "5": "VCC25", "4": "NC"},
   mpn="TPS7A2025PDBVR", spec="SOT-23-5 (DBV) 1.6 mm body")
C(sh, "C215", 20, 170, "2.2uF", "0603", {"1": "3V3_LO", "2": "GND"})
C(sh, "C216", 72, 170, "2.2uF", "0603", {"1": "VCC25", "2": "GND"})
sh.text(16, 182, "VCC25: divider logic U8, U9 (100 nF at each, sheet lo).")


def divider(x, rt, rb, vt, vb, top, mid, ct, cb, spec, variant="both", pkg="0603"):
    R(sh, rt, x, 138, vt, pkg, {"1": top, "2": mid}, spec=spec, variant=variant)
    R(sh, rb, x, 162, vb, pkg, {"1": mid, "2": "GND"}, spec=spec, variant=variant)
    C(sh, ct, x + 14, 150, "10uF", "0805", {"1": mid, "2": "GND"}, variant=variant, spec="X5R")
    C(sh, cb, x + 24, 150, "100nF", "0603", {"1": mid, "2": "GND"}, variant=variant)


divider(116, "R205", "R206", "10k", "10k", "3V3_QSD", "VREF_Q", "C217", "C218", "1%")
divider(170, "R207", "R208", "5.1k", "5.1k", "AVDD_A", "VBIAS", "C219", "C220", "1%, equal pair", "lite", "0402")
divider(224, "R209", "R210", "8.2k", "5.1k", "3V3_ADC", "VCM_W", "C221", "C222", "1%", "wide")
sh.text(104, 176, "VREF_Q = 1.65 V (QSD)        VBIAS = 0.50 x AVDD (Lite)      VCM_W = 1.27 V (Lite-Wide)")

R(sh, "R211", 294, 136, "0R", "0603", {"1": "AVDD_A", "2": "VOPA"}, variant="lite")
R(sh, "R212", 308, 136, "0R", "0603", {"1": "3V3_ADC", "2": "VOPA"}, variant="wide")
R(sh, "R213", 294, 166, "0R", "0603", {"1": "VBIAS", "2": "VCOM"}, variant="lite")
R(sh, "R214", 308, 166, "0R", "0603", {"1": "VCM_W", "2": "VCOM"}, variant="wide")
# review 2 N5: bypass at the junction of the U3 / U4 non-inverting inputs
C(sh, "C223", 330, 166, "100nF", "0402", {"1": "VCOM", "2": "GND"}, spec="X7R", specref="C_VCOM")
sh.flag(280, 130, "VOPA")
sh.text(262, 184, "Variant links: VOPA = op-amp rail, VCOM = MFB + input.\nLite: R211, R213.  Lite-Wide: R212, R214.")
sh.flag(20, 206, "3V3A")
sh.flag(34, 206, "GND")
for n, net in enumerate(("AVDD_A", "VBIAS", "VREF_Q")):
    tp(sh, f"TP{201 + n}", 60 + 16 * n, 204, net)

# ================================================================== sheet 3: RF input + muxes
sh = P.sheet("rf_input", "rf_input.kicad_sch", "RF input: pad, band muxes, mux control")
Y = 36
sh.label(20, Y, "LITE_RF", (-1, 0))
sh.wire((20, Y), (33, Y))
R(sh, "R301", 28, Y + 7, "150", "0603", rot=0, spec="1%", specref="R_P1")
sh.wire((28, Y), (28, Y + 4))
sh.gnd(28, Y + 10)
sh.junction(28, Y)
R(sh, "R302", 36, Y, "37.4", "0603", rot=90, spec="1%", specref="R_P2")
R(sh, "R303", 36, Y - 8, "0R", "0603", rot=90, variant="option", specref="R_PB")
sh.wire((33, Y), (33, Y - 8))
sh.wire((39, Y), (39, Y - 8))
sh.junction(33, Y)
sh.junction(39, Y)
sh.wire((39, Y), (63, Y))
R(sh, "R304", 44, Y + 7, "150", "0603", spec="1%", specref="R_P3")
sh.wire((44, Y), (44, Y + 4))
sh.gnd(44, Y + 10)
sh.junction(44, Y)
d = sh.place("D301", my("SMS7621-005LF"), 44, Y + 24, value="SMS7621-005LF", fp="Package_TO_SOT_SMD:SOT-23",
             props=fields("both", "series pair, pins 1+2 tied = antiparallel clamp, SOT-23", "SMS7621-005LF",
                          "C74287", "D_IN1/D_IN2"))
bus(sh, d, ["1", "2"], "GND")
x3, y3, _ = d.pin("3")
sh.wire((x3, y3), (x3 + 2, y3), (x3 + 2, Y))
assert 44 < x3 + 2 < 63, x3
sh.junction(x3 + 2, Y)
C(sh, "C301", 66, Y, "100nF", "0402", rot=90, spec="X7R, DC block", specref="C_PB (added)")
sh.wire((69, Y), (84, Y))
sh.label(84, Y, "LPF_IN", (1, 0))
R(sh, "R305", 76, Y + 7, "10k", "0603", spec="1%, bias", specref="R_BIAS (added)")
sh.wire((76, Y), (76, Y + 4))
sh.junction(76, Y)
sh.wire((76, Y + 10), (76, Y + 12))
sh.label(76, Y + 12, "VREF_Q", (0, 1))
sh.text(20, 70, "6 dB Pi pad.  Remove it: fit R303, leave R301/R304 off.\n"
        "C301 + R305 hold the mux / filter path at VREF_Q (1.65 V); the pad alone would pull it to 0 V.\n"
        "D301 sits before the DC block for the same reason (a clamp to GND on a 1.65 V node would conduct).\n"
        "The calibration tone is injected at LPF_IN (sheet lo).")

for ref, x, oe, nets, spec_ref in (
        ("U1", 160, "LPF_OEA_N", ("LPF1", "LPF2", "LPF3", "LPF6"), "U1"),
        ("U15", 250, "LPF_OEB_N", ("LPF0", "LPF4", None, None), "U1B")):
    conns = {"7": "LPF_IN", "9": "LPF_OUT", "16": "3V3_QSD", "8": "GND", "14": "LPF_S0", "2": "LPF_S1",
             "1": oe, "15": oe}
    for k, n in enumerate(nets):
        conns[("6", "5", "4", "3")[k]] = f"{n}_IN" if n else "NC"
        conns[("10", "11", "12", "13")[k]] = f"{n}_OUT" if n else "NC"
    ic(sh, ref, "CBTLV3253", x, 44, "74CBTLV3253PW", TSSOP16, conns=conns, mpn="74CBTLV3253PW,118",
       lcsc="C546447", spec="TSSOP-16, 4.4 mm body (NOT the SOIC D version)", specref=spec_ref)
C(sh, "C302", 196, 44, "100nF", "0603", {"1": "3V3_QSD", "2": "GND"})
C(sh, "C303", 286, 44, "100nF", "0603", {"1": "3V3_QSD", "2": "GND"})
sh.text(130, 78,
        "Band select (firmware: U16 over I2C picks the bank, LPF_S1:S0 from J1 the branch)\n"
        "  bank A (U1, power-up default):  00 LPF1 80 m   01 LPF2 60-30 m   10 LPF3 12-10 m   11 LPF6 6 m\n"
        "  bank B (U15):                   00 LPF0 160 m  01 LPF4 20-15 m\n"
        "Never enable both banks at once in operation.")

ic(sh, "U16", "PCA9536", 60, 128, "PCA9536", "Package_SO:VSSOP-8_3x3mm_P0.65mm",
   conns={"6": "I2C_SCL", "7": "I2C_SDA", "8": "3V3_LO", "1": "LPF_OEA_N", "2": "LPF_OEB_N",
          "3": "NC", "5": "NC", "4": "GND"},
   mpn="PCA9536DGKR", lcsc="C2649389", spec="VSSOP-8 (DGK) 3 mm body, I2C address 0x41", specref="added")
C(sh, "C304", 96, 128, "100nF", "0603", {"1": "3V3_LO", "2": "GND"})
R(sh, "R306", 112, 128, "10k", "0603", {"1": "LPF_OEA_N", "2": "GND"}, spec="default: bank A on")
R(sh, "R307", 128, 128, "10k", "0603", {"1": "3V3_LO", "2": "LPF_OEB_N"}, spec="default: bank B off")

Y = 176
sh.label(20, Y, "LPF_OUT", (-1, 0))
sh.wire((20, Y), (25, Y))
C(sh, "C305", 28, Y, "100nF", "0402", rot=90, spec="X7R, DC block", specref="C_3DB (added)")
sh.wire((31, Y), (45, Y))
R(sh, "R308", 38, Y + 7, "294", "0603", variant="option", spec="1%", specref="R_3DB1")
sh.wire((38, Y), (38, Y + 4))
sh.gnd(38, Y + 10)
sh.junction(38, Y)
R(sh, "R309", 48, Y, "17.8", "0603", rot=90, variant="option", spec="1%", specref="R_3DB2")
R(sh, "R310", 48, Y - 8, "0R", "0603", rot=90, specref="R_3DBB")
sh.wire((45, Y), (45, Y - 8))
sh.wire((51, Y), (51, Y - 8))
sh.junction(45, Y)
sh.junction(51, Y)
sh.wire((51, Y), (65, Y))
R(sh, "R311", 58, Y + 7, "294", "0603", variant="option", spec="1%", specref="R_3DB3")
sh.wire((58, Y), (58, Y + 4))
sh.gnd(58, Y + 10)
sh.junction(58, Y)
C(sh, "C306", 68, Y, "100nF", "0402", rot=90, spec="X7R", specref="C_IN")
sh.wire((71, Y), (78, Y))
sh.label(78, Y, "QSD_IN", (1, 0))
sh.text(20, 192, "3 dB pad is DNP; R310 (0R) bypasses the series arm.  To fit the pad: R308, R309, R311 in, R310 out.")

# ================================================================== sheet 4: LPF bank
sh = P.sheet("lpf_bank", "lpf_bank.kicad_sch", "LPF bank: six 7th-order Chebyshev")
BRANCHES = [
    ("LPF0", "160 m, fc 2.3 MHz", ["1.6nF", "4.7uH", "3.3nF", "4.7uH", "3.3nF", "4.7uH", "1.6nF"]),
    ("LPF1", "80 m, fc 4.5 MHz", ["820pF", "2.2uH", "1.8nF", "2.2uH", "1.8nF", "2.2uH", "820pF"]),
    ("LPF2", "60-30 m, fc 10.7 MHz + trap", ["270pF", "1.2uH", "470pF", "1uH", "470pF", "1.2uH", "270pF"]),
    ("LPF4", "20-15 m, fc 22.5 MHz", ["120pF", "510nH", "300pF", "560nH", "300pF", "510nH", "120pF"]),
    ("LPF3", "12-10 m, fc 32 MHz", ["68pF", "360nH", "200pF", "390nH", "200pF", "360nH", "68pF"]),
    ("LPF6", "6 m, fc 60 MHz", ["16pF", "180nH", "110pF", "200nH", "110pF", "180nH", "16pF"]),
]
for b_i, (name, title, v) in enumerate(BRANCHES):
    col, row = b_i % 2, b_i // 2
    x0, y = 24 + col * 160, 40 + row * 56
    base = 400 + b_i * 10
    sh.text(x0, y - 14, f"{name}: {title}", 1.8)
    sh.label(x0, y, f"{name}_IN", (-1, 0))
    sh.label(x0 + 118, y, f"{name}_OUT", (1, 0))
    xs = x0 + 8
    prev = x0
    for k in range(4):  # shunt capacitors C1, C3, C5, C7
        x = xs + k * 34
        val = v[2 * k]
        pf = float(val[:-2]) * (1000 if val.endswith("nF") else 1)
        C(sh, f"C{base + k + 1}", x, y + 7, val, "0603" if pf >= 100 else "0402",
          spec="C0G 50 V " + ("1%" if name == "LPF6" else "2%"), specref=f"{name} C{2 * k + 1}")
        sh.wire((x, y), (x, y + 4))
        sh.gnd(x, y + 10)
        sh.junction(x, y)
    for k in range(3):  # series inductors L2, L4, L6
        x = xs + k * 34 + 17
        val = v[2 * k + 1]
        nh = float(val[:-2]) * (1000 if val.endswith("uH") else 1)
        pkg = "1008" if nh >= 1000 else ("0805" if nh > 390 else "0603")
        fam = {"1008": "Coilcraft 1008CS", "0805": "Coilcraft 0805CS", "0603": "Murata LQW18 / Coilcraft 0603CS"}[pkg]
        passive("L", sh, f"L{base + k + 1}", x, y, val, pkg, rot=90, specref=f"{name} L{2 * k + 2}",
                spec=f"wirewound ceramic core, 5% or better ({fam} class)")
        sh.wire((prev, y), (x - 3, y))
        prev = x + 3
    sh.wire((prev, y), (x0 + 118, y))
    if name == "LPF2":  # trap across L4
        x = xs + 34 + 17
        C(sh, f"C{base + 5}", x, y - 8, "100pF", "0402", rot=90, spec="C0G 50 V 2%", specref="LPF2 Ct (added)")
        for xx in (x - 3, x + 3):
            sh.wire((xx, y), (xx, y - 8))
            sh.junction(xx, y)
sh.text(24, 204,
        "End capacitors already absorb the mux capacitance: on-mux 26 pF + the other (disabled) mux 20.5 pF per end.\n"
        "Rejection at 3 x f (ideal parts, finite Q, 6 ohm Ron): >= 50 dB on all branches (LPF2 uses a trap at 15.9 MHz).\n"
        "Unselected branches float (spec 4.6).  Layout: inductors orthogonal, spaced >= 2 body widths, GND vias around.")

# ================================================================== sheet 5: QSD
sh = P.sheet("qsd", "qsd.kicad_sch", "QSD: Tayloe detector U2 with sampling capacitors")
u2 = ic(sh, "U2", "CBTLV3253", 90, 60, "74CBTLV3253PW", TSSOP16, mpn="74CBTLV3253PW,118", lcsc="C546447",
   spec="TSSOP-16, 4.4 mm body (NOT the SOIC D version)",
   conns={"7": "QSD_IN", "6": "P0", "5": "P1", "4": "P2", "3": "P3", "16": "3V3_QSD", "8": "GND",
          "14": "LO_S0", "2": "LO_S1", "1": "GND", "15": "3V3_QSD"})
bus(sh, u2, ["9", "10", "11", "12", "13"], "U2_UNUSED", 4)
R(sh, "R501", 40, 100, "0R", "0603", {"1": "U2_UNUSED", "2": "GND"}, specref="U2 unused half")
C(sh, "C501", 128, 60, "100nF", "0603", {"1": "3V3_QSD", "2": "GND"})
R(sh, "R502", 160, 60, "10k", "0603", {"1": "QSD_IN", "2": "VREF_Q"}, spec="1%, input bias", specref="R3")
for k in range(4):
    C(sh, f"C{502 + k}", 90 + 22 * k, 126, "1.5nF", "0603", {"1": f"P{k}", "2": "VREF_Q"},
      spec="C0G 50 V, 1-2%, reel matched", specref=f"C_S{k}", wide={"Value": "560pF"})
sh.text(80, 142, "Sampling caps return to VREF_Q.  Lite 1.5 nF (465 kHz), Lite-Wide 560 pF (1.25 MHz).\n"
        "Phase order B1=0, B3=90, B4=180, B2=270 deg:  I = P0 - P3,  Q = P2 - P1.\n"
        "Keep C502..C505 within 5 mm of U2.")
tp(sh, "TP501", 190, 56, "QSD_IN")
for k in range(4):
    tp(sh, f"TP{502 + k}", 206 + 14 * k, 56, f"P{k}")

# ================================================================== sheet 6: baseband
sh = P.sheet("baseband", "baseband.kicad_sch", "Baseband: four MFB low-pass legs")
LEGS = [("U3", 1, "P0", "LEG_P0", "I+"), ("U3", 2, "P3", "LEG_P3", "I-"),
        ("U4", 1, "P2", "LEG_P2", "Q+"), ("U4", 2, "P1", "LEG_P1", "Q-")]


def opamp(sh, ref, unit, x, y, conns=None, variant="both"):
    return sh.place(ref, my("OPA_Dual_SOIC8"), x, y, unit=unit, value="OPA2365AIDR", fp=SOIC8, variant=variant,
                    props=fields(variant, "SOIC-8 narrow, 3.9 mm body", "OPA2365AIDR", "C130011"), conns=conns)


for k, (ref, unit, src, out, role) in enumerate(LEGS):
    col, row = k // 2, k % 2
    x0, y = 24 + col * 160, 52 + row * 72
    base = 601 + k * 10
    sh.text(x0, y - 24, f"{role}: {src} -> {out}  ({ref}{'AB'[unit - 1]})", 1.8)
    sh.label(x0, y, src, (-1, 0))
    sh.wire((x0, y), (x0 + 7, y))
    C(sh, f"C{base}", x0 + 10, y, "2.2uF", "0603", rot=90, spec="X7R, DC block", specref="Cc")
    sh.wire((x0 + 13, y), (x0 + 21, y))
    R(sh, f"R{base}", x0 + 24, y, "2.2k", "0402", rot=90, spec="0.1%", specref="R1")
    xn_x = x0 + 36  # node X
    sh.wire((x0 + 27, y), (x0 + 43, y))
    R(sh, f"R{base + 1}", x0 + 46, y, "1.0k", "0402", rot=90, spec="0.1%", specref="R2")
    n_x = x0 + 56  # node N (inverting input)
    amp_x = x0 + 70
    sh.wire((x0 + 49, y), (amp_x - 6, y))
    opamp(sh, ref, unit, amp_x, y + 2)
    # C1: node X to VCOM
    C(sh, f"C{base + 1}", xn_x, y + 7, "180pF", "0402", spec="C0G 1%", specref="C1", wide={"Value": "200pF"})
    sh.wire((xn_x, y), (xn_x, y + 4))
    sh.wire((xn_x, y + 10), (xn_x, y + 12))
    sh.label(xn_x, y + 12, "VCOM", (0, 1))
    sh.junction(xn_x, y)
    # + input
    sh.wire((amp_x - 6, y + 4), (amp_x - 8, y + 4), (amp_x - 8, y + 12))
    sh.label(amp_x - 8, y + 12, "VCOM", (0, 1))
    out_x = amp_x + 12
    sh.wire((amp_x + 6, y + 2), (out_x + 4, y + 2))
    # R3: node X to output (upper loop), C2: node N to output (lower loop)
    R(sh, f"R{base + 2}", x0 + 56, y - 16, "22k", "0402", rot=90, spec="0.1%", specref="R3",
      wide={"Value": "8.87k"})
    sh.wire((xn_x, y), (xn_x, y - 16), (x0 + 53, y - 16))
    sh.wire((x0 + 59, y - 16), (out_x, y - 16), (out_x, y - 8))
    C(sh, f"C{base + 2}", x0 + 66, y - 8, "7.5pF", "0402", rot=90, spec="C0G 1% (Wide), tune on bench",
      specref="C2", wide={"Value": "36pF"})
    sh.wire((n_x, y), (n_x, y - 8), (x0 + 63, y - 8))
    sh.junction(n_x, y)
    sh.wire((x0 + 69, y - 8), (out_x, y - 8), (out_x, y + 2))
    sh.junction(out_x, y - 8)
    sh.junction(out_x, y + 2)
    sh.label(out_x + 4, y + 2, out, (1, 0))
for k, (ref, c1, c2) in enumerate((("U3", "C641", "C642"), ("U4", "C643", "C644"))):
    x = 40 + 90 * k
    opamp(sh, ref, 3, x, 186, conns={"8": "VOPA", "4": "GND"})
    C(sh, c1, x + 18, 186, "100nF", "0603", {"1": "VOPA", "2": "GND"})
    C(sh, c2, x + 30, 186, "1uF", "0603", {"1": "VOPA", "2": "GND"})
sh.text(220, 176, "MFB: H = -(R3/R1) / [1 + s C2 (R2+R3+R2 R3/R1) + s^2 R2 R3 C1 C2]\n"
        "Lite: G = 10, corner about 500 kHz (C halved for the 50 MHz GBW).\n"
        "Lite-Wide: G = 4, stage 1 (Q 0.52) of a 6th-order Butterworth, fc 600 kHz (sheet wide_aa).\n"
        "VOPA = AVDD_A (Lite) or 3V3_ADC (Wide); VCOM = VBIAS or VCM_W (sheet power).")

for k, net in enumerate(("LEG_P0", "LEG_P3", "LEG_P2", "LEG_P1")):
    tp(sh, f"TP{601 + k}", 296 + 14 * (k // 2), 46 + 72 * (k % 2), net)

# ================================================================== sheet 7: AK5552 (Lite)
sh = P.sheet("adc_ak5552", "adc_ak5552.kicad_sch", "ADC (Lite): AK5552, MCLK, straps")
# input network
for k, (leg, net) in enumerate((("LEG_P0", "AIN1P"), ("LEG_P3", "AIN1N"), ("LEG_P2", "AIN2P"), ("LEG_P1", "AIN2N"))):
    y = 28 + k * 24
    R(sh, f"R{701 + k}", 34, y, "10", "0402", {"1": leg, "2": net}, rot=90, variant="lite", specref="R_AI")
    C(sh, f"C{701 + k}", 58, y + 6, "100pF", "0402", {"1": net, "2": "GND"}, variant="lite", spec="C0G",
      specref="C_AIG")
C(sh, "C705", 80, 40, "15nF", "1206", {"1": "AIN1P", "2": "AIN1N"}, variant="lite", spec="C0G or PPS film",
  specref="C_AID")
C(sh, "C706", 80, 88, "15nF", "1206", {"1": "AIN2P", "2": "AIN2N"}, variant="lite", spec="C0G or PPS film",
  specref="C_AID")
u5 = ic(sh, "U5", "AK5552VN", 176, 66, "AK5552VN",
        "Package_DFN_QFN:QFN-48-1EP_7x7mm_P0.5mm_EP5.1x5.1mm_ThermalVias",
        variant="lite", mpn="AK5552VN", lcsc="C2651617",
        spec="QFN-48 7x7 mm, EP 5.1 mm to AVSS, 25 vias 0.2 mm (DS outline drawing p.68)")
for num, net in {"47": "AIN1P", "48": "AIN1N", "5": "AIN2P", "4": "AIN2N", "6": "AVDD_A", "3": "VREFH",
                 "17": "3V3_ADC", "19": "AK_VDD18",
                 "16": "AK_MCLK", "25": "AK_BICK", "26": "AK_LRCK", "28": "AK_SDTO", "27": "GND",
                 "29": "AK_TESTO", "30": "OVF", "20": "ADC_PDN",
                 "31": "I2C_SDA", "33": "I2C_SCL", "32": "AK_CAD0", "34": "AK_CAD1", "21": "AK_PW0",
                 "22": "AK_PW1", "23": "AK_PW2", "24": "AK_MSN", "35": "AK_SLOW", "36": "AK_SD",
                 "37": "AK_DIF0", "38": "AK_DIF1", "39": "GND", "40": "GND", "41": "GND", "42": "AK_I2C",
                 "43": "GND", "44": "AK_HPFE", "45": "AK_LDOE", "46": "AK_ODP"}.items():
    if net == "GND":
        x, y, (dx, _) = u5.pin(num)
        sh.wire((x, y), (x + 2 * dx, y))
        sh.gnd(x + 2 * dx, y, (dx, 0))
    else:
        sh.connect(u5, num, net)
bus(sh, u5, ["2", "7", "49", "18"], "GND", 4)
bus(sh, u5, ["1", "8", "9", "10", "11", "12", "13", "14", "15"], "GND", 4)

# straps: H to 3V3_ADC, L to GND
HI = ["AK_PW0", "AK_PW1", "AK_PW2", "AK_MSN", "AK_DIF1", "AK_I2C", "AK_HPFE", "AK_LDOE"]
LO = ["AK_CAD0", "AK_CAD1", "AK_SLOW", "AK_SD", "AK_DIF0", "AK_ODP"]
for k, net in enumerate(HI):
    R(sh, f"R{711 + k}", 24 + 14 * k, 138, "10k", "0402", {"1": "3V3_ADC", "2": net}, variant="lite",
      specref="R_STRAP")
for k, net in enumerate(LO):
    R(sh, f"R{719 + k}", 148 + 14 * k, 138, "10k", "0402", {"1": net, "2": "GND"}, variant="lite",
      specref="R_STRAP")
sh.text(18, 122, "Straps: I2C control mode (I2C = H, PSN = GND), address CAD1:0 = 00, master, PCM, 32-bit MSB justified.\n"
        "384 kHz needs CKS3-0 = HLLL (register), MCLK 24.576 MHz.  Change clock mode only with PDN low.")
R(sh, "R725", 250, 138, "100k", "0603", {"1": "ADC_PDN", "2": "GND"}, variant="lite", spec="reset at power-up")

# supplies
C(sh, "C707", 24, 176, "100nF", "0402", {"1": "AVDD_A", "2": "GND"}, variant="lite", specref="AVDD")
C(sh, "C708", 34, 176, "10uF", "0805", {"1": "AVDD_A", "2": "GND"}, variant="lite", specref="AVDD")
R(sh, "R726", 54, 176, "20", "0402", {"1": "AVDD_A", "2": "VREFH"}, variant="lite", spec="1%", specref="R_VREFH")
C(sh, "C709", 68, 176, "100nF", "0402", {"1": "VREFH", "2": "GND"}, variant="lite", spec="closest to pin 3")
polymer(sh, "C710", 78, 176, {"1": "VREFH", "2": "GND"}, "lite", "polymer tantalum 10 V (5 V on the node)",
        "C_VREFH")
C(sh, "C711", 98, 176, "100nF", "0402", {"1": "3V3_ADC", "2": "GND"}, variant="lite", specref="TVDD")
C(sh, "C712", 108, 176, "10uF", "0805", {"1": "3V3_ADC", "2": "GND"}, variant="lite", specref="TVDD")
C(sh, "C713", 128, 176, "4.7uF", "0603", {"1": "AK_VDD18", "2": "GND"}, variant="lite", specref="VDD18")
C(sh, "C714", 138, 176, "100nF", "0402", {"1": "AK_VDD18", "2": "GND"}, variant="lite", specref="VDD18")

# MCLK oscillator and serial resistors
ic(sh, "X2", "XO_4pin", 188, 180, "24.576MHz XO", "Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm",
   variant="lite", conns={"1": "3V3_ADC", "2": "GND", "4": "3V3_ADC", "3": "XO24_OUT"},
   spec="3.3 V CMOS, +-25 ppm, low jitter, 3225")
C(sh, "C715", 220, 180, "100nF", "0603", {"1": "3V3_ADC", "2": "GND"}, variant="lite")
R(sh, "R727", 246, 166, "33", "0402", {"1": "XO24_OUT", "2": "AK_MCLK"}, rot=90, variant="lite", specref="R_SER")
R(sh, "R728", 276, 156, "33", "0402", {"1": "AK_BICK", "2": "ADC_CLK"}, rot=90, variant="lite", specref="R_SER")
R(sh, "R729", 276, 170, "33", "0402", {"1": "AK_SDTO", "2": "ADC_D0"}, rot=90, variant="lite", specref="R_SER")
R(sh, "R730", 276, 184, "33", "0402", {"1": "AK_LRCK", "2": "ADC_D1"}, rot=90, variant="lite", specref="R_SER")
sh.text(232, 194, "33 ohm at the source.  ADC_CLK / D0 / D1 length matched (5 mm).")
for k, (net, name) in enumerate((("AIN1P", None), ("AIN1N", None), ("AK_MCLK", "MCLK_24M"), ("AK_BICK", "BICK"),
                                 ("OVF", None), ("AK_TESTO", "TESTO1"), ("AK_LRCK", "LRCK"), ("AK_SDTO", "SDTO1"),
                                 ("AIN2P", None), ("AIN2N", None), ("GND", None))):
    tp(sh, f"TP{701 + k}", 270 + (k % 3) * 18, 30 + (k // 3) * 20, net, name)
sh.text(236, 112, "Bench: BICK / LRCK / SDTO1 pads for the CH32V305 SPI-slave test\n(TP711 = probe ground).")

# ================================================================== sheet 8: Lite-Wide anti-alias
LEGS_W = [("LEG_P0", "P0", "W_AP", "U17", "U18", 1), ("LEG_P3", "P3", "W_AN", "U17", "U18", 2),
          ("LEG_P2", "P2", "W_BP", "U19", "U20", 1), ("LEG_P1", "P1", "W_BN", "U19", "U20", 2)]
sh = P.sheet("wide_aa", "wide_aa.kicad_sch", "Lite-Wide: anti-alias stages 2 and 3")


def sallen_key(sh, x0, y, src, out, amp, unit, rref, cref, r, c1, c2, title):
    """Unity-gain Sallen-Key low-pass: R - node A - R - node B (+); C1 A to output, C2 B to ground."""
    sh.text(x0, y - 18, title, 1.8)
    sh.label(x0, y, src, (-1, 0))
    sh.wire((x0, y), (x0 + 5, y))
    R(sh, f"R{rref}", x0 + 8, y, r, "0402", rot=90, variant="wide", spec="0.1%")
    sh.wire((x0 + 11, y), (x0 + 21, y))
    R(sh, f"R{rref + 1}", x0 + 24, y, r, "0402", rot=90, variant="wide", spec="0.1%")
    amp_x, out_x = x0 + 46, x0 + 56
    sh.wire((x0 + 27, y), (amp_x - 6, y))
    opamp(sh, amp, unit, amp_x, y - 2, variant="wide")
    # unity feedback to the inverting input
    sh.wire((amp_x - 6, y - 4), (amp_x - 8, y - 4), (amp_x - 8, y - 7), (out_x, y - 7), (out_x, y - 2))
    sh.wire((amp_x + 6, y - 2), (out_x + 4, y - 2))
    sh.label(out_x + 4, y - 2, out, (1, 0))
    # C1: node A to output
    C(sh, f"C{cref}", x0 + 30, y - 12, c1, "0603" if c1.endswith("nF") else "0402", rot=90, variant="wide",
      spec="C0G 1%")
    sh.wire((x0 + 16, y), (x0 + 16, y - 12), (x0 + 27, y - 12))
    sh.wire((x0 + 33, y - 12), (out_x, y - 12), (out_x, y - 7))
    # C2: node B to ground
    C(sh, f"C{cref + 1}", x0 + 34, y + 7, c2, "0402", variant="wide", spec="C0G 1%")
    sh.wire((x0 + 34, y), (x0 + 34, y + 4))
    sh.gnd(x0 + 34, y + 10)
    for pt in ((x0 + 16, y), (x0 + 34, y), (out_x, y - 7), (out_x, y - 2)):
        sh.junction(*pt)


for k, (leg, p_n, pin_net, a2, a3, unit) in enumerate(LEGS_W):
    y = 42 + k * 40
    base = 801 + k * 10
    sallen_key(sh, 24, y, leg, f"W2_{p_n}", a2, unit, base, base, "1.05k", "360pF", "180pF",
               f"{leg} stage 2: Q 0.707 ({a2}{'AB'[unit - 1]})")
    sallen_key(sh, 130, y, f"W2_{p_n}", f"W3_{p_n}", a3, unit, base + 3, base + 3, "909", "1.1nF", "75pF",
               f"{leg} stage 3: Q 1.93 ({a3}{'AB'[unit - 1]})")
for k, ref in enumerate(("U17", "U18", "U19", "U20")):
    x = 30 + 52 * k
    opamp(sh, ref, 3, x, 206, conns={"8": "VOPA", "4": "GND"}, variant="wide")
    C(sh, f"C{851 + 2 * k}", x + 18, 206, "100nF", "0603", {"1": "VOPA", "2": "GND"}, variant="wide")
    C(sh, f"C{852 + 2 * k}", x + 30, 206, "1uF", "0603", {"1": "VOPA", "2": "GND"}, variant="wide")
sh.text(210, 28, "Fitted on Lite-Wide only.\n"
        "Stage 1 = MFB U3/U4 (Q 0.52, G = 4); stages 2, 3 = unity Sallen-Key.\n"
        "6th-order Butterworth, fc 600 kHz, for fs = 1.92 MS/s.\n"
        "Alias rejection >= 48 dB for everything folding into +-500 kHz.\n"
        "DC level = VCOM (1.27 V) from stage 1, passed through to the ADC.\n"
        "Calculation: sim/lite/wide_antialias.py.\n"
        "Keep the I legs and Q legs symmetric (image rejection).")

# ================================================================== sheet 9: AD7380 (Lite-Wide)
sh = P.sheet("adc_ad7380", "adc_ad7380.kicad_sch", "ADC (Lite-Wide): AD7380")
for k, (leg, p_n, net, a2, a3, unit) in enumerate(LEGS_W):
    y = 34 + k * 30
    base = 801 + k * 10
    sh.label(60, y, f"W3_{p_n}", (-1, 0))
    sh.wire((60, y), (81, y))
    R(sh, f"R{base + 2}", 84, y, "33", "0402", rot=90, variant="wide", spec="1%", specref="R (DS)")
    sh.wire((87, y), (106, y))
    sh.label(106, y, net, (1, 0))
    C(sh, f"C{base + 2}", 96, y + 7, "68pF", "0402", variant="wide", spec="C0G", specref="C1 (DS)")
    sh.wire((96, y), (96, y + 4))
    sh.gnd(96, y + 10)
    sh.junction(96, y)
C(sh, "C841", 128, 46, "330pF", "0402", {"1": "W_AP", "2": "W_AN"}, variant="wide", spec="C0G", specref="C2 (DS)")
C(sh, "C842", 128, 106, "330pF", "0402", {"1": "W_BP", "2": "W_BN"}, variant="wide", spec="C0G", specref="C2 (DS)")
for k, net in enumerate(("W_AP", "W_AN", "W_BP", "W_BN")):
    tp(sh, f"TP{801 + k}", 270 + 16 * k, 100, net)
u6 = ic(sh, "U6", "AD7380", 210, 60, "AD7380", "Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.1x1.1mm_ThermalVias",
   variant="wide", mpn="AD7380BCPZ-RL7", lcsc="C578426", spec="LFCSP-16 3x3 mm CP-16-45, EP 1.10 mm to GND, 1 via 0.33 mm (DS outline p.31)",
   conns={"8": "W_AP", "7": "W_AN", "6": "W_BP", "5": "W_BN", "9": "AD_REFCAP", "11": "AD_REFIO",
          "3": "AD_REGCAP", "4": "3V3_ADC", "2": "3V3_ADC", "12": "ADC_CS", "16": "ADC_CLK", "15": "GND",
          "13": "AD_SDOA", "14": "AD_SDOB"})
bus(sh, u6, ["1", "10", "17"], "GND", 4)
C(sh, "C843", 166, 130, "100nF", "0402", {"1": "AD_REFCAP", "2": "GND"}, variant="wide")
C(sh, "C844", 182, 130, "1uF", "0603", {"1": "AD_REFIO", "2": "GND"}, variant="wide")
C(sh, "C845", 198, 130, "1uF", "0603", {"1": "AD_REGCAP", "2": "GND"}, variant="wide")
C(sh, "C846", 214, 130, "1uF", "0603", {"1": "3V3_ADC", "2": "GND"}, variant="wide", specref="VCC")
C(sh, "C847", 224, 130, "100nF", "0603", {"1": "3V3_ADC", "2": "GND"}, variant="wide", specref="VCC")
C(sh, "C848", 240, 130, "1uF", "0603", {"1": "3V3_ADC", "2": "GND"}, variant="wide", specref="VLOGIC")
R(sh, "R841", 262, 130, "100k", "0603", {"1": "3V3_ADC", "2": "ADC_CS"}, spec="CS idle high, both variants")
R(sh, "R842", 266, 56, "33", "0402", {"1": "AD_SDOA", "2": "ADC_D0"}, rot=90, variant="wide")
R(sh, "R843", 266, 72, "33", "0402", {"1": "AD_SDOB", "2": "ADC_D1"}, rot=90, variant="wide")
sh.text(20, 170, "Fitted on Lite-Wide only.  MCU is SPI master: ADC_CLK = SCLK (input), ADC_CS = CS.\n"
        "Anti-alias filter: sheets baseband (stage 1) and wide_aa.  33R + 68 pF + 330 pF is the datasheet input network.\n"
        "R841 is fitted on both variants so that ADC_CS never floats.")

# ================================================================== sheet 10: LO
sh = P.sheet("lo", "lo.kicad_sch", "LO: Si5351A, divider, mux, cal tone")
ic(sh, "U7", "Si5351A-B-GT", 66, 48, "Si5351A-B-GT", "Package_SO:MSOP-10_3x3mm_P0.5mm",
   conns={"2": "SI_XA", "3": "SI_XB", "4": "I2C_SCL", "5": "I2C_SDA", "8": "GND", "1": "3V3_LO", "7": "3V3_LO",
          "10": "SI_CLK0", "9": "SI_CLK1", "6": "SI_CLK2"},
   mpn="Si5351A-B-GT", lcsc="C529366", spec="MSOP-10 3 mm; MS5351M is pin compatible")
for k, (ref, val, pkg) in enumerate((("C901", "100nF", "0603"), ("C902", "10uF", "0805"),
                                      ("C903", "100nF", "0603"), ("C904", "10uF", "0805"))):
    C(sh, ref, 108 + 10 * k, 30, val, pkg, {"1": "3V3_LO", "2": "GND"}, specref="VDD" if k < 2 else "VDDO")
sh.place("Y1", S("Device:Crystal_GND24"), 30, 90, value="25MHz CL10pF",
         fp="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
         props=fields("both", "+-10 ppm, CL 10 pF (Si5351 internal load), 3225"),
         conns={"1": "SI_XA", "3": "SI_XB", "2": "GND", "4": "GND"})
ic(sh, "X1", "XO_4pin", 70, 90, "25MHz TCXO", "Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm",
   variant="option", conns={"1": "TCXO_EN", "2": "GND", "4": "3V3_ADC", "3": "TCXO_OUT"},
   spec="3225 TCXO, clipped sine; DNP (plain crystal first)")
C(sh, "C905", 102, 90, "100nF", "0402", {"1": "TCXO_OUT", "2": "SI_XA"}, rot=90, variant="option", specref="C_X1")
C(sh, "C906", 124, 90, "100nF", "0603", {"1": "3V3_ADC", "2": "GND"}, variant="option")
R(sh, "R907", 140, 90, "0R", "0603", {"1": "3V3_ADC", "2": "TCXO_EN"}, variant="option", specref="X1 enable")
sh.text(20, 102, "TCXO option: fit X1, C905, C906, R907 (enable) and remove Y1 (XB open).")
for k, (src, dst) in enumerate((("SI_CLK0", "LO4F"), ("SI_CLK0", "LO_I1"), ("SI_CLK1", "LO_I2"), ("SI_CLK2", "CAL_CLK"))):
    R(sh, f"R{901 + k}", 164, 28 + 14 * k, "33", "0402", {"1": src, "2": dst}, rot=90, spec="source series")
R(sh, "R905", 164, 90, "1k", "0603", {"1": "LO4F", "2": "LO4F_TP"}, rot=90)
tp(sh, "TP901", 190, 86, "LO4F_TP", "LO4F")

ic(sh, "U8", "SN74AUC2G79", 60, 140, "SN74AUC2G79", "Package_SO:SSOP-8_2.95x2.8mm_P0.65mm",
   conns={"1": "LO4F", "2": "NQ2", "5": "LO4F", "6": "Q1", "8": "VCC25", "7": "Q1", "3": "Q2", "4": "GND"},
   mpn="SN74AUC2G79DCTR", lcsc="C2677827", spec="SSOP-8 (DCT) 2.8 mm body (NOT DCU)")
ic(sh, "U9", "SN74AUC1G04", 110, 140, "SN74AUC1G04", SOT235,
   conns={"2": "Q2", "1": "GND", "5": "VCC25", "4": "NQ2", "3": "GND"},
   mpn="SN74AUC1G04DBVR", lcsc="C163713", spec="SOT-23-5 (DBV) 1.6 mm body")
u10 = ic(sh, "U10", "SN74LVC157A", 180, 144, "SN74LVC157APW", TSSOP16,
   conns={"2": "Q1", "3": "LO_I1", "5": "Q2", "6": "LO_I2", "1": "LO_DIRECT", "16": "3V3_LO",
          "4": "LO_Y1", "7": "LO_Y2", "9": "NC", "12": "NC", "8": "GND"},
   mpn="SN74LVC157APWR", lcsc="C406871", spec="TSSOP-16, 4.4 mm body; replaces the spec's 74LVC2G157 (single mux)")
for n in ("11", "10", "14", "13", "15"):
    x, y, (dx, _) = u10.pin(n)
    sh.wire((x, y), (x + 2 * dx, y))
    sh.gnd(x + 2 * dx, y, (dx, 0))
for k, (ref, rail) in enumerate((("C907", "VCC25"), ("C908", "VCC25"), ("C909", "3V3_LO"))):
    C(sh, ref, 52 + 40 * k + (40 if k == 2 else 0), 178, "100nF", "0603", {"1": rail, "2": "GND"},
      specref=("U8", "U9", "U10")[k])
# bench: take the divider and U10 out of the LO path
R(sh, "R908", 228, 124, "0R", "0402", {"1": "LO_Y1", "2": "LO_S1"}, rot=90, specref="divider path")
R(sh, "R909", 228, 138, "0R", "0402", {"1": "LO_Y2", "2": "LO_S0"}, rot=90, specref="divider path")
R(sh, "R910", 228, 152, "0R", "0402", {"1": "LO_I1", "2": "LO_S1"}, rot=90, variant="option", specref="/4 bypass")
R(sh, "R911", 228, 166, "0R", "0402", {"1": "LO_I2", "2": "LO_S0"}, rot=90, variant="option", specref="/4 bypass")
tp(sh, "TP902", 254, 130, "LO_S1")
tp(sh, "TP903", 270, 130, "LO_S0")
R(sh, "R912", 262, 160, "1k", "0402", {"1": "Q1", "2": "Q1_TP"}, rot=90, spec="probe isolation")
R(sh, "R913", 262, 174, "1k", "0402", {"1": "Q2", "2": "Q2_TP"}, rot=90, spec="probe isolation")
tp(sh, "TP904", 288, 156, "Q1_TP", "Q1")
tp(sh, "TP905", 304, 156, "Q2_TP", "Q2")
tp(sh, "TP906", 320, 156, "GND")
sh.text(224, 186, "Divider path (default): R908, R909 in, R910, R911 out.\n"
        "Bypass /4 and U10: move the two 0R to R910, R911; CLK0 / CLK1 quadrature then drives U2 directly.")
sh.text(20, 194, "LO_DIRECT low: Johnson counter (4f input, states 00-10-11-01).  High: direct quadrature CLK0 / CLK1 "
        "(6 m, fallback).\nU2 S1 = LO_S1, S0 = LO_S0.  Match length and load of Q1 and Q2.")

ic(sh, "U11", "SN74LVC1G66", 300, 60, "SN74LVC1G66DCK", "Package_TO_SOT_SMD:SOT-353_SC-70-5",
   conns={"1": "CAL_IN", "4": "CAL_EN", "5": "3V3_LO", "2": "LPF_IN", "3": "GND"},
   mpn="SN74LVC1G66DCKR", lcsc="C113518", spec="SC70-5 (DCK) 1.25 mm body", specref="SW_CAL")
R(sh, "R906", 262, 40, "330k", "0402", {"1": "CAL_CLK", "2": "CAL_IN"}, rot=90, spec="1%", specref="R_CAL")
C(sh, "C910", 318, 100, "100nF", "0603", {"1": "3V3_LO", "2": "GND"})
sh.text(256, 80, "Calibration tone about -60 dBm into LPF_IN (CLK2 = f_lo + 20 kHz).\nCAL_EN low = switch open.")

# ================================================================== root + project files
notes = [
    (20, 118, "rig-iq Lite / Lite-Wide receiver daughterboard (one PCB, two assembly variants)"),
    (20, 124, "Signal chain: J2 LITE_RF -> 6 dB pad -> 6-branch LPF bank (U1/U15) -> QSD U2 -> 4 x MFB (U3/U4)\n"
              "  -> AK5552 U5 (Lite) or anti-alias U17-U20 + AD7380 U6 (Lite-Wide).  "
              "LO: Si5351A -> /4 Johnson counter or direct -> U2 selects."),
    (20, 136, "Variants: the sheets show the Lite assembly (DNP crosses = not fitted on Lite).  The KiCad design variant\n"
              "'Lite-Wide' swaps the DNP flags and values (see the 'Variant' field of each part).\n"
              "Lite only: U5, X2, boost + LDO + AVDD_A, AK straps.   Wide only: U6, U17-U20 filter stages, VCM_W.\n"
              "Wide value changes: C502-C505 560 pF, R3 8.87k, C1 200 pF, C2 36 pF, R101 22k."),
    (20, 152, "Authority: docs/spec/lite-daughterboard-schematic-spec.md.  Values are preliminary (QSD not yet breadboard-verified).\n"
              "See SCHEMATIC-REPORT.md for deviations, TBD parts and open questions.  No PCB layout yet."),
]

# LCSC numbers / MPNs from lite_lcsc.py (reference + value); Lite-Wide value overrides are looked up the same way
unmatched = []
for part in P.all_parts():
    if part.ref.startswith("#") or not part.in_bom:
        continue
    hit = LITE_PARTS.get((part.ref, part.value))
    if hit:
        part.props["LCSC"], part.props["MPN"] = hit
    elif part.variant != "option" and part.props.get("LCSC", "TBD") in ("TBD", ""):
        unmatched.append((part.ref, part.value))
    if "Value" in part.wide:
        wide_hit = LITE_PARTS.get((part.ref, part.wide["Value"]))
        if wide_hit:
            part.wide["LCSC"], part.wide["MPN"] = wide_hit
        else:
            unmatched.append((part.ref, part.wide["Value"] + " (Wide)"))
assert not unmatched, f"no LCSC entry in lite_lcsc.py: {unmatched}"

OUT.mkdir(parents=True, exist_ok=True)
root_uuid = P.write(OUT, "rig-iq Lite receiver daughterboard", notes)

pro_path = OUT / f"{NAME}.kicad_pro"
pro = json.loads(pro_path.read_text()) if pro_path.exists() else {}
pro.setdefault("meta", {"filename": f"{NAME}.kicad_pro", "version": 3})
pro.setdefault("schematic", {})["variants"] = [
    {"name": WIDE, "description": "AD7380 wideband assembly (base design is Lite / AK5552)"}]
pro["sheets"] = [[root_uuid, "Root"]] + [[L.uid(NAME, "sheetsym", s.name), s.name] for s in P.sheets]
pro_path.write_text(json.dumps(pro, indent=2) + "\n")

refs = {}
for part in P.all_parts():
    if not part.ref.startswith("#"):
        refs.setdefault(part.ref, []).append(part.unit)
for ref, units in refs.items():
    assert len(units) == len(set(units)), f"duplicate reference {ref}"
print(f"{len(refs)} parts on {len(P.sheets)} sheets -> {OUT}")
