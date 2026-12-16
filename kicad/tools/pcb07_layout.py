"""rev 0.7 main board: floorplan and hand-routed RF / USB geometry (board-local mm, origin top-left, y down).

HF strip on the top edge, VHF/UHF strip on the bottom edge, common core between them (plan P1).
RF ports: left edge RADIO_HF, RX ANT, SDR, USB, ANT_VU. Right edge ANT_HF, coupon (2x), RADIO_VU.
The D1 internal link runs down the right side and is connected at BOTH ends by 0 ohm selectors, so that no
variant has an open stub on a through line (layout fix round 1).

All RF is on L1 over the solid L2, except one short LNA bypass hop on L4 over L3 ground. L3 and L4 under RF are
closed to the router (RF_KEEP); the only exceptions are the GATES: short L4 windows for DC and static nets.
The Lite header sits next to the MCU, so no clock, data, I2C or USB net crosses any RF line.
"""
W, H = 100.0, 100.0
Y_HF, Y_VU = 10.0, 94.0
CPL_X0, CPL_X1 = 42.0, 83.2                       # parallel run of the coupler (41.2 mm)
CPL_YT = Y_VU - 0.687                             # tap line
CPL_YM = (Y_VU + CPL_YT) / 2

RF_W = 0.34                                       # 50 ohm microstrip, L1 over L2, with mask (sim/vu)
USB_W, USB_GAP = 0.21, 0.15                       # 89.7 ohm differential (sim/vu/t6_coplanar.py)
# HF through line (review N2): 50 ohm grounded coplanar line on L1 referenced to L3 (L2 removed under it), sim/vu/t8_hf_wide.py
HF_W = 2.0                                        # strip width: Z0 50.1 ohm (solver), eeff 3.17
HF_GAP = 1.0                                      # L1 pour to strip edge (the 300 V clearance rule)
HF_H = 1.2906                                     # L1 to L3 with L2 removed
HF_KEEP = 2.6                                     # >= 2 h: L2 void, no foreign L3 / L4 copper beyond the strip edge
HF_HALF = HF_W / 2 + HF_KEEP                      # corridor half width, 3.6 mm
HF_STEPS = [(1.5, 1.0), (1.8, 1.0)]               # stepped transition from the 1.2 mm SMA launch pad (w, length)
# VU through path (round 4, plan L26): the same 50 ohm cross-section outside the 41.2 mm coupled section. L1 pour 1.05 mm
# from the strip edge (DRU rule of the VU through line), Z0 50.4 ohm at 2.0 mm (sim/vu/t9_vu_heat.py)
VU_W = 2.0
VU_KEEP = 1.3                                     # L2 void margin and keep-out for foreign L3 / L4 copper: 1 h (Z0 50.36 / 50.44 ohm at 1.3 / 3.6 mm)
VU_STEPS = HF_STEPS                               # SMA launch pad -> wide line
VU_END = (1.0, 0.8)                               # step into the narrow line at the coupled section (w, length)
VU_XL = (CPL_X0 - 2.0 - VU_END[1], CPL_X0 - 2.0)  # ANT_VU: wide until 40.0 - 0.8, step to 40.0, 0.34 mm to the coupler (x 42)
VU_XR = (CPL_X1 + 1.8, CPL_X1 + 1.8 + VU_END[1])  # RADIO_VU: 0.34 mm from the coupler to 85.0, step to 85.8, wide
RF_KEEP = 0.65                                    # >= 3 x 0.2104 mm, RF copper edge to foreign L3/L4 copper
X_HFT = 52.0                                      # TAP_HF vertical run
X_VUT = 41.5                                      # TAP_VU vertical run
J_VU = 89.5                                       # junction of the VU-end link selectors on RADIO_VU
J_HF = 75.0                                       # junction of the HF-end link selectors on ANT_HF

