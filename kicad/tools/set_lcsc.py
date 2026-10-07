"""Add LCSC part numbers to schematic symbols and the matching PCB footprints.

Run with KiCad's bundled Python (pcbnew needed for the board part):
  .../python3 kicad/tools/set_lcsc.py
Numbers verified on lcsc.com / jlcpcb.com on 2026-10-07.
"""
import os
import re

import pcbnew

PRJ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "rig-iq"))
SCH = os.path.join(PRJ, "rig-iq.kicad_sch")
PCB = os.path.join(PRJ, "rig-iq.kicad_pcb")

LCSC = {
    # capacitors 0603
    "C10": "C1588", "C40": "C1588",                      # 1 nF 50 V X7R
    "C33": "C15849", "C34": "C15849",                    # 1 uF 50 V X5R
    "C5": "C14663", "C6": "C14663", "C11": "C14663", "C12": "C14663",
    "C41": "C14663",                                     # 100 nF
    # resistors 0603 1 %
    "R7": "C25803", "R8": "C25803", "R9": "C25803", "R20": "C25803",
    "R41": "C25803", "R42": "C25803",
    "R43": "C25803", "R44": "C25803",                    # 100k
    "R10": "C304761", "R11": "C304761",                  # 49.9R
    "R21": "C31850",                                     # 22k
    "R24": "C22807",                                     # 150k
    "R25": "C22978",                                     # 3.3k
    "R30": "C23186", "R31": "C23186",                    # 5.1k
    "R40": "C4190", "R49": "C4190",                      # 2.2k
    "R48": "C22548",                                     # 1k Yageo RC0603FR-071KL
    # FWD port termination: 4x 200R 1 W 2512 in parallel = 50R, 4 W
    # (UNI-ROYAL 25121WJ0201T4E, 5 %; level is calibrated in firmware anyway)
    "R1": "C25474", "R2": "C25474", "R3": "C25474", "R4": "C25474",
    "LED1": "C2286", "LED2": "C2286",                    # red 0603
    "D11": "C2135",                                      # BAT54C SOT-23
    "SW1": "C221895",                                    # C&K PTS810 4.2x3.2
    # SMA edge-launch, BAT WIRELESS BWSMA-KE-P001 (1.6 mm board)
    "J1": "C496550", "J2": "C496550", "J3": "C496550", "J4": "C496550",
}


def set_schematic():
    s = open(SCH).read()
    tmpl = re.search(r'\n(\t\t)\(property "LCSC" "C2500"\n[\s\S]*?\n\t\t\)', s)
    if not tmpl:
        raise SystemExit("no LCSC property template found")
    count = 0
    for ref, num in LCSC.items():
        m = re.search(r'\n\t\t\(property "Reference" "%s"\n[\s\S]*?\n\t\t\)' % re.escape(ref), s)
        if not m:
            raise SystemExit(f"symbol {ref} not found")
        start = s.rfind("\n\t(symbol\n", 0, m.start())
        end = s.find("\n\t(symbol\n", m.end())
        block = s[start:end if end > 0 else len(s)]
        if '(property "LCSC"' in block:
            block2 = re.sub(r'\(property "LCSC" "[^"]*"', f'(property "LCSC" "{num}"', block)
        else:
            prop = tmpl.group(0).replace('"C2500"', f'"{num}"')
            block2 = block.replace(m.group(0), m.group(0) + prop, 1)
        s = s.replace(block, block2, 1)
        count += 1
    open(SCH, "w").write(s)
    print("schematic: LCSC set on", count, "symbols")


def set_board():
    b = pcbnew.LoadBoard(PCB)
    count = 0
    for fp in b.GetFootprints():
        num = LCSC.get(fp.GetReference())
        if num:
            fp.SetField("LCSC", num)
            for f in fp.GetFields():
                if f.GetName() == "LCSC":
                    f.SetVisible(False)
                    f.SetLayer(pcbnew.F_Fab)
            count += 1
    pcbnew.SaveBoard(PCB, b)
    print("board: LCSC set on", count, "footprints")


if __name__ == "__main__":
    set_schematic()
    set_board()
