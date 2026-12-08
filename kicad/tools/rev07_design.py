"""rig-iq rev 0.7 main board: parts, pin-to-net map and assembly variants.

Single source for gen_rev07_sch.py. Spec: docs/spec/rev07-main-schematic-spec.md.
Deviations from the spec are explained in kicad/rig-iq-rev07/SCHEMATIC-REPORT.md.
"""

# ---------------------------------------------------------------- variants
RF_ALL = ('HF', 'VU', 'D4', 'D1')
HF = ('HF', 'D4', 'D1')          # HF strip fitted
VU = ('VU', 'D4', 'D1')          # VHF/UHF strip fitted
DUAL = ('D4', 'D1')

# KiCad variant name -> (RF configuration, product tier). The base schematic
# (no variant selected) equals D4.
RF_TEXT = {'HF': 'HF strip only', 'VU': 'VHF/UHF strip only', 'D4': 'Dual, four RF connectors',
           'D1': 'Dual, one-jack (RADIO-HF-link-VU-ANT)'}
TIER_TEXT = {'switch': ('', 'Switch tier'), 'lite': ('-Lite', 'Lite header (AK5552)'),
             'wide': ('-Wide', 'Lite header, Lite-Wide (AD7380)')}
VARIANTS = {
    rf + suffix: (rf, tier, '%s, %s' % (RF_TEXT[rf], text) + (' (= base)' if rf + suffix == 'D4' else ''))
    for tier, (suffix, text) in TIER_TEXT.items() for rf in RF_ALL
}
BASE_VARIANT = 'D4'

# tier tags:  all    - fitted in every tier (since layout fix round 1 this includes the LNA and its bypass)
#             switch - fitted only without the Lite option (unused at present)
#             lite   - Lite option (Lite and Lite-Wide)
#             ak     - Lite (AK5552) only
#             wide   - Lite-Wide (AD7380) only
#             ptt    - optional PTT/SEND input (never in a stock variant)
#             never  - DNP footprint / bench option
TIERS = {'all': ('switch', 'lite', 'wide'), 'switch': ('switch',), 'lite': ('lite', 'wide'),
         'ak': ('lite',), 'wide': ('wide',), 'ptt': (), 'never': ()}


def fitted(part, variant):
    rf, tier, _ = VARIANTS[variant]
    return rf in part.rf and tier in TIERS[part.tier]


class Part:
    def __init__(self, ref, lib, value, fp, pins, mpn='generic', lcsc='TBD', spec='',
                 rf=RF_ALL, tier='all', note='', bom=True, board=True, datasheet=''):
        self.ref, self.lib, self.value, self.fp, self.pins = ref, lib, value, fp, pins
        self.mpn, self.lcsc, self.spec = mpn, lcsc, spec
        self.rf, self.tier, self.note = tuple(rf), tier, note
        self.bom, self.board, self.datasheet = bom, board, datasheet


class Sheet:
    def __init__(self, name, title, groups, notes=(), flags=()):
        self.name, self.title, self.groups = name, title, groups
        self.notes, self.flags = list(notes), list(flags)


# ---------------------------------------------------------------- footprints
FP_R = {'0402': 'Resistor_SMD:R_0402_1005Metric', '0603': 'Resistor_SMD:R_0603_1608Metric',
        '0805': 'Resistor_SMD:R_0805_2012Metric', '1206': 'Resistor_SMD:R_1206_3216Metric',
        '2512': 'Resistor_SMD:R_2512_6332Metric'}
FP_C = {'0402': 'Capacitor_SMD:C_0402_1005Metric', '0603': 'Capacitor_SMD:C_0603_1608Metric',
        '0805': 'Capacitor_SMD:C_0805_2012Metric'}
FP_L0603 = 'Inductor_SMD:L_0603_1608Metric'
FP_SOT23 = 'Package_TO_SOT_SMD:SOT-23'
FP_SOT363 = 'Package_TO_SOT_SMD:SOT-363_SC-70-6'
FP_TP = 'TestPoint:TestPoint_Pad_D1.0mm'
FP_SMA = 'rig-iq:SMA_BWSMA-KE-P001_EdgeLaunch'

# LCSC numbers: from the rev 0.6 BOM, or looked up by value/package on 2026-12-07 (jlcsearch,
# JLC Basic where one exists). Stock changes: re-check before ordering. Others "TBD".
R_PARTS = {
    ('0402', '0R'): ('C17168', '0402WGF0000TCE'), ('0402', '10R'): ('C25077', '0402WGF100JTCE'),
    ('0402', '33R'): ('C25105', '0402WGF330JTCE'), ('0402', '100R'): ('C25076', '0402WGF1000TCE'),
    ('0402', '680R'): ('C25130', '0402WGF6800TCE'), ('0402', '1k'): ('C11702', '0402WGF1001TCE'),
    ('0402', '2.2k'): ('C25879', '0402WGF2201TCE'), ('0402', '5.1k'): ('C25905', '0402WGF5101TCE'),
    ('0402', '9.1k'): ('C4968', 'RTT029101FTH'), ('0402', '10k'): ('C25744', '0402WGF1002TCE'),
    ('0402', '49.9k'): ('C25897', '0402WGF4992TCE'), ('0402', '100k'): ('C25741', '0402WGF1003TCE'),
    ('0402', '470k'): ('C25790', '0402WGF4703TCE'), ('0402', '1M'): ('C26083', '0402WGF1004TCE'),
    ('0402', '2.2M'): ('C482136', 'CRCW04022M20FKED'),
    ('0603', '100k'): ('C25803', ''), ('0603', '49.9R'): ('C304761', ''), ('0603', '5.1k'): ('C23186', ''),
    ('0603', '2.2k'): ('C4190', ''), ('0603', '1k'): ('C22548', ''), ('0603', '510R'): ('C23193', '0603WAF5100T5E'),
    ('0805', '47R'): ('C17714', '0805W8F470JT5E'),
}
C_PARTS = {
    ('0402', '100nF'): ('C1525', 'CL05B104KO5NNNC'), ('0402', '100pF'): ('C1546', '0402CG101J500NT'),
    ('0402', '10nF'): ('C15195', 'CL05B103KB5NNNC'), ('0402', '15pF'): ('C1548', '0402CG150J500NT'),
    ('0402', '1nF'): ('C53547', '0402CG102J500NT'), ('0402', '1uF'): ('C52923', 'CL05A105KA5NQNC'),
    ('0402', '220nF'): ('C16772', 'CL05B224KO5NNNC'), ('0402', '24pF'): ('C22728', 'CL05C240JB5NNNC'),
    ('0402', '27pF'): ('C1557', '0402CG270J500NT'), ('0402', '47nF'): ('C726525', 'AC0402KRX7R8BB473'),
    ('0402', '68pF'): ('C14441', 'CL05C680JB5NNNC'),
    ('0603', '100nF'): ('C14663', ''), ('0603', '1nF'): ('C1588', ''), ('0603', '1uF'): ('C15849', ''),
    ('0603', '2.2uF'): ('C23630', 'CL10A225KO8NNNC'), ('0603', '4.7uF'): ('C19666', 'CL10A475KO8NNNC'),
    ('0805', '10uF'): ('C15850', 'CL21A106KAYNNNE'),
}


