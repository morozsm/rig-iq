"""Board file, project rules, BOM and CPL of the Lite daughterboard (reuses the rev 0.7 s-expression writer)."""
import csv
import json
import re
import types

import gen_rev07_sch as G
import pcb07_kio as K
import pcb07_model as M
import pcb07_route as R
import pcblite_model as LM
import pcblite_layout as L
import pcblite_silk as SILK
import pcblite_can as CAN
import stackup as STACKUP

Q, n = G.q, K.n
# footprint_node() asks the design module whether a part is fitted in the base variant
K.D = types.SimpleNamespace(BASE_VARIANT='Lite', fitted=lambda part, variant: not part.dnp)

# KiCad -> JLC rotation, added to the KiCad angle: same community table (JLCKicadTools) as the main board, plus
# the packages this board adds. NOT verified against JLC: check every IC in the placement preview.
ROT_FIX = [(r'^SOT-23', -90), (r'^SOT-353', 180), (r'^SOT-363', 180), (r'^TSSOP-', 270), (r'^SSOP-', 270),
           (r'^SOIC-', 270), (r'^VSSOP-', 270), (r'^MSOP-', 270), (r'^QFN-', 270), (r'^VQFN-', 270),
           (r'^CP_EIA-', 180)]
NO_CPL = {'J1'}                # through-hole, soldered by hand
HAND = {'J1'}                  # not in the JLC BOM (listed in fab/hand-parts.txt)


def mirror(node):
    """turn a footprint node written for the top side into the same footprint on the bottom side"""
    angle = float(next(c for c in node[1:] if isinstance(c, list) and str(c[0]) == 'at')[3])

    def side(name):
        s = str(name).strip('"')
        return Q(('B.' if s.startswith('F.') else 'F.' if s.startswith('B.') else s[:2]) + s[2:])

    def walk(c, local):
        if not isinstance(c, list):
            return
        head = str(c[0])
        if head in ('layer', 'layers'):
            c[1:] = [side(v) for v in c[1:]]
        elif head in ('start', 'end', 'mid', 'center', 'xy') and local:
            c[2] = n(-float(c[2]))
        elif head == 'at' and local:
            c[2] = n(-float(c[2]))
            if len(c) > 3:                                   # stored angle = footprint angle - local angle
                c[3] = n((2 * angle - float(c[3])) % 360)
        for x in c[1:]:
            walk(x, local)
        if head == 'effects' and not any(isinstance(x, list) and str(x[0]) == 'justify' for x in c):
            c.append(['justify', 'mirror'])

    for c in node[1:]:
        if not isinstance(c, list):
            continue
        head = str(c[0])
        if head in ('at', 'uuid'):
            continue
        walk(c, head not in ('zone', 'model'))
    return node


def board_text(text, x, y, layer='F.SilkS', size=0.8):
    node = K.board_text(text, x, y, layer, size)
    if layer.startswith('B.'):
        node[-1].append(['justify', 'mirror'])
    return node


FP_NAME = 'WE_SHC_3670473_Frame'


def custom_pad(sample, poly, layers, key, net=None):
    """a pad of arbitrary shape: the polygon, with a small round anchor on the land centre line"""
    ax, ay = CAN.at(sample, -0.2)
    pts = [['xy', n(x - ax), n(y - ay)] for x, y in poly]
    node = ['pad', Q('1' if net else ''), 'smd', 'custom', ['at', n(ax), n(ay)], ['size', '0.3', '0.3'],
            ['layers'] + [Q(v) for v in layers]]
    if net:
        node += [['net', Q(net)], ['zone_connect', '2']]
    node += [['options', ['clearance', 'outline'], ['anchor', 'circle']],
             ['primitives', ['gr_poly', ['pts'] + pts, ['width', '0'], ['fill', 'yes']]], K.uid('pad', 'SH1', *key)]
    return node


def fab_rect(w, h, layer, width, key):
    x0, y0 = CAN.CX - w / 2, CAN.CY - h / 2
    return ['fp_rect', ['start', n(x0), n(y0)], ['end', n(x0 + w), n(y0 + h)],
            ['stroke', ['width', n(width)], ['type', 'solid']], ['fill', 'no'], ['layer', Q(layer)],
            K.uid('rect', 'SH1', key)]


