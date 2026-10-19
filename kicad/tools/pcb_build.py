"""Generate the initial rig-iq v1 PCB from the schematic netlist.

Run with KiCad's bundled Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
      kicad/tools/pcb_build.py

Steps: place footprints, assign nets, board outline, net classes, bottom GND
plane, hand-routed RF/HV spine (locked), then export a Specctra DSN for
Freerouting. After autorouting, run pcb_finish.py.

This is an initial-placement generator; once the board is edited by hand in
KiCad, KiCad's own "Update PCB from Schematic" is the source of truth.
"""
import os
import subprocess
import xml.etree.ElementTree as ET

import pcbnew

from stackup import add_stackup

PRJ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "rig-iq"))
SCH = os.path.join(PRJ, "rig-iq.kicad_sch")
PCB = os.path.join(PRJ, "rig-iq.kicad_pcb")
DSN = os.path.join(PRJ, "output", "rig-iq.dsn")
STDLIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"

OX, OY = 100.0, 100.0          # board origin in KiCad coordinates (mm)
W, H = 80.0, 56.0              # board size (mm)
EDGE_KEEPOUT = 0.5             # track/via keep-out frame along the edge (mm)
MOUNT_FP = "MountingHole_3.2mm_M3_Pad_Via"
MOUNT_HOLES = [(20, 4), (60, 4), (4, 24), (76, 24)]   # board-local mm
TOOLING_HOLES = [(2.0, 2.0), (78.0, 2.0), (71.5, 54.5)]  # JLC PCBA, board-local mm


def mm(x, y):
    return pcbnew.VECTOR2I_MM(OX + x, OY + y)


# ref: (x, y, rotation_deg) in board-local mm, top side
PLACE = {
    # through line and coupler
    "J2": (2.7, 10, 180), "J1": (77.3, 10, 0),
    "T1": (44, 10, 0), "T2": (21, 28, 180),
    # FWD termination and detector
    "R1": (2.05, 37, 90), "R2": (6.05, 37, 90),
    "R3": (2.05, 44.8, 90), "R4": (6.05, 44.8, 90),
    "D10": (13.5, 38, 180), "R20": (17.8, 38, 0), "C10": (17.5, 41, 90),
    "R21": (20.5, 41, 90), "R24": (24, 38.2, 90), "R25": (24, 42, 90),
    "U10": (28, 39.5, 0), "C11": (28, 43.3, 0),
    # LEDs
    "LED1": (2, 51, 0), "R40": (5.5, 51, 0),
    "LED2": (2, 53.6, 0), "R49": (5.5, 53.6, 0),
    # USB and power
    "J6": (14, 52.3, 0), "U31": (14, 44.5, 0),
    "R30": (10.5, 45.5, 90), "R31": (17.5, 45.5, 90),
    "D20": (23, 54, 0), "C33": (21.5, 50, 90), "U20": (24.5, 49.5, 0),
    "C34": (27.5, 50, 90),
    # MCU island
    "U30": (34, 46.5, 0), "C12": (39.2, 44.5, 90),
    "JP1": (32, 39.5, 0), "JP2": (35.5, 39.5, 0),
    "R48": (40.5, 48.5, 0), "SW1": (41, 52.6, 0), "J7": (46.5, 53.6, 90),
    "R41": (41, 40, 0), "R42": (41, 42, 0),
    "R43": (44.5, 40.5, 90), "R44": (46.5, 40.5, 90), "D11": (46, 44.8, 0),
    # RF switch
    "U1": (54, 40, 0), "C40": (49.5, 36.5, 90), "C41": (47.5, 36.5, 90),
    "R10": (57.5, 35.2, 90), "R11": (51, 45, 270),
    # TAP clippers
    "R7": (34.5, 31.5, 270), "D1": (38.5, 31.5, 0), "D2": (42.5, 31.5, 0),
    # SDR output
    "R9": (59.5, 43, 90), "D5": (62.5, 44, 0), "C5": (67, 37, 0),
    "J4": (77.3, 37, 0),
    # RX antenna input
    # D3/D4 clip on the connector side of the DC block C6, so they also
    # drain static from the RX antenna (C6 alone would leave it floating)
    "J3": (77.3, 50, 0), "C6": (72.0, 50, 0), "D3": (71.4, 46.6, 0), "D4": (67.0, 46.6, 0),
    "R8": (68, 52, 270),
}

NETCLASSES = {
    # name: (track mm, clearance mm, nets)
    "HV": (2.5, 1.0, ["/ANT", "/RADIO"]),
    "RF": (0.8, 0.2, ["/TAP", "/RXANT", "/RXANT_IN", "/SW_OUT", "/SDR_OUT", "/FWD_PORT",
                      "/ISO_TERM1", "/ISO_TERM4"]),
    "PWR": (0.4, 0.2, ["+5V", "+3V3"]),
}


