# J_LITE: main board to Lite daughterboard (shared pinout)

Single reference for both schematics (rev 0.7 main board `J1101`, daughterboard header `J1`).
Source: section 12 of `rev07-main-schematic-spec.md` and section 2 of `lite-daughterboard-schematic-spec.md`.
Change this file and both schematics together.

Connector (decided 2026-12-07, schematic review M-B1):

| Board | Part | Side | KiCad footprint |
|---|---|---|---|
| Main, `J1101` | 2 x 12 **female** socket, vertical, 8.5 mm (HCTL PM254-2-12-Z-8.5, LCSC C2897413) | **top** (F.Cu) | `Connector_PinSocket_2.54mm:PinSocket_2x12_P2.54mm_Vertical` |
| Daughterboard, `J1` | 2 x 12 **male** pin header, vertical | **bottom** (B.Cu) | `Connector_PinHeader_2.54mm:PinHeader_2x12_P2.54mm_Vertical`, flipped to B.Cu |

Numbering: odd pins in one row, even pins in the other (KiCad `Conn_02x12_Odd_Even`).

| Pin | Net | Dir (seen from main) | Pin | Net | Dir (seen from main) |
|---|---|---|---|---|---|
| 1 | `+5V_L` | power out | 2 | `+5V_L` | power out |
| 3 | GND | | 4 | GND | |
| 5 | `3V3A` | power out | 6 | `3V3A` | power out |
| 7 | `3V3D` | power out (logic reference) | 8 | GND | |
| 9 | `ADC_CLK` | in (AK5552) / out (Wide) | 10 | GND | |
| 11 | `ADC_D0` | in | 12 | GND | |
| 13 | `ADC_D1` | in | 14 | `ADC_CS` | out |
| 15 | `I2C_SCL` | out (open drain) | 16 | `I2C_SDA` | bidirectional |
| 17 | `LPF_S0` | out | 18 | `LPF_S1` | out |
| 19 | `LNA_EN_LITE` (= `LNA_EN`) | out | 20 | `LO_DIRECT` | out |
| 21 | `CAL_EN` | out | 22 | `ADC_PDN` | out |
| 23 | `LITE_ID` | analog in | 24 | GND | |

RF is not on this header: `LITE_RF` goes by U.FL (main `J1002`, daughterboard `J2`) with 1.13 mm micro-coax.

## Electrical notes

- All logic is 3.3 V.
- `I2C_SCL`, `I2C_SDA`: 2.2 k pull-ups to `3V3D` are on the main board. None on the daughterboard.
- `LITE_ID`: **10 k pull-up to `3V3A` on the main board**; resistor to GND on the daughterboard.
  10 k = Lite (AK5552), reads 1.65 V. 22 k = Lite-Wide (AD7380), reads 2.27 V. Open = absent, reads 3.3 V.
- `ADC_CLK`, `ADC_D0`: the main board has a 33 ohm resistor in each MCU leg. Source termination for signals
  driven by the daughterboard (`ADC_CLK` in AK mode, `ADC_D0`, `ADC_D1`) is on the daughterboard.
  In Wide mode the MCU drives `ADC_CLK` through its own 33 ohm leg.
- `+5V_L` comes from USB VBUS through a PTC and two ferrite beads (about 4.6 to 5.1 V). 10 uF at the main-board header.
- `+5V_L` and the header are fitted only in the Lite assembly (main-board variant `D4-Lite`).
- `3V3A` and `3V3D` come from 300 mA LDOs on the main board.

## Positions from the main-board layout (rev 0.7 draft, layout fix round 1)

J1101 moved next to the MCU: it is now near the **left** edge of the daughterboard, not near the middle.
The daughterboard outline on the main board did not move.

Seen from the top, relative to J1101 pin 1 (x right, y down, mm). Main-board coordinates: `LAYOUT-REPORT.md`.

| Item | x | y |
|---|---|---|
| Pin 2 | -2.54 | 0 |
| Pin 23 | 0 | 27.94 |
| H1101 | -6.4 | -23.0 |
| H1102 | 45.6 | -23.0 |
| H1103 | 45.6 | 18.5 |
| Daughterboard outline | -9.9 to 49.1 | -25.7 to 29.0 |

## LPF bank select with six branches

Two select lines (`LPF_S0`, `LPF_S1`) address only four of the six branches. The daughterboard draft
(branch `lite-daughterboard-schematic`, commit ae0c7f6) solves this on its own side: an I2C expander
PCA9536 at **0x41** enables mux bank A or B. Pin 19 is unconnected there. Firmware must drive it.
I2C addresses on this bus: Si5351 0x60, PCA9536 0x41, plus the AK5552.

Fallback on the main board, not used by default: pin 19 can carry a third select bit `LPF_S2`
(MCU PC12) by fitting `R1108` instead of `R1107`.

## Mating, pin 1 and keying

The daughterboard is stacked face up (components on top) above the main board.

- **Pin 1 meets pin 1.** On the daughterboard, place the `PinHeader` footprint and flip it to B.Cu in the
  PCB editor. KiCad mirrors a bottom-side footprint automatically: do **not** mirror the symbol, swap
  rows or renumber pins by hand.
- Seen from the top, with pin 1 at the origin: main socket (top side) has pin 2 at x = -2.54 mm and pin 3
  at y = +2.54 mm. The flipped male header has the same positions. (Unflipped, the `PinHeader` footprint
  has pin 2 at x = +2.54 mm.) Check in layout that both boards put pin 1 at the same board coordinates
  and use the same rotation.
- **Keying: 3 x M2.5 mounting holes in an asymmetric pattern**, so the daughterboard fits one way only.
  The 2 x 12 pair itself is not keyed. Positions are defined during layout and must be copied to both
  boards (main board: `H1101`-`H1103`).
- Board spacing: 8.5 mm socket plus the male header insulator (about 2.5 mm), so about 11 mm standoffs.
  Confirm with the parts actually bought. The standing FT50 toroids on the main board are taller than
  that: keep the daughterboard outline clear of them.