def _passive(table, size, value, kw):
    if 'lcsc' not in kw:
        lcsc, mpn = table.get((size, value.split()[0]), ('TBD', ''))
        kw['lcsc'] = lcsc
        if mpn:
            kw.setdefault('mpn', mpn)
    kw.setdefault('mpn', 'generic %s %s' % (value, size))


def R(ref, value, a, b, size='0402', **kw):
    _passive(R_PARTS, size, value, kw)
    return Part(ref, 'Device:R', value, FP_R[size], {'1': a, '2': b}, **kw)


def C(ref, value, a, b='GND', size='0402', **kw):
    _passive(C_PARTS, size, value, kw)
    return Part(ref, 'Device:C', value, FP_C[size], {'1': a, '2': b}, **kw)


L_PARTS = {'47nH': ('C98076', 'LQW18AN47NG00D'), '100nH': ('C98088', 'LQW18ANR10G00D'),
           '150nH': ('C113131', 'LQW18ANR15G00D'), '220nH': ('C77127', 'LQW18ANR22J00D')}


def L(ref, value, a, b, **kw):
    lcsc, mpn = L_PARTS.get(value, ('TBD', 'TBD (wire-wound 0603)'))
    return Part(ref, 'Device:L', value, FP_L0603, {'1': a, '2': b}, mpn=mpn, lcsc=lcsc, **kw)


def TP(ref, net, **kw):
    kw.setdefault('bom', False)
    return Part(ref, 'Connector:TestPoint', net, FP_TP, {'1': net}, mpn='n/a (pad)', lcsc='n/a', **kw)


def SMA(ref, value, net, **kw):
    return Part(ref, 'Connector:Conn_Coaxial', value, FP_SMA, {'1': net, '2': 'GND'},
                mpn='BWSMA-KE-P001', lcsc='C496550', **kw)


def LINK(ref, a, b, **kw):
    """0 ohm selector on a 100 W line. Pad 1 is the common pad: two selectors share it (never both fitted)."""
    return Part(ref, 'Device:R', '0R', 'rig-iq:R_1206_Selector', {'1': a, '2': b},
                mpn='HoLLR1206-1W-0R-1% (Milliohm metal alloy, 1 W)', lcsc='C2988666',
                note='carries full TX current; pad 1 shared with the other selector: fit only one of the two', **kw)


CONSIGN = 'CONSIGN OR SOURCE GLOBALLY (LCSC out of stock 2026-12-07)'


def SMS7621(ref, node, **kw):
    kw.setdefault('note', 'antiparallel pair node-GND (pins 1+2 tied). ' + CONSIGN)
    return Part(ref, 'rig-iq07:SMS7621-005LF', 'SMS7621-005LF', FP_SOT23,
                {'1': node, '2': node, '3': 'GND'}, mpn='SMS7621-005LF', lcsc='C74287', **kw)


def SMS7630(ref, a, k, **kw):
    kw.setdefault('note', 'POLARITY: package mark = ANODE on this part (opposite of the footprint cathode '
                          'bar); check placement rotation. ' + CONSIGN)
    return Part(ref, 'Device:D_Schottky', 'SMS7630-079LF', 'Diode_SMD:D_SOD-523', {'1': k, '2': a},
                mpn='SMS7630-079LF', lcsc='C4468530', **kw)


def BAT15x4(refs, node, **kw):
    """two antiparallel pairs of BAT15-03W from node to GND (pin 1 = cathode)"""
    kw.setdefault('note', '4 x BAT15-03W = 2 antiparallel pairs; place at one point. ' + CONSIGN)
    return [Part(ref, 'Device:D_Schottky', 'BAT15-03W', 'Diode_SMD:D_SOD-323',
                 {'1': node, '2': 'GND'} if i % 2 == 0 else {'1': 'GND', '2': node},
                 mpn='BAT15-03W E6327 (BAT1503WE6327HTSA1)', lcsc='C5310874', **kw)
            for i, ref in enumerate(refs)]


def PE4239(ref, rfc, rf1, rf2, ctrl, **kw):
    return Part(ref, 'rig-iq07:PE4239', 'PE4239', FP_SOT363,
                {'5': rfc, '1': rf1, '3': rf2, '4': ctrl, '6': '3V3D', '2': 'GND'},
                mpn='PE4239 (alt. PE4259-63, LCSC C470892)', **kw)


def TLV9002(ref, pins, **kw):
    return Part(ref, 'Amplifier_Operational:LM358', 'TLV9002',
                'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', pins, mpn='TLV9002IDR', lcsc='C398360',
                note='SOIC-8 NARROW body 3.9 mm (generic dual op-amp symbol)', **kw)


# ---------------------------------------------------------------- 1 power
power = Sheet('power', 'Power and USB', [
    ('USB-C input, protection', [
        Part('J101', 'Connector:USB_C_Receptacle_USB2.0_16P', 'USB-C',
             'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12',
             {'A4': 'VBUS', 'A9': 'VBUS', 'B4': 'VBUS', 'B9': 'VBUS', 'A5': 'CC1', 'B5': 'CC2',
              'A6': 'USB_DP', 'B6': 'USB_DP', 'A7': 'USB_DM', 'B7': 'USB_DM', 'A8': None, 'B8': None,
              'A1': 'GND', 'A12': 'GND', 'B1': 'GND', 'B12': 'GND', 'SH': 'GND'},
             mpn='TYPE-C-31-M-12', lcsc='C165948', spec='J1'),
        R('R101', '5.1k', 'CC1', 'GND', spec='R_CC1'),
        R('R102', '5.1k', 'CC2', 'GND', spec='R_CC2'),
        Part('F101', 'Device:Polyfuse', '0.5A hold PTC', 'Fuse:Fuse_1812_4532Metric',
             {'1': 'VBUS', '2': 'VBUS_F'}, mpn='MF-MSMF050-2', lcsc='C17313', spec='F1',
             note='1812 body (spec said 1206); hold current derates when warm'),
        Part('D101', 'Device:D_TVS', 'SMF5.0A', 'Diode_SMD:D_SMF', {'1': 'VBUS_F', '2': 'GND'},
             mpn='SMF5.0A', lcsc='C193402', spec='VBUS TVS',
             note='rev 0.6 part, fitted (spec: optional)'),
        Part('FB101', 'Device:FerriteBead', '220R@100MHz 2A', FP_L0603, {'1': 'VBUS_F', '2': '+5V'},
             mpn='BLM18PG221SN1D', lcsc='C80165', spec='FB1'),
        Part('D102', 'Power_Protection:USBLC6-2SC6', 'USBLC6-2SC6', 'Package_TO_SOT_SMD:SOT-23-6',
             {'1': 'USB_DP', '6': 'USB_DP', '3': 'USB_DM', '4': 'USB_DM', '2': 'GND', '5': '+5V'},
             mpn='USBLC6-2SC6', lcsc='C7519', spec='D_USB'),
    ]),
    ('3V3D and 3V3A LDOs', [
        C('C101', '2.2uF 10V', '+5V', size='0603', spec='C_IN1', note='USB inrush: <=10 uF direct on VBUS'),
        C('C102', '100nF', '+5V', spec='C_BYP'),
        Part('U101', 'Regulator_Linear:TPS7A20xxxDBV', 'TPS7A2033', 'Package_TO_SOT_SMD:SOT-23-5',
             {'1': '+5V', '2': 'GND', '3': '+5V', '4': None, '5': '3V3D'},
             mpn='TPS7A2033PDBVR', lcsc='C2862740', spec='U_LDO_D'),
        C('C103', '2.2uF 10V', '3V3D', size='0603', spec='C_OUT_D'),
        C('C104', '100nF', '3V3D'),
        C('C105', '2.2uF 10V', '+5V', size='0603', spec='C_IN1'),
        C('C106', '100nF', '+5V', spec='C_BYP'),
        Part('U102', 'Regulator_Linear:TPS7A20xxxDBV', 'TPS7A2033', 'Package_TO_SOT_SMD:SOT-23-5',
             {'1': '+5V', '2': 'GND', '3': '+5V', '4': None, '5': '3V3A'},
             mpn='TPS7A2033PDBVR', lcsc='C2862740', spec='U_LDO_A'),
        C('C107', '2.2uF 10V', '3V3A', size='0603', spec='C_OUT_A'),
        C('C108', '100nF', '3V3A'),
    ]),
    ('Soft-start switch for the LNA / Lite 5 V branches (USB inrush)', [
        Part('Q101', 'Transistor_FET:AO3401A', 'AO3401A', FP_SOT23,
             {'1': 'SS_G', '2': '+5V', '3': '+5V_SW'}, mpn='AO3401A', lcsc='C15127'),
        R('R103', '100k', 'SS_G', 'GND'),
        R('R104', '1M', '+5V', 'SS_G'),
        C('C113', '100nF', '+5V', 'SS_G', note='gate-source: keeps Q101 off at plug-in'),
        C('C114', '10nF', 'SS_G', '+5V_SW', note='gate-drain: sets the output slew rate'),
    ]),
    ('Filtered 5 V branches', [
        Part('FB102', 'Device:FerriteBead', '600R@100MHz', FP_L0603, {'1': '+5V_SW', '2': '+5V_RF'},
             mpn='BLM18KG601SN1D', lcsc='C85833', spec='FB2 (RF)'),
        C('C109', '10uF 10V', '+5V_RF', size='0805', spec='C_5V'),
        C('C110', '100nF', '+5V_RF', spec='C_5V'),
        Part('FB103', 'Device:FerriteBead', '600R@100MHz', FP_L0603, {'1': '+5V_SW', '2': '+5V_L'},
             mpn='BLM18KG601SN1D', lcsc='C85833', spec='FB2 (Lite)', tier='lite'),
        C('C111', '10uF 10V', '+5V_L', size='0805', spec='C_5V', tier='lite'),
        C('C112', '100nF', '+5V_L', spec='C_5V', tier='lite'),
    ]),
    ('Supply test points', [
        TP('TP101', '3V3D', spec='TP1'), TP('TP102', '3V3A', spec='TP2'), TP('TP103', '+5V', spec='TP3'),
        TP('TP104', 'GND', spec='TP14'), TP('TP105', 'GND', spec='TP14'), TP('TP106', 'GND', spec='TP14'),
    ]),
], flags=['+5V', 'GND'])