def shield_node(b):
    node = ['footprint', Q('rig-iq-lite:' + FP_NAME), ['layer', Q('F.Cu')], K.uid('fp', 'SH1'),
            ['at', n(K.OX), n(K.OY)],
            ['property', Q('Reference'), Q('SH1'), ['at', n(CAN.CX), n(CAN.CY - CAN.HY), '0'], ['layer', Q('F.Fab')],
             K.uid('prop', 'SH1', 'Reference'), ['effects', ['font', ['size', '1', '1'], ['thickness', '0.15']]]],
            ['property', Q('Value'), Q(f'WE-SHC {CAN.FRAME_MPN} frame + {CAN.COVER_MPN} cover'), ['at', '0', '0', '0'],
             ['layer', Q('F.Fab')], ['hide', 'yes'], K.uid('prop', 'SH1', 'Value'),
             ['effects', ['font', ['size', '0.8', '0.8'], ['thickness', '0.12']]]],
            ['attr', 'smd', 'board_only', 'exclude_from_pos_files', 'exclude_from_bom']]
    node.append(fab_rect(CAN.FRAME[0], CAN.FRAME[1], 'F.Fab', 0.1, 'frame'))
    node.append(fab_rect(CAN.COVER[0], CAN.COVER[1], 'F.Fab', 0.05, 'cover'))
    gnd = b.full['GND']
    # copper: the datasheet land; mask: a narrower opening on it (vias beside it stay tented); paste: stripes
    for k, (smp, poly) in enumerate(CAN.polygons(CAN.LAND_W, 12)):
        node.append(custom_pad(smp, poly, ('F.Cu',), ('cu', k), gnd))
    for k, (smp, poly) in enumerate(CAN.polygons(CAN.MASK_W, 12)):
        node.append(custom_pad(smp, poly, ('F.Cu', 'F.Mask'), ('mask', k), gnd))
    for k, (smp, poly) in enumerate(CAN.polygons(CAN.PASTE_W, 12, CAN.paste_gaps())):
        node.append(custom_pad(smp, poly, ('F.Paste',), ('paste', k)))
    x, y = CAN.COVER[0] / 2, CAN.COVER[1] / 2
    node.append(['model', Q('${KIPRJMOD}/footprints/shield-frame.wrl'),
                 ['offset', ['xyz', n(CAN.CX), n(-CAN.CY), '0']], ['scale', ['xyz', '1', '1', '1']],
                 ['rotate', ['xyz', '0', '0', '0']]])
    return node


def write_library(node):
    """the shield frame as a project footprint library, so that DRC can compare it"""
    lib = LM.PRJ / 'footprints' / 'rig-iq-lite.pretty'
    lib.mkdir(parents=True, exist_ok=True)
    body = [c for c in node[2:] if not (isinstance(c, list) and str(c[0]) in ('at', 'uuid'))]
    body = [[x for x in c if not (isinstance(x, list) and str(x[0]) in ('uuid', 'net'))] if isinstance(c, list) else c
            for c in body]
    mod = ['footprint', Q(FP_NAME), ['version', '20260206'], ['generator', Q('pcblite_gen')]] + body
    (lib / f'{FP_NAME}.kicad_mod').write_text(G.dump(mod) + '\n')
    (LM.PRJ / 'fp-lib-table').write_text(
        '(fp_lib_table\n  (version 7)\n  (lib (name "rig-iq-lite")(type "KiCad")'
        '(uri "${KIPRJMOD}/footprints/rig-iq-lite.pretty")(options "")(descr ""))\n)\n')


def silk_text_effects(size, side):
    effects = ['effects', ['font', ['size', n(size), n(size)], ['thickness', n(SILK.STROKE)]]]
    if side == 'B':
        effects.append(['justify', 'mirror'])
    return effects


