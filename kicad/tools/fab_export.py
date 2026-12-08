"""Export JLCPCB fabrication + assembly files for rig-iq v1.

Run with any Python 3 (uses kicad-cli):
  python3 kicad/tools/fab_export.py

Output: kicad/rig-iq/fab/
  rig-iq-gerbers.zip      Gerbers + Excellon drill
  rig-iq-bom-jlc.csv      Comment, Designator, Footprint, LCSC Part #
  rig-iq-cpl-jlc.csv      Designator, Mid X, Mid Y, Layer, Rotation
Parts assembled by hand (not in the JLC BOM/CPL): see HAND below.
Surface finish: ENIG (preferred) or leaded HASL. Never OSP, never lead-free HASL.
The board stackup carries it into the Gerber job file (see stackup.py); export
stops if the board says anything else. Still pick the same finish in the JLCPCB order form.
"""
import csv
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

from stackup import check_finish

PRJ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "rig-iq"))
PCB = os.path.join(PRJ, "rig-iq.kicad_pcb")
SCH = os.path.join(PRJ, "rig-iq.kicad_sch")
FAB = os.path.join(PRJ, "fab")

# hand-assembled or not a component
HAND = {"T1", "T2",                    # hand-wound toroids
        "J7",                          # SWD header (optional)
        "JP1", "JP2"}                  # solder jumpers (PCB only)

# KiCad -> JLC rotation corrections (degrees, added to KiCad rotation), from
# the community-maintained JLCKicadTools cpl_rotations_db.csv. The custom
# LGA-32 (U1) comes from EasyEDA/LCSC and is already in JLC orientation.
# Always confirm pin 1 of every IC in the JLC placement preview before ordering.
ROT_FIX = [
    (r"^SOT-23", -90),        # SOT-23, SOT-23-5, SOT-23-6
    (r"^SOT-353", 180),
    (r"^TSSOP-", 270),
    # HRO TYPE-C-31-M-12 (C165948): no correction. The community table says
    # 180, but in the JLC placement preview (2026-10-07) that put the
    # receptacle mouth inward, with its leads at the board edge.
]


def rot_fix(footprint):
    for pat, deg in ROT_FIX:
        if re.match(pat, footprint):
            return deg
    return 0


def run(*args):
    subprocess.run(args, check=True, capture_output=True)


def gerbers_rev07():
    """rev 0.7 (4 layers): Gerbers + drill only, into kicad/rig-iq-rev07/fab/. The BOM and CPL there come from
    pcb07_gen.py per variant. The board must have been zone-filled and DRC-checked first (pcb07_kicad.sh)."""
    prj = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "rig-iq-rev07"))
    pcb = os.path.join(prj, "rig-iq-rev07.kicad_pcb")
    check_finish(pcb)
    if "(filled_polygon" not in open(pcb).read():
        raise SystemExit("zones are not filled: Gerbers would have no ground planes (run pcb07_kicad.sh)")
    gdir = os.path.join(prj, "fab", "gerbers")
    shutil.rmtree(gdir, ignore_errors=True)
    os.makedirs(gdir)
    run("kicad-cli", "pcb", "export", "gerbers", "--output", gdir + "/",
        "--layers", "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,"
                    "F.Mask,B.Mask,Edge.Cuts",
        "--subtract-soldermask", pcb)
    run("kicad-cli", "pcb", "export", "drill", "--output", gdir + "/",
        "--format", "excellon", "--excellon-separate-th", "--generate-map",
        "--map-format", "gerberx2", pcb)
    with zipfile.ZipFile(os.path.join(prj, "fab", "rig-iq-rev07-gerbers.zip"), "w",
                         zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(gdir)):
            z.write(os.path.join(gdir, f), f)
    print("gerbers in", gdir)