# ---------------------------------------------------------------- 2 MCU
MCU_PINS = {
    1: '3V3D', 2: None, 3: None, 4: None, 5: 'OSC_IN', 6: 'OSC_OUT', 7: 'NRST', 8: 'REV_HF_ADC',
    9: 'CFG_RX', 10: 'LITE_ID', 11: 'PTT_RAW', 12: 'GND', 13: 'VDDA', 14: 'CMP_N_MCU',
    15: 'CTL1_MCU', 16: 'CTL2_MCU', 17: 'RLY_CLOSE', 18: 'GND', 19: '3V3D', 20: 'FWD_HF_ADC',
    21: 'ADC_CLK_M', 22: 'ADC_D0_W', 23: 'FWD_VU_ADC', 24: 'LPF_S0', 25: 'LPF_S1', 26: 'ADC_CS',
    27: 'ADC_PDN', 28: 'BOOT1', 29: 'I2C_SCL', 30: 'I2C_SDA', 31: 'GND', 32: '3V3D',
    33: 'CMP_HF_MON', 34: 'ADC_CLK_S2', 35: 'CMP_VU_MON', 36: 'ADC_D1', 37: 'CFG_CW', 38: 'LNA_EN',
    39: 'LO_DIRECT', 40: 'CAL_EN', 41: 'MCO', 42: 'UART_TX', 43: 'UART_RX', 44: None, 45: None,
    46: 'SWDIO', 47: 'GND', 48: '3V3D', 49: 'SWCLK', 50: 'BYP_SEL', 51: 'LED_ST', 52: 'LED_SPARE',
    53: 'LPF_S2', 54: 'PD2_SPARE', 55: 'ADC_CLK_S3', 56: None, 57: 'ADC_D0_A', 58: 'USB_DM_MCU',
    59: 'USB_DP_MCU', 60: 'BOOT0', 61: 'SEL_LITE', 62: None, 63: 'GND', 64: '3V3D',
}