# ---------------------------------------------------------------- hand placement  ref: (x, y, angle)
FIXED = {
    # HF strip and its link selectors
    'J302': (2.7, Y_HF, 180), 'J301': (W - 2.7, Y_HF, 0), 'T301': (52, Y_HF, 0), 'T302': (24, 27, 180),
    'R301': (4.5, 19.9, 90), 'R302': (9.5, 19.9, 90), 'R303': (4.5, 31.1, 270), 'R304': (9.5, 31.1, 270),
    'R307': (J_HF + 1.4625, Y_HF, 0), 'R306': (J_HF, Y_HF + 1.4625, 270),
    'R305': (X_HFT + 0.825, 31.0, 0), 'R615': (X_HFT + 0.825, 33.2, 0),
    # test coupon
    'J403': (W - 2.7, 22, 0), 'J404': (W - 2.7, 33, 0),
    # VHF/UHF strip
    'J401': (2.7, Y_VU, 180), 'J402': (W - 2.7, Y_VU, 0),
    'TL401': ((CPL_X0 + CPL_X1) / 2, CPL_YM, 0),
    'C402': (CPL_X0 + 0.25, CPL_YM, 0), 'C401': (CPL_X0 + 0.93, CPL_YM, 0), 'C403': (CPL_X0 + 1.61, CPL_YM, 0),
    'C405': (CPL_X1 - 0.25, CPL_YM, 0), 'C404': (CPL_X1 - 0.93, CPL_YM, 0), 'C406': (CPL_X1 - 1.61, CPL_YM, 0),
    'R401': (84.3, 88.6, 90), 'R604': (80.6, 90.9, 180),
    'R309': (J_VU + 1.4625, Y_VU, 0), 'R308': (J_VU, Y_VU - 1.4625, 90),
    # connectors on the left edge
    'J801': (2.7, 42, 180), 'J1001': (2.7, 59.5, 180), 'J101': (3.7, 75, 270),
    # RF switch and its terminations
    'U801': (46, 56, 180), 'C802': (50.0, 56.75, 0), 'C801': (54.0, 56.75, 0),
    'TP801': (47.25, 64.25, 0), 'TP1001': (26.2, 58.85, 0),
    'R801': (43.0, 60.4, 270), 'R802': (49.2, 51.6, 90),
    # RX ANT
    'C803': (7.5, 42, 0), 'R803': (7.5, 42, 0), 'R804': (5.45, 42.86, 270), 'R805': (37.6, 42.825, 270),
    'D802': (42.95, 50.6, 180), 'D806': (42.95, 48.7, 0), 'D807': (46.55, 50.6, 0), 'D808': (46.55, 48.7, 180),
    # RF3 clamp, FM notch
    'D801': (45.45, 60.4, 180), 'D803': (45.45, 62.3, 0), 'D804': (49.05, 60.4, 0), 'D805': (49.05, 62.3, 180),
    'L506': (46.46, 66.0, 180), 'C506': (44.0, 66.0, 180),
    # diplexer: R501 / R502 lie on the pads of the filter parts they replace, so neither leaves a stub
    'C503': (47.98, 69.98, 270), 'C505': (49.0, 69.98, 90), 'R502': (48.49, 69.5, 0),
    'L503': (50.5, 70.29, 90), 'L501': (X_HFT + 0.7875, 69.5, 0), 'R501': (51.25, 69.5, 180),
    'C504': (48.49, 71.4, 0), 'L504': (46.1, 72.6, 180), 'L505': (49.0, 73.4, 270),
    'L502': (52.0, 73.0, 180), 'C501': (54.9, 72.0, 0), 'C502': (51.2, 74.9, 270),
    # LNA with bypass
    'U901': (32.0, 56.5, 270), 'U902': (28.5, 56.5, 270),
    'U903': (30.25, 50.5, 90), 'C902': (33.9, 52.9, 90), 'C903': (26.6, 52.9, 270),
    'L902': (25.6, 50.5, 0), 'L901': (22.5, 50.5, 0),
    # SDR / Lite select and fail-safe
    'U1001': (23.5, 58.85, 0), 'R1006': (20.6, 59.5, 180), 'R1005': (21.3, 61.5, 270),
    'K1001': (15.0, 57.9, 0), 'C1003': (7.2, 59.5, 180), 'R1011': (5.45, 60.36, 270),
    'D1001': (9.4, 57.0, 90), 'D1003': (9.4, 62.0, 90), 'D1004': (7.3, 57.0, 90), 'D1005': (7.3, 62.0, 90),
    'J1002': (22.25, 53.25, 90),
    # USB, MCU, crystal
    'D102': (11.5, 75, 180), 'R206': (15.3, 78.5, 0), 'R205': (15.3, 79.5, 0),
    'U201': (23.0, 78, 90), 'Y201': (21.5, 87.1, 270), 'C206': (19.5, 70.75, 0),
    'SW201': (11.5, 85.0, 0), 'J201': (13.5, 89.0, 90),
    # Lite header next to the MCU, daughterboard holes
    'J1101': (39.4, 61.5, 0), 'H1101': (33, 38.5, 0), 'H1102': (85, 38.5, 0), 'H1103': (85, 80, 0),
    # MCU decoupling of the right-hand supply pins, outside the 3V3D area: hand-routed to the pins
    'C204': (30.2, 80.75, 90), 'C205': (30.2, 74.25, 90),
    # LEDs, PTT
    'D702': (58, 33.8, 90), 'D201': (63.5, 33.8, 90), 'D202': (69, 33.8, 90), 'J701': (68, 19, 0),
}

