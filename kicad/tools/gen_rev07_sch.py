#!/usr/bin/env python3
"""Generate kicad/rig-iq-rev07/ (project, libraries, hierarchical schematic) from rev07_design.py.

Usage: python3 kicad/tools/gen_rev07_sch.py [--check NETLIST]
  --check compares an exported KiCad netlist with the design table, pin by pin.

Regenerating overwrites the .kicad_sch files (UUIDs are stable). Once the
schematic is edited by hand in KiCad, stop using this script.
"""
import json
import re
import shutil
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rev07_design as D  # noqa: E402

ROOT = HERE.parent
OLD = ROOT / 'rig-iq'
PRJ = ROOT / 'rig-iq-rev07'
NAME = 'rig-iq-rev07'
SHARE = Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport')
NS = uuid.UUID('6f1e1c52-3a57-4e7e-9a53-2c2f1b0d0700')
G = 1.27


def uid(*k):
    return str(uuid.uuid5(NS, '/'.join(map(str, k))))


# ------------------------------------------------------------------ s-expressions
class Q(str):
    """quoted string atom"""


def parse(text):
    stack = [[]]
    for m in re.finditer(r'\(|\)|"((?:\\.|[^"\\])*)"|([^\s()"]+)', text):
        t = m.group(0)
        if t == '(':
            stack.append([])
        elif t == ')':
            x = stack.pop()
            stack[-1].append(x)
        elif t[0] == '"':
            stack[-1].append(Q(m.group(1)))
        else:
            stack[-1].append(t)
    return stack[0][0]


def dump(x, ind=0):
    if isinstance(x, Q):
        return '"%s"' % x
    if not isinstance(x, list):
        return str(x)
    if all(not isinstance(c, list) for c in x):
        return '(' + ' '.join(dump(c) for c in x) + ')'
    pad = '\t' * (ind + 1)
    out = '('
    head = True
    for c in x:
        if head and not isinstance(c, list):
            out += dump(c) + ' '
        else:
            head = False
            out = out.rstrip(' ') + '\n' + pad + dump(c, ind + 1)
    return out + '\n' + '\t' * ind + ')'


def q(s):
    return Q(str(s).replace('\\', '\\\\').replace('"', '\\"'))


def kids(x, key):
    return [c for c in x if isinstance(c, list) and c and c[0] == key]


def kid(x, key):
    k = kids(x, key)
    return k[0] if k else None


# ------------------------------------------------------------------ custom symbols
def eff(size=1.27, hide=False, just=None):
    e = ['effects', ['font', ['size', size, size]]]
    if just:
        e.append(['justify'] + just.split())
    if hide:
        e.append(['hide', 'yes'])
    return e


def pin(etype, x, y, ang, name, num, length=2.54, hide=False):
    p = ['pin', etype, 'line', ['at', x, y, ang], ['length', length]]
    if hide:
        p.append(['hide', 'yes'])
    return p + [['name', q(name), eff()], ['number', q(num), eff()]]


def rect(x1, y1, x2, y2):
    return ['rectangle', ['start', x1, y1], ['end', x2, y2], ['stroke', ['width', 0.254], ['type', 'default']],
            ['fill', ['type', 'background']]]


def line(*pts):
    return ['polyline', ['pts'] + [['xy', x, y] for x, y in pts], ['stroke', ['width', 0.254], ['type', 'default']],
            ['fill', ['type', 'none']]]


def prop(name, value, x=0, y=0, ang=0, hide=False, just=None):
    return ['property', q(name), q(value), ['at', x, y, ang], eff(hide=hide, just=just)]


def symbol(name, ref, desc, fp, ds, graphics, pins, names=True):
    hide = [] if names else [['pin_names', ['hide', 'yes']]]
    return ['symbol', q(name)] + hide + [['exclude_from_sim', 'no'], ['in_bom', 'yes'], ['on_board', 'yes'],
            prop('Reference', ref, 0, 5.08), prop('Value', name, 0, -5.08), prop('Footprint', fp, hide=True),
            prop('Datasheet', ds, hide=True), prop('Description', desc, hide=True),
            ['symbol', q(name + '_0_1')] + graphics, ['symbol', q(name + '_1_1')] + pins]


MCU_NAMES = (
    'VBAT PC13 PC14 PC15 OSC_IN OSC_OUT NRST PC0 PC1 PC2 PC3 VSSA VDDA PA0 PA1 PA2 PA3 VSS_4 VDD_4 PA4 '
    'PA5 PA6 PA7 PC4 PC5 PB0 PB1 PB2/BOOT1 PB10 PB11 VSS_1 VIO_1 PB12 PB13 PB14 PB15 PC6 PC7 PC8 PC9 PA8 '
    'PA9 PA10 PA11 PA12 PA13/SWDIO VSS_2 VDD_2 PA14/SWCLK PA15 PC10 PC11 PC12 PD2 PB3 PB4 PB5 PB6/HSDM '
    'PB7/HSDP BOOT0 PB8 PB9 VSS_3 VIO_3').split()


