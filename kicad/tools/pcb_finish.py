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
STDLIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
LOGO_FP = "OSHW-Logo2_9.8x8mm_SilkScreen"
LOGO_AT = (65.0, 21.0)  # board-local mm: free area between T1 and the SDR jack


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _chains(poly, i):
    """Outline i and its holes of a SHAPE_POLY_SET as lists of (x, y) mm."""
    def pts(lc):
        return [(pcbnew.ToMM(lc.CPoint(k).x), pcbnew.ToMM(lc.CPoint(k).y))
                for k in range(lc.PointCount())]
    return [pts(poly.Outline(i))] + [pts(poly.Hole(i, j)) for j in range(poly.HoleCount(i))]


def _inside(x, y, chain):
    c, n = False, len(chain)
    for k in range(n):
        (ax, ay), (bx, by) = chain[k], chain[(k + 1) % n]
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            c = not c
    return c


def _edge_dist(x, y, chains, near=2.0):
    d = 1e9
    for ch in chains:
        n = len(ch)
        for k in range(n):
            (ax, ay), (bx, by) = ch[k], ch[(k + 1) % n]
            if min(ax, bx) - near > x or max(ax, bx) + near < x or \
               min(ay, by) - near > y or max(ay, by) + near < y:
                continue
            d = min(d, seg_dist(x, y, ax, ay, bx, by))
    return d


def tie_islands(board, gnd):
    """Give every top-pour fragment without a via one GND via to the bottom
    plane. The via goes where it lies inside the poured copper on both
    layers with margin, so it inherits the pours' clearance to other nets."""
    zones = {z.GetLayer(): z for z in board.Zones() if z.GetNetname() == "GND"}
    top = zones[pcbnew.F_Cu].GetFilledPolysList(pcbnew.F_Cu)
    bot = zones[pcbnew.B_Cu].GetFilledPolysList(pcbnew.B_Cu)
    bot_frags = [_chains(bot, i) for i in range(bot.OutlineCount())]
    holes = [(pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y))
             for v in board.GetTracks() if v.GetClass() == "PCB_VIA"]
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.HasHole():
                holes.append((pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)))
    margin = VIA_D / 2 + 0.1
    added = 0
    for i in range(top.OutlineCount()):
        frag = _chains(top, i)
        if any(_inside(hx, hy, frag[0]) and not any(_inside(hx, hy, h) for h in frag[1:])
               for hx, hy in holes):
            continue                                   # already tied by a via/THT pad
        xs = [p[0] for p in frag[0]]
        ys = [p[1] for p in frag[0]]
        best = None
        y = min(ys) + margin
        while y < max(ys) - margin:
            x = min(xs) + margin
            while x < max(xs) - margin:
                if _inside(x, y, frag[0]) and not any(_inside(x, y, h) for h in frag[1:]):
                    d = _edge_dist(x, y, frag)
                    if d >= margin and all(math.hypot(x - hx, y - hy) > 1.0 for hx, hy in holes):
                        for bf in bot_frags:
                            if _inside(x, y, bf[0]) and not any(_inside(x, y, h) for h in bf[1:]) \
                                    and _edge_dist(x, y, bf) >= margin:
                                if best is None or d > best[0]:
                                    best = (d, x, y)
                                break
                x += 0.1
            y += 0.1
        if best:
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(best[1]), pcbnew.FromMM(best[2])))
            v.SetDrill(pcbnew.FromMM(VIA_DRILL))
            v.SetWidth(pcbnew.FromMM(VIA_D))
            v.SetNet(gnd)
            board.Add(v)
            holes.append((best[1], best[2]))
            added += 1
            print(f"island via at ({best[1] - OX:.2f}, {best[2] - OY:.2f})")
    if added:
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    return added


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

    # Open Source Hardware logo on the top silkscreen (board-only footprint,
    # not in the BOM or CPL). Added before via stitching so no via lands
    # under the artwork.
    logo = pcbnew.FootprintLoad(STDLIB + "/Symbol.pretty", LOGO_FP)
    logo.SetFPIDAsString("Symbol:" + LOGO_FP)
    logo.SetReference("LOGO1")
    logo.Reference().SetVisible(False)
    logo.Value().SetVisible(False)
    logo.SetBoardOnly(True)
    logo.SetExcludedFromBOM(True)
    logo.SetExcludedFromPosFiles(True)
    logo.SetPosition(pcbnew.VECTOR2I_MM(OX + LOGO_AT[0], OY + LOGO_AT[1]))
    board.Add(logo)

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
    added += tie_islands(board, gnd)

    # keep silkscreen references only on parts placed or checked by hand
    keep_silk = ("T", "J", "SW", "LED", "JP", "U1", "U30")
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if not ref.startswith(keep_silk) or ref in ("U10", "U20", "U31", "J6", "J7", "LED1", "LED2"):
            fp.Reference().SetLayer(pcbnew.F_Fab)
    # connector labels
    for text, x, y in (("RADIO", 7.5, 2.6), ("ANT", 73.0, 2.6), ("SDR", 73.0, 30.2),
                       ("RX ANT", 71.5, 43.4), ("USB 5V", 14.0, 41.6),
                       ("rig-iq v1 rev0.6  KN4KYD", 40.0, 23.5)):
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