# board-only items
MOUNT_M3 = [(20, 3.8), (80, 3.8), (4.2, 84.5), (95.8, 76)]
TOOLING = [(2.0, 2.0), (98.0, 2.0), (88.0, 98.0)]
FIDUCIALS = [(34.0, 3.0), (96.5, 52.0), (30.0, 96.5)]

# ---------------------------------------------------------------- auto placement  (anchor x, y): [refs, in order]
AUTO = [
    ((22.0, 55.8), ['C1001']), ((26.5, 62.0), ['R1001', 'R1002']),
    ((15.0, 50.0), ['D1002']), ((14.0, 65.5), ['Q1001', 'R1008', 'C1002', 'R1009', 'R1010', 'TP1002']),
    ((34.8, 54.0), ['C901']), ((28.0, 60.8), ['C904']), ((31.0, 62.0), ['R906', 'R907', 'C906']),
    ((21.0, 48.8), ['R905', 'C905', 'Q901', 'R902']), ((15.5, 46.5), ['Q902', 'R903', 'R904']),
    # HF detector, and its comparator right next to it (short high-impedance line)
    ((14.0, 36.2), ['R601', 'R602', 'D601', 'D602', 'C601', 'R603', 'TP601', 'R607']),
    ((20.5, 37.0), ['U701', 'C702', 'R705', 'R703', 'R708']),
    # REV detector (DNP)
    ((57.0, 29.0), ['R616', 'D605', 'D606', 'C606', 'R617']),
    ((64.0, 28.0), ['U602', 'C607', 'R618', 'R619', 'R620', 'C608']),
    # VU detector, and its comparator next to it
    ((78.5, 89.0), ['D603', 'D604', 'C602', 'R605', 'R608', 'TP602']),
    ((77.0, 84.0), ['U702', 'C703', 'R706', 'R704', 'R709']),
    # ADC gain
    ((62, 47), ['U601', 'C603', 'R609', 'R610', 'R611', 'C604', 'R612', 'R613', 'R614', 'C605', 'R606']),
    # reference, comparator logic
    ((73, 42), ['R701', 'R702', 'C701', 'R718', 'R719', 'TP701']),
    ((74, 55), ['U703', 'C704', 'R707', 'TP702']),
    ((80, 60), ['R721', 'D704', 'C705', 'R722', 'U704', 'C706', 'TP705', 'TP706']),
    ((63, 56), ['U705', 'C707', 'R710', 'R711', 'R723', 'R724', 'R712', 'R713', 'TP703', 'TP704']),
    ((58, 37.8), ['R714']), ((63.5, 37.8), ['R209']), ((69, 37.8), ['R210']),
    ((72.5, 21.0), ['C708', 'R716', 'D703', 'R715', 'R717']),
    # USB and power
    ((9.8, 70.8), ['R101']), ((9.8, 79.8), ['R102']),
    ((13.0, 70.0), ['F101']), ((17.0, 70.5), ['D101', 'FB101']),
    ((29.0, 66.5), ['U101', 'C101', 'C102', 'C103', 'C104']),
    ((21.0, 66.0), ['U102', 'C105', 'C106', 'C107', 'C108']),
    ((6.0, 66.5), ['Q101', 'R103', 'R104', 'C113', 'C114']),
    ((9.0, 64.8), ['FB102', 'C109', 'C110']), ((29.0, 89.0), ['FB103', 'C111', 'C112']),
    # MCU
    ((19.2, 85.6), ['C203']),
    ((15.6, 82.2), ['C207']), ((25.8, 85.8), ['C211', 'C210', 'R201']), ((31.5, 88.0), ['C208', 'C209']),
    ((18.8, 87.2), ['C201']), ((24.4, 88.6), ['C202']), ((17.5, 89.5), ['R202', 'C212']),
    ((13.0, 84.0), ['R203']), ((28.5, 86.0), ['R204']), ((29.0, 71.0), ['R207', 'R208']),
    ((26.0, 89.5), ['JP201', 'JP202']),
    ((18.0, 90.5), ['TP201', 'TP206']), ((28.0, 90.5), ['TP202', 'TP203']),
    ((8.5, 90.0), ['TP204', 'TP205', 'TP207']),
    # test points
    ((31.0, 63.5), ['TP101']), ((17.0, 62.5), ['TP102']), ((24.0, 66.0), ['TP103']),
    ((58, 18), ['TP104']), ((86, 71), ['TP105']), ((12, 53), ['TP106']),
    # Lite header support
    ((32.5, 61.8), ['C1101']), ((33.0, 85.0), ['R1101']),
    ((33.0, 68.0), ['R1102', 'R1103', 'R1104', 'R1105', 'R1106', 'TP1101']),
    ((33.0, 81.0), ['R1107', 'R1108']),
]


