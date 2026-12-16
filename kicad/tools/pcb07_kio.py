"""KiCad board file, project rules, BOM and CPL writers for the rev 0.7 layout generator."""
import copy
import csv
import json
import re
import uuid

import gen_rev07_sch as G
import pcb07_layout as L
import pcb07_model as M
import pcb07_refs as REFS
import pcb07_route as R
import pcb07_tp as TP
import rev07_design as D
import stackup as STACKUP

OX = OY = 100.0
NS = uuid.UUID('6f0c1d52-7a0e-4d8e-9a39-1d2b6c0f7a11')
Q = G.q
DAUGHTER = (29.5, 35.8, 88.5, 90.5)


def uid(*key):
    return ['uuid', Q(str(uuid.uuid5(NS, ':'.join(str(k) for k in key))))]


def n(v):
    return ('%.4f' % v).rstrip('0').rstrip('.') if abs(v) > 1e-9 else '0'


def xy(tag, p):
    return [tag, n(p[0] + OX), n(p[1] + OY)]


def _modern(node):
    """convert the few legacy (module) constructs of the EasyEDA LGA footprint"""
    if not isinstance(node, list):
        return node
    head = str(node[0])
    out = [node[0]] + [_modern(c) for c in node[1:]]
    if head in ('fp_line', 'fp_circle', 'fp_arc') and G.kid(out, 'width'):
        w = G.kid(out, 'width')
        out.remove(w)
        out.append(['stroke', ['width', w[1]], ['type', 'solid']])
    if head in ('fp_line', 'fp_circle', 'fp_arc', 'fp_text', 'fp_rect'):
        lay = G.kid(out, 'layer')
        if lay:
            lay[1] = Q(str(lay[1]))
    if head == 'pad':
        out[1] = Q(str(out[1]))
        lay = G.kid(out, 'layers')
        lay[1:] = [Q(str(v)) for v in lay[1:]]
    return out


def footprint_node(b, comp, silk_ref=None):
    tree = copy.deepcopy(comp.fp.tree)
    if str(tree[0]) == 'module':
        tree = _modern(tree)
        tree = [c for c in tree if not (isinstance(c, list) and (str(c[0]) in ('tedit', 'property') or
                (str(c[0]) == 'fp_text' and str(c[1]) in ('reference', 'value'))))]
    part = comp.part
    skip = ('version', 'generator', 'generator_version', 'layer', 'property', 'attr', 'embedded_fonts')
    attr = G.kid(tree, 'attr')
    flags = [str(a) for a in attr[1:]] if attr else []
    if part is None:
        flags += ['board_only', 'exclude_from_pos_files', 'exclude_from_bom']
    else:
        if not part.bom:
            flags.append('exclude_from_bom')
        if not D.fitted(part, D.BASE_VARIANT) and (part.bom or part.tier == 'never'):
            flags.append('dnp')
    out = ['footprint', Q(comp.fpid), ['layer', Q('F.Cu')], uid('fp', comp.ref),
           ['at', n(comp.x + OX), n(comp.y + OY), n(comp.angle)]]

    def prop(name, value, layer, y, hide):
        p = ['property', Q(name), Q(value), ['at', '0', n(y), n(comp.angle)], ['layer', Q(layer)]]
        if hide:
            p.append(['hide', 'yes'])
        p += [uid('prop', comp.ref, name),
              ['effects', ['font', ['size', '0.8', '0.8'], ['thickness', '0.12']]]]
        return p

    ref = prop('Reference', comp.ref, 'F.Fab', -1.5, False)
    if silk_ref:                    # designator on the silkscreen: position local to the footprint, angle absolute
        x, y, size, angle, _ = silk_ref
        lx, ly = M.rot(x - comp.x, y - comp.y, -comp.angle)
        ref = ['property', Q('Reference'), Q(comp.ref), ['at', n(lx), n(ly), n(angle)], ['layer', Q('F.SilkS')],
               uid('prop', comp.ref, 'Reference'),
               ['effects', ['font', ['size', n(size), n(size)], ['thickness', n(REFS.STROKE)]]]]
    out.append(ref)
    out.append(prop('Value', comp.value, 'F.Fab', 1.5, True))
    if part is not None:
        for name, value in b.fields.get(comp.ref, {}).items():
            if name != 'Footprint':
                out.append(prop(name, value, 'F.Fab', 0, True))
        path, sheet = b.sym[comp.ref]
        out.append(['path', Q(path)])
        out.append(['sheetname', Q(sheet)])
    if flags:
        out.append(['attr'] + list(dict.fromkeys(flags)))
    for k, c in enumerate(tree[2:]):
        if not isinstance(c, list) or str(c[0]) in skip:
            continue
        c = copy.deepcopy(c)
        head = str(c[0])
        if head == 'pad':
            at = G.kid(c, 'at')
            local = float(str(at[3])) if len(at) > 3 else 0.0
            at[1:] = [at[1], at[2], n((local + comp.angle) % 360)]
            net = b.pins.get((comp.ref, str(c[1])))
            if part is None and comp.ref.startswith('H') and str(c[2]) != 'np_thru_hole':
                net = b.full['GND']
            c = [x for x in c if not (isinstance(x, list) and str(x[0]) in ('net', 'uuid', 'pinfunction', 'pintype'))]
            if net:
                c.append(['net', Q(net)])
            c.append(uid('pad', comp.ref, k))
        elif head == 'zone':
            for p in G.kid(G.kid(c, 'polygon'), 'pts')[1:]:
                x, y = comp.at(float(str(p[1])), float(str(p[2])))
                p[1:] = [n(x + OX), n(y + OY)]
        elif head.startswith('fp_'):
            c = [x for x in c if not (isinstance(x, list) and str(x[0]) == 'uuid')]
            c.append(uid('g', comp.ref, k))
        out.append(c)
    return out


