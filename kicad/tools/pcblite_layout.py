"""Floorplan and hand routes of the rig-iq Lite / Lite-Wide daughterboard.

Board-local mm, origin top-left, y down, seen from the top. J1 pin 1 and H1-H3 follow
docs/spec/lite-header-pinout.md (main board J1101 pin 1 at (39.4, 61.5) = (9.9, 25.7) here).
Signal flow: J2 -> pad -> LPF bank (left to right) -> mixer (top right) -> baseband (down the right side)
-> ADC (bottom) -> J1 (left). The module also carries the names pcb07_gen expects of a layout module.
"""
from pcblite_placed import PLACED

W, H = 59.0, 54.7
PIN1 = (9.9, 25.7)
HOLES = {'H1': (3.5, 2.7), 'H2': (55.5, 2.7), 'H3': (55.5, 44.2)}      # = H1101 / H1102 / H1103
HOLE_KEEP = 2.75                                                        # M2.5 screw head and standoff
FIDUCIALS = [(1.6, 52.9), (57.4, 52.9), (1.6, 26.5)]
FIDUCIALS_B = [(1.6, 52.9), (57.4, 52.9), (1.6, 26.5)]                 # second side of Lite-Wide (N6)
W_TRACK = 0.34                                                          # 50 ohm over L2

# ------------------------------------------------------------------ nets
RF_NETS = {'LITE_RF', 'Net-(D301-K1{slash}A2)', 'LPF_IN', 'LPF_OUT', 'Net-(C305-Pad2)', 'Net-(C306-Pad1)',
           'QSD_IN'}
for _n in (0, 1, 2, 3, 4, 6):
    RF_NETS |= {f'LPF{_n}_IN', f'LPF{_n}_OUT'}
for _d in (0, 1, 2, 3, 4, 5):
    RF_NETS |= {f'Net-(C4{_d}2-Pad1)', f'Net-(C4{_d}3-Pad1)'}
LO_NETS = {'SI_CLK0', 'LO4F', 'LO_Y1', 'LO_Y2', 'LO_S0', 'LO_S1', 'Q1', 'Q2'}
KEEP_NETS = RF_NETS | LO_NETS                                           # nothing foreign on L3 / L4 below them
POWER_NETS = {'+5V_L', '3V3A', '3V3_QSD', '3V3_LO', '3V3_ADC', 'AVDD_A', 'VOPA', 'V_BOOST', 'V5_PRE', 'VCC25',
              'BOOST_SW'}

# ------------------------------------------------------------------ names pcb07_gen expects
# U5 pins 20 to 24 beside C714: (pin, net, via x), staggered by hand (the automatic escape boxes three of them in)
U5_LEFT = (('20', 'ADC_PDN', 35.45), ('21', 'AK_PW0', 35.8), ('22', 'AK_PW1', 35.45), ('23', 'AK_PW2', 34.7),
           ('24', 'AK_MSN', 35.45))
U5_LEFT_Y = {'20': 47.25, '21': 47.75, '22': 48.25, '23': 48.75, '24': 49.25}
SMALL_VIAS = {(x, U5_LEFT_Y[p]) for p, _, x in U5_LEFT} | {(33.3, 51.1), (6.75, 10.2)}
CPL_X0, CPL_X1, CPL_YM, CPL_YT = -60.0, -59.0, -60.0, -60.0             # the main board's coupler: none here
Y_VU = 1000.0
V33_POLYS = []
RF_KEEP = 0.65
LAUNCHES = ['J2']
LAUNCH_KEEP = 1.5
STRIP_FENCES = []
# static DC lines that may cross under RF on L4 only (L2 and L3 between); L3 stays closed there
GATES = [('rf bank', 0.5, 0.5, 58.5, 27.0), ('baseband', 40.0, 20.0, 58.7, 54.4), ('wide filter', 11.5, 24.0, 45.0, 54.4)]
GATE_NETS = {'LPF_S0', 'LPF_S1', 'LPF_OEA_N', 'LPF_OEB_N', '3V3_QSD', '3V3_LO', 'VREF_Q', 'CAL_EN'}
# audio-rate analog and its rails: may pass on L4 below the LO lines beside the baseband
GATE_NETS |= {'VOPA', 'VCOM', 'VCM_W', 'LEG_P0', 'LEG_P1', 'LEG_P2', 'LEG_P3'}
GATE_NETS |= {f'W{s}_P{n}' for s in (2, 3) for n in range(4)}
GATE_NETS |= {f'Net-(C8{d}{k}-Pad1)' for d in range(4) for k in (1, 4)}
GATE_NETS |= {f'Net-(U{u}{c}-+)' for u in (17, 18, 19, 20) for c in 'AB'}
GATE_NETS |= {'W_AP', 'W_AN', 'W_BP', 'W_BN'}
# no foreign track or via on L3 / L4 under the mixer
MIXER_BOX = (45.8, 8.6, 52.2, 16.8)