# ---------------------------------------------------------------- hand-routed copper
def routes():
    """(net short name, layer 'F'/'B', width, points). Vias are listed separately."""
    r = []

    def rt(net, pts, w=RF_W, layer='F'):
        r.append((net, layer, w, pts))

    # HF through line, its tap-off to T302, and the selectors at the ANT end. 2.0 mm wide (50 ohm over L3), stepped
    # from the 1.2 mm launch pads (pad 4.8 mm long, centred on the connector: it ends 2.4 mm from the pad centre).
    x_l = 2.7 + 2.4                                           # J302: launch pad end
    x_r = W - 2.7 - 2.4                                       # J301: launch pad start
    rt('RADIO_HF', [('J302', 1), (x_l, Y_HF)], 1.2)
    x = x_l
    for w_, l_ in HF_STEPS:
        rt('RADIO_HF', [(x, Y_HF), (x + l_, Y_HF)], w_)
        x += l_
    rt('RADIO_HF', [(x, Y_HF), (27.2, Y_HF)], HF_W)
    rt('RADIO_HF', [(27.2, Y_HF), ('T301', 1)], HF_W)
    rt('RADIO_HF', [(27.2, Y_HF), ('T302', 3)])               # T302 voltage tap stays 0.34 mm
    rt('ANT_HF', [('T301', 2), (J_HF - 0.5, Y_HF)], HF_W)       # ends inside selector pad 1 (round cap, 2.0 mm)
    rt('ANT_HF_J', [(J_HF + 3.4, Y_HF), (x_r - sum(l for _, l in HF_STEPS), Y_HF)], HF_W)   # starts inside selector pad 2
    x = x_r
    for w_, l_ in HF_STEPS:
        rt('ANT_HF_J', [(x - l_, Y_HF), (x, Y_HF)], w_)
        x -= l_
    rt('ANT_HF_J', [(x_r, Y_HF), ('J301', 1)], 1.2)
    # D1 internal link, selector to selector
    rt('LINK_HF', [('R306', 2), (J_HF, 33.5), (91, 49.5), (91, Y_VU - 4.425), ('R308', 2)])
    # FWD port of the tandem match: 4 x 200 ohm
    rt('FWD_HF', [('T302', 2), (13.0, 25.5), (4.5, 25.5), ('R301', 1)], 0.8)
    rt('FWD_HF', [(4.5, 25.5), ('R303', 1)], 0.8)
    rt('FWD_HF', [('R302', 1), (9.5, 25.5), ('R304', 1)], 0.8)
    # HF tap -> diplexer, on L1 all the way
    rt('TAP_HF', [('T302', 1), (49.7, 27), (X_HFT - 1.8, 27), (X_HFT, 28.8), ('L501', 1)])
    rt('TAP_HF', [('T301', 4), (55.2, 21.5), (49.7, 27)])
    # VHF/UHF through line and the selectors at the RADIO end
    # 2.0 mm / 50 ohm over L3 (L2 void) outside the coupled section (round 4); the coupled section keeps 0.337 mm over L2
    x_l = 2.7 + 2.4                                           # J401: launch pad end
    rt('ANT_VU', [('J401', 1), (x_l, Y_VU)], 1.2)
    x = x_l
    for w_, l_ in VU_STEPS:
        rt('ANT_VU', [(x, Y_VU), (x + l_, Y_VU)], w_)
        x += l_
    rt('ANT_VU', [(x, Y_VU), (VU_XL[0], Y_VU)], VU_W)
    rt('ANT_VU', [(VU_XL[0], Y_VU), (VU_XL[1], Y_VU)], VU_END[0])
    rt('ANT_VU', [(VU_XL[1], Y_VU), (CPL_X0, Y_VU)])
    rt('RADIO_VU', [(CPL_X1, Y_VU), (VU_XR[0], Y_VU)])
    rt('RADIO_VU', [(VU_XR[0], Y_VU), (VU_XR[1], Y_VU)], VU_END[0])
    rt('RADIO_VU', [(VU_XR[1], Y_VU), (J_VU - 0.5, Y_VU)], VU_W)        # ends inside selector pad 1 (round cap)
    x_r = W - 2.7 - 2.4                                       # J402: launch pad start (4.8 mm pad)
    rt('RADIO_VU_J', [('R309', 2), (x_r, Y_VU)], 1.5)         # only 1.6 mm between the selector pad and the launch
    rt('RADIO_VU_J', [(x_r, Y_VU), ('J402', 1)], 1.2)
    # coupled tap line leaves at the ends of the parallel run
    rt('TAP_VU', [(CPL_X0, CPL_YT), (X_VUT, CPL_YT - (CPL_X0 - X_VUT)), (X_VUT, 68.8), (42.71, 67.59), (46.9, 67.59),
                  (47.98, 68.67), ('C503', 1)])
    rt('FWD_VU', [(CPL_X1, CPL_YT), (84.3, CPL_YT - 1.1), ('R401', 1)])
    rt('FWD_VU', [('R604', 1), (82.5, 90.9), (83.0, 91.4), ('R401', 1)])
    # coupon
    rt('COUPON', [('J403', 1), (85.5, 22), (83.5, 24), (83.5, 31), (85.5, 33), ('J404', 1)])
    # RF3_IN: switch pin, clamps, diplexer output node
    rt('RF3_IN', [('U801', 23), (47.25, 59.0)], 0.25)
    rt('RF3_IN', [(47.25, 59.0), (47.25, 66.5), (49.75, 69.0), (49.75, 69.5)])
    rt('RF3_IN', [('C505', 2), (49.75, 69.5), ('L503', 2)])
    for ref, pin, y in (('D801', 1, 60.4), ('D803', 2, 62.3), ('D804', 1, 60.4), ('D805', 2, 62.3)):
        rt('RF3_IN', [(47.25, y), (ref, pin)])
    rt('FM_N', [('L506', 2), ('C506', 1)])
    # diplexer internal nodes
    rt('HP_C', [('C503', 2), ('C504', 1), (46.89, 72.52), ('L504', 1)])
    rt('HP_D', [('C505', 1), ('C504', 2), ('L505', 1)])
    rt('LP_A', [('L501', 2), (53.58, 72.2), ('L502', 1)])
    rt('LP_A', [(53.58, 72.0), ('C501', 1)])
    rt('LP_B', [('L503', 1), (50.5, 72.29), ('L502', 2), ('C502', 1)])
    # switch isolate loads
    rt('ISO50_1', [('U801', 18), (44.75, 58.9)], 0.25)
    rt('ISO50_1', [(44.75, 58.9), (44.1, 59.575), ('R801', 1)])
    rt('ISO50_4', [('U801', 2), (47.25, 53.1)], 0.25)
    rt('ISO50_4', [(47.25, 53.1), (47.95, 52.425), ('R802', 1)])
    # RX antenna (R804 and R803 sit on the line pads)
    rt('RXANT_IN', [('J801', 1), ('C803', 1)])
    rt('RXANT_SW', [('C803', 2), (42.5, 42), (44.75, 44.25), (44.75, 53.0)])
    rt('RXANT_SW', [(44.75, 53.0), ('U801', 7)], 0.25)
    for ref, pin in (('D802', 1), ('D806', 2), ('D807', 1), ('D808', 2)):
        y = 50.6 if ref in ('D802', 'D807') else 48.7
        rt('RXANT_SW', [(44.75, y), (ref, pin)])
    # switch common -> LNA bypass pair
    rt('RXOUT_RAW', [('U801', 13), (42.9, 56.25)], 0.25)
    rt('RXOUT_RAW', [(42.9, 56.25), (40.85, 58.3), (32.0, 58.3), ('U901', 5)])
    rt('SWA_LNA', [('U901', 1), (32.65, 54.6), (33.9, 53.35), ('C902', 1)])
    rt('LNA_IN', [('C902', 2), (33.9, 51.2), (33.2, 50.5), ('U903', 1)])
    rt('LNA_OUT', [('U903', 3), (27.6, 50.5), ('L902', 2)])
    rt('LNA_OUT', [(27.6, 50.5), (27.3, 50.5), (26.6, 51.2), ('C903', 1)])
    rt('SWB_LNA', [('C903', 2), (26.6, 53.8), (27.4, 54.6), (29.15, 54.6), ('U902', 1)])
    rt('BYP_LINE', [('U901', 3), (31.35, 54.4)])
    rt('BYP_LINE', [('U902', 3), (27.0, 55.55)])
    rt('BYP_LINE', [(31.35, 54.4), (28.15, 54.4), (27.0, 55.55)], RF_W, 'B')
    rt('LNA_CHOKE', [('L901', 2), ('L902', 1)])
    # LNA / bypass common -> SDR / Lite select
    rt('RXOUT', [('U902', 5), (28.5, 58.2), (27.85, 58.85), ('U1001', 5)])
    # escapes of buried pins (non-ground vias at least 3 h from the RF lines)
    rt('GND', [('U901', 2), (32.0, 56.4)], 0.25)
    rt('GND', [('U902', 2), (28.5, 56.4)], 0.25)
    rt('GND', [('U1001', 2), (23.4, 58.85)], 0.25)
    rt('GND', [('D102', 2), (13.4, 75.0)], 0.3)
    rt('3V3D', [('U1001', 6), (24.9, 58.2), (25.4, 57.7)], 0.25)
    rt('SEL_CTL', [('U1001', 4), (24.9, 59.5), (25.4, 60.0)], 0.25)
    rt('SW_CTL', [('U901', 4), (31.35, 57.6), (30.5, 57.85)], 0.25)
    rt('3V3D', [('U902', 6), (29.4, 57.1), (29.95, 56.9)], 0.25)
    rt('SW_CTL', [('U902', 4), (26.9, 57.35)], 0.25)
    rt('3V3D', [('U901', 6), (33.2, 57.35), (33.75, 56.95)], 0.25)
    rt('+5V', [('D102', 5), (11.5, 75.0)], 0.3)
    rt('LITE_RF', [('U1001', 1), (22.25, 57.9), ('J1002', 1)])
    rt('RXOUT_SDR', [('U1001', 3), ('R1006', 1)])
    rt('RXOUT_SDR', [(21.3, 59.5), ('R1005', 1)])
    # fail-safe: straight through relay pins 6 and 3, clamps, DC block, SMA (R1011 sits on the launch)
    rt('FS_NODE', [('R1006', 2), ('K1001', 6)])
    rt('FS_NODE', [('K1001', 6), ('K1001', 3)])
    rt('FS_NODE', [('K1001', 3), ('C1003', 1)])
    rt('FS_NODE', [('D1001', 1), (9.4, 59.5), ('D1003', 2)])
    rt('FS_NODE', [('D1004', 1), (8.0, 58.95), ('C1003', 1)])
    rt('FS_NODE', [('D1005', 2), (8.0, 60.05), ('C1003', 1)])
    rt('SDR_OUT', [('C1003', 2), ('J1001', 1)])
    # crystal, both legs on L1
    rt('OSC_IN', [('U201', 5), (21.25, 84.7), (20.65, 85.3), ('Y201', 1)], 0.2)
    rt('OSC_OUT', [('U201', 6), (21.75, 84.8), (21.5, 85.05), (21.5, 87.35), ('Y201', 3)], 0.2)
    rt('3V3D', [('U201', 48), (19.25, 71.0), ('C206', 1)], 0.25)
    rt('3V3D', [('U201', 19), (29.7, 80.75), ('C204', 1)], 0.25)
    rt('3V3D', [('U201', 32), (29.7, 74.25), ('C205', 1)], 0.25)
    # USB high speed: coupled (w 0.21, gap 0.15) wherever the connector, ESD array and MCU pitch allow
    rt('USB_DM', [('J101', 'B7'), (6.55, 74.25), (6.55, 75.25), ('J101', 'A7')], USB_W)
    rt('USB_DM', [('J101', 'B7'), (9.5, 74.25), (9.7, 74.05), ('D102', 4)], USB_W)
    rt('USB_DP', [('J101', 'A6'), (9.0, 74.75), (9.0, 75.75), ('J101', 'B6')], USB_W)
    rt('USB_DP', [(9.0, 75.75), (9.5, 75.75), (9.7, 75.95), ('D102', 6)], USB_W)
    rt('USB_DM', [('D102', 4), ('D102', 3)], USB_W)
    rt('USB_DP', [('D102', 6), ('D102', 1)], USB_W)
    rt('USB_DM', [('D102', 3), (13.95, 74.05), (14.61, 74.71), (14.61, 78.32), ('R206', 1)], USB_W)
    rt('USB_DP', [('D102', 1), (13.3, 75.95), (14.07, 75.18), (14.25, 75.36), (14.25, 78.96), ('R205', 1)], USB_W)
    rt('USB_DM_MCU', [('R206', 2), (16.05, 78.5), (16.3, 78.75), ('U201', 58)], USB_W)
    rt('USB_DP_MCU', [('R205', 2), (16.05, 79.5), (16.3, 79.25), ('U201', 59)], USB_W)
    # 3V3D from the MCU side to the logic side: L4 through the gate under TAP_VU
    rt('3V3D', [(23.0, 77.4), (23.0, 87.0), (24.17, 88.17), (56.0, 88.17)], 0.5, 'B')
    return r