def zone(net, layer, pts, priority, name, clearance):
    return ['zone', ['net', Q(net)], ['layer', Q(layer)], uid('zone', name), ['name', Q(name)],
            ['hatch', 'edge', '0.5'], ['priority', str(priority)], ['connect_pads', ['clearance', n(clearance)]],
            ['min_thickness', '0.15'], ['filled_areas_thickness', 'no'],
            ['fill', 'yes', ['thermal_gap', '0.25'], ['thermal_bridge_width', '0.35']],
            ['polygon', ['pts'] + [xy('xy', p) for p in pts]]]


def keepout(layers, pts, name):
    return ['zone', ['net', Q('')], ['layers'] + [Q(x) for x in layers], uid('keepout', name), ['name', Q(name)],
            ['hatch', 'edge', '0.5'], ['connect_pads', ['clearance', '0']], ['min_thickness', '0.15'],
            ['keepout', ['tracks', 'allowed'], ['vias', 'allowed'], ['pads', 'allowed'],
             ['copperpour', 'not_allowed'], ['footprints', 'allowed']],
            ['fill', ['thermal_gap', '0.25'], ['thermal_bridge_width', '0.35']],
            ['polygon', ['pts'] + [xy('xy', p) for p in pts]]]


def board_text(text, x, y, layer='F.SilkS', size=1.0):
    return ['gr_text', Q(text), ['at', n(x + OX), n(y + OY), '0'], ['layer', Q(layer)], uid('text', text, x, y),
            ['effects', ['font', ['size', n(size), n(size)], ['thickness', n(size * 0.15)]]]]


def gr_rect(box, layer, kind, name):
    return ['gr_rect', xy('start', box[:2]), xy('end', box[2:]), ['stroke', ['width', '0.1'], ['type', kind]],
            ['fill', 'no'], ['layer', Q(layer)], uid('rect', name)]