# ------------------------------------------------------------------ fixed placement: ref -> (x, y, angle[, 'B'])
FIXED = {
    'J1': (PIN1[0], PIN1[1], 180, 'B'),
    'J2': (3.0, 9.5, 180),
    # input pad, clamp, coupling
    'R301': (6.575, 12.77, 180), 'R302': (7.4, 15.4, 270), 'R303': (8.9, 15.4, 270), 'R304': (6.575, 17.66, 180),
    'D301': (6.46, 20.12, 0), 'C301': (7.4, 22.76, 270),
    # muxes
    'U1': (12.5, 12.5, 90), 'U15': (45.0, 12.5, 90),
    'U11': (15.5, 25.6, 270), 'R305': (18.0, 24.575, 270),
    # LPF output -> mixer
    'C305': (49.9, 6.5, 0), 'R310': (52.35, 6.5, 0), 'R309': (52.55, 8.1, 0), 'C306': (55.9, 6.5, 0),
    'R308': (51.0, 4.25, 90), 'R311': (55.65, 8.1, 0),
    'U2': (52.8, 13.3, 90), 'R502': (57.6, 18.425, 270), 'TP501': (57.6, 12.0, 0), 'R501': (56.35, 14.55, 270),
    'C505': (51.0, 20.475, 270), 'C504': (52.6, 20.475, 270), 'C503': (54.2, 20.475, 270),
    'C502': (55.8, 20.475, 270),
    # LO
    'Y1': (15.9, 31.0, 0), 'U7': (21.6, 31.0, 0), 'U9': (26.85, 31.8, 0), 'U8': (31.8, 31.5, 0),
    'U10': (38.5, 30.9, 180), 'R908': (43.3, 31.225, 0), 'R909': (43.3, 29.275, 0), 'R910': (43.3, 32.3, 0),
    'R911': (43.3, 28.2, 0), 'R901': (26.0, 29.4, 0), 'R902': (26.0, 28.3, 0), 'X1': (15.9, 35.8, 0),
    'U14': (28.4, 36.6, 0), 'U16': (22.5, 42.0, 0),
    # baseband: U3 = I (P0 / P3), U4 = Q (P2 / P1), identical cells 5.55 mm apart
    'U3': (48.75, 34.65, 90), 'U4': (55.7, 34.65, 90),
    'C641': (46.35, 30.22, 180), 'C643': (52.25, 31.9, 90),
    # LO bench hooks next to their nets
    'R912': (33.8, 34.6, 270), 'TP904': (33.8, 36.62, 0), 'R913': (31.9, 34.6, 270), 'TP905': (31.7, 36.62, 0),
    'TP906': (35.9, 36.5, 0), 'R905': (30.2, 27.6, 90), 'TP901': (30.2, 25.1, 0),
    'TP902': (43.2, 35.2, 0), 'TP903': (42.9, 26.4, 0), 'R903': (25.0, 34.5, 270), 'R904': (23.0, 34.4, 270),
    # AK5552 and its input networks: I (right) and Q (above) are the same arrangement
    'U5': (40.0, 46.5, 270), 'C705': (47.9, 44.4, 90), 'C706': (42.5, 39.55, 270),
    'R701': (50.4, 45.85, 180), 'R702': (50.4, 42.95, 180), 'R703': (44.9, 38.55, 180), 'R704': (44.9, 41.45, 180),
    'R728': (36.5, 52.9, 270), 'R730': (37.75, 52.9, 270), 'R729': (39.0, 52.9, 270),
    'X2': (31.6, 44.8, 0),
    # bench hooks for MCLK, BICK, LRCK, SDTO next to their sources
    'TP703': (33.2, 41.9, 0), 'TP704': (34.4, 52.9, 0), 'TP707': (32.2, 52.9, 0), 'TP708': (30.0, 52.9, 0),
    # 5 V boost (bottom left, far from the mixer) and analog LDO next to the ADC side
    'L201': (15.0, 45.6, 0), 'U12': (15.0, 48.8, 0), 'U13': (22.0, 49.5, 0),
    # Lite-Wide (bottom side): anti-alias stages under the baseband, AD7380 next to the 33 ohm resistors
    'U17': (45.5, 30.5, 90, 'B'), 'U18': (28.0, 30.5, 90, 'B'), 'U19': (28.0, 39.0, 90, 'B'),
    'U20': (18.0, 39.0, 90, 'B'),
    # AD7380 series resistors in a row above its inputs; AK5552 straps of pins 32-36 under their pins
    'R833': (28.9, 45.9, 270, 'B'), 'R823': (29.9, 45.9, 270, 'B'), 'R813': (30.9, 45.9, 270, 'B'),
    'R803': (32.4, 45.9, 270, 'B'),
    'R719': (40.45, 53.4, 270), 'R720': (41.55, 53.4, 270), 'R721': (42.65, 53.4, 270), 'R722': (43.75, 53.4, 270), 'U6': (31.4, 49.6, 0, 'B'),
}

# I / Q cells: offsets from the op-amp centre. Section A (pins 1-3) below, section B (pins 5-7) above.
_CELL_A = (('C603', -1.27, 4.17, 180), ('C602', 0.88, 4.17, 0), ('R603', -1.55, 5.6, 90), ('R602', -0.55, 5.6, 90),
           ('R601', 0.85, 5.6, 270), ('C601', 2.55, 5.6, 90))
_CELL_B = (('C603', 0.0, -4.17, 180), ('C602', 1.84, -4.17, 0), ('R603', -0.28, -5.6, 270), ('R602', 0.92, -5.6, 270),
           ('R601', 2.1, -5.6, 90), ('C601', -1.7, -6.7, 270))
for _op, _a, _b in (('U3', 0, 10), ('U4', 20, 30)):
    _x, _y = FIXED[_op][0], FIXED[_op][1]
    for _cell, _off in ((_CELL_A, _a), (_CELL_B, _b)):
        for _ref, _dx, _dy, _ang in _cell:
            _name = _ref[0] + str(int(_ref[1:]) + _off)
            FIXED[_name] = (round(_x + _dx, 3), round(_y + _dy, 3), _ang)

# ------------------------------------------------------------------ LPF columns
# name: (x, y bottom (IN), y top (OUT), L refs from IN, caps C1 C2 C3 C4, +1 if the bus comes from the left)
COLUMNS = {
    'LPF1': (16.65, 19.1, 5.9, ('L411', 'L412', 'L413'), ('C411', 'C412', 'C413', 'C414'), 1),
    'LPF2': (21.05, 20.2, 4.8, ('L421', 'L422', 'L423'), ('C421', 'C422', 'C423', 'C424'), 1),
    'LPF3': (25.45, 21.3, 3.7, ('L441', 'L442', 'L443'), ('C441', 'C442', 'C443', 'C444'), 1),
    'LPF6': (29.05, 22.0, 3.0, ('L451', 'L452', 'L453'), ('C451', 'C452', 'C453', 'C454'), 1),
    'LPF0': (33.45, 20.2, 4.8, ('L401', 'L402', 'L403'), ('C401', 'C402', 'C403', 'C404'), -1),
    'LPF4': (37.45, 19.1, 5.9, ('L431', 'L432', 'L433'), ('C431', 'C432', 'C433', 'C434'), -1),
}
CAP_X = 2.1                                    # internal shunt capacitors sit this far right of the column