mcu = Sheet('mcu', 'MCU CH32V305RBT6', [
    ('MCU', [
        Part('U201', 'rig-iq07:CH32V305RBT6', 'CH32V305RBT6', 'Package_QFP:LQFP-64_10x10mm_P0.5mm',
             {str(k): v for k, v in MCU_PINS.items()}, mpn='CH32V305RBT6', lcsc='C5187529', spec='U1',
             note='CH32V305RCT6 is the drop-in with more SRAM'),
    ]),
    ('Decoupling', [
        C('C203', '100nF', '3V3D', spec='C_VDD (VBAT pin 1)'),
        C('C204', '100nF', '3V3D', spec='C_VDD (pin 19)'),
        C('C205', '100nF', '3V3D', spec='C_VDD (pin 32)'),
        C('C206', '100nF', '3V3D', spec='C_VDD (pin 48)'),
        C('C207', '100nF', '3V3D', spec='C_VDD (pin 64)'),
        C('C208', '4.7uF 10V', '3V3D', size='0603', spec='C_BULK'),
        C('C209', '10uF 10V', '3V3D', size='0805', spec='C_BULK'),
        R('R201', '10R', '3V3A', 'VDDA', spec='R_VDDA'),
        C('C210', '1uF', 'VDDA', spec='C_VDDA'),
        C('C211', '100nF', 'VDDA', spec='C_VDDA'),
    ]),
    ('Clock, reset, boot, SWD', [
        Part('Y201', 'Device:Crystal_GND24', '8MHz 12pF 20ppm', 'Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',
             {'1': 'OSC_IN', '3': 'OSC_OUT', '2': 'GND', '4': 'GND'}, mpn='X32258MOB4SI (YXC, CL 12 pF, ESR 180 ohm)', lcsc='C2682775', spec='Y1'),
        C('C201', '15pF C0G', 'OSC_IN', spec='C_Y1'),
        C('C202', '15pF C0G', 'OSC_OUT', spec='C_Y2'),
        R('R202', '10k', '3V3D', 'NRST', spec='R_NRST'),
        C('C212', '100nF', 'NRST', spec='R_NRST cap'),
        R('R203', '10k', 'BOOT0', 'GND', spec='R_BOOT0'),
        Part('SW201', 'Switch:SW_Push', 'BOOT', 'Button_Switch_SMD:SW_SPST_PTS810',
             {'1': '3V3D', '2': 'BOOT0'}, mpn='PTS810SJG250SMTRLFS', lcsc='C221895', spec='BOOT0 jumper',
             note='rev 0.6 button instead of the spec solder jumper'),
        R('R204', '10k', 'BOOT1', 'GND', spec='BOOT1 pull-down'),
        Part('J201', 'Connector_Generic:Conn_01x04', 'SWD', 'Connector_PinHeader_1.27mm:PinHeader_1x04_P1.27mm_Vertical',
             {'1': '3V3D', '2': 'SWDIO', '3': 'SWCLK', '4': 'GND'}, mpn='n/a (pads)', lcsc='n/a',
             spec='J_SWD', tier='never', bom=False),
    ]),
    ('USB series, I2C pull-ups, config, LEDs', [
        R('R205', '0R', 'USB_DP', 'USB_DP_MCU', spec='R_USB', note='fitted 0R (spec said DNP, which would open D+)'),
        R('R206', '0R', 'USB_DM', 'USB_DM_MCU', spec='R_USB'),
        R('R207', '2.2k', '3V3D', 'I2C_SCL', spec='I2C pull-up'),
        R('R208', '2.2k', '3V3D', 'I2C_SDA', spec='I2C pull-up'),
        Part('JP201', 'Jumper:SolderJumper_2_Open', 'RX_ANT', 'Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm',
             {'1': 'CFG_RX', '2': 'GND'}, mpn='n/a', lcsc='n/a', spec='CFG_RX', bom=False),
        Part('JP202', 'Jumper:SolderJumper_2_Open', 'CW_HANG', 'Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm',
             {'1': 'CFG_CW', '2': 'GND'}, mpn='n/a', lcsc='n/a', spec='CFG_CW', bom=False),
        R('R209', '1k', 'LED_ST', 'LED_ST_A', spec='R_LED_ST'),
        Part('D201', 'Device:LED', 'green STATUS', 'LED_SMD:LED_0603_1608Metric',
             {'2': 'LED_ST_A', '1': 'GND'}, mpn='KT-0603G', lcsc='C12624', spec='LED_ST'),
        R('R210', '1k', 'LED_SPARE', 'LED_SPARE_A', tier='never'),
        Part('D202', 'Device:LED', 'spare', 'LED_SMD:LED_0603_1608Metric',
             {'2': 'LED_SPARE_A', '1': 'GND'}, mpn='TBD (0603)', spec='LED_SPARE', tier='never'),
    ]),
    ('MCU test pads', [
        TP('TP201', 'BOOT0', spec='TP_BOOT0'), TP('TP202', 'BOOT1', spec='TP_BOOT1'),
        TP('TP203', 'UART_TX', spec='UART_TX'), TP('TP204', 'UART_RX', spec='UART_RX'),
        TP('TP205', 'MCO', spec='MCO'), TP('TP206', 'NRST', spec='SWD NRST pad'),
        TP('TP207', 'PD2_SPARE', spec='PD2 spare'),
    ]),
], flags=['VDDA'])

# ---------------------------------------------------------------- 3 HF strip
hf = Sheet('hf_strip', 'HF strip (tandem match, rev 0.6)', [
    ('Through line ANT_HF - RADIO_HF (never switched)', [
        SMA('J301', 'ANT_HF', 'ANT_HF_J', rf=('HF', 'D4'), spec='J_ANT_HF'),
        SMA('J302', 'RADIO_HF', 'RADIO_HF', rf=HF, spec='J_RADIO_HF', note='D1: this is "RADIO"'),
        Part('T301', 'rig-iq:Toroid_1T_NT', 'FT50-43 1:10 (I)', 'rig-iq:Toroid_FT50_Standing_1T_NT',
             {'1': 'RADIO_HF', '2': 'ANT_HF', '3': 'GND', '4': 'TAP_HF', '5': 'GND'},
             mpn='FT50-43, N=10 (hand wound)', lcsc='n/a', spec='T1', rf=HF,
             note='single core as rev 0.6; see docs/winding-guide-ru.md'),
        Part('T302', 'rig-iq:Toroid_1T_NT', 'FT50-43x2 1:10 (V)', 'rig-iq:Toroid_FT50x2_Standing_1T_NT',
             {'1': 'TAP_HF', '2': 'FWD_HF', '3': 'RADIO_HF', '4': 'GND', '5': 'GND'},
             mpn='FT50-43 x2 stacked, N=10 (hand wound)', lcsc='n/a', spec='T2', rf=HF,
             note='two stacked cores (thermal finding)'),
    ]),
    ('FWD port 50 ohm termination (4 x 200 ohm) and TAP bleed', [
        R('R%d' % n, '200R 1W', 'FWD_HF', 'GND', size='2512', lcsc='C25474', mpn='25121WJ0201T4E', rf=HF)
        for n in (301, 302, 303, 304)
    ] + [R('R305', '100k', 'TAP_HF', 'GND', size='0603', rf=HF)]),
], notes=['Same netlist as rev 0.6 (T1, T2, R1-R4, R7), checked pin by pin. rev 0.6 names: TAP = TAP_HF, FWD_PORT = FWD_HF.',
          'TAP_HF is also the reverse (SWR) port; the DNP REV detector hangs on it. The spec name REV_HF = TAP_HF.',
          'Removed on purpose: BAV99 clippers D1/D2 (plan P12, clamp at RF3_IN now) and the old detector (see detectors sheet).',
          'T302 = two stacked cores (T2 heating, bring-up). T301 single.'])

# ---------------------------------------------------------------- 4 VU strip
vu = Sheet('vu_strip', 'VHF/UHF strip (coupled microstrip)', [
    ('Coupler: w 0.337 mm, gap 0.35 mm, 41.2 mm (copper on every board)', [
        SMA('J401', 'ANT_VU', 'ANT_VU', rf=VU, spec='J_ANT_VU', note='D1: this is "ANT"'),
        Part('TL401', 'rig-iq07:CoupledLine', 'VU coupler 41mm', 'rig-iq:CoupledLine_VU_41mm_w0.337_g0.35',
             {'1': 'ANT_VU', '2': 'RADIO_VU', '3': 'TAP_VU', '4': 'FWD_VU'},
             mpn='PCB copper', lcsc='n/a', spec='coupler', bom=False),
        SMA('J402', 'RADIO_VU', 'RADIO_VU_J', rf=('VU', 'D4'), spec='J_RADIO_VU'),
    ]),
    ('Link selectors: fit R307 + R309 (own jacks) OR R306 + R308 (D1 link), never both at one end', [
        LINK('R307', 'ANT_HF', 'ANT_HF_J', rf=('HF', 'D4'), spec='R_SEL_ANT_HF'),
        LINK('R306', 'ANT_HF', 'LINK_HF', rf=('D1',), spec='R_LINK_A'),
        LINK('R308', 'RADIO_VU', 'LINK_HF', rf=('D1',), spec='R_LINK_B'),
        LINK('R309', 'RADIO_VU', 'RADIO_VU_J', rf=('VU', 'D4'), spec='R_SEL_RADIO_VU'),
    ]),
    ('Bridge capacitors, ANT end (fit one, default 0.2 pF)', [
        C('C401', '0.1pF 200V', 'ANT_VU', 'TAP_VU', spec='C_BR1A', mpn='TBD (Murata GJM1555C2E series)', tier='never'),
        C('C402', '0.2pF 200V', 'ANT_VU', 'TAP_VU', spec='C_BR1B', mpn='GJM1555C2ER20WB01 (verify)', rf=VU),
        C('C403', '0.3pF 200V', 'ANT_VU', 'TAP_VU', spec='C_BR1C', mpn='TBD (Murata GJM1555C2E series)', tier='never'),
    ]),
    ('Bridge capacitors, RADIO end', [
        C('C404', '0.1pF 200V', 'RADIO_VU', 'FWD_VU', spec='C_BR2A', mpn='TBD (Murata GJM1555C2E series)', tier='never'),
        C('C405', '0.2pF 200V', 'RADIO_VU', 'FWD_VU', spec='C_BR2B', mpn='GJM1555C2ER20WB01 (verify)', rf=VU),
        C('C406', '0.3pF 200V', 'RADIO_VU', 'FWD_VU', spec='C_BR2C', mpn='TBD (Murata GJM1555C2E series)', tier='never'),
    ]),
    ('Tap termination (L2 cut-out under pads)', [
        R('R401', '49.9R 1W', 'FWD_VU', 'GND', size='2512', rf=VU, spec='R_TERM_VU',
          mpn='25121WF499JT4E', lcsc='C25487'),
    ]),
    ('50 ohm test coupon (w 0.34 mm, 30-40 mm, bench only)', [
        SMA('J403', 'COUPON_A', 'COUPON', tier='never', spec='coupon'),
        SMA('J404', 'COUPON_B', 'COUPON', tier='never', spec='coupon'),
    ]),
])

