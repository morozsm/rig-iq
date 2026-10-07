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


def drc_items(kinds):
    rpt = os.path.join(tempfile.mkdtemp(), "drc.json")
    subprocess.run(["kicad-cli", "pcb", "drc", "--severity-all", "--format", "json",
                    "-o", rpt, PCB], check=True, capture_output=True)
    out = set()
    for v in json.load(open(rpt)).get("violations", []):
        if v.get("type") in kinds:
            for it in v.get("items", []):
                out.add(it["uuid"])
    return out


def widen_necks(min_mm=0.15):
    """Freerouting sometimes necks a track below the board minimum width at a
    fine-pitch pin. Widen such segments to the minimum, then undo any widening
    that DRC reports as a clearance problem."""
    board = pcbnew.LoadBoard(PCB)
    w = pcbnew.FromMM(min_mm)
    thin = {}
    for t in board.GetTracks():
        if t.GetClass() != "PCB_VIA" and not t.IsLocked() and t.GetWidth() < w:
            thin[t.m_Uuid.AsString()] = t.GetWidth()
            t.SetWidth(w)
    if not thin:
        return 0
    pcbnew.SaveBoard(PCB, board)
    bad = drc_items(("clearance", "shorting_items")) & set(thin)
    if bad:
        board = pcbnew.LoadBoard(PCB)
        for t in board.GetTracks():
            u = t.m_Uuid.AsString()
            if u in bad:
                t.SetWidth(thin[u])
        pcbnew.SaveBoard(PCB, board)
    return len(thin) - len(bad)


def main():
    print("widened router necks to the minimum width:", widen_necks())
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
