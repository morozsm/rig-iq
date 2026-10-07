"""Import the Freerouting session, add the top GND pour and stitching vias.

Run with KiCad's bundled Python after pcb_build.py and Freerouting:
  java -jar freerouting.jar -de output/rig-iq.dsn -do output/rig-iq.ses
  .../python3 kicad/tools/pcb_finish.py
"""
import math
import os

import pcbnew

PRJ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "rig-iq"))
PCB = os.path.join(PRJ, "rig-iq.kicad_pcb")
SES = os.path.join(PRJ, "output", "rig-iq.ses")

OX, OY, W, H = 100.0, 100.0, 80.0, 56.0
STITCH_PITCH = 3.0     # mm
VIA_D, VIA_DRILL = 0.6, 0.3
KEEP = 0.45            # extra copper keep-out around a stitching via (mm)
HV_KEEP = 1.3          # keep-out from the high-voltage through line (mm)


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def main():
    board = pcbnew.LoadBoard(PCB)
    if not pcbnew.ImportSpecctraSES(board, SES):
        raise SystemExit("SES import failed")
    gnd = board.FindNet("GND")
    to_mm = pcbnew.ToMM

    # top GND pour
    z = pcbnew.ZONE(board)
    z.SetLayer(pcbnew.F_Cu)
    z.SetNet(gnd)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)):
        p = pcbnew.VECTOR2I_MM(OX + x, OY + y)
        ol.Append(p.x, p.y)
    z.SetLocalClearance(pcbnew.FromMM(0.3))
    z.SetMinThickness(pcbnew.FromMM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(pcbnew.FromMM(0.3))
    z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.5))
    z.SetAssignedPriority(1)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)

    # obstacles for stitching vias: all non-GND copper and every courtyard
    pads, segs, courtyards = [], [], []
    for fp in board.GetFootprints():
        bb = fp.GetBoundingBox(False)
        courtyards.append((to_mm(bb.GetLeft()), to_mm(bb.GetTop()),
                           to_mm(bb.GetRight()), to_mm(bb.GetBottom())))
        for p in fp.Pads():
            if p.GetNetname() == "GND":
                continue
            b = p.GetBoundingBox()
            pads.append((to_mm(b.GetLeft()), to_mm(b.GetTop()),
                         to_mm(b.GetRight()), to_mm(b.GetBottom())))
    for t in board.GetTracks():
        if t.GetNetname() == "GND":
            continue
        w = to_mm(t.GetWidth()) if t.GetClass() != "PCB_VIA" else to_mm(t.GetWidth(pcbnew.F_Cu))
        keep = HV_KEEP if t.GetNetname() in ("/ANT", "/RADIO") else KEEP
        s, e = t.GetStart(), t.GetEnd()
        segs.append((to_mm(s.x), to_mm(s.y), to_mm(e.x), to_mm(e.y), w / 2 + keep))

    added = 0
    r = VIA_D / 2
    y = OY + 1.5
    while y < OY + H - 1.0:
        x = OX + 1.5
        while x < OX + W - 1.0:
            ok = True
            for (l, t, rr, b) in courtyards:
                if l - r < x < rr + r and t - r < y < b + r:
                    ok = False
                    break
            if ok:
                for (l, t, rr, b) in pads:
                    if l - r - KEEP < x < rr + r + KEEP and t - r - KEEP < y < b + r + KEEP:
                        ok = False
                        break
            if ok:
                for (ax, ay, bx, by, k) in segs:
                    if seg_dist(x, y, ax, ay, bx, by) < k + r:
                        ok = False
                        break
            if ok:
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(pcbnew.VECTOR2I_MM(x, y))
                v.SetDrill(pcbnew.FromMM(VIA_DRILL))
                v.SetWidth(pcbnew.FromMM(VIA_D))
                v.SetNet(gnd)
                board.Add(v)
                added += 1
            x += STITCH_PITCH
        y += STITCH_PITCH

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    # keep silkscreen references only on parts placed or checked by hand
    keep_silk = ("T", "J", "SW", "LED", "JP", "U1", "U30")
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if not ref.startswith(keep_silk) or ref in ("U10", "U20", "U31", "J6", "J7", "LED1", "LED2"):
            fp.Reference().SetLayer(pcbnew.F_Fab)
    # connector labels
    for text, x, y in (("RADIO", 7.5, 2.6), ("ANT", 73.0, 2.6), ("SDR", 73.0, 30.2),
                       ("RX ANT", 71.5, 43.4), ("USB 5V", 14.0, 41.6),
                       ("rig-iq v1 rev0.5  KN4KYD", 40.0, 23.5)):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(text)
        t.SetPosition(pcbnew.VECTOR2I_MM(OX + x, OY + y))
        t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I_MM(1.0, 1.0))
        t.SetTextThickness(pcbnew.FromMM(0.15))
        board.Add(t)
    board.BuildConnectivity()
    pcbnew.SaveBoard(PCB, board)
    print("SES imported, stitching vias:", added)


if __name__ == "__main__":
    main()