# (net, x, y) signal vias belonging to the hand routing
SIGNAL_VIAS = [('BYP_LINE', 31.35, 54.4), ('BYP_LINE', 27.0, 55.55),
               ('GND', 32.0, 56.4), ('GND', 28.5, 56.4), ('GND', 23.4, 58.85), ('3V3D', 25.4, 57.7),
               ('SEL_CTL', 25.4, 60.0), ('SW_CTL', 30.5, 57.85), ('3V3D', 29.95, 56.9), ('SW_CTL', 26.9, 57.35),
               ('3V3D', 33.75, 56.95), ('+5V', 11.5, 75.0), ('GND', 13.4, 75.0),
               ('3V3D', 23.0, 77.4), ('3V3D', 56.0, 88.17)]
# 0.45 / 0.2 mm vias (JLC minimum) under the PE4239 bodies (0.65 mm between the pad rows)
SMALL_VIAS = {(32.0, 56.4), (28.5, 56.4), (23.4, 58.85)}

# ---------------------------------------------------------------- crossings under RF (L4 only, DC / static nets)
# Both strips span the board and the tap lines join them, so the RF copper cuts the board into closed areas:
# DC and control lines cannot avoid crossing. They do so only here, on L4, with L3 ground and L2 between them
# and the L1 line. No clock, data, I2C, USB, SWD, crystal or LPF-select net is in this list.
GATE_NETS = {
    '3V3D', '3V3A', '+5V', '+5V_SW', '+5V_RF', 'GND',
    'OUT_HF', 'V_REF', 'REF_HF', 'CMP_HF_N', 'CMP_HF_MON', 'CMP_N_MCU', 'CMP_VU_MON',
    'CTL1', 'CTL2', 'CTL1_MCU', 'CTL2_MCU', 'FWD_HF_ADC', 'FWD_VU_ADC', 'REV_HF_ADC', 'PTT_RAW',
    'LED_ST', 'LED_SPARE', 'TX_HOLD_N',
    'LNA_EN', 'BYP_SEL', 'SEL_LITE', 'SEL_CTL', 'SW_CTL', 'RLY_COIL', 'RLY_CLOSE',
}
# SMA launches: L2 is cut under the centre pad, so L3 is the reference there. Nothing but ground on L3 / L4 and no
# signal via within LAUNCH_KEEP of the centre pad.
LAUNCHES = ['J301', 'J302', 'J401', 'J402', 'J403', 'J404', 'J801', 'J1001']
LAUNCH_KEEP = 1.5
# (name, x0, y0, x1, y1): the part of an RF line inside the box may be crossed
GATES = [
    ('G1 TAP_HF upper', 49.0, 34.5, 55.0, 40.5),
    ('G2 TAP_HF switch', 49.0, 52.6, 55.0, 55.4),
    ('G3 TAP_VU', 39.0, 73.5, 44.0, 90.0),
    ('G4 SDR chain east', 34.5, 55.5, 39.5, 61.0),
    ('G5 SDR chain relay', 13.2, 57.2, 16.8, 61.8),
    ('G6 RXANT', 13.0, 39.8, 18.0, 44.2),
]