def custom_symbols():
    syms = []
    mp = []
    for i, n in enumerate(MCU_NAMES):
        t = 'power_in' if re.match(r'V(BAT|SS|DD|IO)', n) else 'bidirectional'
        if n in ('NRST', 'BOOT0'):
            t = 'input'
        if i < 32:
            mp.append(pin(t, -20.32, 39.37 - 2.54 * i, 0, n, i + 1, 5.08))
        else:
            mp.append(pin(t, 20.32, -39.37 + 2.54 * (i - 32), 180, n, i + 1, 5.08))
    syms.append(symbol('CH32V305RBT6', 'U', 'WCH RISC-V MCU, USB HS, LQFP64M', 'Package_QFP:LQFP-64_10x10mm_P0.5mm',
                       'reference/sdr-v2/CH32V307_datasheet.pdf', [rect(-15.24, 43.18, 15.24, -43.18)], mp))
    syms.append(symbol(
        'PE4239', 'U', 'SPDT UltraCMOS RF switch DC-3 GHz; pin6 = VDD (single-pin control): CTRL high = RF1, low = RF2',
        D.FP_SOT363, 'reference/rev07/PE4239_spdt.pdf', [rect(-7.62, 5.08, 7.62, -5.08)],
        [pin('passive', -10.16, 2.54, 0, 'RFC', 5), pin('input', -10.16, -2.54, 0, 'CTRL', 4),
         pin('passive', 10.16, 2.54, 180, 'RF1', 1), pin('passive', 10.16, -2.54, 180, 'RF2', 3),
         pin('power_in', 0, 7.62, 270, 'VDD', 6), pin('passive', 0, -7.62, 90, 'GND', 2)]))
    syms.append(symbol(
        'ERA-3SM', 'U', 'Mini-Circuits MMIC gain block DC-3 GHz, Micro-X WW107', 'rig-iq:MiniCircuits_WW107',
        'reference/rev07/ERA-3SM+_mmic.pdf', [line((-5.08, 5.08), (5.08, 0), (-5.08, -5.08), (-5.08, 5.08))],
        [pin('input', -7.62, 0, 0, 'RF_IN', 1), pin('output', 7.62, 0, 180, 'RF_OUT/DC', 3),
         pin('passive', 0, -5.08, 90, 'GND', 2), pin('passive', 0, -5.08, 90, 'GND', 4, hide=True)], names=False))
    syms.append(symbol(
        'SMS7621-005LF', 'D', 'Schottky series pair, SOT-23: diode 1(A)-3(K), diode 3(A)-2(K); 1+2 tied = '
        'antiparallel pair', D.FP_SOT23, 'reference/rev07/SMS7621_SMS7630_skyworks.pdf',
        [rect(-5.08, 5.08, 5.08, -5.08)],
        [pin('passive', -7.62, 2.54, 0, 'A1', 1), pin('passive', -7.62, -2.54, 0, 'K2', 2),
         pin('passive', 7.62, 0, 180, 'K1/A2', 3)]))
    syms.append(symbol(
        'CoupledLine', 'TL', 'Coupled microstrip (net tie): through 1-2, tap 3-4', '', '',
        [rect(-7.62, 5.08, 7.62, -5.08), line((-7.62, 2.54), (7.62, 2.54)), line((-7.62, -2.54), (7.62, -2.54))],
        [pin('passive', -10.16, 2.54, 0, 'THRU_A', 1), pin('passive', 10.16, 2.54, 180, 'THRU_B', 2),
         pin('passive', -10.16, -2.54, 0, 'TAP_A', 3), pin('passive', 10.16, -2.54, 180, 'TAP_B', 4)]))
    return syms


def write_symbol_lib():
    lib = ['kicad_symbol_lib', ['version', '20241209'], ['generator', q('gen_rev07_sch')]] + custom_symbols()
    (PRJ / 'symbols' / 'rig-iq07.kicad_sym').write_text(dump(lib) + '\n')


# ------------------------------------------------------------------ footprints
def mod(name, desc, body, attr='smd', extra=''):
    return ('(footprint "%s"\n\t(version 20241229)\n\t(generator "gen_rev07_sch")\n\t(layer "F.Cu")\n'
            '\t(descr "%s")\n'
            '\t(property "Reference" "REF**" (at 0 -4 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))\n'
            '\t(property "Value" "%s" (at 0 4 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
            '\t(attr %s)\n%s%s)\n') % (name, desc, name, attr, extra, body)


def pad(num, x, y, w, h, layers='"F.Cu" "F.Mask" "F.Paste"'):
    return '\t(pad "%s" smd rect (at %.4f %.4f) (size %.4f %.4f) (layers %s))\n' % (num, x, y, w, h, layers)