# ---------------------------------------------------------------- 5 diplexer
dpx = Sheet('diplexer', 'Diplexer into RF3', [
    ('LPF (HF branch): 150n / 68p / 220n / 68p / 150n', [
        L('L501', '150nH', 'TAP_HF', 'LP_A', rf=DUAL, spec='L_LP1'),
        C('C501', '68pF C0G', 'LP_A', rf=DUAL, spec='C_LP1'),
        L('L502', '220nH', 'LP_A', 'LP_B', rf=DUAL, spec='L_LP2'),
        C('C502', '68pF C0G', 'LP_B', rf=DUAL, spec='C_LP2'),
        L('L503', '150nH', 'LP_B', 'RF3_IN', rf=DUAL, spec='L_LP3'),
    ]),
    ('HPF (VU branch): 24p / 47n / 15p / 47n / 24p', [
        C('C503', '24pF C0G', 'TAP_VU', 'HP_C', rf=DUAL, spec='C_HP1'),
        L('L504', '47nH', 'HP_C', 'GND', rf=DUAL, spec='L_HP1'),
        C('C504', '15pF C0G', 'HP_C', 'HP_D', rf=DUAL, spec='C_HP2'),
        L('L505', '47nH', 'HP_D', 'GND', rf=DUAL, spec='L_HP2'),
        C('C505', '24pF C0G', 'HP_D', 'RF3_IN', rf=DUAL, spec='C_HP3'),
    ]),
    ('Single-strip bypass links', [
        R('R501', '0R', 'TAP_HF', 'RF3_IN', rf=('HF',), spec='R_BYP_HF'),
        R('R502', '0R', 'TAP_VU', 'RF3_IN', rf=('VU',), spec='R_BYP_VU'),
    ]),
    ('FM broadcast notch (DNP, bench decision Q10)', [
        L('L506', '100nH', 'RF3_IN', 'FM_N', tier='never', spec='FM_NOTCH L'),
        C('C506', '27pF C0G', 'FM_N', tier='never', spec='FM_NOTCH C'),
    ]),
])

# ---------------------------------------------------------------- 6 detectors
det = Sheet('detectors', 'FWD detectors, ADC gain', [
    ('HF detector (divider 2.2k / 510)', [
        R('R601', '2.2k', 'FWD_HF', 'N_HF', size='0603', rf=HF, spec='R_S_HF'),
        R('R602', '510R', 'N_HF', 'GND', size='0603', rf=HF, spec='R2_HF'),
        SMS7621('D601', 'N_HF', rf=HF, spec='D_HC1+D_HC2'),
        SMS7630('D602', 'N_HF', 'OUT_HF', rf=HF, spec='D_HF1'),
        C('C601', '100pF C0G', 'OUT_HF', rf=HF, spec='C_O_HF'),
        R('R603', '100k', 'OUT_HF', 'GND', rf=HF, spec='R_O_HF'),
        TP('TP601', 'OUT_HF', spec='TP4'),
    ]),
    ('VU detector (no divider)', [
        R('R604', '2.2k', 'FWD_VU', 'N_VU', size='0603', rf=VU, spec='R_S_VU'),
        SMS7621('D603', 'N_VU', rf=VU, spec='D_VC1+D_VC2'),
        SMS7630('D604', 'N_VU', 'OUT_VU', rf=VU, spec='D_VU1'),
        C('C602', '100pF C0G', 'OUT_VU', rf=VU, spec='C_O_VU'),
        R('R605', '100k', 'OUT_VU', 'GND', rf=VU, spec='R_O_VU'),
        TP('TP602', 'OUT_VU', spec='TP5'),
    ]),
    ('Tie and unused-half links', [
        R('R606', '0R', 'OUT_HF', 'OUT_VU', tier='never', spec='R_TIE'),
        R('R607', '0R', 'OUT_HF', 'GND', rf=('VU',), spec='R_NC_HF'),
        R('R608', '0R', 'OUT_VU', 'GND', rf=('HF',), spec='R_NC_VU'),
    ]),
    ('ADC gain x10.1', [
        TLV9002('U601', {'3': 'OUT_HF', '2': 'FB_HF', '1': 'ADC_HF_O',
                         '5': 'OUT_VU', '6': 'FB_VU', '7': 'ADC_VU_O', '8': '3V3D', '4': 'GND'}, spec='U_ADC1'),
        C('C603', '100nF', '3V3D'),
        R('R609', '9.1k', 'ADC_HF_O', 'FB_HF', spec='R_F1'),
        R('R610', '1k', 'FB_HF', 'GND', spec='R_G1'),
        R('R611', '1k', 'ADC_HF_O', 'FWD_HF_ADC', spec='R_A1'),
        C('C604', '1nF C0G', 'FWD_HF_ADC', spec='C_A1'),
        R('R612', '9.1k', 'ADC_VU_O', 'FB_VU', spec='R_F2'),
        R('R613', '1k', 'FB_VU', 'GND', spec='R_G2'),
        R('R614', '1k', 'ADC_VU_O', 'FWD_VU_ADC', spec='R_A2'),
        C('C605', '1nF C0G', 'FWD_VU_ADC', spec='C_A2'),
    ]),
    ('REV (SWR) detector footprint on TAP_HF (DNP everywhere, plan L12)', [
        R('R615', '2.2k', 'TAP_HF', 'N_REV_HF', size='0603', tier='never'),
        R('R616', '510R', 'N_REV_HF', 'GND', size='0603', tier='never'),
        SMS7621('D605', 'N_REV_HF', tier='never'),
        SMS7630('D606', 'N_REV_HF', 'OUT_REV_HF', tier='never'),
        C('C606', '100pF C0G', 'OUT_REV_HF', tier='never'),
        R('R617', '100k', 'OUT_REV_HF', 'GND', tier='never'),
        TLV9002('U602', {'3': 'OUT_REV_HF', '2': 'FB_REV_HF', '1': 'ADC_REV_HF_O',
                         '5': 'GND', '6': 'REV_HF_SPARE', '7': 'REV_HF_SPARE', '8': '3V3D', '4': 'GND'}, tier='never'),
        C('C607', '100nF', '3V3D', tier='never'),
        R('R618', '9.1k', 'ADC_REV_HF_O', 'FB_REV_HF', tier='never'),
        R('R619', '1k', 'FB_REV_HF', 'GND', tier='never'),
        R('R620', '1k', 'ADC_REV_HF_O', 'REV_HF_ADC', tier='never'),
        C('C608', '1nF C0G', 'REV_HF_ADC', tier='never'),
    ]),
])

