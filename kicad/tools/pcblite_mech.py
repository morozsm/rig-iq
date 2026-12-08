"""Mechanical BOM rows of the Lite daughterboard in output/bom-lite.csv and bom-lite-wide.csv.

    python3 kicad/tools/pcblite_mech.py        (again after every `kicad-cli sch export bom`; safe to repeat)

SpecRef MECHANICAL marks the rows; Spec starts with who fits the part.
"""
import csv
import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / 'rig-iq-lite' / 'output'
BOTH = 'Lite + Lite-Wide'
# (refs, value, mpn, spec, quantity)
ROWS = [
    ('SH1', 'Shield frame 47.3 x 23.3 x 5.3', 'Wurth 3670473 (same size: Masach MS473-10F)',
     'JLC machine placed (no LCSC number: global sourcing or consigned); tin-plated steel, seamless', 1),
    ('MECH1', 'Shield cover 47.9 x 23.9 x 3.5', 'Wurth 3671473 (same size: Masach MS473-10C)',
     'Loose part in the box: snap on after bring-up', 1),
    ('MECH2', 'U.FL to U.FL jumper, 50 mm', 'generic',
     'Loose part: U.FL / MHF1 plug both ends, 1.13 mm micro-coax, 50 ohm, 50 mm (100 mm also works); '
     'main J1002 to daughterboard J2', 1),
    ('MECH3', 'Standoff M2.5 x 11, female-female', 'generic',
     'Loose part: across flats 5 mm or less; 11 mm = 8.5 mm socket J1101 + 2.5 mm header insulator J1', 3),
    ('MECH4', 'Screw M2.5 x 5, cheese head (H1, H2 top)', 'generic ISO 1207 / DIN 84',
     'Loose part: head diameter 4.5 mm or less, head height 1.7 mm or less (it sits beside the shield, under the '
     'cover edge); no washer here; nylon preferred', 2),
    ('MECH5', 'Screw M2.5 x 5 (H3 top, 3 x from under the main board)', 'generic',
     'Loose part: any head up to 5 mm diameter', 4),
    ('MECH6', 'Washer M2.5 nylon, 5 mm OD x 0.5 (H3)', 'generic', 'Loose part: under the screw head at H3', 1),
]


def main():
    for name in ('bom-lite.csv', 'bom-lite-wide.csv'):
        path = OUT / name
        with open(path, newline='') as f:
            rows = list(csv.reader(f))
        head = rows[0]
        keep = [r for r in rows[1:] if r[head.index('SpecRef')] != 'MECHANICAL']
        for refs, value, mpn, spec, qty in ROWS:
            row = {'Refs': refs, 'Value': value, 'MPN': mpn, 'LCSC': 'none', 'Variant': BOTH, 'Spec': spec,
                   'SpecRef': 'MECHANICAL', 'Qty': str(qty)}
            keep.append([row.get(c, '') for c in head])
        with open(path, 'w', newline='') as f:
            w = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator='\n')
            w.writerows([head] + keep)
        print(name, len(keep), 'rows')


if __name__ == '__main__':
    main()