def write_board(b):
    layers = ['layers']
    for num, name, kind, alias in (
            (0, 'F.Cu', 'signal', None), (4, 'In1.Cu', 'power', None), (6, 'In2.Cu', 'power', None),
            (2, 'B.Cu', 'signal', None), (9, 'F.Adhes', 'user', 'F.Adhesive'), (11, 'B.Adhes', 'user', 'B.Adhesive'),
            (13, 'F.Paste', 'user', None), (15, 'B.Paste', 'user', None), (5, 'F.SilkS', 'user', 'F.Silkscreen'),
            (7, 'B.SilkS', 'user', 'B.Silkscreen'), (1, 'F.Mask', 'user', None), (3, 'B.Mask', 'user', None),
            (17, 'Dwgs.User', 'user', 'User.Drawings'), (19, 'Cmts.User', 'user', 'User.Comments'),
            (25, 'Edge.Cuts', 'user', None), (27, 'Margin', 'user', None), (31, 'F.CrtYd', 'user', 'F.Courtyard'),
            (29, 'B.CrtYd', 'user', 'B.Courtyard'), (35, 'F.Fab', 'user', None), (33, 'B.Fab', 'user', None)):
        layers.append([str(num), Q(name), kind] + ([Q(alias)] if alias else []))
    tree = ['kicad_pcb', ['version', '20260206'], ['generator', Q('pcb07_gen')], ['generator_version', Q('10.0')],
            ['general', ['thickness', '1.6'], ['legacy_teardrops', 'no']], ['paper', Q('A4')], layers,
            ['setup', ['pad_to_mask_clearance', '0'], ['allow_soldermask_bridges_in_footprints', 'no'],
             ['aux_axis_origin', n(OX), n(OY + b.H)]]]
    silk_refs, tp_labels, pin1, summary = REFS.place(b)
    for name, got, total, missing, led in summary:
        print(f'silk designators, {name}: {got}/{total}' + (f'; with leader: {", ".join(led)}' if led else '')
              + (f'; not on silk: {", ".join(missing)}' if missing else ''))
    for ref in sorted(b.comps):
        tree.append(footprint_node(b, b.comps[ref], silk_refs.get(ref)))
    for ref, (*_, leader) in sorted(silk_refs.items()):
        if leader:
            tree.append(['gr_line', xy('start', leader[0]), xy('end', leader[1]),
                         ['stroke', ['width', n(REFS.STROKE)], ['type', 'solid']], ['layer', Q('F.SilkS')],
                         uid('leader', ref)])
    for ref, x, y, r in pin1:
        tree.append(['gr_circle', xy('center', (x, y)), xy('end', (x + r, y)),
                     ['stroke', ['width', '0'], ['type', 'solid']], ['fill', 'yes'], ['layer', Q('F.SilkS')],
                     uid('pin1', ref)])
    tree.append(gr_rect((0, 0, b.W, b.H), 'Edge.Cuts', 'solid', 'outline'))
    tree.append(gr_rect(DAUGHTER, 'Dwgs.User', 'dash', 'daughter'))
    tree.append(board_text('Lite daughterboard outline, about 11 mm above the board',
                           (DAUGHTER[0] + DAUGHTER[2]) / 2, DAUGHTER[1] + 1.5, 'Dwgs.User'))
    for text, x, y in L.TEXTS:
        tree.append(board_text(text, x, y))
    for ref, net, text, x, y, size, angle in tp_labels:
        tree.append(['gr_text', Q(text), ['at', n(x + OX), n(y + OY), n(angle)], ['layer', Q('F.SilkS')],
                     uid('tplabel', ref),
                     ['effects', ['font', ['size', n(size), n(size)], ['thickness', n(TP.STROKE)]]]])
        print(f'TP label {ref}: {text:8s} net {net:10s} pad ({b.comps[ref].x:g}, {b.comps[ref].y:g})  '
              f'text ({x:g}, {y:g}) {size:g} mm {angle} deg')
    for i,(net, layer, width, p0, p1) in enumerate(b.tracks):
        tree.append(['segment', xy('start', p0), xy('end', p1), ['width', n(width)],
                     ['layer', Q(M.LAYER_NAME[layer])], ['net', Q(b.full[net])], uid('seg', i)])
    for i, (net, x, y) in enumerate(b.vias):
        small = (x, y) in L.SMALL_VIAS
        tree.append(['via', xy('at', (x, y)), ['size', n(0.45 if small else R.VIA_D)],
                     ['drill', n(0.2 if small else R.VIA_DRILL)],
                     ['layers', Q('F.Cu'), Q('B.Cu')], ['net', Q(b.full[net])], uid('via', i)])
    whole = [(0.3, 0.3), (b.W - 0.3, 0.3), (b.W - 0.3, b.H - 0.3), (0.3, b.H - 0.3)]
    for layer, name in (('F.Cu', 'GND top'), ('In1.Cu', 'GND plane L2'), ('In2.Cu', 'GND L3'), ('B.Cu', 'GND bottom')):
        tree.append(zone(b.full['GND'], layer, whole, 0, name, 0.25))
    for i, pts in enumerate(L.V33_POLYS):
        tree.append(zone(b.full['3V3D'], 'In2.Cu', pts, 2 + i, f'3V3D L3 {i}', 0.2))
    x0, y0, x1, y1 = L.CPL_POUR_KEEPOUT
    tree.append(keepout(['F.Cu'], [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 'no pour beside the coupled lines'))
    x0, y0, x1, y1 = L.HF_VOID
    tree.append(keepout(['In1.Cu'], [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 'L2 void under the HF through line'))
    for i, (x0, y0, x1, y1) in enumerate(L.VU_VOIDS):
        tree.append(keepout(['In1.Cu'], [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], f'L2 void under the VU through line {i + 1}'))
    for ref, nums, inner in L.CUTOUTS:
        comp = b.comps[ref]
        for p in comp.fp.pads:
            if p.num in nums and p.copper and M.F in p.layers:
                x0, y0, x1, y1 = M.bbox(comp.pad_shape(p))
                tree.append(keepout(list(inner), [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
                                    f'cut-out under {ref}.{p.num}'))
    text = G.dump(tree) + '\n'
    m = re.search(r'\(setup\b', text)
    path = M.PRJ / 'rig-iq-rev07.kicad_pcb'
    path.write_text(text[:m.end()] + '\n' + STACKUP.STACKUP_4L + text[m.end():])
    STACKUP.check_finish(path)


# ------------------------------------------------------------------ project rules
NETCLASS = {  # name: (track, clearance, diff width, diff gap)
    'Default': (0.2, 0.15, 0.2, 0.15), 'HV': (0.34, 0.2, 0.2, 0.15), 'RF': (0.34, 0.2, 0.2, 0.15),
    'USB': (L.USB_W, 0.15, L.USB_W, L.USB_GAP), 'PWR': (0.35, 0.15, 0.2, 0.15),
}


def write_project(b, hv, rf, power):
    members = {'Default': (), 'HV': sorted(hv), 'RF': sorted(rf - hv), 'PWR': sorted(power),
               'USB': ('USB_DP', 'USB_DM', 'USB_DP_MCU', 'USB_DM_MCU')}
    path = M.PRJ / 'rig-iq-rev07.kicad_pro'
    pro = json.loads(path.read_text())
    classes, patterns = [], []
    for prio, (name, (tw, clr, dw, dg)) in enumerate(NETCLASS.items()):
        classes.append({'name': name, 'track_width': tw, 'clearance': clr, 'via_diameter': R.VIA_D,
                        'via_drill': R.VIA_DRILL, 'diff_pair_width': dw, 'diff_pair_gap': dg,
                        'microvia_diameter': 0.3, 'microvia_drill': 0.1, 'bus_width': 12, 'wire_width': 6,
                        'line_style': 0, 'priority': 2147483647 if name == 'Default' else prio,
                        'pcb_color': 'rgba(0, 0, 0, 0.000)', 'schematic_color': 'rgba(0, 0, 0, 0.000)'})
        for s in members[name]:
            if s in b.full:
                patterns.append({'netclass': name, 'pattern': b.full[s]})
    pro['net_settings'] = {'classes': classes, 'meta': {'version': 4}, 'netclass_assignments': None,
                           'netclass_patterns': patterns, 'net_colors': None}
    rules = pro.setdefault('board', {}).setdefault('design_settings', {}).setdefault('rules', {})
    rules.update({'min_clearance': 0.127, 'min_track_width': 0.15, 'min_via_diameter': 0.45,
                  'min_through_hole_diameter': 0.2, 'min_via_annular_width': 0.12, 'min_hole_to_hole': 0.25,
                  'min_hole_clearance': 0.25, 'min_copper_edge_clearance': 0.3})
    path.write_text(json.dumps(pro, indent=2) + '\n')

    def names(side, nets):
        return ' || '.join("%s.NetName == '%s'" % (side, b.full[x]) for x in sorted(nets))

    import pcb07_gen as GEN
    thru = '(%s)' % names('A', GEN.VU_THRU)
    coupled = ' && '.join("B.NetName != '%s'" % b.full[x] for x in ('TAP_VU', 'FWD_VU'))
    smas = ' || '.join("A.Parent == '%s'" % r for r in
                       ('J301', 'J302', 'J401', 'J402', 'J403', 'J404', 'J801', 'J1001'))
    dru = [
        '(version 1)',
        '# base: kicad/rig-iq/rig-iq.kicad_dru (rev 0.6). Later rules win.',
        '',
        '(rule "50 ohm RF to pour (IPC-2221 B4, 0.4 mm)"',
        '\t(condition "A.NetClass == \'RF\' && B.Type == \'Zone\'")',
        '\t(constraint clearance (min 0.4mm)))',
        '',
        '(rule "HF forward port to pour (0.4 mm like every other RF line)"',
        '\t(condition "A.NetName == \'*FWD_HF\' && B.Type == \'Zone\'")',
        '\t(constraint clearance (min 0.4mm)))',
        '',
        '# 100 W voltages on the VU through line; the 0.35 mm coupler gap to TAP_VU / FWD_VU is the one exception',
        '(rule "VU through line to other copper"',
        '\t(condition "%s && %s && B.Type != \'Zone\'")' % (thru, coupled),
        '\t(constraint clearance (min 0.4mm)))',
        '',
        '(rule "VU through line and coupon: no coplanar ground within 1.05 mm"',
        '\t(condition "%s && B.Type == \'Zone\'")' % thru,
        '\t(constraint clearance (min 1.05mm)))',
        '',
        '(rule "HF through line clearance (about 300 V peak)"',
        '\t(condition "A.NetClass == \'HV\' && B.NetClass != \'HV\'")',
        '\t(constraint clearance (min 1.0mm)))',
        '',
        '(rule "Edge-launch SMA pads touch the board edge"',
        '\t(condition "A.Type == \'Pad\' && (%s)")' % smas,
        '\t(constraint edge_clearance (min 0mm)))',
        '',
        '(rule "PE42540 0.5 mm pitch LGA"',
        '\t(condition "A.Type == \'Pad\' && A.Parent == \'U801\' && B.Type != \'Zone\'")',
        '\t(constraint clearance (min 0.127mm)))',
        '',
        '(rule "Solid GND connection: RF switch, USB shield, SMA, relay and LNA returns"',
        '\t(condition "A.Type == \'Pad\' && (A.Parent == \'U801\' || A.Parent == \'J101\' || '
        'A.Parent == \'K1001\' || A.Parent == \'U903\' || %s) && A.NetName == \'GND\'")' % smas,
        '\t(constraint zone_connection solid))',
        '',
        '# THT ground pins (Lite header, SWD, USB shell) are also tied by the L2 and L3 planes: spokes on outer pours may be few',
        '(rule "Through-hole ground pins also on the inner planes"',
        '\t(condition "A.Type == \'Pad\' && (A.Parent == \'J1101\' || A.Parent == \'J201\' || A.Parent == \'J101\')")',
        '\t(constraint min_resolved_spokes 0))',
    ]
    (M.PRJ / 'rig-iq-rev07.kicad_dru').write_text('\n'.join(dru) + '\n')


# ------------------------------------------------------------------ BOM / CPL (JLC column format)
# KiCad -> JLC rotation, added to the KiCad angle. Community table JLCKicadTools cpl_rotations_db.csv (read
# 2026-12-07). USB-C: the table says 180, but the rev 0.6 JLC placement preview showed 0 is right (fab_export.py).
ROT_FIX = [(r'^SOT-23', -90), (r'^SOT-353', 180), (r'^SOT-363', 180), (r'^TSSOP-', 270), (r'^SSOP-', 270),
           (r'^SOIC-', 270), (r'^LQFP-', 270), (r'^Relay_DPDT_Omron_G6K-2F-Y', 270)]
HAND = {'T301', 'T302', 'J201', 'JP201', 'JP202',          # not in the JLC order at all
        'J1101', 'J701'}                                   # through-hole, soldered by hand (not in BOM or CPL)
NO_CPL = set()


def write_bom_cpl(b):
    fab = M.PRJ / 'fab'
    fab.mkdir(exist_ok=True)
    report = []
    for variant in D.VARIANTS:
        groups, rows, missing = {}, [], []
        for ref, comp in sorted(b.comps.items()):
            part = comp.part
            if part is None or not part.bom or ref in HAND or not D.fitted(part, variant):
                continue
            name = part.fp.split(':')[1]
            lcsc = part.lcsc if part.lcsc.startswith('C') else ''
            shown = part.value
            if not lcsc:
                missing.append(f'  {ref}  {part.value}  Global Sourcing, MPN {part.mpn}')
                shown = part.value if part.value == part.mpn else f'{part.value} [{part.mpn}]'
            g = groups.setdefault((name, lcsc or shown), {'refs': [], 'values': set(), 'lcsc': lcsc})
            g['refs'].append(ref)
            g['values'].add(shown)
            if ref in NO_CPL:
                continue
            rot = comp.angle + next((d for pat, d in ROT_FIX if re.match(pat, name)), 0)
            rows.append([ref, '%.3fmm' % comp.x, '%.3fmm' % (b.H - comp.y), 'Top', '%g' % (rot % 360)])
        with open(fab / f'rig-iq-rev07-{variant}-bom-jlc.csv', 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
            for (name, _), g in sorted(groups.items(), key=lambda kv: sorted(kv[1]['refs'])[0]):
                w.writerow(['/'.join(sorted(g['values'])), ','.join(sorted(g['refs'])), name, g['lcsc']])
        with open(fab / f'rig-iq-rev07-{variant}-cpl-jlc.csv', 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
            w.writerows(rows)
        report.append(f'{variant}: {len(rows)} placed parts, {len(missing)} without an LCSC number')
        report += missing

    report += ['', 'hand soldered, not in the JLC BOM or CPL: ' + ', '.join(sorted(HAND))]
    (fab / 'missing-lcsc.txt').write_text('\n'.join(report) + '\n')