def column_nodes(yb, yt):
    p = (yb - yt - 1.5) / 3
    return p, yb - 0.75 - p, yb - 0.75 - 2 * p


for _name, (_x, _yb, _yt, _ls, _cs, _side) in COLUMNS.items():
    _p, _ya, _yc = column_nodes(_yb, _yt)
    for _k, _l in enumerate(_ls):
        FIXED[_l] = (_x, round(_yb - 0.75 - _p * (_k + 0.5), 3), 90)
    _half = 0.48 if _cs[0] in ('C441', 'C451') else 0.775      # 0402 or 0603 end capacitor
    _half4 = 0.48 if _cs[3] in ('C444', 'C454') else 0.775
    FIXED[_cs[0]] = (round(_x + _side * _half, 3), _yb, 0 if _side > 0 else 180)
    FIXED[_cs[3]] = (round(_x + _side * _half4, 3), _yt, 0 if _side > 0 else 180)
    FIXED[_cs[1]] = (round(_x + CAP_X, 3), round(_ya + 0.775, 3), 270)
    FIXED[_cs[2]] = (round(_x + CAP_X, 3), round(_yc - 0.775, 3), 90)
    if _name == 'LPF2':
        FIXED['C425'] = (round(_x + CAP_X, 3), round((_ya + _yc) / 2, 3), 90)

# ------------------------------------------------------------------ placement
# The first draft placed most parts automatically; those positions are now frozen in pcblite_placed.py.
FIXED = {**PLACED, **FIXED}
# review fixes (docs/reviews/2026-12-08-lite-layout-review.md): ref -> new position
MOVES = {
    # M1: the mixer's own 100 nF at its VCC pins
    'C501': (49.3, 10.4, 90),
    # M2: VREF_Q bypass under the sampling capacitors, bulk 10 uF where it was
    'C218': (53.4, 23.45, 270), 'C217': (44.55, 21.3, 180), 'TP504': (51.4, 23.75, 0),
    # M3: AD7380 reference, regulator and supply capacitors at their pins
    'C843': (34.0, 47.0, 90, 'B'), 'C844': (34.25, 51.4, 270, 'B'), 'C845': (27.8, 49.35, 180, 'B'),
    'C847': (27.8, 47.85, 180, 'B'), 'C848': (27.75, 51.05, 180, 'B'), 'C846': (25.5, 49.75, 90, 'B'),
    # N1: decoupling at the pins
    'C909': (35.8, 34.4, 0), 'C908': (28.1, 28.62, 90),
    'C709': (42.05, 41.48, 90), 'C706': (42.5, 38.2, 270), 'TP902': (43.2, 34.8, 0),
    'C714': (33.85, 47.05, 180),
    'TP906': (35.85, 36.5, 0),
    'C304': (23.0, 33.5, 0), 'C904': (19.8, 33.9, 180), 'R904': (23.0, 35.2, 270),
    'C853': (29.75, 26.0, 180, 'B'),
    # M3: AD7380 test points at their nets (they ended 14 to 20 mm away: long stubs on ADC inputs)
    'C833': (27.0, 43.95, 90, 'B'), 'TP802': (25.3, 46.5, 0, 'B'), 'TP803': (31.72, 40.0, 0, 'B'),
    'C822': (33.65, 38.75, PLACED['C822'][2], 'B'),
    'TP804': (27.35, 46.0, 0, 'B'),
}
FIXED.update(MOVES)
# draft C (M3): the whole Lite-Wide filter and ADC input network re-placed as one chain above U6.
# Stage 1 (U17 = I, U19 = Q) at the top, stage 2 (U18, U20) below it, then the 33 ohm / C network at the AD7380.
WIDE_C = {
    'C801': (38.45, 27.7, 270, 'B'), 'C802': (41.65, 26.3, 0, 'B'), 'C803': (32.25, 42.45, 180, 'B'),
    'C804': (38.05, 37.85, 270, 'B'), 'C805': (40.1, 34.75, 270, 'B'), 'C811': (42.4, 24.05, 270, 'B'),
    'C812': (46.55, 23.55, 0, 'B'), 'C813': (33.45, 44.0, 180, 'B'), 'C814': (44.8, 36.8, 180, 'B'),
    'C815': (50.95, 32.9, 0, 'B'), 'C821': (32.45, 25.3, 180, 'B'), 'C822': (32.3, 28.1, 270, 'B'),
    'C823': (31.35, 46.25, 90, 'B'), 'C824': (29.0, 35.75, 180, 'B'), 'C825': (33.65, 37.15, 0, 'B'),
    'C831': (23.15, 31.7, 0, 'B'), 'C832': (22.75, 29.85, 270, 'B'), 'C833': (24.95, 45.05, 180, 'B'),
    'C834': (19.95, 41.2, 0, 'B'), 'C835': (22.35, 43.7, 270, 'B'), 'C841': (32.7, 45.8, 270, 'B'),
    'C842': (30.2, 46.25, 270, 'B'), 'C851': (52.2, 28.95, 0, 'B'), 'C852': (51.7, 31.1, 0, 'B'),
    'C853': (47.55, 37.65, 270, 'B'), 'C854': (49.55, 37.3, 270, 'B'), 'C855': (23.95, 24.0, 180, 'B'),
    'C856': (20.05, 24.4, 180, 'B'), 'C857': (22.65, 37.35, 90, 'B'), 'C858': (19.9, 38.2, 180, 'B'),
    'R801': (37.85, 25.25, 270, 'B'), 'R802': (39.8, 26.6, 90, 'B'), 'R803': (34.4, 40.1, 180, 'B'),
    'R804': (39.8, 28.6, 270, 'B'), 'R805': (38.8, 35.15, 90, 'B'), 'R811': (40.6, 23.65, 0, 'B'),
    'R812': (44.2, 23.45, 0, 'B'), 'R813': (37.75, 40.7, 180, 'B'), 'R814': (49.25, 31.15, 270, 'B'),
    'R815': (49.2, 33.4, 90, 'B'), 'R821': (32.8, 23.7, 0, 'B'), 'R822': (33.5, 27.15, 270, 'B'),
    'R823': (30.25, 44.4, 270, 'B'), 'R824': (29.25, 32.0, 270, 'B'), 'R825': (31.85, 36.7, 270, 'B'),
    'R831': (20.0, 30.45, 270, 'B'), 'R832': (21.4, 30.3, 90, 'B'), 'R833': (26.75, 44.6, 270, 'B'),
    'R834': (20.75, 34.9, 270, 'B'), 'R835': (19.95, 42.9, 0, 'B'), 'TP801': (32.45, 40.55, 0, 'B'),
    'TP802': (35.2, 42.0, 90, 'B'), 'TP803': (28.45, 45.9, 90, 'B'), 'TP804': (25.2, 46.95, 0, 'B'),
    'U17': (46.65, 27.25, 0, 'B'), 'U18': (44.65, 33.15, 0, 'B'), 'U19': (27.3, 27.55, 180, 'B'),
    'U20': (27.25, 40.55, 180, 'B'),
}
FIXED.update(WIDE_C)
FIXED['C844'] = (34.27, 50.8, 270, 'B')                    # REFIO within 1.5 mm of pin 11
# draft E (review 2 N1): the U17B Sallen-Key leaves the corridor under the LO selects (x 43.9 to 44.65)
FIXED.update({'R811': (45.9, 22.35, 0, 'B'), 'C812': (45.9, 24.05, 180, 'B'), 'R812': (47.35, 23.6, 270, 'B'),
              'C811': (48.35, 23.6, 270, 'B')})
