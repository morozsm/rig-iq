"""Remove Freerouting leftovers that KiCad's DRC reports as dangling.

Freerouting sometimes leaves a via connected on one layer only, or a track
stub with a free end. They are harmless electrically but show up as DRC
warnings. This script runs KiCad's DRC (JSON), deletes the unlocked items
it reports as via_dangling / track_dangling, refills the zones and repeats
until none are left. KiCad decides what is dangling, not this script.

Run with KiCad's bundled Python after pcb_finish.py.
"""
import json
import os
import subprocess
import tempfile

import pcbnew

PRJ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "rig-iq"))
PCB = os.path.join(PRJ, "rig-iq.kicad_pcb")
KINDS = ("via_dangling", "track_dangling")


def dangling_uuids():
    rpt = os.path.join(tempfile.mkdtemp(), "drc.json")
    subprocess.run(["kicad-cli", "pcb", "drc", "--severity-all", "--format", "json",
                    "-o", rpt, PCB], check=True, capture_output=True)
    data = json.load(open(rpt))
    out = set()
    for v in data.get("violations", []):
        if v.get("type") in KINDS:
            for it in v.get("items", []):
                out.add(it["uuid"])
    return out


def main():
    total = 0
    for _ in range(5):
        uuids = dangling_uuids()
        if not uuids:
            break
        board = pcbnew.LoadBoard(PCB)
        dead = [t for t in board.GetTracks()
                if t.m_Uuid.AsString() in uuids and not t.IsLocked()]
        if not dead:
            break
        for t in dead:
            board.Remove(t)
        total += len(dead)
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        pcbnew.SaveBoard(PCB, board)
    print("removed dangling router leftovers:", total)


if __name__ == "__main__":
    main()