def lib_path(lib):
    if lib == "rig-iq":
        return os.path.join(PRJ, "footprints", "rig-iq.pretty")
    return os.path.join(STDLIB, lib + ".pretty")


def read_netlist():
    xml = os.path.join(PRJ, "output", "rig-iq.net.xml")
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", xml, SCH], check=True, capture_output=True)
    root = ET.parse(xml).getroot()
    comps = {}
    for c in root.find("components").findall("comp"):
        fields = {f.get("name"): (f.text or "") for f in c.find("fields").findall("field")}
        comps[c.get("ref")] = {
            "value": c.findtext("value"),
            "footprint": c.findtext("footprint"),
            "uuid": c.findtext("tstamps"),
            "fields": {k: v for k, v in fields.items()
                       if k not in ("Footprint", "Datasheet", "Description") and v},
        }
    nets = {}
    for n in root.find("nets").findall("net"):
        nets[n.get("name")] = [(x.get("ref"), x.get("pin")) for x in n.findall("node")]
    return comps, nets


def add_track(board, net, pts, width, layer=pcbnew.F_Cu, lock=True):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(int(x0), int(y0)))
        t.SetEnd(pcbnew.VECTOR2I(int(x1), int(y1)))
        t.SetWidth(pcbnew.FromMM(width))
        t.SetLayer(layer)
        t.SetNet(net)
        t.SetLocked(lock)
        board.Add(t)