def write_footprints():
    pretty = PRJ / 'footprints' / 'rig-iq.pretty'
    # Mini-Circuits WW107 land pattern: J = L = 5.97 mm, pad 1.83 x 1.02 mm
    c = 5.97 / 2 - 1.83 / 2
    body = (pad(1, 0, c, 1.02, 1.83) + pad(2, c, 0, 1.83, 1.02) + pad(3, 0, -c, 1.02, 1.83) +
            pad(4, -c, 0, 1.83, 1.02) +
            '\t(fp_circle (center 0 0) (end 1.08 0) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))\n'
            '\t(fp_circle (center 0.9 2.9) (end 1.05 2.9) (stroke (width 0.2) (type solid)) (fill yes) (layer "F.SilkS"))\n')
    (pretty / 'MiniCircuits_WW107.kicad_mod').write_text(mod(
        'MiniCircuits_WW107', 'Mini-Circuits Micro-X WW107 (ERA-3SM+), land pattern from case drawing WW107 rev H',
        body))
    # VU coupler (sim/vu/RESULTS.md 1): two lines w 0.337, gap 0.35, parallel length 41.2 mm. Each line is two
    # custom pads meeting in the middle (net tie), so the copper carries nets and the mask stays closed.
    # Through line (pads 1, 2) at +y, tap line (pads 3, 4) at -y; pad positions = ends of the parallel run.
    w, gap, length = 0.337, 0.35, 41.2
    y = (gap + w) / 2
    body = ''
    for num, x, yy, d in (('1', -length / 2, y, 1), ('2', length / 2, y, -1),
                          ('3', -length / 2, -y, 1), ('4', length / 2, -y, -1)):
        pts = ' '.join('(xy %.4f %.4f)' % p for p in ((0, -w / 2), (d * length / 2, -w / 2),
                                                      (d * length / 2, w / 2), (0, w / 2)))
        body += ('\t(pad "%s" smd custom (at %.4f %.4f) (size 0.2 0.2) (layers "F.Cu")\n'
                 '\t\t(options (clearance outline) (anchor circle))\n'
                 '\t\t(primitives (gr_poly (pts %s) (width 0) (fill yes))))\n') % (num, x, yy, pts)
    (pretty / 'CoupledLine_VU_41mm_w0.337_g0.35.kicad_mod').write_text(mod(
        'CoupledLine_VU_41mm_w0.337_g0.35',
        'VHF/UHF backward-wave coupler, JLC04161H-7628 L1 over solid L2, soldermask over copper. sim/vu.',
        body, 'exclude_from_pos_files exclude_from_bom allow_missing_courtyard', '\t(net_tie_pad_groups "1, 2" "3, 4")\n'))
    # 0402 bridge capacitor lying across the two coupled lines: the pads are the trace itself (no stubs).
    body = (pad(1, 0, y, 0.5, w) + pad(2, 0, -y, 0.5, w) +
            '\t(fp_rect (start -0.25 -0.5) (end 0.25 0.5) (stroke (width 0.05) (type solid)) (fill no) (layer "F.Fab"))\n'
            '\t(fp_rect (start -0.33 -0.75) (end 0.33 0.75) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n')
    (pretty / 'C_0402_CoupledBridge.kicad_mod').write_text(mod(
        'C_0402_CoupledBridge', '0402 C0G across the coupled lines (centre pitch 0.687 mm), pads no wider than the line', body))
    # same bridge site without a paste aperture, for the values that are never fitted
    (pretty / 'C_0402_CoupledBridge_NoPaste.kicad_mod').write_text(mod(
        'C_0402_CoupledBridge_NoPaste', 'Unfitted bridge-capacitor site: copper and mask, no paste',
        body.replace(' "F.Paste"', '')))
    # 1206 0 ohm selector. Pad 1 is square and is SHARED with a second selector turned by 90 degrees (only one of
    # the two is ever fitted), so the courtyard starts beyond the shared pad.
    body = (pad(1, -1.4625, 0, 1.75, 1.75) + pad(2, 1.4625, 0, 1.125, 1.75) +
            '\t(fp_rect (start -1.6 -0.8) (end 1.6 0.8) (stroke (width 0.05) (type solid)) (fill no) (layer "F.Fab"))\n'
            '\t(fp_rect (start -0.31 -1.12) (end 2.28 1.12) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n')
    (pretty / 'R_1206_Selector.kicad_mod').write_text(mod(
        'R_1206_Selector', '1206 link selector on a through line; pad 1 shared with the alternative selector', body))
    # 0402 that shares its pads with a larger part it replaces (never both fitted): no courtyard
    body = (pad(1, -0.51, 0, 0.54, 0.64) + pad(2, 0.51, 0, 0.54, 0.64) +
            '\t(fp_rect (start -0.5 -0.25) (end 0.5 0.25) (stroke (width 0.05) (type solid)) (fill no) (layer "F.Fab"))\n')
    (pretty / 'R_0402_SharedPad.kicad_mod').write_text(mod(
        'R_0402_SharedPad', '0402 on shared pads (stub-free option or bleed on a launch pad), no courtyard',
        body, 'smd allow_missing_courtyard'))
    # two stacked FT50 cores standing on edge (T302): rig-iq single-core footprint widened
    src = (pretty / 'Toroid_FT50_Standing_1T_NT.kicad_mod').read_text()
    for a, b in (('"Toroid_FT50_Standing_1T_NT"', '"Toroid_FT50x2_Standing_1T_NT"'),
                 ('(start -2.6 -6.6) (end 2.6 6.6)', '(start -5.0 -6.6) (end 5.0 6.6)'),
                 ('(at -6 -4.5)', '(at -7.5 -4.5)'), ('(at -3.2 8.6)', '(at -5.8 8.6)'),
                 ('(at 3.2 8.6)', '(at 5.8 8.6)'), ('FT50 (12.7 x 7.15 x 4.8 mm) or FT37 toroid',
                                                    'Two stacked FT50 cores (9.6 mm deep)')):
        assert a in src, a
        src = src.replace(a, b)
    (pretty / 'Toroid_FT50x2_Standing_1T_NT.kicad_mod').write_text(src)


