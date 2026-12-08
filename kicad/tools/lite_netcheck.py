#!/usr/bin/env python3
"""Check the exported netlist of rig-iq-lite against the spec pin tables.

The expectations here are typed from docs/spec/lite-daughterboard-schematic-spec.md
and the datasheets, independently of the generator.  Also checks per variant that
no net has two fitted push-pull drivers and that LPF branches are wired in order.

    kicad-cli sch export netlist -o kicad/rig-iq-lite/output/rig-iq-lite.net ...
    python3 kicad/tools/lite_netcheck.py
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

from lite_sch_lib import parse

NET = Path(__file__).resolve().parents[1] / "rig-iq-lite" / "output" / "rig-iq-lite.net"


def kids(node, tag):
    return [x for x in node if isinstance(x, list) and x[0] == tag]


def val(node, tag):
    return kids(node, tag)[0][1].strip('"')


tree = parse(NET.read_text())
pin_net, members = {}, defaultdict(list)
for net in kids(kids(tree, "nets")[0], "net"):
    name = val(net, "name").lstrip("/")
    for node in kids(net, "node"):
        key = (val(node, "ref"), val(node, "pin"))
        pin_net[key] = name
        members[name].append(key)

errors = []


def expect(ref, table):
    for pin, want in table.items():
        got = pin_net.get((ref, str(pin)), "<missing>")
        if want == "NC":
            if not (got.startswith("unconnected-") or got == "<missing>"):
                errors.append(f"{ref}.{pin}: expected NC, got {got}")
        elif got != want:
            errors.append(f"{ref}.{pin}: expected {want}, got {got}")


def words(s):
    return {i + 1: n for i, n in enumerate(s.split())}


# spec section 2 / main spec section 12
expect("J1", words("+5V_L +5V_L GND GND 3V3A 3V3A 3V3D GND ADC_CLK GND ADC_D0 GND ADC_D1 ADC_CS "
                   "I2C_SCL I2C_SDA LPF_S0 LPF_S1 NC LO_DIRECT CAL_EN ADC_PDN LITE_ID GND"))
expect("J2", words("LITE_RF GND"))
# 4.6 (OE pins now driven by U16)
expect("U1", words("LPF_OEA_N LPF_S1 LPF6_IN LPF3_IN LPF2_IN LPF1_IN LPF_IN GND LPF_OUT LPF1_OUT "
                   "LPF2_OUT LPF3_OUT LPF6_OUT LPF_S0 LPF_OEA_N 3V3_QSD"))
expect("U15", words("LPF_OEB_N LPF_S1 NC NC LPF4_IN LPF0_IN LPF_IN GND LPF_OUT LPF0_OUT LPF4_OUT NC NC "
                    "LPF_S0 LPF_OEB_N 3V3_QSD"))
# 5.1
expect("U2", words("GND LO_S1 P3 P2 P1 P0 QSD_IN GND U2_UNUSED U2_UNUSED U2_UNUSED U2_UNUSED U2_UNUSED "
                   "LO_S0 3V3_QSD 3V3_QSD"))
# 5.2
expect("U3", {3: "VCOM", 5: "VCOM", 4: "GND", 8: "VOPA", 1: "LEG_P0", 7: "LEG_P3"})
expect("U4", {3: "VCOM", 5: "VCOM", 4: "GND", 8: "VOPA", 1: "LEG_P2", 7: "LEG_P1"})
# 6.2
ak = {1: "GND", 2: "GND", 3: "VREFH", 4: "AIN2N", 5: "AIN2P", 6: "AVDD_A", 7: "GND", 16: "AK_MCLK",
      17: "3V3_ADC", 18: "GND", 19: "AK_VDD18", 20: "ADC_PDN", 21: "AK_PW0", 22: "AK_PW1", 23: "AK_PW2",
      24: "AK_MSN", 25: "AK_BICK", 26: "AK_LRCK", 27: "GND", 28: "AK_SDTO", 29: "AK_TESTO", 30: "OVF",
      31: "I2C_SDA", 32: "AK_CAD0", 33: "I2C_SCL", 34: "AK_CAD1", 35: "AK_SLOW", 36: "AK_SD",
      37: "AK_DIF0", 38: "AK_DIF1", 39: "GND", 40: "GND", 41: "GND", 42: "AK_I2C", 43: "GND",
      44: "AK_HPFE", 45: "AK_LDOE", 46: "AK_ODP", 47: "AIN1P", 48: "AIN1N", 49: "GND"}
ak.update({n: "GND" for n in range(8, 16)})
expect("U5", ak)
# 9.1
expect("U6", {1: "GND", 2: "3V3_ADC", 3: "AD_REGCAP", 4: "3V3_ADC", 5: "W_BN", 6: "W_BP", 7: "W_AN",
              8: "W_AP", 9: "AD_REFCAP", 10: "GND", 11: "AD_REFIO", 12: "ADC_CS", 13: "AD_SDOA",
              14: "AD_SDOB", 15: "GND", 16: "ADC_CLK", 17: "GND"})
# 7
expect("U7", words("3V3_LO SI_XA SI_XB I2C_SCL I2C_SDA SI_CLK2 3V3_LO GND SI_CLK1 SI_CLK0"))
expect("U8", words("LO4F NQ2 Q2 GND LO4F Q1 Q1 VCC25"))
expect("U9", words("GND Q2 GND NQ2 VCC25"))
expect("U10", words("LO_DIRECT Q1 LO_I1 LO_Y1 Q2 LO_I2 LO_Y2 GND NC GND GND NC GND GND GND 3V3_LO"))
expect("X1", {1: "TCXO_EN", 2: "GND", 3: "TCXO_OUT", 4: "3V3_ADC"})
# Lite-Wide filter stages: unit A = first leg, unit B = second leg, unity gain (- tied to output)
for ref, o1, o2 in (("U17", "W2_P0", "W2_P3"), ("U18", "W3_P0", "W3_P3"),
                    ("U19", "W2_P2", "W2_P1"), ("U20", "W3_P2", "W3_P1")):
    expect(ref, {1: o1, 2: o1, 7: o2, 6: o2, 4: "GND", 8: "VOPA"})
expect("U11", words("CAL_IN LPF_IN GND CAL_EN 3V3_LO"))
expect("U12", words("BOOST_FB BOOST_EN +5V_L GND BOOST_SW V_BOOST"))
expect("U13", words("V_BOOST GND V_BOOST NC V5_PRE"))
expect("U14", words("3V3_LO GND 3V3_LO NC VCC25"))
expect("U16", words("LPF_OEA_N LPF_OEB_N NC GND NC I2C_SCL I2C_SDA 3V3_LO"))

# LPF ladders: IN - L - L - L - OUT with a shunt C at each of the four nodes
for b, name in enumerate(("LPF0", "LPF1", "LPF2", "LPF4", "LPF3", "LPF6")):
    base = 400 + b * 10
    node = f"{name}_IN"
    for k in range(4):
        c = f"C{base + k + 1}"
        if {pin_net[(c, "1")], pin_net[(c, "2")]} != {node, "GND"}:
            errors.append(f"{c}: not a shunt at {node}")
        if k < 3:
            ends = [pin_net[(f"L{base + k + 1}", "1")], pin_net[(f"L{base + k + 1}", "2")]]
            if node not in ends:
                errors.append(f"L{base + k + 1}: not connected to {node}")
                break
            node = ends[1 - ends.index(node)]
    if node != f"{name}_OUT":
        errors.append(f"{name}: ladder ends on {node}")


def two(ref, a, b):
    got = {pin_net.get((ref, "1")), pin_net.get((ref, "2"))}
    if got != {a, b}:
        errors.append(f"{ref}: expected {a} <-> {b}, got {got}")


# MFB topology, per leg
for k, (src, inn, out) in enumerate((("P0", ("U3", "2"), "LEG_P0"), ("P3", ("U3", "6"), "LEG_P3"),
                                     ("P2", ("U4", "2"), "LEG_P2"), ("P1", ("U4", "6"), "LEG_P1"))):
    base = 601 + k * 10
    a = pin_net[(f"C{base}", "2")] if pin_net[(f"C{base}", "1")] == src else pin_net[(f"C{base}", "1")]
    ends = {pin_net[(f"R{base}", "1")], pin_net[(f"R{base}", "2")]}
    x = (ends - {a}).pop()
    n = pin_net[inn]
    two(f"C{base}", src, a)
    two(f"R{base}", a, x)
    two(f"R{base + 1}", x, n)
    two(f"R{base + 2}", x, out)
    two(f"C{base + 1}", x, "VCOM")
    two(f"C{base + 2}", n, out)
    if len({src, a, x, n, out}) != 5:
        errors.append(f"leg {src}: nodes merged {a} {x} {n} {out}")

two("C425", pin_net[("L422", "1")], pin_net[("L422", "2")])  # LPF2 trap across L4
two("R907", "3V3_ADC", "TCXO_EN")
for ref, a, b in (("R908", "LO_Y1", "LO_S1"), ("R909", "LO_Y2", "LO_S0"),
                  ("R910", "LO_I1", "LO_S1"), ("R911", "LO_I2", "LO_S0")):
    two(ref, a, b)

# RF input chain
two("R301", "LITE_RF", "GND")
pad = (({pin_net[("R302", "1")], pin_net[("R302", "2")]}) - {"LITE_RF"}).pop()
two("R302", "LITE_RF", pad)
two("R303", "LITE_RF", pad)
two("R304", pad, "GND")
two("C301", pad, "LPF_IN")
two("R305", "LPF_IN", "VREF_Q")
expect("D301", {1: "GND", 2: "GND", 3: pad})
m1 = (({pin_net[("C305", "1")], pin_net[("C305", "2")]}) - {"LPF_OUT"}).pop()
m2 = (({pin_net[("C306", "1")], pin_net[("C306", "2")]}) - {"QSD_IN"}).pop()
two("R308", m1, "GND")
two("R309", m1, m2)
two("R310", m1, m2)
two("R311", m2, "GND")
if len({"LPF_OUT", m1, m2, "QSD_IN"}) != 4:
    errors.append("3 dB pad nodes merged")

# Wide chains: two Sallen-Key stages, then 33R / 68 pF into the ADC
def other(ref, net):
    return ({pin_net[(ref, "1")], pin_net[(ref, "2")]} - {net}).pop()


for k, (p, pinnet, amps) in enumerate((("P0", "W_AP", (("U17", "3"), ("U18", "3"))),
                                       ("P3", "W_AN", (("U17", "5"), ("U18", "5"))),
                                       ("P2", "W_BP", (("U19", "3"), ("U20", "3"))),
                                       ("P1", "W_BN", (("U19", "5"), ("U20", "5"))))):
    base = 801 + k * 10
    for (src, out, amp, r, c) in ((f"LEG_{p}", f"W2_{p}", amps[0], base, base),
                                  (f"W2_{p}", f"W3_{p}", amps[1], base + 3, base + 3)):
        a = other(f"R{r}", src)
        b = pin_net[amp]  # non-inverting input
        two(f"R{r}", src, a)
        two(f"R{r + 1}", a, b)
        two(f"C{c}", a, out)
        two(f"C{c + 1}", b, "GND")
        if len({src, a, b, out}) != 4:
            errors.append(f"{src}: Sallen-Key nodes merged {a} {b} {out}")
    two(f"R{base + 2}", f"W3_{p}", pinnet)
    two(f"C{base + 2}", pinnet, "GND")

# per variant: exactly one source on shared nets, and every footprint exists in the KiCad libraries
FPDIR = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
footprints = {}
for comp in kids(kids(tree, "components")[0], "comp"):
    fp = kids(comp, "footprint")
    footprints[val(comp, "ref")] = fp[0][1].strip('"') if fp else ""
for ref, fp in footprints.items():
    lib, _, name = fp.partition(":")
    if not name or not (FPDIR / f"{lib}.pretty" / f"{name}.kicad_mod").exists():
        errors.append(f"{ref}: footprint not found: {fp!r}")
for variant in ("lite", "lite-wide"):
    path = NET.parent / f"bom-{variant}.csv"
    if not path.exists():
        errors.append(f"missing {path.name}: export the BOMs first")
        continue
    fitted = set()
    for row in csv.DictReader(path.open()):
        for item in row["Refs"].split(","):
            m = re.fullmatch(r"([A-Z]+)(\d+)(?:-[A-Z]+(\d+))?", item)
            for k in range(int(m[2]), int(m[3] or m[2]) + 1):
                fitted.add(f"{m[1]}{k}")
    for net, sources in (("ADC_CLK", {"R728"}), ("ADC_D0", {"R729", "R842"}), ("ADC_D1", {"R730", "R843"}),
                         ("VOPA", {"R211", "R212"}), ("VCOM", {"R213", "R214"}),
                         ("V5_PRE", {"U13", "R204"})):
        on = sorted(sources & fitted)
        want = 0 if variant == "lite-wide" and net in ("ADC_CLK", "V5_PRE") else 1
        if len(on) != want:
            errors.append(f"{variant}: {net} has sources {on}, expected {want}")
    wide = variant == "lite-wide"
    has = {"U5": not wide, "U6": wide, "U17": wide, "U18": wide, "U19": wide, "U20": wide, "R801": wide,
           "D301": True, "R841": True, "R908": True, "R909": True, "R910": False, "R911": False}
    for ref, want in has.items():
        if (ref in fitted) != want:
            errors.append(f"{variant}: {ref} fitted={ref in fitted}")
    print(f"{variant}: {len(fitted)} parts fitted")

print(f"{len(members)} nets, {len(pin_net)} pins")
single = sorted(n for n, m in members.items() if len(m) == 1 and not n.startswith("unconnected-"))
print("single-pin nets:", single)
for e in errors:
    print("ERROR", e)
print(f"{len(errors)} error(s)")
sys.exit(1 if errors else 0)