# Plane cut-outs under pads: (ref, pad numbers, inner layers)
# R401: VU tap termination, L2 + L3 (sim/vu section 3). SMA centre pads: L2 only, so that the 1.2 mm launch pad
# refers to L3 (sim/vu/REVIEW-em3d-vs-qs.md rule 6); the 50 ohm coupon has the same launch and can verify it.
CUTOUTS = [('R401', ('1', '2'), ('In1.Cu', 'In2.Cu'))] + [
    (r, ('1',), ('In1.Cu',)) for r in ('J301', 'J302', 'J401', 'J402', 'J403', 'J404', 'J801', 'J1001')]

# L2 void under the HF through line (keepout zone on In1.Cu, whole board width: the SMA cut-outs under J301 / J302
# merge with it); L3 stays solid ground and L3 / L4 carry nothing foreign inside the same corridor.
HF_VOID = (0.0, Y_HF - HF_HALF, W, Y_HF + HF_HALF)
# the same for the VU through path outside the coupled section: from the SMA launches to the step into the narrow line
VU_HALF = VU_W / 2 + VU_KEEP
VU_VOIDS = [(0.0, Y_VU - VU_HALF, VU_XL[1], Y_VU + VU_HALF), (VU_XR[0], Y_VU - VU_HALF, W, Y_VU + VU_HALF)]