def footprint(b, comp, silk_ref=None):
    node = K.footprint_node(b, comp)
    if comp.side == 'B':
        node = mirror(node)
        for c in node[1:]:
            if isinstance(c, list) and str(c[0]) == 'layer':
                c[1] = Q('B.Cu')
    if silk_ref:                 # designator on the silkscreen: position local to the footprint, angle absolute
        x, y, size, angle, side = silk_ref
        lx, ly = M.rot(x - comp.x, y - comp.y, -comp.angle)
        for k, c in enumerate(node):
            if isinstance(c, list) and str(c[0]) == 'property' and str(c[1]).strip('"') == 'Reference':
                node[k] = ['property', c[1], c[2], ['at', n(lx), n(ly), n(angle)], ['layer', Q(side + '.SilkS')],
                           K.uid('prop', comp.ref, 'Reference'), silk_text_effects(size, side)]
    return node


def write_board(b):
    layers = ['layers']
    for num, name, kind, alias in (
            (0, 'F.Cu', 'signal', None), (4, 'In1.Cu', 'power', None), (6, 'In2.Cu', 'mixed', None),
            (2, 'B.Cu', 'signal', None), (9, 'F.Adhes', 'user', 'F.Adhesive'), (11, 'B.Adhes', 'user', 'B.Adhesive'),
            (13, 'F.Paste', 'user', None), (15, 'B.Paste', 'user', None), (5, 'F.SilkS', 'user', 'F.Silkscreen'),
            (7, 'B.SilkS', 'user', 'B.Silkscreen'), (1, 'F.Mask', 'user', None), (3, 'B.Mask', 'user', None),
            (17, 'Dwgs.User', 'user', 'User.Drawings'), (19, 'Cmts.User', 'user', 'User.Comments'),
            (25, 'Edge.Cuts', 'user', None), (27, 'Margin', 'user', None), (31, 'F.CrtYd', 'user', 'F.Courtyard'),
            (29, 'B.CrtYd', 'user', 'B.Courtyard'), (35, 'F.Fab', 'user', None), (33, 'B.Fab', 'user', None)):
        layers.append([str(num), Q(name), kind] + ([Q(alias)] if alias else []))
    tree = ['kicad_pcb', ['version', '20260206'], ['generator', Q('pcblite_gen')], ['generator_version', Q('10.0')],
            ['general', ['thickness', '1.6'], ['legacy_teardrops', 'no']], ['paper', Q('A4')], layers,
            ['setup', ['pad_to_mask_clearance', '0'], ['allow_soldermask_bridges_in_footprints', 'no'],
             ['aux_axis_origin', n(K.OX), n(K.OY + b.H)]]]
    refs, tp_labels, leaders, dots, summary = SILK.place(b)
    lines = [f'{name}: {got}/{total} on silk' + (f'; not on silk: {", ".join(missing)}' if missing else '')
             for name, got, total, missing in summary]
    lines.append(f'test point labels: {len(tp_labels)}')
    lines += [f'  {ref}  {text}  side {side}  ({x:g}, {y:g})  {size:g} mm  {angle} deg'
              for ref, text, x, y, size, angle, side in tp_labels]
    lines.append('leader lines: ' + ', '.join(sorted(r for r, _, _ in leaders)))
    lines.append('added pin-1 dots: ' + (', '.join(d[0] for d in dots) or 'none'))
    (LM.OUT / 'silk.txt').write_text('\n'.join(lines) + '\n')
    print('\n'.join(x for x in lines if not x.startswith('  ')))
    for ref in sorted(b.comps):
        tree.append(footprint(b, b.comps[ref], refs.get(ref)))
    for ref, (p0, p1), side in leaders:
        tree.append(['gr_line', K.xy('start', p0), K.xy('end', p1),
                     ['stroke', ['width', n(SILK.STROKE)], ['type', 'solid']], ['layer', Q(side + '.SilkS')],
                     K.uid('leader', ref)])
    for ref, x, y, r, side in dots:
        tree.append(['gr_circle', K.xy('center', (x, y)), K.xy('end', (x + r, y)),
                     ['stroke', ['width', '0'], ['type', 'solid']], ['fill', 'yes'], ['layer', Q(side + '.SilkS')],
                     K.uid('pin1', ref)])
    for ref, text, x, y, size, angle, side in tp_labels:
        tree.append(['gr_text', Q(text), ['at', n(x + K.OX), n(y + K.OY), n(angle)], ['layer', Q(side + '.SilkS')],
                     K.uid('tplabel', ref), silk_text_effects(size, side)])
    node = shield_node(b)
    tree.append(node)
    write_library(node)
    tree.append(K.gr_rect((0, 0, b.W, b.H), 'Edge.Cuts', 'solid', 'outline'))
    for text, x, y, size in SILK.TEXTS_B:
        tree.append(board_text(text, x, y, 'B.SilkS', size))
    for i, (net, layer, width, p0, p1) in enumerate(b.tracks):
        tree.append(['segment', K.xy('start', p0), K.xy('end', p1), ['width', n(width)],
                     ['layer', Q(M.LAYER_NAME[layer])], ['net', Q(b.full[net])], K.uid('seg', i)])
    for i, (net, x, y) in enumerate(b.vias):
        small = (x, y) in L.SMALL_VIAS
        tree.append(['via', K.xy('at', (x, y)), ['size', n(0.45 if small else R.VIA_D)],
                     ['drill', n(0.2 if small else R.VIA_DRILL)],
                     ['layers', Q('F.Cu'), Q('B.Cu')], ['net', Q(b.full[net])], K.uid('via', i)])
    whole = [(0.3, 0.3), (b.W - 0.3, 0.3), (b.W - 0.3, b.H - 0.3), (0.3, b.H - 0.3)]
    for layer, name in (('F.Cu', 'GND top'), ('In1.Cu', 'GND plane L2'), ('In2.Cu', 'GND L3'), ('B.Cu', 'GND bottom')):
        # N3: smaller antipads on L2, so that the web between neighbouring vias survives (no merged slots)
        tree.append(K.zone(b.full['GND'], layer, whole, 0, name, 0.18 if layer == 'In1.Cu' else 0.25))
    text = G.dump(tree) + '\n'
    m = re.search(r'\(setup\b', text)
    path = LM.PRJ / f'{LM.NAME}.kicad_pcb'
    path.write_text(text[:m.end()] + '\n' + STACKUP.STACKUP_4L + text[m.end():])
    STACKUP.check_finish(path)