# ------------------------------------------------------------------ library access
_libs = {}


def load_lib(lib):
    if lib not in _libs:
        if lib in ('rig-iq', 'rig-iq07'):
            p = PRJ / 'symbols' / (lib + '.kicad_sym')
        else:
            p = SHARE / 'symbols' / (lib + '.kicad_sym')
        _libs[lib] = {str(s[1]): s for s in kids(parse(p.read_text()), 'symbol')}
    return _libs[lib]


def flat_symbol(lib_id):
    """library symbol with 'extends' resolved, named Lib:Name for lib_symbols"""
    lib, name = lib_id.split(':')
    table = load_lib(lib)
    s = table[name]
    ext = kid(s, 'extends')
    if ext:
        base_name = str(ext[1])
        base = table[base_name]
        props = {str(p[1]): p for p in kids(base, 'property')}
        for p in kids(s, 'property'):
            props[str(p[1])] = p
        merged = ['symbol', q(name)] + [c for c in base[2:] if not (isinstance(c, list) and c[0] in ('property', 'symbol'))]
        merged += list(props.values())
        for sub in kids(base, 'symbol'):
            merged.append(['symbol', q(str(sub[1]).replace(base_name, name, 1))] + sub[2:])
        s = merged
    return ['symbol', q(lib_id)] + s[2:]


def sym_pins(sym):
    """[(unit, number, x, y, angle, hidden)]"""
    out = []
    for sub in kids(sym, 'symbol'):
        m = re.search(r'_(\d+)_(\d+)$', str(sub[1]))
        unit, style = int(m.group(1)), int(m.group(2))
        if style > 1:
            continue
        for p in kids(sub, 'pin'):
            at = kid(p, 'at')
            hid = kid(p, 'hide') is not None or 'hide' in [c for c in p if not isinstance(c, list)]
            out.append((unit, str(kid(p, 'number')[1]), float(at[1]), float(at[2]), int(float(at[3])), hid))
    return out


def sym_extent(sym, unit):
    xs, ys = [], []
    for sub in kids(sym, 'symbol'):
        m = re.search(r'_(\d+)_(\d+)$', str(sub[1]))
        if int(m.group(1)) not in (0, unit) or int(m.group(2)) > 1:
            continue

        def walk(n):
            if not isinstance(n, list):
                return
            if n and n[0] in ('start', 'end', 'xy', 'center', 'mid'):
                xs.append(float(n[1]))
                ys.append(float(n[2]))
            if n and n[0] == 'pin':
                at = kid(n, 'at')
                xs.append(float(at[1]))
                ys.append(float(at[2]))
                return
            for c in n:
                walk(c)
        walk(sub)
    return min(xs), min(ys), max(xs), max(ys)


def rot(x, y, a):
    return {0: (x, y), 90: (-y, x), 180: (-x, -y), 270: (y, -x)}[a % 360]


# outward direction (sheet coordinates) of a pin whose library angle is the key
OUT = {0: (-1, 0), 90: (0, 1), 180: (1, 0), 270: (0, -1)}
POWER = {'GND': 'power:GND', '+5V': 'power:+5V', '3V3D': 'power:+3V3', '3V3A': 'power:+3V3'}
STUB = 2.54