WIDE_PLACED = set(WIDE_C) | {'C843', 'C844', 'C845', 'C846', 'C847', 'C848'}

AUTO = [# parts that made room for the fixes
        ((40.5, 36.2), ['C704'], 'F'), ((38.5, 36.2), ['C703'], 'F'), ((47.5, 24.5), ['C644'], 'F')]
for _r in ('C703', 'C704', 'C644'):
    del FIXED[_r]


GAP_B = 0.45                   # the bottom side has room
GAP = 0.12                     # extra space around automatically placed parts
TIGHT = {f'TP{n}' for n in range(100, 1000)}# parts allowed to abut their neighbours
NO_AUTO = (10.2, 1.0, 41.8, 22.9)                  # the filter bank: nothing is placed there automatically
ESCAPE = {'U5': 1.1, 'U6': 0.8, 'U7': 0.3, 'U10': 0.2, 'U16': 0.3}      # free ring for pin escape



# draft D: the RF section under the standard shield can (frame land x 5.25..53.75, y 0.2..24.7). The mixer and its
# parts move left under the frame, the input pad moves right of J2, a few parts leave the land.
CAN_D = {
    'J2': (2.2, 9.5, 180),
    # input pad, clamp, coupling: one column left of U1
    'R301': (8.2, 8.0, 90), 'R302': (7.44, 12.0, 270), 'R303': (8.9, 12.0, 270), 'R304': (7.44, 15.0, 270),
    'D301': (8.2, 18.45, 90), 'C301': (8.2, 21.32, 270),
    'U1': (12.4, 12.5, 90), 'C302': (10.1, 7.1, 90), 'U15': (43.15, 12.5, 90), 'C303': (42.0, 7.55, 0),
    # LPF output -> 3 dB pad option -> mixer
    'C305': (46.1, 3.95, 0), 'R310': (48.65, 3.95, 0), 'R309': (48.65, 2.45, 0), 'R308': (47.25, 5.45, 0),
    'R311': (49.5, 6.95, 270), 'C306': (51.05, 3.95, 0), 'TP501': (51.25, 7.45, 0),
    'U2': (49.0, 12.3, 90), 'C501': (47.2, 7.7, 0),
    'C505': (45.65, 18.7, 270), 'C504': (47.12, 18.7, 270), 'C503': (48.59, 18.7, 270), 'C502': (50.06, 18.7, 270),
    'R502': (51.55, 18.7, 270), 'C218': (47.855, 21.67, 270),
    # outside the can: right of it (DC only), and below it
    'R501': (56.0, 11.2, 0), 'C217': (55.9, 19.4, 0), 'R205': (55.9, 15.0, 90), 'R206': (57.5, 15.0, 90),
    'TP203': (2.5, 15.75, 0), 'TP504': (57.6, 21.6, 0), 'TP505': (45.9, 21.5, 0), 'C202': (4.55, 24.8, 90),
    'U11': (15.5, 26.75, 270), 'R305': (18.0, 26.75, 270), 'R906': (15.5, 28.7, 180),
    'TP901': (30.2, 25.45, 0), 'R905': (30.2, 27.95, 90),
}
FIXED.update(CAN_D)
# draft E (review 2 N5): VCOM bypass at the junction of the U3 / U4 non-inverting inputs
FIXED['C223'] = (52.4, 36.4, 270)
AUTO += [((20.5, 25.5), ['C204'], 'F'), ]
for _r in ('C204',):
    del FIXED[_r]