NETCLASS = {'Default': (0.2, 0.127), 'RF': (0.34, 0.2), 'PWR': (0.35, 0.127)}


def write_project(b):
    path = LM.PRJ / f'{LM.NAME}.kicad_pro'
    pro = json.loads(path.read_text())
    members = {'Default': (), 'RF': sorted(L.RF_NETS), 'PWR': sorted(L.POWER_NETS)}
    classes, patterns = [], []
    for prio, (name, (tw, clr)) in enumerate(NETCLASS.items()):
        classes.append({'name': name, 'track_width': tw, 'clearance': clr, 'via_diameter': R.VIA_D,
                        'via_drill': R.VIA_DRILL, 'diff_pair_width': 0.2, 'diff_pair_gap': 0.15,
                        'microvia_diameter': 0.3, 'microvia_drill': 0.1, 'bus_width': 12, 'wire_width': 6,
                        'line_style': 0, 'priority': 2147483647 if name == 'Default' else prio,
                        'pcb_color': 'rgba(0, 0, 0, 0.000)', 'schematic_color': 'rgba(0, 0, 0, 0.000)'})
        for s in members[name]:
            if s in b.full:
                patterns.append({'netclass': name, 'pattern': b.full[s].replace('(', '\\(').replace(')', '\\)')
                                 if False else b.full[s]})
    pro['net_settings'] = {'classes': classes, 'meta': {'version': 4}, 'netclass_assignments': None,
                           'netclass_patterns': patterns, 'net_colors': None}
    rules = pro.setdefault('board', {}).setdefault('design_settings', {}).setdefault('rules', {})
    # JLC 4-layer: track / space 0.127 mm, via 0.45 / 0.2, hole to hole 0.25
    rules.update({'min_clearance': 0.127, 'min_track_width': 0.15, 'min_via_diameter': 0.45,
                  'min_through_hole_diameter': 0.2, 'min_via_annular_width': 0.12, 'min_hole_to_hole': 0.25,
                  'min_hole_clearance': 0.25,
                  # JLC routed outline: 0.2 mm. J1 pins 23 / 24 sit 0.21 mm from the edge: both the pin and the
                  # edge are fixed by the main board
                  'min_copper_edge_clearance': 0.2})
    path.write_text(json.dumps(pro, indent=2) + '\n')
    dru = [
        '(version 1)',
        '(rule "50 ohm RF to pour 0.4 mm"',
        '\t(condition "A.NetClass == \'RF\' && B.Type == \'Zone\'")',
        '\t(constraint clearance (min 0.4mm)))',
        '',
        '(rule "Through-hole ground pins also on the inner planes"',
        '\t(condition "A.Type == \'Pad\' && A.Parent == \'J1\'")',
        '\t(constraint min_resolved_spokes 1))',
        '',
        '(rule "ADC thermal vias connect solid"',
        '\t(condition "A.Type == \'Pad\' && (A.Parent == \'U5\' || A.Parent == \'U6\')")',
        '\t(constraint zone_connection solid))',
    ]
    (LM.PRJ / f'{LM.NAME}.kicad_dru').write_text('\n'.join(dru) + '\n')