def choose_rotation(part):
    """two-pin R/C/L/FB/fuse/diode: vertical when one side is a rail, else horizontal"""
    if part.lib not in ('Device:R', 'Device:C', 'Device:L', 'Device:FerriteBead', 'Device:Polyfuse',
                        'Device:D', 'Device:LED', 'Device:D_TVS'):
        return 0
    a, b = part.pins.get('1'), part.pins.get('2')
    diode = part.lib in ('Device:D', 'Device:LED', 'Device:D_TVS')
    # unrotated: pin 1 on top (R, C, L, FB, fuse) or pin 1 (K) on the left (diodes)
    if b == 'GND' or (a in POWER and a != 'GND' and b != 'GND'):
        return 270 if diode else 0
    if a == 'GND' or b in POWER:
        return 90 if diode else 180
    if diode:
        return 0
    return 90


def text_w(s):
    return len(s) * 1.1 + 2.5


class Placed:
    def __init__(self, part, sym, unit):
        self.part, self.sym, self.unit = part, sym, unit
        self.rot = choose_rotation(part)
        self.pins = []
        for u, num, x, y, ang, hid in sym_pins(sym):
            if u not in (0, unit):
                continue
            rx, ry = rot(x, y, self.rot)
            self.pins.append((num, rx, -ry, OUT[(ang + self.rot) % 360], hid))
        x1, y1, x2, y2 = sym_extent(sym, unit)
        pts = [rot(x, y, self.rot) for x, y in ((x1, y1), (x2, y2))]
        self.body = (min(p[0] for p in pts), min(-p[1] for p in pts),
                     max(p[0] for p in pts), max(-p[1] for p in pts))
        left, top, right, bot = self.body
        for num, px, py, (dx, dy), hid in self.pins:
            net = part.pins.get(num)
            ln = STUB + (4.0 if net in POWER else text_w(net or ''))
            if net in POWER and net != 'GND':
                ln += 3.0
            ex, ey = px + dx * ln, py + dy * ln
            left, right = min(left, ex - 1.5), max(right, ex + 1.5)
            top, bot = min(top, ey - 1.5), max(bot, ey + 1.5)
        self.vertical2 = len(self.pins) == 2 and all(p[3][0] == 0 for p in self.pins)
        label_w = max(text_w(part.value), text_w(part.ref))
        if self.vertical2:
            right = max(right, self.body[2] + label_w + 1)
        else:
            left = min(left, -label_w / 2)
            right = max(right, label_w / 2)
            top -= 4.0
            bot += 4.0
        self.box = (left, top, right, bot)


def snap(v):
    return round(round(v / G) * G, 4)


# ------------------------------------------------------------------ sheet emission
PAGES = [('A4', 297, 210), ('A3', 420, 297), ('A2', 594, 420), ('A1', 841, 594)]


def layout(sheet, syms):
    """flow layout: groups -> rows; returns (page, placements, headings, notes_y)"""
    for page, W, H in PAGES[1:]:
        placements, headings = [], []
        y = 17.0
        x0 = 17.0
        for title, parts in sheet.groups:
            items = []
            for part in parts:
                sym = syms[part.lib]
                units = sorted({u for u, *_ in sym_pins(sym) if u}) or [1]
                items += [Placed(part, sym, u) for u in units]
            headings.append((title, x0, y))
            y += 5.0
            x, rowh = x0, 0.0
            for it in items:
                l, t, r, b = it.box
                w, h = r - l, b - t
                if x + w > W - 14 and x > x0:
                    x, y, rowh = x0, y + rowh + 3.0, 0.0
                placements.append((it, snap(x - l), snap(y - t)))
                x += w + 5.0
                rowh = max(rowh, h)
            y += rowh + 8.0
        notes_y = y
        if y + 5 * len(sheet.notes) < H - 42:
            return page, placements, headings, notes_y
    raise SystemExit('sheet %s does not fit' % sheet.name)


def text(s, x, y, size, key, bold=False):
    font = ['font', ['size', size, size]]
    if bold:
        font.append(['bold', 'yes'])
    return ['text', q(s), ['exclude_from_sim', 'no'], ['at', snap(x), snap(y), 0],
            ['effects', font, ['justify', 'left', 'bottom']], ['uuid', q(uid('text', key))]]


def wire(x1, y1, x2, y2, key):
    return ['wire', ['pts', ['xy', x1, y1], ['xy', x2, y2]], ['stroke', ['width', 0], ['type', 'default']],
            ['uuid', q(uid('wire', key))]]


def label(net, x, y, d, is_global, key):
    ang, just = {(1, 0): (0, 'left'), (-1, 0): (180, 'right'), (0, -1): (90, 'left'), (0, 1): (270, 'right')}[d]
    if is_global:
        return ['global_label', q(net), ['shape', 'passive'], ['at', x, y, ang], ['fields_autoplaced', 'yes'],
                eff(just=just), ['uuid', q(uid('gl', key))]]
    return ['label', q(net), ['at', x, y, ang], eff(just=just + (' bottom' if d[1] else '')), ['uuid', q(uid('lb', key))]]


def instances(path, ref, unit, extra=()):
    return ['instances', ['project', q(NAME), ['path', q(path), ['reference', q(ref)], ['unit', unit]] + list(extra)]]