# ---------------------------------------------------------------- 7 override
MCP = {'mpn': 'MCP6561T-E/LT', 'lcsc': 'C144221'}


def comparator(ref, out, inp, inn, spec):
    return Part(ref, 'Comparator:MCP6561x-LT', 'MCP6561T-E/LT', 'Package_TO_SOT_SMD:SOT-353_SC-70-5',
                {'1': out, '2': 'GND', '3': inp, '4': inn, '5': '3V3D'}, spec=spec,
                note='rev 0.6 comparator (replaces spec TLV3202, A0)', **MCP)


ovr = Sheet('override', 'TX detect and override', [
    ('Threshold 64.8 mV, about 3 mV hysteresis', [
        R('R701', '49.9k', '3V3D', 'V_REF', spec='R_REF1'),
        R('R702', '1k', 'V_REF', 'GND', spec='R_REF2', note='bench trim of trip power'),
        C('C701', '100nF', 'V_REF', spec='C_REF'),
        R('R703', '1k', 'V_REF', 'REF_HF', note='added: keeps hysteresis fast and per comparator'),
        R('R704', '1k', 'V_REF', 'REF_VU', note='added: keeps hysteresis fast and per comparator'),
        R('R705', '1M', 'CMP_HF_N', 'REF_HF', spec='R_HYS1'),
        R('R706', '1M', 'CMP_VU_N', 'REF_VU', spec='R_HYS2'),
        R('R718', '470k trim', '3V3D', 'V_REF', tier='never', note='bench trim: fit to raise V_REF (+10 %)'),
        R('R719', '10k trim', 'V_REF', 'GND', tier='never', note='bench trim: fit to lower V_REF (-9 %)'),
        TP('TP701', 'V_REF', spec='TP6'),
    ]),
    ('One comparator per band (low = TX), AND gate (low = any TX or PTT)', [
        comparator('U701', 'CMP_HF_N', 'REF_HF', 'OUT_HF', 'U_CMP A'),
        C('C702', '100nF', '3V3D'),
        comparator('U702', 'CMP_VU_N', 'REF_VU', 'OUT_VU', 'U_CMP B'),
        C('C703', '100nF', '3V3D'),
        Part('U703', '74xGxx:74LVC1G11', 'SN74LVC1G11', 'Package_TO_SOT_SMD:SOT-23-6',
             {'1': 'CMP_HF_N', '3': 'CMP_VU_N', '6': 'PTT_N', '4': 'CMP_N', '2': 'GND', '5': '3V3D'},
             mpn='SN74LVC1G11DBVR', lcsc='C22046', spec='U_AND'),
        C('C704', '100nF', '3V3D'),
        R('R707', '1k', 'CMP_N', 'CMP_N_MCU', note='added: a faulty MCU pin cannot hold CMP_N'),
        R('R708', '1k', 'CMP_HF_N', 'CMP_HF_MON', note='added: monitor isolation'),
        R('R709', '1k', 'CMP_VU_N', 'CMP_VU_MON', note='added: monitor isolation'),
        TP('TP702', 'CMP_N', spec='TP7'),
    ]),
    ('Hold-off: CMP_N low acts at once; release after 12-20 ms (hardware, no MCU)', [
        R('R721', '100R', 'HOLD_D', 'CMP_N', note='limits the C705 discharge current to about 25 mA'),
        Part('D704', 'Device:D_Schottky', 'BAT54WS', 'Diode_SMD:D_SOD-323', {'1': 'HOLD_D', '2': 'HOLD_RC'},
             mpn='BAT54WS-7-F', lcsc='C124205', spec='hold-off diode'),
        C('C705', '47nF', 'HOLD_RC', spec='hold-off C'),
        R('R722', '470k', '3V3D', 'HOLD_RC', spec='hold-off R', note='tau 22 ms: release about 12-20 ms'),
        Part('U704', '74xGxx:74LVC1G97', 'SN74LVC1G97', 'Package_TO_SOT_SMD:SOT-23-6',
             {'6': 'CMP_N', '3': 'HOLD_RC', '1': 'GND', '4': 'TX_HOLD_N', '2': 'GND', '5': '3V3D'},
             mpn='SN74LVC1G97DBVR', lcsc='C128411',
             note='wired as AND with Schmitt inputs: Y = C ? A : B, B = GND, so Y = CMP_N and HOLD_RC'),
        C('C706', '100nF', '3V3D'),
        TP('TP705', 'TX_HOLD_N'), TP('TP706', 'HOLD_RC'),
    ]),
    ('Override gate: CTL = MCU line AND TX_HOLD_N (low = TX forces CTL1 = CTL2 = 0 = RF1, 50 ohm)', [
        R('R710', '1k', 'CTL1_MCU', 'CTL1_IN', spec='R_OV1'),
        R('R711', '1k', 'CTL2_MCU', 'CTL2_IN', spec='R_OV2'),
        R('R723', '100k', 'CTL1_IN', 'GND', size='0603', note='blank / reset MCU = 0'),
        R('R724', '100k', 'CTL2_IN', 'GND', size='0603', note='blank / reset MCU = 0'),
        Part('U705', '74xGxx:74LVC2G08', 'SN74LVC2G08', 'Package_SO:SSOP-8_2.95x2.8mm_P0.65mm',
             {'1': 'CTL1_IN', '2': 'TX_HOLD_N', '7': 'CTL1', '5': 'CTL2_IN', '6': 'TX_HOLD_N', '3': 'CTL2',
              '4': 'GND', '8': '3V3D'}, mpn='SN74LVC2G08DCTR', lcsc='C352973', spec='D_OVR replacement'),
        C('C707', '100nF', '3V3D'),
        R('R712', '100k', 'CTL1', 'GND', size='0603', spec='R_PD1'),
        R('R713', '100k', 'CTL2', 'GND', size='0603', spec='R_PD2'),
        TP('TP703', 'CTL1', spec='TP8'), TP('TP704', 'CTL2', spec='TP9'),
    ]),
    ('TX LED (lit by hardware, no MCU; shows the hold time too)', [
        R('R714', '680R', '3V3D', 'LED_TX_A', spec='R_LED_TX'),
        Part('D702', 'Device:LED', 'red TX', 'LED_SMD:LED_0603_1608Metric', {'2': 'LED_TX_A', '1': 'TX_HOLD_N'},
             mpn='KT-0603R', lcsc='C2286', spec='LED_TX'),
    ]),
    ('PTT / SEND input (optional; R715 pull-up is ALWAYS fitted)', [
        Part('J701', 'Connector_Generic:Conn_01x02', 'PTT', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',
             {'1': 'PTT_IN', '2': 'GND'}, spec='J_PTT', tier='ptt', mpn='generic 1x2 2.54'),
        C('C708', '100pF C0G', 'PTT_IN', tier='ptt', note='RF bypass at J701'),
        R('R716', '1k', 'PTT_IN', 'PTT_N', size='0603', tier='ptt', note='PTT_N 0.73 V max at SEND = 0.7 V'),
        R('R715', '100k', '3V3D', 'PTT_N', spec='R_PU_PTT', note='AND input must not float'),
        Part('D703', 'Diode:BAT54S', 'BAT54S', FP_SOT23, {'1': 'GND', '2': '3V3D', '3': 'PTT_N'},
             mpn='BAT54S,215', lcsc='C47546', spec='PTT clamp', tier='ptt',
             note='series pair as rail clamp (spec said BAT54C, which cannot do it)'),
        R('R717', '100k', 'PTT_N', 'PTT_RAW', size='0603', note='MCU monitor, cannot mask PTT'),
    ]),
])