def gerbers_lite():
    """Lite daughterboard: one board, one set of copper / mask / silk / drill, and one paste layer pair per assembly
    variant (paste only on the pads of parts that variant fits). BOM and CPL come from pcblite_gen.py. Gerbers and drill use
    the same origin as the CPL: the lower left board corner."""
    import tempfile
    import gen_rev07_sch as G
    import pcblite_model as LM

    pcb = str(LM.PRJ / "rig-iq-lite.kicad_pcb")
    check_finish(pcb)
    text = open(pcb).read()
    if "(filled_polygon" not in text:
        raise SystemExit("zones are not filled: run pcblite_kicad.sh first")
    cli = shutil.which("kicad-cli") or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
    fab = str(LM.PRJ / "fab")
    parts, _, _ = LM.read_netlist()
    with tempfile.TemporaryDirectory() as tmp:
        common = os.path.join(tmp, "common")
        os.makedirs(common)
        run(cli, "pcb", "export", "gerbers", "--output", common + "/",
            "--layers", "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
            "--subtract-soldermask", "--use-drill-file-origin", pcb)
        run(cli, "pcb", "export", "drill", "--output", common + "/", "--format", "excellon",
            "--excellon-separate-th", "--drill-origin", "plot", "--generate-map", "--map-format", "gerberx2", pcb)
        for variant in LM.VARIANTS:
            tree = G.parse(text)
            for fp in G.kids(tree, "footprint"):
                ref = next(str(p[2]) for p in G.kids(fp, "property") if str(p[1]) == "Reference")
                if ref == "SH1" or ref in parts and LM.fitted(parts[ref], variant):
                    continue
                for pad in list(G.kids(fp, "pad")):
                    layers = G.kid(pad, "layers")
                    layers[1:] = [v for v in layers[1:] if "Paste" not in str(v)]
                    if len(layers) == 1:
                        fp.remove(pad)
            # the copy keeps the name, so that the Gerber files keep it too
            vdir = os.path.join(tmp, variant)
            os.makedirs(vdir)
            copy = os.path.join(vdir, "rig-iq-lite.kicad_pcb")
            open(copy, "w").write(G.dump(tree) + "\n")
            out = os.path.join(vdir, "paste")
            os.makedirs(out)
            run(cli, "pcb", "export", "gerbers", "--output", out + "/", "--layers", "F.Paste,B.Paste", "--use-drill-file-origin", copy)
            gdir = os.path.join(fab, "gerbers-" + variant)
            shutil.rmtree(gdir, ignore_errors=True)
            shutil.copytree(common, gdir)
            for f in os.listdir(out):
                if not f.endswith(".gbrjob"):
                    shutil.copy(os.path.join(out, f), gdir)
            with zipfile.ZipFile(os.path.join(fab, f"rig-iq-lite-{variant}-gerbers.zip"), "w",
                                 zipfile.ZIP_DEFLATED) as z:
                for f in sorted(os.listdir(gdir)):
                    z.write(os.path.join(gdir, f), f)
            print("gerbers in", gdir)


def main():
    if "lite" in sys.argv[1:]:
        return gerbers_lite()
    if "rev07" in sys.argv[1:]:
        return gerbers_rev07()
    check_finish(PCB)  # before the old fab/ is removed
    if os.path.isdir(FAB):
        shutil.rmtree(FAB)
    gdir = os.path.join(FAB, "gerbers")
    os.makedirs(gdir)

    run("kicad-cli", "pcb", "export", "gerbers", "--output", gdir + "/",
        "--layers", "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,"
                    "F.Mask,B.Mask,Edge.Cuts",
        "--subtract-soldermask", PCB)
    run("kicad-cli", "pcb", "export", "drill", "--output", gdir + "/",
        "--format", "excellon", "--excellon-separate-th", "--generate-map",
        "--map-format", "gerberx2", PCB)
    with zipfile.ZipFile(os.path.join(FAB, "rig-iq-gerbers.zip"), "w",
                         zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(gdir)):
            z.write(os.path.join(gdir, f), f)

    # BOM from the schematic netlist (values + LCSC field)
    xml = os.path.join(FAB, "netlist.xml")
    run("kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", xml, SCH)
    groups = {}
    for c in ET.parse(xml).getroot().find("components").findall("comp"):
        ref = c.get("ref")
        if ref in HAND:
            continue
        fields = {f.get("name"): (f.text or "") for f in c.find("fields").findall("field")}
        fp = c.findtext("footprint").split(":")[1]
        lcsc = fields.get("LCSC", "")
        # One BOM line per LCSC part: JLC deselects parts that appear on
        # several lines (e.g. LED1 "TX" / LED2 "PWR", J1-J4 with port names).
        key = (fp, lcsc) if lcsc else (fp, c.findtext("value"))
        g = groups.setdefault(key, {"refs": [], "values": set()})
        g["refs"].append(ref)
        g["values"].add(c.findtext("value"))
    os.remove(xml)
    with open(os.path.join(FAB, "rig-iq-bom-jlc.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (fp, lcsc), g in sorted(groups.items(), key=lambda kv: sorted(kv[1]["refs"])[0]):
            w.writerow(["/".join(sorted(g["values"])), ",".join(sorted(g["refs"])), fp,
                        lcsc if lcsc.startswith("C") else ""])

    # placement
    pos = os.path.join(FAB, "pos.csv")
    run("kicad-cli", "pcb", "export", "pos", "--format", "csv", "--units", "mm",
        "--side", "front", "--use-drill-file-origin", "-o", pos, PCB)
    with open(pos) as fi, open(os.path.join(FAB, "rig-iq-cpl-jlc.csv"), "w", newline="") as fo:
        r = csv.DictReader(fi)
        w = csv.writer(fo)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for row in r:
            if row["Ref"] in HAND:
                continue
            rot = (float(row["Rot"]) + rot_fix(row["Package"])) % 360
            w.writerow([row["Ref"], row["PosX"] + "mm", row["PosY"] + "mm",
                        "Top", f"{rot:g}"])
    os.remove(pos)
    print("fab files in", FAB)


if __name__ == "__main__":
    main()