# routes that get a ground-via fence (short net names)
FENCED = ['RADIO_HF', 'ANT_HF', 'ANT_HF_J', 'LINK_HF', 'TAP_HF', 'ANT_VU', 'RADIO_VU', 'RADIO_VU_J', 'TAP_VU',
          'FWD_VU', 'COUPON', 'RF3_IN', 'RXANT_IN', 'RXANT_SW', 'RXOUT_RAW', 'RXOUT', 'LITE_RF', 'RXOUT_SDR',
          'FS_NODE', 'SDR_OUT', 'SWA_LNA', 'LNA_IN', 'LNA_OUT', 'SWB_LNA']
# extra fence line between the two strips and the core (x0, y, x1)
STRIP_FENCES = [(12.0, 41.0 - 0.6, 30.0), (60.0, 90.4, 76.0)]

# L1 pour kept off the coupled section: 1.05 mm outside both lines (the simulated geometry has no coplanar ground)
CPL_POUR_KEEPOUT = (CPL_X0, CPL_YT - 0.1685 - 1.05, CPL_X1, Y_VU + 0.1685 + 1.05)

# areas of L3 filled with 3V3D (the rest of L3 is ground). Neither lies under an RF line.
# The MCU-side area stops short of the MCU's right and lower pin rows: L3 there carries the signals that
# escape towards J1101.
V33_POLYS = [[(15.0, 72.5), (27.0, 72.5), (27.0, 82.5), (15.0, 82.5)],
             [(54.5, 36.0), (75.5, 36.0), (88.5, 49.0), (88.5, 89.0), (54.5, 89.0)]]

TEXTS = [('RADIO HF', 11.0, 5.2), ('ANT HF', 89.0, 5.2), ('RX ANT', 5.0, 48.2), ('SDR', 3.0, 53.3),
         ('ANT VU', 11.0, 97.8), ('RADIO VU', 80.0, 98.0), ('COUPON 50R', 90.0, 27.5),
         ('TX', 55.8, 33.8), ('ST', 61.5, 33.8), ('PTT', 68.0, 16.3), ('BOOT', 9.0, 82.1),
         ('rig-iq rev 0.7 draft  KN4KYD', 55.0, 97.8), ('FIT 0R LINKS', 84.0, 13.6), ('HF R307  VU R309', 84.0, 15.2),
         ('D4 R307+R309', 84.0, 16.8), ('D1 R306+R308', 84.0, 18.4)]