# ---------------------------------------------------------------- 8 RF switch
sw = Sheet('rf_switch', 'PE42540 SP4T, RF3 clamp, RX ANT', [
    ('SP4T: 00 = RF1 isolate, CTL2 = RF2 RX ANT, CTL1 = RF3 TAP', [
        Part('U801', 'rig-iq:PE42540', 'PE42540', 'rig-iq:LGA-32_L5.0-W5.0-P0.50-BL-EP3.1',
             dict([('13', 'RXOUT_RAW'), ('18', 'ISO50_1'), ('7', 'RXANT_SW'), ('23', 'RF3_IN'),
                   ('2', 'ISO50_4'), ('27', '3V3D'), ('29', 'CTL2'), ('30', 'CTL1'), ('31', 'GND')]
                  + [(str(n), 'GND') for n in (1, 3, 4, 5, 6, 8, 9, 10, 11, 12, 14, 15, 16, 17, 19,
                                               20, 21, 22, 24, 25, 26, 28, 32, 33)]),
             mpn='PE42540G-Z', lcsc='C17553633', spec='U_SW', note='LGA-32 5x5 mm (spec said 4x4 QFN)'),
        C('C801', '100nF', '3V3D', size='0603'),
        C('C802', '1nF', '3V3D', size='0603'),
        R('R801', '49.9R', 'ISO50_1', 'GND', size='0603', spec='R_RF1'),
        R('R802', '49.9R', 'ISO50_4', 'GND', size='0603', spec='R_RF4'),
    ]),
    ('RF3 clamp, at the switch pin', BAT15x4(('D801', 'D803', 'D804', 'D805'), 'RF3_IN', spec='D_RF3A+B') + [
        TP('TP801', 'RF3_IN', spec='TP12'),
    ]),
    ('RX ANT (DC blocked by C803; R803 is the DNP alternative)', [
        SMA('J801', 'RXANT', 'RXANT_IN', spec='J_RXANT'),
        R('R804', '100k', 'RXANT_IN', 'GND', note='static bleed, antenna side; on the SMA launch pad'),
        C('C803', '100nF C0G 50V', 'RXANT_IN', 'RXANT_SW', size='0603', spec='C_DB2', lcsc='TBD',
          mpn='TBD (100nF C0G 50V; 0603 availability not confirmed)'),
        R('R803', '0R', 'RXANT_IN', 'RXANT_SW', spec='R_RXA', tier='never', note='fit INSTEAD of C803'),
        R('R805', '100k', 'RXANT_SW', 'GND', size='0603', note='0 V DC on the switch pin (rev 0.6 R8)'),
    ] + BAT15x4(('D802', 'D806', 'D807', 'D808'), 'RXANT_SW', spec='RX ANT clamp')),
])

# ---------------------------------------------------------------- 9 LNA
lna = Sheet('lna', 'LNA with bypass (option, plan L8)', [
    ('RF path: BYP_SEL low = bypass (RF2), high = LNA (RF1)', [
        PE4239('U901', 'RXOUT_RAW', 'SWA_LNA', 'BYP_LINE', 'SW_CTL', spec='SW_A'),
        C('C901', '100nF', '3V3D'),
        C('C902', '1nF C0G', 'SWA_LNA', 'LNA_IN', spec='C_LNA_IN'),
        Part('U903', 'rig-iq07:ERA-3SM', 'ERA-3SM+', 'rig-iq:MiniCircuits_WW107',
             {'1': 'LNA_IN', '3': 'LNA_OUT', '2': 'GND', '4': 'GND'}, mpn='ERA-3SM+', lcsc='C879835',
             spec='U_LNA', note='Micro-X WW107, not SOT-89'),
        C('C903', '1nF C0G', 'LNA_OUT', 'SWB_LNA', spec='C_LNA_OUT'),
        PE4239('U902', 'RXOUT', 'SWB_LNA', 'BYP_LINE', 'SW_CTL', spec='SW_B'),
        C('C904', '100nF', '3V3D'),
    ]),
    ('Bias: 5 V, 47 ohm, high-side switch', [
        Part('Q901', 'Transistor_FET:AO3401A', 'AO3401A', FP_SOT23,
             {'1': 'QLNA_G', '2': '+5V_RF', '3': 'LNA_VCC'}, mpn='AO3401A', lcsc='C15127', spec='Q_LNA'),
        R('R902', '100k', '+5V_RF', 'QLNA_G'),
        Part('Q902', 'Transistor_FET:2N7002', '2N7002', FP_SOT23,
             {'1': 'LNA_EN_G', '2': 'GND', '3': 'QLNA_G'}, mpn='2N7002', lcsc='C8545'),
        R('R903', '1k', 'LNA_EN', 'LNA_EN_G'),
        R('R904', '100k', 'LNA_EN_G', 'GND'),
        R('R905', '47R 0.25W', 'LNA_VCC', 'LNA_BIAS', size='0805', spec='R_LNA'),
        C('C905', '100nF', 'LNA_VCC'),
        L('L901', '1uH', 'LNA_BIAS', 'LNA_CHOKE', spec='L_LNA'),
        L('L902', '100nH', 'LNA_CHOKE', 'LNA_OUT', spec='L_LNA'),
    ]),
    ('Switch control (blank MCU = bypass)', [
        R('R906', '1k', 'BYP_SEL', 'SW_CTL'),
        R('R907', '100k', 'SW_CTL', 'GND'),
        C('C906', '100pF C0G', 'SW_CTL'),
    ]),
])