# ------------------------------------------------------------------ hand routes
def _lpf_routes():
    out = []
    for name, (x, yb, yt, ls, cs, side) in COLUMNS.items():
        p, ya, yc = column_nodes(yb, yt)
        na, nb = f'Net-(C{cs[1][1:]}-Pad1)', f'Net-(C{cs[2][1:]}-Pad1)'
        out += [(f'{name}_IN', 'F', W_TRACK, [(x, yb), (ls[0], '1')]),
                (na, 'F', W_TRACK, [(ls[0], '2'), (ls[1], '1')]),
                (nb, 'F', W_TRACK, [(ls[1], '2'), (ls[2], '1')]),
                (f'{name}_OUT', 'F', W_TRACK, [(ls[2], '2'), (x, yt)]),
                (na, 'F', W_TRACK, [(x, ya), (cs[1], '1')]),
                (nb, 'F', W_TRACK, [(x, yc), (cs[2], '1')])]
        if name == 'LPF2':
            out += [(na, 'F', W_TRACK, [(cs[1], '1'), ('C425', '1')]), (nb, 'F', W_TRACK, [(cs[2], '1'), ('C425', '2')])]
    return out


# mux pin -> (column, level): L-shaped buses, nested so that nothing crosses
_BUS = (('U1', '6', 'LPF1', 'IN'), ('U1', '10', 'LPF1', 'OUT'), ('U1', '5', 'LPF2', 'IN'), ('U1', '11', 'LPF2', 'OUT'),
        ('U1', '4', 'LPF3', 'IN'), ('U1', '12', 'LPF3', 'OUT'), ('U1', '3', 'LPF6', 'IN'), ('U1', '13', 'LPF6', 'OUT'),
        ('U15', '5', 'LPF4', 'IN'), ('U15', '11', 'LPF4', 'OUT'), ('U15', '6', 'LPF0', 'IN'),
        ('U15', '10', 'LPF0', 'OUT'))
IN_RUN, OUT_RUN = 22.75, 2.3     # inside the frame land (pcblite_can)
W_STRIP = 0.27                   # 50 ohm on L3 under the frame land (closed-form estimate)
# S1 gets a hairpin of this depth so that both LO select lines are equally long
S_HAIRPIN = 1.42


