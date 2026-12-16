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
     'Tin-plated steel, seamless. JLC machine placed through global sourcing or consignment: not in the JLC parts '
     'library (checked 2026-12-08; the same-size Masach MS473-10F is C4365544, stock 0). Fallback: remove SH1 from '
     'the JLC BOM / CPL and solder the frame by hand', 1),
    ('MECH1', 'Shield cover 47.9 x 23.9 x 3.5', 'Wurth 3671473 (same size: Masach MS473-10C)',
     'Loose part, bought separately (not through the JLC order): snap on after bring-up', 1),
    ('MECH2', 'U.FL to U.FL jumper, 50 mm', 'generic',
     'Loose part: U.FL / MHF1 plug both ends, 1.13 mm micro-coax, 50 ohm, 50 mm (100 mm also works); '
     'main J1002 to daughterboard J2', 1),
    ('MECH3', 'Standoff M2 x 11, hex 4 mm, female-female', 'Dremec 111X11 (TME TFF-M2X11/DR111)',
     'Loose part: brass, nickel plated; 11 mm = 8.5 mm socket J1101 + 2.5 mm header insulator J1. '
     'Same size in zinc-plated steel: Dremec 121X11', 3),
    ('MECH4', 'Screw M2 x 5, slotted cheese head DIN 84 / ISO 1207, A2', 'Accu SFE-M2-5-A2',
     'Loose part: head 3.8 mm dia x 1.3 mm. 3 on the daughterboard (no washer at H1 / H2), '
     '3 from under the main board. No larger head at H1 / H2: it sits beside the shield frame', 6),
    ('MECH5', 'Washer M2 nylon DIN 125, 2.2 x 5 x 0.3 (H3)', 'MFW010A',
     'Loose part: under the screw head at H3 only', 1),
    ('NOTE1', 'Hand soldering J1', '-',
     'Assembly note: J1 is soldered by hand from the top side after reflow. Pins 1 / 2 (+5V_L) are next to the '
     'grounded shield frame: use a fine tip and measure +5V_L (J1 pin 1) to GND before the first power-up', 0),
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