def main():
    comps, nets = read_netlist()
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)

    ds = board.GetDesignSettings()
    ds.m_TrackMinWidth = pcbnew.FromMM(0.15)
    ds.m_MinClearance = pcbnew.FromMM(0.2)
    ds.m_ViasMinSize = pcbnew.FromMM(0.6)
    ds.m_MinThroughDrill = pcbnew.FromMM(0.3)
    ds.m_CopperEdgeClearance = pcbnew.FromMM(0.2)
    ds.SetAuxOrigin(mm(0, H))      # lower-left corner: drill/placement origin

    # net classes
    ns = ds.m_NetSettings
    for name, (w, clr, members) in NETCLASSES.items():
        nc = pcbnew.NETCLASS(name)
        nc.SetTrackWidth(pcbnew.FromMM(w))
        nc.SetClearance(pcbnew.FromMM(clr))
        nc.SetViaDiameter(pcbnew.FromMM(0.8))
        nc.SetViaDrill(pcbnew.FromMM(0.4))
        ns.SetNetclass(name, nc)
        for m in members:
            ns.SetNetclassPatternAssignment(m, name)
    dflt = ns.GetDefaultNetclass()
    dflt.SetTrackWidth(pcbnew.FromMM(0.25))
    dflt.SetClearance(pcbnew.FromMM(0.2))
    dflt.SetViaDiameter(pcbnew.FromMM(0.6))
    dflt.SetViaDrill(pcbnew.FromMM(0.3))

    # nets
    netinfo = {}
    for name in nets:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni
    pad_net = {}
    for name, nodes in nets.items():
        for ref, pin in nodes:
            pad_net[(ref, pin)] = netinfo[name]

    # footprints
    fps = {}
    for ref, c in comps.items():
        lib, name = c["footprint"].split(":")
        fp = pcbnew.FootprintLoad(lib_path(lib), name)
        if fp is None:
            raise SystemExit(f"footprint not found: {c['footprint']} ({ref})")
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        fp.SetFPIDAsString(c["footprint"])
        fp.SetPath(pcbnew.KIID_PATH("/" + c["uuid"]))
        fp.SetExcludedFromBOM(False)
        for k, v in c["fields"].items():
            fp.SetField(k, v)
        for f in fp.GetFields():
            if f.GetName() in c["fields"]:
                f.SetVisible(False)
                f.SetLayer(pcbnew.F_Fab)
        if ref not in PLACE:
            raise SystemExit(f"no placement for {ref}")
        x, y, rot = PLACE[ref]
        fp.SetPosition(mm(x, y))
        fp.SetOrientationDegrees(rot)
        board.Add(fp)
        for pad in fp.Pads():
            n = pad_net.get((ref, pad.GetNumber()))
            if n is not None:
                pad.SetNet(n)
        fps[ref] = fp
    missing = set(PLACE) - set(comps)
    if missing:
        print("placement entries without component:", sorted(missing))

    # M3 mounting holes, plated and tied to GND (enclosure/chassis ground
    # through the standoffs). Board-only: not in the schematic, BOM or CPL.
    for i, (x, y) in enumerate(MOUNT_HOLES, 1):
        mh = pcbnew.FootprintLoad(lib_path("MountingHole"), MOUNT_FP)
        mh.SetFPIDAsString("MountingHole:" + MOUNT_FP)
        mh.SetReference(f"H{i}")
        mh.SetValue("M3")
        mh.Reference().SetVisible(False)
        mh.Value().SetVisible(False)
        mh.SetBoardOnly(True)
        mh.SetExcludedFromBOM(True)
        mh.SetExcludedFromPosFiles(True)
        mh.SetPosition(mm(x, y))
        for p in mh.Pads():
            p.SetNet(netinfo["GND"])
        board.Add(mh)

    # JLC economic PCBA tooling holes (1.152 mm NPTH), opposite corners.
    # Without them JLC drills its own in corners, where they would hit
    # the SMA ground pads or the LEDs.
    for i, (x, y) in enumerate(TOOLING_HOLES, 1):
        th = pcbnew.FootprintLoad(lib_path("rig-iq"), "JLC_ToolingHole_1.152mm")
        th.SetFPIDAsString("rig-iq:JLC_ToolingHole_1.152mm")
        th.SetReference(f"TH{i}")
        th.SetValue("tooling")
        th.Reference().SetVisible(False)
        th.Value().SetVisible(False)
        th.SetBoardOnly(True)
        th.SetExcludedFromBOM(True)
        th.SetExcludedFromPosFiles(True)
        th.SetPosition(mm(x, y))
        board.Add(th)

    # outline
    rect = pcbnew.PCB_SHAPE(board)
    rect.SetShape(pcbnew.SHAPE_T_RECT)
    rect.SetStart(mm(0, 0))
    rect.SetEnd(mm(W, H))
    rect.SetLayer(pcbnew.Edge_Cuts)
    rect.SetWidth(pcbnew.FromMM(0.1))
    board.Add(rect)

    # bottom GND plane (exported to DSN as a plane for Freerouting)
    gnd = netinfo["GND"]
    z = pcbnew.ZONE(board)
    z.SetLayer(pcbnew.B_Cu)
    z.SetNet(gnd)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)):
        p = mm(x, y)
        ol.Append(p.x, p.y)
    z.SetLocalClearance(pcbnew.FromMM(0.3))
    z.SetMinThickness(pcbnew.FromMM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(pcbnew.FromMM(0.3))
    z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.5))
    z.SetAssignedPriority(0)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)

    # 0.5 mm track/via keep-out frame along the board edge. Exported to the
    # DSN as keep-outs, so Freerouting cannot run tracks closer to the edge
    # than the 0.2 mm edge clearance (it ignores that board setting).
    lset = pcbnew.LSET()
    lset.AddLayer(pcbnew.F_Cu)
    lset.AddLayer(pcbnew.B_Cu)
    e = EDGE_KEEPOUT
    for x0, y0, x1, y1 in ((0, 0, W, e), (0, H - e, W, H), (0, e, e, H - e), (W - e, e, W, H - e)):
        ra = pcbnew.ZONE(board)
        ra.SetIsRuleArea(True)
        ra.SetLayerSet(lset)
        ra.SetDoNotAllowTracks(True)
        ra.SetDoNotAllowVias(True)
        ra.SetDoNotAllowPads(False)
        ra.SetDoNotAllowFootprints(False)
        if hasattr(ra, "SetDoNotAllowZoneFills"):      # KiCad 9+
            ra.SetDoNotAllowZoneFills(False)
        else:
            ra.SetDoNotAllowCopperPour(False)
        ra.SetZoneName("edge keep-out")
        rol = ra.Outline()
        rol.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            p = mm(x, y)
            rol.Append(p.x, p.y)
        board.Add(ra)

    def pad(ref, num):
        p = fps[ref].FindPadByNumber(num)
        return (p.GetPosition().x, p.GetPosition().y)

    def pt(x, y):
        v = mm(x, y)
        return (v.x, v.y)

    # --- hand-routed spine (locked) ---
    radio, ant = netinfo["/RADIO"], netinfo["/ANT"]
    tap, rx = netinfo["/TAP"], netinfo["/RXANT"]
    sw, sdr = netinfo["/SW_OUT"], netinfo["/SDR_OUT"]
    # through line, 2.5 mm, top
    t23 = pad("T2", "3")
    j2, j1 = pad("J2", "1"), pad("J1", "1")
    # The SMA ground legs sit 1.95 mm from the centre pad: run the HV line at
    # pad width (1.2 mm) until it is clear of them, then widen to 2.5 mm.
    sma_neck = pcbnew.FromMM(3.8)   # round 2.5 mm end cap stays 1 mm off the legs
    j2n, j1n = (j2[0] + sma_neck, j2[1]), (j1[0] - sma_neck, j1[1])
    add_track(board, radio, [j2, j2n], 1.2)
    add_track(board, radio, [j2n, (t23[0], j2[1]), pad("T1", "1")], 2.5)
    add_track(board, ant, [pad("T1", "2"), j1n], 2.5)
    add_track(board, ant, [j1n, j1], 1.2)
    add_track(board, radio, [t23, (t23[0], j2[1])], 1.0)
    # TAP spine: T2.1 -> along y=28 -> U1 RF3 (top); T1.4 drops onto it
    t21 = pad("T2", "1")
    u23 = pad("U1", "23")
    y_tap = pt(0, 28)[1]
    neck = pcbnew.FromMM(1.1)
    t14 = pad("T1", "4")
    # TAP clippers R7/D1/D2 hang below the spine: give the spine a vertex at
    # each drop (no mid-segment T-junctions, Freerouting needs shared ends)
    drops = sorted((p.GetPosition() for ref in ("R7", "D1", "D2")
                    for p in fps[ref].Pads() if p.GetNetname() == "/TAP"), key=lambda v: v.x)
    spine = [t21] + [(d.x, y_tap) for d in drops] + [(t14[0], y_tap), (u23[0], y_tap),
                                                      (u23[0], u23[1] - neck)]
    add_track(board, tap, spine, 0.8)
    for d in drops:
        add_track(board, tap, [(d.x, y_tap), (d.x, d.y)], 0.5)
    add_track(board, tap, [(u23[0], u23[1] - neck), u23], 0.25)
    add_track(board, tap, [t14, (t14[0], y_tap)], 0.8)
    # RXANT: J3 -> DC block C6 -> left along its row -> U1 RF2 (bottom)
    j3 = pad("J3", "1")
    c61, c62 = pad("C6", "1"), pad("C6", "2")
    u7 = pad("U1", "7")
    add_track(board, netinfo["/RXANT_IN"], [j3, c62], 0.8)
    add_track(board, rx, [c61, (u7[0], c61[1]), (u7[0], u7[1] + neck)], 0.8)
    add_track(board, rx, [(u7[0], u7[1] + neck), u7], 0.25)
    # SW_OUT: U1 RFC (right) -> C5 ; SDR_OUT: C5 -> J4
    u13 = pad("U1", "13")
    c51, c52 = pad("C5", "1"), pad("C5", "2")
    jog = c51[0] - pcbnew.FromMM(3)
    add_track(board, sw, [u13, (u13[0] + neck, u13[1])], 0.25)
    add_track(board, sw, [(u13[0] + neck, u13[1]), (jog, u13[1]), (jog, c51[1]), c51], 0.8)
    # isolate loads on RF1 (top) and RF4 (bottom)
    u18, r101 = pad("U1", "18"), pad("R10", "1")
    add_track(board, netinfo["/ISO_TERM1"], [u18, (u18[0], u18[1] - neck)], 0.25)
    add_track(board, netinfo["/ISO_TERM1"], [(u18[0], u18[1] - neck), (r101[0], u18[1] - neck), r101], 0.4)
    u2, r111 = pad("U1", "2"), pad("R11", "1")
    add_track(board, netinfo["/ISO_TERM4"], [u2, (u2[0], u2[1] + neck)], 0.25)
    add_track(board, netinfo["/ISO_TERM4"], [(u2[0], u2[1] + neck), (r111[0], u2[1] + neck), r111], 0.4)
    # dedicated GND via for the USB ESD clamp (its pad sits in a small pour island)
    u312 = pad("U31", "2")
    vx = u312[0] - pcbnew.FromMM(1.3)
    add_track(board, gnd, [u312, (vx, u312[1])], 0.3)
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(int(vx), int(u312[1])))
    v.SetDrill(pcbnew.FromMM(0.3))
    v.SetWidth(pcbnew.FromMM(0.6))
    v.SetNet(gnd)
    v.SetLocked(True)
    board.Add(v)
    # ground vias in the PE42540 exposed pad: a "+" pattern that sits in the
    # gaps of the 2x2 windowpane paste stencil, so no via wicks solder paste
    ep = pad("U1", "33")
    for dx, dy in ((0, 0), (-0.9, 0), (0.9, 0), (0, -0.9), (0, 0.9)):
        if True:
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(ep[0] + pcbnew.FromMM(dx), ep[1] + pcbnew.FromMM(dy)))
            v.SetDrill(pcbnew.FromMM(0.3))
            v.SetWidth(pcbnew.FromMM(0.6))
            v.SetNet(gnd)
            v.SetLocked(True)
            board.Add(v)
    add_track(board, sdr, [c52, pad("J4", "1")], 0.8)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.BuildConnectivity()
    pcbnew.SaveBoard(PCB, board)
    add_stackup(PCB)               # copper finish ENIG (stackup.py)
    os.makedirs(os.path.dirname(DSN), exist_ok=True)
    ok = pcbnew.ExportSpecctraDSN(board, DSN)
    print("saved", PCB, "dsn export:", ok)


if __name__ == "__main__":
    main()