def routes(pos):
    """pos(ref, pad) -> (x, y). Returns (net, layer, width, [points]); a point is (x, y) or (ref, pad)."""
    t = W_TRACK
    r = _lpf_routes()
    for ref, pad, col, end in _BUS:
        x, yb, yt = COLUMNS[col][:3]
        px = pos(ref, pad)[0]
        y = yb if end == 'IN' else yt
        r.append((f'{col}_{end}', 'F', t, [(ref, pad), (px, y), (x, y)]))
    n_d = 'Net-(D301-K1{slash}A2)'
    r += [
        # J2 -> under the frame land on L3 -> pad -> clamp -> coupling capacitor
        ('LITE_RF', 'F', t, [('J2', '1'), (4.7, 9.5)]),
        ('LITE_RF', 'I', W_STRIP, [(4.7, 9.5), (7.3, 9.5)]),
        ('LITE_RF', 'F', t, [(7.3, 9.5), (8.2, 9.5), ('R301', '1')]),
        ('LITE_RF', 'F', t, [(7.3, 9.5), (7.44, 9.7), ('R302', '1')]),
        ('LITE_RF', 'F', t, [(8.2, 9.5), (8.9, 10.2), (8.9, 10.6), ('R303', '1')]),
        (n_d, 'F', t, [('R302', '2'), ('R304', '1')]),
        (n_d, 'F', t, [('R302', '2'), ('R303', '2'), (9.2, 13.13), (9.2, 15.9), (8.2, 16.9), ('D301', '3'),
                       ('C301', '1')]),
        # LPF_IN: along the bottom of the bank to U15; short L4 hop up to U1 (it crosses four buses)
        ('LPF_IN', 'F', t, [('C301', '2'), (8.2, 22.25), (8.7, IN_RUN), (14.25, IN_RUN), (15.5, IN_RUN), (18.0, IN_RUN),
                            (pos('U15', '7')[0], IN_RUN), ('U15', '7')]),
        # the detector / calibration tap leaves the can on L3
        ('LPF_IN', 'I', 0.2, [(15.5, IN_RUN), (15.5, TAP_Y)]),
        ('LPF_IN', 'F', 0.2, [(15.5, TAP_Y), ('U11', '2')]),
        ('LPF_IN', 'I', 0.2, [(18.0, IN_RUN), (18.0, TAP_Y)]),
        ('LPF_IN', 'F', 0.2, [(18.0, TAP_Y), ('R305', '1')]),
        ('LPF_IN', 'F', t, [('U1', '7'), (pos('U1', '7')[0], 16.6), (14.25, 17.0), (14.25, 17.5)]),
        ('LPF_IN', 'B', t, [(14.25, 17.5), (14.25, IN_RUN)]),
        # LPF_OUT: same on top
        ('LPF_OUT', 'F', t, [('U1', '9'), (pos('U1', '9')[0], 8.2), (14.85, 7.8), (14.85, 7.4)]),
        ('LPF_OUT', 'B', t, [(14.85, 7.4), (14.85, OUT_RUN)]),
        ('LPF_OUT', 'F', t, [(14.85, OUT_RUN), (pos('U15', '9')[0], OUT_RUN), (pos('U15', '9')[0], 3.95),
                             ('U15', '9')]),
        ('LPF_OUT', 'F', t, [(pos('U15', '9')[0], 3.95), ('C305', '1')]),
        # 3 dB pad option -> C306 -> mixer
        ('Net-(C305-Pad2)', 'F', t, [('C305', '2'), ('R310', '1')]),
        ('Net-(C305-Pad2)', 'F', t, [(47.2, 3.95), ('R309', '1')]),
        ('Net-(C305-Pad2)', 'F', t, [(47.2, 3.95), (46.82, 4.35), ('R308', '1')]),
        ('Net-(C306-Pad1)', 'F', t, [('R310', '2'), ('C306', '1')]),
        ('Net-(C306-Pad1)', 'F', t, [('R310', '2'), ('R309', '2')]),
        ('Net-(C306-Pad1)', 'F', t, [('R310', '2'), (49.5, 4.45), ('R311', '1')]),
        ('QSD_IN', 'F', t, [(51.86, 7.45), ('TP501', '1')]),
        ('QSD_IN', 'F', t, [('C306', '2'), (51.86, 4.28), (51.86, 7.45), (51.86, 16.2), (51.41, 16.65), (50.93, 16.65),
                            (50.625, 16.35), ('U2', '7')]),
        ('QSD_IN', 'F', t, [(51.86, 16.2), (51.86, 17.6), ('R502', '1')]),
    ]
    s0x, s1x, d = 44.15, 44.55, S_HAIRPIN
    y4 = pos('R908', '2')[1]
    r += [
        # LO: U10 -> 0 ohm selectors -> under the frame land on L3 -> mixer select pins (two vias each)
        ('LO_Y1', 'F', 0.2, [('U10', '4'), ('R908', '1')]),
        ('LO_Y2', 'F', 0.2, [('U10', '7'), ('R909', '1')]),
        ('LO_S0', 'F', 0.2, [('R909', '2'), (s0x, pos('R909', '2')[1]), (s0x, 27.2), (42.75, 25.8), (42.75, 25.3)]),
        ('LO_S0', 'I', 0.2, [(42.75, 25.3), (43.9, 24.15), (43.9, 14.75), (47.7, 10.95), (47.9, 10.95)]),
        ('LO_S0', 'F', 0.2, [(47.9, 10.95), (48.025, 10.7), ('U2', '14')]),
        ('LO_S0', 'F', 0.2, [('R909', '2'), ('R911', '2')]),
        ('LO_S1', 'F', 0.2, [('R908', '2'), (s1x, y4), (s1x, y4 + d), (s1x + 0.34, y4 + d), (s1x + 0.34, 26.4), (45.55, 25.75),
                             (45.55, 25.5)]),
        ('LO_S1', 'I', 0.2, [(45.55, 25.5), (44.65, 24.6), (44.65, 16.35), (44.8, 16.2), (46.3, 16.2)]),
        ('LO_S1', 'F', 0.2, [(46.3, 16.2), (46.45, 16.13), (47.15, 16.13), (47.375, 15.9), ('U2', '2')]),
        ('LO_S1', 'F', 0.2, [('R908', '2'), ('R910', '2')]),
        # Si5351 -> series resistors -> divider clocks
        ('SI_CLK0', 'F', 0.2, [('U7', '10'), (24.5, pos('U7', '10')[1]), ('R901', '1')]),
        ('SI_CLK0', 'F', 0.2, [(24.5, pos('U7', '10')[1]), (24.5, 28.3), ('R902', '1')]),
        ('LO4F', 'F', 0.2, [('R901', '2'), (27.15, 29.4), (27.15, 25.9), (29.05, 25.9), (29.05, 29.4),
                            (29.05, pos('U8', '1')[1]), ('U8', '1')]),
        ('LO4F', 'F', 0.2, [(29.05, 29.4), (32.3, 29.4), (32.3, pos('U8', '5')[1]), ('U8', '5')]),
        # quadrature to the select mux, both on L4 with two vias each
        ('Q1', 'F', 0.2, [('U8', '6'), ('U8', '7'), (34.45, pos('U8', '7')[1])]),
        ('Q1', 'B', 0.2, [(34.45, pos('U8', '7')[1]), (34.45, 33.9), (36.5, 33.9), (36.5, pos('U10', '2')[1]),
                          (39.9, pos('U10', '2')[1])]),
        ('Q1', 'F', 0.2, [(39.9, pos('U10', '2')[1]), ('U10', '2')]),
        ('Q2', 'F', 0.2, [('U8', '3'), (31.25, pos('U8', '3')[1])]),
        ('Q2', 'B', 0.2, [(31.25, pos('U8', '3')[1]), (31.9, pos('U8', '3')[1]), (33.15, pos('U10', '5')[1]),
                          (39.9, pos('U10', '5')[1])]),
        ('Q2', 'F', 0.2, [(39.9, pos('U10', '5')[1]), ('U10', '5')]),
    ]
    for k in ('9', '10', '11', '12', '13'):
        px = pos('U2', k)[0]
        r.append(('U2_UNUSED', 'F', 0.2, [('U2', k), (px, 10.75)]))
    r.append(('U2_UNUSED', 'F', 0.2, [(pos('U2', '13')[0], 10.75), (pos('U2', '9')[0], 10.75), (50.7, 11.2)]))
    r += [('U2_UNUSED', 'I', 0.2, [(50.7, 11.2), (54.5, 11.2)]), ('U2_UNUSED', 'F', 0.2, [(54.5, 11.2), ('R501', '1')])]
    # QSD nodes to the sampling capacitors: one via each above the capacitors, then L3 under the frame land
    r += [('P3', 'F', 0.2, [('U2', '3'), (48.025, 15.9), (47.6, 16.35), (45.9, 17.0), ('C505', '1')]),
          ('P2', 'F', 0.2, [('U2', '4'), (48.675, 16.15), (47.15, 17.1), ('C504', '1')]),
          ('P1', 'F', 0.2, [('U2', '5'), (49.325, 16.2), (48.59, 17.0), ('C503', '1')]),
          ('P0', 'F', 0.2, [('U2', '6'), (49.975, 16.9), (50.06, 17.0), ('C502', '1')])]
    # M2: the returns of the four sampling capacitors and C218 are one wide L1 island, no vias in any of them
    r += [('VREF_Q', 'F', 0.9, [('C505', '2'), ('C504', '2'), (47.855, 19.475), ('C503', '2'), ('C502', '2'),
                                ('R502', '2')]),
          ('VREF_Q', 'F', 0.9, [(47.855, 19.475), ('C218', '1')])]
    # M1: the mixer's supply. C501 pad -> both VCC pins; fed straight from C303 on L4 (outside the mixer box)
    r += [('3V3_QSD', 'F', 0.35, [('C501', '1'), (46.725, 8.6), ('U2', '16'), ('U2', '15')]),
          ('3V3_QSD', 'F', 0.35, [('C501', '1'), (46.3, 6.8)]),
          ('3V3_QSD', 'B', 0.35, [(46.3, 6.8), (45.55, 7.55), (40.4, 7.55)]),
          ('3V3_QSD', 'F', 0.35, [(40.4, 7.55), ('C303', '1')])]
    # sampling nodes under the wall and on to the coupling capacitors
    r += [
        ('P3', 'I', 0.2, [(45.9, 17.0), (45.9, 20.5), (45.9, 24.0), (46.4, 24.5), (46.4, 25.5)]),
        ('P3', 'F', 0.2, [(45.9, 20.5), ('TP505', '1')]),
        ('P3', 'F', 0.2, [(46.4, 25.5), (47.05, 26.15), ('C611', '1')]),
        ('P2', 'I', 0.2, [(47.15, 17.1), (47.12, 17.5), (47.12, 25.2)]),
        ('P2', 'F', 0.2, [(47.12, 25.2), (57.6, 25.2), (58.4, 26.0)]),
        ('P2', 'B', 0.2, [(58.4, 26.0), (58.4, 42.2)]),
        ('P2', 'F', 0.2, [(58.4, 42.2), ('C621', '1')]),
        ('P1', 'I', 0.2, [(48.59, 17.0), (49.29, 16.4), (50.4, 16.4), (50.9, 16.9), (50.9, 23.8), (53.1, 26.0),
                          (54.0, 26.0)]),
        ('P1', 'F', 0.2, [(54.0, 26.0), ('C631', '1')]),
        ('P0', 'I', 0.2, [(50.06, 17.0), (50.06, 24.76), (52.2, 26.9), (52.2, 40.35)]),
        ('P0', 'F', 0.2, [(52.2, 40.35), ('C601', '1')]),
    ]
    r += [
    # op-amp outputs to the ADC series resistors: I on L1, Q on L4 (it has to cross P0 on L3)
        ('LEG_P0', 'F', 0.2, [('U3', '1'), ('C603', '2'), ('R603', '2'), (46.55, 40.1), (46.55, 42.1)]),
        ('LEG_P0', 'B', 0.2, [(46.55, 42.1), (47.25, 42.8), (49.2, 42.8), (51.85, 45.45), (51.85, 45.85)]),
        ('LEG_P0', 'F', 0.2, [(51.85, 45.85), ('R701', '1')]),
        ('LEG_P3', 'F', 0.2, [('U3', '7'), (48.115, 34.2), (48.75, 35.4)]),
        ('LEG_P3', 'I', 0.2, [(48.75, 35.4), (48.75, 40.0), (51.7, 42.95), (51.9, 42.95)]),
        ('LEG_P3', 'F', 0.2, [(51.9, 42.95), ('R702', '1')]),
        ('LEG_P2', 'F', 0.2, [('U4', '1'), ('C623', '2'), (53.4, 39.55)]),
        ('LEG_P2', 'B', 0.2, [(53.4, 39.55), (47.2, 39.55), (46.2, 38.55)]),
        ('LEG_P2', 'F', 0.2, [(46.2, 38.55), ('R703', '1')]),
        ('LEG_P1', 'F', 0.2, [('U4', '7'), (55.065, 33.9), (55.7, 34.6)]),
        # y = 40.87: stays outside the 3.2 mm circle of H3 (N5)
        ('LEG_P1', 'B', 0.2, [(55.7, 34.6), (55.7, 40.37), (55.2, 40.87), (46.4, 40.87), (46.0, 41.27),
                              (46.0, 41.45)]),
        ('LEG_P1', 'F', 0.2, [(46.0, 41.45), ('R704', '1')]),
        # ADC inputs
        ('AIN1P', 'F', 0.2, [('R701', '2'), ('C705', '1'), (46.6, 45.85), (45.0, 44.25), ('U5', '47')]),
        ('AIN1N', 'F', 0.2, [('R702', '2'), ('C705', '2'), (46.4, 42.95), (45.6, 43.75), ('U5', '48')]),
        ('AIN2P', 'F', 0.2, [('R703', '2'), ('C706', '1'), (41.0, 38.0), (41.0, 39.2), (40.75, 39.45), ('U5', '5')]),
        ('AIN2N', 'F', 0.2, [('R704', '2'), ('C706', '2'), (41.6, 39.7), (41.25, 40.05), ('U5', '4')]),
        # N1: VREF 100 nF at pin 3
        ('VREFH', 'F', 0.2, [('U5', '3'), (41.75, 42.4), ('C709', '1')]),
        # N1: internal regulator capacitor at pin 19
        ('AK_VDD18', 'F', 0.2, [('U5', '19'), (34.9, 46.75), (34.6, 47.05), ('C714', '1')]),
        ('VREFH', 'F', 0.2, [('C709', '1'), (43.05, 41.96)]),
    ]
    r += [(net, 'F', 0.2, [('U5', pin), (x, U5_LEFT_Y[pin])]) for pin, net, x in U5_LEFT]
    # M3: AD7380 reference / regulator / supply pins straight to their capacitors, no vias
    r += [('AD_REGCAP', 'B', 0.2, [('U6', '3'), ('C845', '1')]),
          ('3V3_ADC', 'B', 0.2, [('U6', '4'), (29.4, 48.85), (29.1, 48.55), ('C847', '1')]),
          ('3V3_ADC', 'B', 0.2, [('U6', '2'), (29.4, 49.85), (29.1, 50.15), ('C848', '1')]),
          ('AD_REFCAP', 'B', 0.2, [('U6', '9'), (33.5, 48.85), (34.05, 48.3), ('C843', '1')]),
          ('AD_REFIO', 'B', 0.2, [('U6', '11'), (34.1, 49.85), ('C844', '1')]),
          ('ADC_CS', 'B', 0.2, [('U6', '12'), (33.3, 50.35), (33.3, 51.1)])]
    # M3: the 68 pF on W_BP shares the ground via of the one on W_AN (no room for its own beside X2)
    r += [('GND', 'B', 0.3, [('C823', '2'), (31.63, 44.774)])]
    # N1: decoupling straight from the pin to its capacitor
    r += [('GND', 'F', 0.3, [('C908', '2'), (28.1, 26.6)])]
    r += [('3V3_LO', 'F', 0.35, [('U10', '16'), ('C909', '1')]),
          ('3V3_LO', 'F', 0.25, [('U7', '7'), (22.6, 31.5), (22.23, 31.9), ('C304', '1')]),
          ('VCC25', 'F', 0.35, [('U9', '5'), ('C908', '1')])]
    return r


