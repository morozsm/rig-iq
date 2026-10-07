"""Export JLCPCB fabrication + assembly files for rig-iq v1.

Run with any Python 3 (uses kicad-cli):
  python3 kicad/tools/fab_export.py

Output: kicad/rig-iq/fab/
  rig-iq-gerbers.zip      Gerbers + Excellon drill
  rig-iq-bom-jlc.csv      Comment, Designator, Footprint, LCSC Part #
  rig-iq-cpl-jlc.csv      Designator, Mid X, Mid Y, Layer, Rotation
Parts assembled by hand (not in the JLC BOM/CPL): see HAND below.
"""
import csv
import os
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
import zipfile

PRJ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "rig-iq"))
PCB = os.path.join(PRJ, "rig-iq.kicad_pcb")
SCH = os.path.join(PRJ, "rig-iq.kicad_sch")
FAB = os.path.join(PRJ, "fab")

# hand-assembled or not a component
HAND = {"T1", "T2",                    # hand-wound toroids
        "J1", "J2", "J3", "J4",        # edge-launch SMA, soldered by hand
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


def main():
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
        key = (c.findtext("value"), fp, fields.get("LCSC", ""))
        groups.setdefault(key, []).append(ref)
    os.remove(xml)
    with open(os.path.join(FAB, "rig-iq-bom-jlc.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(sorted(refs)), fp, lcsc])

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