def power_symbol(net, x, y, d, ref, path, lib_id=None):
    lib_id = lib_id or POWER[net]
    down_default = (net == 'GND')
    table = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270} if down_default else \
            {(0, -1): 0, (-1, 0): 90, (0, 1): 180, (1, 0): 270}
    a = table[d]
    vx, vy = x + d[0] * 5.0, y + d[1] * 4.5
    just = None
    vang = 0
    if d[0]:
        vx = x + d[0] * 3.5
        just = 'left' if d[0] > 0 else 'right'
        if a in (90, 270):
            vang = 90
            just = {(1, 0): 'left', (-1, 0): 'right'}[d] if False else just
    value_prop = ['property', q('Value'), q(net), ['at', snap(vx), snap(vy), vang],
                  eff(just=just if not vang else None, hide=(net == 'GND'))]
    return ['symbol', ['lib_id', q(lib_id)], ['at', x, y, a], ['unit', 1], ['exclude_from_sim', 'no'],
            ['in_bom', 'yes'], ['on_board', 'yes'], ['dnp', 'no'], ['uuid', q(uid('pwr', ref))],
            prop('Reference', ref, x, y, hide=True), value_prop, prop('Footprint', '', x, y, hide=True),
            ['pin', q('1'), ['uuid', q(uid('pwrpin', ref))]], instances(path, ref, 1)]


def part_symbol(pl, x, y, path):
    p = pl.part
    base_dnp = not D.fitted(p, D.BASE_VARIANT)
    variants = []
    for v in D.VARIANTS:
        dnp = not D.fitted(p, v)
        if dnp != base_dnp:
            variants.append(['variant', ['name', q(v)], ['dnp', 'yes' if dnp else 'no']])
    l, t, r, b = pl.body
    if pl.vertical2:
        rp, vp = (x + r + 1.0, y - 1.27, 'left'), (x + r + 1.0, y + 1.27, 'left')
    else:
        rp, vp = (x, y + t - 2.8, None), (x, y + b + 2.8, None)
        if len(pl.pins) == 2:
            rp, vp = (x, y - 2.8, None), (x, y + 2.8, None)
        elif any(pn[3] == (0, -1) for pn in pl.pins):
            rp = (x + l, y + t - 1.5, 'right')
            vp = (x + l, y + b + 1.5, 'right')
    ang = 90 if pl.rot in (90, 270) else 0
    if pl.vertical2 and (pl.rot == 180 or (pl.rot == 90 and p.lib in ('Device:LED', 'Device:D', 'Device:D_TVS'))):
        rp, vp = (rp[0], rp[1], 'right'), (vp[0], vp[1], 'right')  # KiCad mirrors justify here
    option = {'all': '', 'switch': 'no-LNA/Switch', 'lite': 'LNA/Lite+Wide', 'ak': 'Lite (AK5552)', 'wide': 'Lite-Wide',
              'ptt': 'PTT', 'never': 'DNP/bench'}[p.tier]
    out = ['symbol', ['lib_id', q(p.lib)], ['at', x, y, pl.rot], ['unit', pl.unit], ['exclude_from_sim', 'no'],
           ['in_bom', 'yes' if p.bom else 'no'], ['on_board', 'yes' if p.board else 'no'],
           ['dnp', 'yes' if base_dnp else 'no'], ['uuid', q(uid('sym', p.ref, pl.unit))],
           prop('Reference', p.ref, snap(rp[0]), snap(rp[1]), ang, just=rp[2]),
           prop('Value', p.value, snap(vp[0]), snap(vp[1]), ang, just=vp[2],
                hide=(p.lib == 'Connector:TestPoint'))]
    fields = [('Footprint', p.fp), ('Datasheet', p.datasheet), ('MPN', p.mpn), ('LCSC', p.lcsc),
              ('SpecRef', p.spec), ('Variants', ','.join(p.rf) if p.tier != 'never' else 'none'),
              ('Option', option), ('Note', p.note)]
    out += [prop(k, v, x, y, hide=True) for k, v in fields]
    for num, *_ in pl.pins:
        out.append(['pin', q(num), ['uuid', q(uid('pin', p.ref, num))]])
    out.append(instances(path, p.ref, pl.unit, variants))
    return out


def check_pins(syms):
    refs = set()
    for sheet in D.SHEETS:
        for _, parts in sheet.groups:
            for p in parts:
                if p.ref in refs:
                    raise SystemExit('duplicate ref ' + p.ref)
                refs.add(p.ref)
                have = {n for _, n, *_ in sym_pins(syms[p.lib])}
                if have != set(p.pins):
                    raise SystemExit('%s (%s): pin mismatch, symbol %s, design %s' % (
                        p.ref, p.lib, sorted(have - set(p.pins)), sorted(set(p.pins) - have)))