# ---------------------------------------------------------------- 10 output
out = Sheet('output', 'SDR select, fail-safe', [
    ('Select: SPDT (blank MCU = SDR port; RF1 goes to the U.FL, fitted on Lite only)', [
        PE4239('U1001', 'RXOUT', 'LITE_RF', 'RXOUT_SDR', 'SEL_CTL', spec='A1 SPDT'),
        C('C1001', '100nF', '3V3D'),
        R('R1001', '1k', 'SEL_LITE', 'SEL_CTL'),
        R('R1002', '100k', 'SEL_CTL', 'GND', note='blank MCU = SDR port'),
        TP('TP1001', 'RXOUT', spec='TP11'),
        Part('J1002', 'Connector:Conn_Coaxial', 'LITE_RF U.FL', 'Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical',
             {'1': 'LITE_RF', '2': 'GND'}, mpn='U.FL-R-SMT-1(80)', lcsc='C88374', spec='J_LITE_RF', tier='lite'),
    ]),
    ('Fail-safe: NC contacts short the SDR port when unpowered', [
        R('R1005', '100k', 'RXOUT_SDR', 'GND', size='0603', note='DC bleed (rev 0.6 R9)'),
        R('R1006', '0R', 'RXOUT_SDR', 'FS_NODE', spec='R_FS'),
        Part('K1001', 'Relay:G6K-2', 'G6K-2F-Y DC5', 'Relay_SMD:Relay_DPDT_Omron_G6K-2F-Y',
             {'1': '+5V', '8': 'RLY_COIL', '3': 'FS_NODE', '6': 'FS_NODE', '2': 'GND', '7': 'GND',
              '4': None, '5': None}, mpn='G6K-2F-Y-TR DC5', lcsc='C47190', spec='K1'),
    ] + BAT15x4(('D1001', 'D1003', 'D1004', 'D1005'), 'FS_NODE', spec='D_FS1+2') + [
        C('C1003', '100nF C0G 50V', 'FS_NODE', 'SDR_OUT', size='0603', spec='R_FS2', lcsc='TBD',
          mpn='TBD (100nF C0G 50V; 0603 availability not confirmed)',
          note='DC block against an SDR bias-T (R1007 position of the first draft)'),
        R('R1011', '100k', 'SDR_OUT', 'GND', note='static bleed at the SMA; on the SMA launch pad'),
        SMA('J1001', 'SDR', 'SDR_OUT', spec='J_SDR'),
    ]),
    ('Relay drive: opens the shunt about 0.15 s after power-up', [
        Part('D1002', 'Device:D', '1N4148WS', 'Diode_SMD:D_SOD-323', {'1': '+5V', '2': 'RLY_COIL'},
             mpn='1N4148WS', lcsc='C2128', spec='D_K1'),
        Part('Q1001', 'Transistor_FET:2N7002', '2N7002', FP_SOT23,
             {'1': 'RLY_G', '2': 'GND', '3': 'RLY_COIL'}, mpn='2N7002', lcsc='C8545', spec='Q_K1'),
        R('R1008', '1M', '+5V', 'RLY_G', spec='R_K_D'),
        C('C1002', '220nF', 'RLY_G', spec='C_K_D'),
        R('R1009', '2.2M', 'RLY_G', 'GND', spec='R_K_G', note='spec 100k would never turn Q1001 on'),
        R('R1010', '1k', 'RLY_G', 'RLY_CLOSE', spec='R_K_M', note='PA3 open-drain; low = shunt closed'),
        TP('TP1002', 'RLY_G', spec='TP10'),
    ]),
], notes=['K1001 (Omron G6K-2F-Y, top view): coil + = pin 1, - = pin 8; at rest 3-2 and 6-7 are closed (NC).',
          'LAYOUT: run the SDR line straight through pins 3 and 6; vias to ground right at pins 2 and 7;',
          'D1001/D1003-D1005 and C1003 between the relay and J1001.'])

# ---------------------------------------------------------------- 11 Lite header
HDR = ['+5V_L', '+5V_L', 'GND', 'GND', '3V3A', '3V3A', '3V3D', 'GND', 'ADC_CLK', 'GND', 'ADC_D0', 'GND',
       'ADC_D1', 'ADC_CS', 'I2C_SCL', 'I2C_SDA', 'LPF_S0', 'LPF_S1', 'HDR_P19', 'LO_DIRECT', 'CAL_EN',
       'ADC_PDN', 'LITE_ID', 'GND']

lite = Sheet('lite_header', 'Lite daughterboard header', [
    ('J_LITE 2x12 (docs/spec/lite-header-pinout.md)', [
        Part('J1101', 'Connector_Generic:Conn_02x12_Odd_Even', 'J_LITE',
             'Connector_PinSocket_2.54mm:PinSocket_2x12_P2.54mm_Vertical',
             {str(i + 1): n for i, n in enumerate(HDR)}, mpn='HCTL PM254-2-12-Z-8.5', lcsc='C2897413',
             spec='J_LITE', tier='lite', note='female socket, top side, 8.5 mm; Lite has the male header underneath'),
        C('C1101', '10uF 10V', '+5V_L', size='0805', tier='lite', note='at the connector'),
        R('R1101', '10k', '3V3A', 'LITE_ID', note='added: pull-up needed to read the ID resistor'),
    ]),
    ('Daughterboard mounting: 3 x M2.5, asymmetric pattern = keying (positions set in layout)', [
        Part('H%d' % n, 'Mechanical:MountingHole', 'M2.5', 'MountingHole:MountingHole_2.7mm_M2.5', {},
             mpn='n/a', lcsc='n/a', bom=False) for n in (1101, 1102, 1103)
    ]),
    ('Header pin 19: LNA_EN (spec); LPF_S2 option for a third bank-select bit', [
        R('R1107', '0R', 'LNA_EN', 'HDR_P19', tier='lite', spec='LNA_EN_LITE'),
        R('R1108', '0R', 'LPF_S2', 'HDR_P19', tier='never', note='fit INSTEAD of R1107'),
    ]),
    ('ADC clock / data fan-out (33 ohm each leg)', [
        R('R1102', '33R', 'ADC_CLK', 'ADC_CLK_S3', tier='ak', spec='R_CLK_S3', note='Lite (AK5552) only'),
        R('R1103', '33R', 'ADC_CLK', 'ADC_CLK_S2', tier='lite', spec='R_CLK_S2', note='Lite and Lite-Wide'),
        R('R1104', '33R', 'ADC_CLK', 'ADC_CLK_M', tier='wide', spec='R_CLK_M', note='Lite-Wide only'),
        R('R1105', '33R', 'ADC_D0', 'ADC_D0_A', tier='ak', spec='R_D0_A', note='Lite (AK5552) only'),
        R('R1106', '33R', 'ADC_D0', 'ADC_D0_W', tier='wide', spec='R_D0_W', note='Lite-Wide only'),
        TP('TP1101', 'ADC_CLK', spec='TP13'),
    ]),
])

for _p in (p for _, parts in vu.groups for p in parts):
    if _p.ref in ('C401', 'C402', 'C403', 'C404', 'C405', 'C406'):
        # sites that are never fitted get no paste aperture (copper and mask only)
        _p.fp = 'rig-iq:C_0402_CoupledBridge' + ('_NoPaste' if _p.tier == 'never' else '')

for _s in (dpx, sw):
    for _p in (p for _, parts in _s.groups for p in parts):
        if _p.ref in ('R501', 'R502', 'R803', 'R804'):
            _p.fp = 'rig-iq:R_0402_SharedPad'
for _p in (p for _, parts in out.groups for p in parts):
    if _p.ref == 'R1011':
        _p.fp = 'rig-iq:R_0402_SharedPad'

SHEETS = [power, mcu, hf, vu, dpx, det, ovr, sw, lna, out, lite]

ROOT_NOTES = [
    'rig-iq rev 0.7 main board - DRAFT schematic. Spec: docs/spec/rev07-main-schematic-spec.md',
    'Assembly variants (KiCad variants): HF, VU, D4 (= base), D1, each also -Lite and -Wide. Fields "Variants"/"Option".',
    'RF chain: strips -> diplexer -> RF3 -> PE42540 RFC -> LNA/bypass -> SDR/Lite select -> fail-safe -> J_SDR',
    'TX protection is hardware only: detectors -> comparators -> AND -> hold-off -> 74LVC2G08 forces CTL1/CTL2 low.',
    'Report: kicad/rig-iq-rev07/SCHEMATIC-REPORT.md. Layout: kicad/rig-iq-rev07/LAYOUT-REPORT.md.',
]