def write_bom_cpl(b):
    fab = LM.PRJ / 'fab'
    fab.mkdir(exist_ok=True)
    report = []
    for variant in LM.VARIANTS:
        values = LM.variant_values(variant)
        groups, rows, missing = {}, [], []
        for ref, comp in sorted(b.comps.items()):
            part = comp.part
            if part is None or not part.bom or not LM.fitted(part, variant) or ref in HAND:
                continue
            name = part.fp.split(':')[1]
            value, v_lcsc, v_mpn = values.get(ref, (part.value, part.lcsc, part.mpn))
            lcsc = v_lcsc if v_lcsc.startswith('C') else ''
            if not lcsc:
                missing.append(f'  {ref}  {value}  Global Sourcing, MPN {v_mpn}')
                value = value if value == v_mpn else f'{value} [{v_mpn}]'
            g = groups.setdefault((name, lcsc or value), {'refs': [], 'values': set(), 'lcsc': lcsc})
            g['refs'].append(ref)
            g['values'].add(value)
            if ref in NO_CPL:
                continue
            rot = comp.angle + next((d for pat, d in ROT_FIX if re.match(pat, name)), 0)
            rows.append([ref, '%.3fmm' % comp.x, '%.3fmm' % (b.H - comp.y), 'Bottom' if comp.side == 'B' else 'Top',
                         '%g' % (rot % 360)])
        # the shield frame is machine placed (no LCSC number: JLC global sourcing or consignment); the cover is
        # a loose part and is not in these files
        groups[(FP_NAME, 'SH1')] = {'refs': ['SH1'], 'values': {f'Wurth {CAN.FRAME_MPN} shield frame [{CAN.FRAME_MPN}]'},
                                    'lcsc': ''}
        rows.append(['SH1', '%.3fmm' % CAN.CX, '%.3fmm' % (b.H - CAN.CY), 'Top', '0'])
        missing.append(f'  SH1  shield frame  Global Sourcing, MPN {CAN.FRAME_MPN}')
        with open(fab / f'{LM.NAME}-{variant}-bom-jlc.csv', 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
            for (name, _), g in sorted(groups.items(), key=lambda kv: sorted(kv[1]['refs'])[0]):
                w.writerow(['/'.join(sorted(g['values'])), ','.join(sorted(g['refs'])), name, g['lcsc']])
        with open(fab / f'{LM.NAME}-{variant}-cpl-jlc.csv', 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
            w.writerows(rows)
        bottom = sum(1 for r in rows if r[3] == 'Bottom')
        report.append(f'{variant}: {len(rows)} placed parts ({bottom} on the bottom), '
                      f'{len(missing)} without an LCSC number')
        report += missing
    report += ['', 'hand soldered, not in the JLC BOM or CPL: ' + ', '.join(sorted(HAND))]
    (fab / 'missing-lcsc.txt').write_text('\n'.join(report) + '\n')
    print('\n'.join(x for x in report if not x.startswith(' ')))


def write_all(b, clear, court, unconnected):
    write_project(b)
    write_board(b)
    write_bom_cpl(b)
    (LM.OUT / 'model-check.txt').write_text('\n'.join(['clearance:'] + clear + ['courtyard:'] + court +
                                                      ['unconnected:'] + unconnected + ['router:'] + b.failures)
                                            + '\n')