def net_sheets():
    use = {}
    for sheet in D.SHEETS:
        for _, parts in sheet.groups:
            for p in parts:
                for n in p.pins.values():
                    if n:
                        use.setdefault(n, set()).add(sheet.name)
    return use


def title_block(title):
    return ['title_block', ['title', q('rig-iq rev 0.7 main board: ' + title)], ['date', q('2026-12-07')],
            ['rev', q('0.7-draft')], ['company', q('rig-iq')]]


def header(uuid_str, page, title):
    return ['kicad_sch', ['version', '20260306'], ['generator', q('eeschema')], ['generator_version', q('10.0')],
            ['uuid', q(uuid_str)], ['paper', q(page)], title_block(title)]


def emit():
    (PRJ / 'symbols').mkdir(parents=True, exist_ok=True)
    (PRJ / 'footprints' / 'rig-iq.pretty').mkdir(parents=True, exist_ok=True)
    (PRJ / 'output').mkdir(exist_ok=True)
    shutil.copy(OLD / 'symbols' / 'rig-iq.kicad_sym', PRJ / 'symbols' / 'rig-iq.kicad_sym')
    for f in (OLD / 'footprints' / 'rig-iq.pretty').glob('*.kicad_mod'):
        shutil.copy(f, PRJ / 'footprints' / 'rig-iq.pretty' / f.name)
    shutil.copytree(OLD / 'footprints' / '3d', PRJ / 'footprints' / '3d', dirs_exist_ok=True)
    write_symbol_lib()
    write_footprints()
    (PRJ / 'sym-lib-table').write_text(
        '(sym_lib_table\n  (version 7)\n'
        '  (lib (name "rig-iq")(type "KiCad")(uri "${KIPRJMOD}/symbols/rig-iq.kicad_sym")(options "")(descr "copied from rev 0.6"))\n'
        '  (lib (name "rig-iq07")(type "KiCad")(uri "${KIPRJMOD}/symbols/rig-iq07.kicad_sym")(options "")(descr "rev 0.7 symbols"))\n)\n')
    (PRJ / 'fp-lib-table').write_text(
        '(fp_lib_table\n  (version 7)\n'
        '  (lib (name "rig-iq")(type "KiCad")(uri "${KIPRJMOD}/footprints/rig-iq.pretty")(options "")(descr "rig-iq footprints"))\n)\n')

    lib_ids = {p.lib for s in D.SHEETS for _, parts in s.groups for p in parts}
    lib_ids |= set(POWER.values()) | {'power:PWR_FLAG'}
    syms = {i: flat_symbol(i) for i in lib_ids}
    check_pins(syms)
    use = net_sheets()

    root_uuid = uid('root')
    pwr_n, flg_n = [0], [0]
    for index, sheet in enumerate(D.SHEETS):
        sheet_uuid = uid('sheetsym', sheet.name)
        path = '/%s/%s' % (root_uuid, sheet_uuid)
        page, placements, headings, notes_y = layout(sheet, syms)
        body, used = [], {p.part.lib for p, _, _ in placements}
        for t, x, y in headings:
            body.append(text(t, x, y, 2.0, (sheet.name, t), True))
        for i, s in enumerate(sheet.notes):
            body.append(text(s, 17, notes_y + 4 * i, 1.5, (sheet.name, 'note', i)))
        for pl, x, y in placements:
            p = pl.part
            body.append(part_symbol(pl, x, y, path))
            seen = {}
            for num, px, py, d, hid in pl.pins:
                net = p.pins[num]
                ax, ay = snap(x + px), snap(y + py)
                if (ax, ay) in seen:
                    if seen[(ax, ay)] != net:
                        raise SystemExit('%s: stacked pins on different nets' % p.ref)
                    continue
                seen[(ax, ay)] = net
                key = (sheet.name, p.ref, num)
                if net is None:
                    body.append(['no_connect', ['at', ax, ay], ['uuid', q(uid('nc', *key))]])
                    continue
                bx, by = snap(ax + d[0] * STUB), snap(ay + d[1] * STUB)
                body.append(wire(ax, ay, bx, by, key))
                if net in POWER:
                    pwr_n[0] += 1
                    used.add(POWER[net])
                    body.append(power_symbol(net, bx, by, d, '#PWR%03d' % pwr_n[0], path))
                else:
                    body.append(label(net, bx, by, d, len(use[net]) > 1, key))
        # PWR_FLAGs in a row under the title
        for i, net in enumerate(sheet.flags):
            flg_n[0] += 1
            used.add('power:PWR_FLAG')
            fx, fy = snap(dict(PAGES_W)[page] - 100 + 22 * i), snap(30)
            ref = '#FLG%02d' % flg_n[0]
            body.append(wire(fx, fy, fx, fy + STUB, (sheet.name, 'flag', net)))
            flag = power_symbol('GND', fx, fy, (0, 1), ref, path, 'power:PWR_FLAG')
            flag[2] = ['at', fx, fy, 0]
            for c in kids(flag, 'property'):
                if str(c[1]) == 'Value':
                    c[:] = prop('Value', 'PWR_FLAG', fx, snap(fy - 5.08))
            body.append(flag)
            if net in POWER:
                pwr_n[0] += 1
                used.add(POWER[net])
                body.append(power_symbol(net, fx, snap(fy + STUB), (0, 1), '#PWR%03d' % pwr_n[0], path))
            else:
                body.append(label(net, fx, snap(fy + STUB), (0, 1), len(use[net]) > 1, (sheet.name, 'flag', net)))
        doc = header(uid('file', sheet.name), page, sheet.title)
        doc.append(['lib_symbols'] + [syms[i] for i in sorted(used)])
        doc += body
        (PRJ / (sheet.name + '.kicad_sch')).write_text(dump(doc) + '\n')

    # root sheet
    doc = header(root_uuid, 'A3', 'top level')
    doc.append(['lib_symbols'])
    for i, s in enumerate(D.ROOT_NOTES):
        doc.append(text(s, 20, 20 + 6 * i, 2.0, ('root', i), i == 0))
    for i, sheet in enumerate(D.SHEETS):
        x, y = snap(25 + 95 * (i % 4)), snap(65 + 50 * (i // 4))
        doc.append(['sheet', ['at', x, y], ['size', 80.01, 30.48], ['exclude_from_sim', 'no'], ['in_bom', 'yes'],
                    ['on_board', 'yes'], ['dnp', 'no'], ['stroke', ['width', 0.1524], ['type', 'solid']],
                    ['fill', ['color', 0, 0, 0, '0.0000']], ['uuid', q(uid('sheetsym', sheet.name))],
                    prop('Sheetname', sheet.name, x, snap(y - 1.27), just='left bottom'),
                    prop('Sheetfile', sheet.name + '.kicad_sch', x, snap(y + 31.75), just='left top'),
                    ['instances', ['project', q(NAME), ['path', q('/' + root_uuid), ['page', q(i + 2)]]]]])
        doc.append(text(sheet.title, x + 3, y + 17, 1.8, ('root', 'st', sheet.name)))
    doc.append(['sheet_instances', ['path', q('/'), ['page', q('1')]]])
    (PRJ / (NAME + '.kicad_sch')).write_text(dump(doc) + '\n')
    write_project()


PAGES_W = [(p, w) for p, w, _ in PAGES]


def write_project():
    pro = json.loads((OLD / 'rig-iq.kicad_pro').read_text())
    out = {k: pro[k] for k in ('erc',) if k in pro}
    out['meta'] = {'filename': NAME + '.kicad_pro', 'version': 3}
    out['schematic'] = {'variants': [{'name': n, 'description': v[2]} for n, v in D.VARIANTS.items()]}
    out['libraries'] = {'pinned_footprint_libs': [], 'pinned_symbol_libs': []}
    path = PRJ / (NAME + '.kicad_pro')
    if path.exists():       # keep the layout's net classes and design rules
        old = json.loads(path.read_text())
        out.update({k: old[k] for k in ('board', 'net_settings') if k in old})
    path.write_text(json.dumps(out, indent=2) + '\n')


# ------------------------------------------------------------------ verification
def check_netlist(path):
    t = parse(Path(path).read_text())
    got = {}
    for n in kids(kid(t, 'nets'), 'net'):
        name = str(kid(n, 'name')[1])
        for node in kids(n, 'node'):
            got[(str(kid(node, 'ref')[1]), str(kid(node, 'pin')[1]))] = name
    want = {}
    for s in D.SHEETS:
        for _, parts in s.groups:
            for p in parts:
                for num, net in p.pins.items():
                    want[(p.ref, num)] = net
    errors = []
    names = {}
    for k, net in want.items():
        g = got.get(k)
        if net is None:
            if g and not g.startswith('unconnected-'):
                errors.append('%s.%s should be NC, is %s' % (k + (g,)))
            continue
        if g is None:
            errors.append('%s.%s missing (want %s)' % (k + (net,)))
            continue
        if g.rsplit('/', 1)[-1] != net:
            errors.append('%s.%s: want %s, got %s' % (k + (net, g)))
        names.setdefault(net, set()).add(g)
    for net, gs in names.items():
        if len(gs) > 1:
            errors.append('net %s split into %s' % (net, sorted(gs)))
    extra = set(got) - set(want)
    errors += ['unexpected node %s.%s' % k for k in sorted(extra)]
    print('netlist check: %d pins, %d nets, %d errors' % (len(want), len(names), len(errors)))
    for e in errors[:60]:
        print('  ' + e)
    return 1 if errors else 0


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--check':
        sys.exit(check_netlist(sys.argv[2]))
    emit()
    print('generated', PRJ)