TAP_Y = 25.15                    # where the LPF_IN tap comes up outside the frame land
SIGNAL_VIAS = [
    ('LPF_IN', 14.25, 17.5), ('LPF_IN', 14.25, IN_RUN), ('LPF_OUT', 14.85, 7.4), ('LPF_OUT', 14.85, OUT_RUN),
    ('LITE_RF', 4.7, 9.5), ('LITE_RF', 7.3, 9.5), ('LPF_IN', 15.5, IN_RUN), ('LPF_IN', 15.5, TAP_Y),
    ('LPF_IN', 18.0, IN_RUN), ('LPF_IN', 18.0, TAP_Y),
    # the stripline under the frame land: ground on both sides at both ends
    ('GND', 4.7, 8.5), ('GND', 4.7, 10.5), ('GND', 7.1, 8.75), ('GND', 6.75, 10.2),
    ('LO_S0', 42.75, 25.3), ('LO_S0', 47.9, 10.95), ('LO_S1', 45.55, 25.5), ('LO_S1', 46.3, 16.2),
    ('U2_UNUSED', 50.7, 11.2), ('U2_UNUSED', 54.5, 11.2),
    ('P3', 45.9, 17.0), ('P3', 46.4, 25.5), ('P3', 45.9, 20.5), ('P2', 47.15, 17.1), ('P2', 47.12, 25.2), ('P2', 58.4, 26.0),
    ('P2', 58.4, 42.2), ('P1', 48.59, 17.0), ('P1', 54.0, 26.0), ('P0', 50.06, 17.0), ('P0', 52.2, 40.35),
    ('VREFH', 43.05, 41.96), ('GND', 28.1, 26.6), ('3V3_QSD', 46.3, 6.8),
    ('3V3_QSD', 40.4, 7.55),
    ('LEG_P2', 53.4, 39.55), ('LEG_P2', 46.2, 38.55), ('LEG_P1', 55.7, 34.6), ('LEG_P0', 46.55, 42.1), ('LEG_P0', 51.85, 45.85),
    ('LEG_P3', 48.75, 35.4), ('LEG_P3', 51.9, 42.95), ('LEG_P1', 46.0, 41.45),
]
SIGNAL_VIAS += [(net, x, U5_LEFT_Y[pin]) for pin, net, x in U5_LEFT] + [('ADC_CS', 33.3, 51.1)]
# vias whose position depends on pad positions: (net, x, ref, pad) -> y taken from the pad
PAD_VIAS = [('Q1', 34.45, 'U8', '7'), ('Q1', 39.9, 'U10', '2'), ('Q2', 31.25, 'U8', '3'), ('Q2', 39.9, 'U10', '5')]
# ground vias that must exist beside the two L4 hops
HOP_VIAS = [(14.25, 17.5), (14.85, 7.4), (14.85, OUT_RUN), (15.5, TAP_Y), (18.0, TAP_Y)]

# ------------------------------------------------------------------ keep-outs of the review fixes
H3_KEEP_B = 3.2                 # N5: no L4 copper but ground pour under the standoff of H3
# M3: under the AD7380 input network no digital line on L3 or L4 (the review's SPI / I2S coupling)
ADC_IN_BOX = (25.0, 41.0, 34.4, 48.0)
DIGITAL_NETS = {'ADC_CLK', 'ADC_D0', 'ADC_D1', 'ADC_CS', 'AD_SDOA', 'AD_SDOB', 'I2C_SCL', 'I2C_SDA', 'AK_BICK',
                'AK_LRCK', 'AK_SDTO', 'AK_MCLK', 'XO24_OUT', 'AK_TESTO', 'OVF'}
# M3: the Lite-Wide filter and ADC input nodes; no digital line within 0.5 mm of them on L3 / L4
W_NODES = {'W_AP', 'W_AN', 'W_BP', 'W_BN'} | {f'W{s}_P{n}' for s in (2, 3) for n in range(4)}
W_NODES |= {f'Net-(C8{d}{k}-Pad1)' for d in range(4) for k in (1, 4)}
W_NODES |= {f'Net-(U{u}{c}-+)' for u in (17, 18, 19, 20) for c in 'AB'}
# ADC pins with a hand-routed capacitor: no automatic escape via
ESCAPE_SKIP = {('U6', '2'), ('U6', '3'), ('U6', '4'), ('U6', '9'), ('U6', '11'), ('U5', '3'), ('U5', '19')}
ESCAPE_SKIP |= {('U5', p) for p, _, _ in U5_LEFT} | {('U6', '12')}
# draft B only: first-draft router copper thrown away (unused once output/route-cache.json is final)
REROUTE = {'3V3_QSD', 'W3_P2', 'W_BN', 'Net-(C804-Pad1)', 'AD_REGCAP', 'AD_REFCAP', 'AD_REFIO'}
WIDE_ONLY_WIDTH = {'3V3_QSD'}   # M1: never narrowed below the PWR class width
CONFINE = {}                    # net -> window it must be routed in; pcblite_wide.py fills it
FIRST = ['3V3_QSD', 'VREF_Q', 'W_AP', 'W_AN', 'W_BP', 'W_BN', 'W3_P2', 'W3_P1', 'W3_P3', 'W3_P0', 'W2_P0', 'W2_P1',
         'W2_P2', 'W2_P3'] + sorted(n for n in W_NODES if n.startswith('Net-')) + ['VOPA', '3V3_ADC']
