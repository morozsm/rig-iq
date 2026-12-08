# rig-iq Lite / Lite-Wide daughterboard: layout report (first draft, 2026-12-08)

**Status: a draft for review. Do not order.** Nothing has been built or measured. The bench-gated risks of
`SCHEMATIC-REPORT.md` section 8 come first.

![floorplan](output/floorplan.png)

| Top | Bottom |
|---|---|
| ![top](output/render-top.png) | ![bottom](output/render-bottom.png) |

## 1. Result

| Check | Result |
|---|---|
| DRC (`kicad-cli pcb drc --severity-all --schematic-parity --refill-zones`, 10.0.6) | **0 errors, 0 unconnected, 0 parity issues**, 2 warnings: J1 silk reaches past the board edge (`output/drc.txt`) |
| ERC | **0 violations** (`output/erc.rpt`) |
| Independent probe of the filled board (`output/probe.txt`) | sections 4 to 6 |
| Manufacturing verdict | **INCOMPLETE**: no JLC DFM or placement preview, no Gerber viewer, 160 / 155 parts without an LCSC number |

DRC rules that are looser than KiCad's defaults, each for a stated reason:

* copper to edge 0.2 mm (JLC routed outline): J1 pins 23 and 24 are 0.21 mm from the edge, and both the pins and the
  edge are fixed by the main board;
* J1 ground pins may have one thermal spoke; U5 / U6 thermal-via pads connect solid;
* clearance 0.127 mm; RF class 0.2 mm, plus a custom rule of 0.4 mm from RF to any pour.

The KiCad review and manufacturing skills expect Konnect MCP tools, which were not available. The checks above use
`kicad-cli` and the project's own scripts.

## 2. Outline fit

**The outline is unchanged: 59.0 x 54.7 mm. The circuit fits only with parts on both sides in Lite-Wide.**

Courtyards add up to about 2000 mm2 on 3245 mm2. On one side that is about 66 % fill, too dense for a left-to-right
RF floorplan. So the parts that only Lite-Wide fits went to the bottom.

| Variant | Placed by machine | of these on the bottom |
|---|---|---|
| Lite | 206 | **0** (single-sided SMT) |
| Lite-Wide | 214 | **69** (two-sided assembly) |

Also on the bottom: C214 (DNP option) and the secondary test points TP701/702/705/706/709/710 and TP801 to TP804.
A larger outline would be needed for single-sided Lite-Wide; I did not size it, and it would change the main board.

Mating, read back from the board file (mm from the daughterboard's top-left corner = main board (29.5, 35.8)):

| Item | Daughterboard | Main board |
|---|---|---|
| J1 pin 1 (bottom side) | (9.90, 25.70) | J1101 pin 1 (39.4, 61.5) |
| J1 pin 2 / pin 23 | (7.36, 25.70) / (9.90, 53.64) | as `lite-header-pinout.md` |
| H1 / H2 / H3 (M2.5) | (3.5, 2.7) / (55.5, 2.7) / (55.5, 44.2) | H1101 / H1102 / H1103 |

* **H3: use a nylon washer.** A mask-covered track (`LEG_P2`, the Q+ op-amp output) passes 1.8 mm from the hole
  centre, inside an M2.5 screw head.
* Toroid clearance is set by the outline, which stays inside the main board's keep-out (1.2 mm, main report).
* Not checked: bottom-side part height of Lite-Wide (SOIC-8, about 1.75 mm) against main-board parts under it in the
  stack of about 11 mm.

## 3. Floorplan

Signal flow is left to right along the top, then down and back left:

1. J2 (U.FL), pad and clamp: top left.
2. LPF bank: U1 and U15 at x = 12.5 and 45, six branches as columns between them. The buses are nested L shapes, so
   only `LPF_IN` and `LPF_OUT` need one short hop each on L4 at U1, with ground vias beside it.
3. 3 dB pad option, then the mixer U2 at the top right; sampling capacitors 3.5 to 5.0 mm from its pins.
4. I and Q op-amps (U3, U4) below the mixer, with identical placement cells.
5. AK5552 at the bottom with mirrored input networks; AD7380 on the bottom side.
6. LO (Y1, Si5351A, dividers, select mux) across the middle, feeding the mixer from the left.
7. 5 V boost (U12, L201) bottom left, as far from the mixer, LPF and ADC as the board allows.

**Boost ground return:** there is no separate ground net or L2 split. L2 stays solid; the boost parts are grouped so
that their loop closes locally, far from the sensitive blocks. Treat boost spurs as a bench item.

## 4. Stackup, RF and planes

JLC **JLC04161H-7628** (select it in the order form), as the main board.

| Layer | Use | Dielectric below |
|---|---|---|
| L1 | RF, signals, ground pour | prepreg 7628, 0.2104 mm, er 4.4 |
| L2 | **solid ground, no tracks** | core 1.065 mm, er 4.6 |
| L3 | ground pour, signals | prepreg 0.2104 mm |
| L4 | signals, ground pour, Lite-Wide parts | |

RF is **0.34 mm** microstrip. The main-board 2-D solver gives 49.99 ohm (48.97 ohm with a pour at 0.4 mm). The JLC
calculator was not run.

| Probe item | Result |
|---|---|
| RF to top pour | 0.400 mm minimum |
| Signal vias within 0.65 mm of RF tracks or pads | 0 |
| Bottom-side pads under RF | 0 |
| L3 / L4 copper in the U.FL and mixer keep-out boxes | none |
| L2 under RF | solid except via antipads: the two bus hops (and 0.15 to 0.23 mm2 of the neighbouring LPF1 / LPF6 strips), and the `Q1` / `Q2` layer changes |

**Deviation: tracks do pass under RF and LO lines.** No clock, I2C, SPI or I2S net does. What does:

* on L4 under RF (L2 and L3 between): static controls `LPF_S0`, `LPF_S1`, `LPF_OEA_N`, `LPF_OEB_N`; rails
  `3V3_QSD`, `3V3_LO`, `VOPA`; bias `VREF_Q`; and **Lite-Wide filter nodes** (`W*`, `U17` / `U18` inputs). `W3_P2`
  passes under 15 RF / LO nets. These are baseband analog nodes behind two planes, but they are signals, not DC;
* on L3 next to `LO_S1` / `Q2` (L2 between): `3V3_QSD`, `VCC25`, `VOPA`, `LO_DIRECT` (static), one `U17A` input.

**RF option stubs:** the DNP resistors R303 (pad bypass) and R308 / R309 / R311 (3 dB pad) leave pad stubs of
about 1.5 to 2 mm on four RF nets, the same in both variants. At 54 MHz they are electrically negligible.

**LPF inductors are parallel**, not orthogonal as the spec's layout rules suggest (marked EST there). Coupling
between branches can limit stop-band rejection: measure it.

## 5. LO and I/Q symmetry

Shortest copper path, pad centre to pad centre:

| LO path | mm | vias |
|---|---|---|
| `LO_S0` R909 to U2 / `LO_S1` R908 to U2 | **29.33 / 29.33** | 0 / 0 |
| `LO_Y2` / `LO_Y1`, mux to series R | **1.43 / 1.43** | 0 / 0 |
| `Q1` / `Q2`, flip-flop to mux | **11.96 / 11.78** | 2 / 2 |
| `LO4F` to U8 clock 1 / clock 2 | 4.72 / 10.07 | 0 |

The `LO4F` difference (5.35 mm, about 35 ps) is about 0.7 degrees at a 54 MHz LO, inside the spec's skew budget.

**Deviation: the I/Q baseband is not length matched.** The op-amp cells are identical, the connections between the
blocks are not.

| Leg | mixer to sampling cap | to coupling cap | op-amp to ADC resistor |
|---|---|---|---|
| I+ (`P0`) | 5.0 | 24.1 (2 vias) | 13.4 |
| I- (`P3`) | 3.8 | 10.5 | 13.3 |
| Q+ (`P2`) | 3.5 | 29.9 (2 vias) | 11.0 |
| Q- (`P1`) | 4.0 | 8.1 | 19.4 |

Between I and Q the largest difference is 6 mm; inside a differential pair it is 22 mm. By my estimate this does not
matter at baseband (under 0.01 degree at 200 kHz, tens of milliohms against kiloohm-level resistors), but pickup is
not equal on the legs. If the rule is meant literally, re-route these eight connections by hand in KiCad.

## 6. ADC digital lines

| Line | source pin to 33 ohm | 33 ohm to J1 |
|---|---|---|
| BICK / `ADC_CLK` | 3.3 mm | 45.0 mm |
| SDTO / `ADC_D0` | 2.5 mm | 44.3 mm |
| LRCK / `ADC_D1` | 2.5 mm | 35.1 mm |

BICK and SDTO differ by 1.5 mm in total (spec: within 5 mm). `AK_MCLK` is 9.4 mm. In Lite, `ADC_CLK` has an 11.9 mm
unterminated branch to the unfitted AD7380.

## 7. Shielding

The fence is footprint SH1: ground strips (mask open, no paste) around the RF / LPF / mixer / LO area, with 24
ground vias beside them.

**It is partial: 45 % of the perimeter.** Strips are cut wherever other copper or a screw head is in the way; the
right and lower sides are almost open. **A standard solder-down can will not seat on it as a closed frame.** Use it
for a hand-formed copper-foil or bent-sheet screen soldered at the strips, or give the fence its own corridor in the
next revision (which needs more board area or tighter placement).

* Height inside: allow **at least 3.0 mm**. Assumed tallest parts: 1008 inductors about 2 mm, mated U.FL plug about
  2.5 mm.
* J2 is inside the fence, so the screen needs a notch for the coax.
* The baseband op-amps and the ADC are outside.

## 8. Manufacturing files

`python3 kicad/tools/fab_export.py lite` writes to `fab/`:

* `rig-iq-lite-{Lite,Lite-Wide}-gerbers.zip`: common copper, mask, silk and drill; paste only on the pads of parts
  that variant fits;
* `*-bom-jlc.csv`, `*-cpl-jlc.csv` per variant, and `missing-lcsc.txt`.

Gerbers, drill and CPL share one origin, the lower left board corner. (The main board's export takes Gerbers from
the page origin and the CPL from the board corner; check the alignment in its placement preview.)

Checked: BOM and CPL references agree (J1 is in the BOM only: through-hole, solder by hand, **bottom side**); no
unfitted part in a CPL; Lite has no bottom paste; outline 59.0 x 54.7 mm. Holes: 156 x 0.2 mm, 494 x 0.25 mm, one
0.33 mm, 24 x 1.0 mm, 3 x 2.7 mm non-plated. The 0.2 mm drills (via 0.45 / 0.2) may cost extra.

**CPL rotation offsets** (added to the KiCad angle; community JLCKicadTools table, **not verified against JLC**):
SOT-23 -90, SOT-353 180, SOT-363 180, TSSOP / SSOP / SOIC / VSSOP / MSOP / QFN / VQFN 270, tantalum (CP_EIA) 180.
No offset for chip R / C / L, crystals, U.FL. **Check every polarised part in the placement preview**, and the
bottom-side parts of Lite-Wide in particular.

## 9. Open items

1. Bench gates below, before any order.
2. LCSC numbers: 160 (Lite) / 155 (Lite-Wide) parts have none. Stock risks are in `SCHEMATIC-REPORT.md` section 10.
3. X1, X2, Y1: no part chosen; footprints assume the usual 3225 pinout.
4. JLC impedance calculator, DFM upload, placement preview, a Gerber viewer pass.
5. Review by a second person or agent; none has been done.
6. Decide: partial shield (section 7), I/Q matching (section 5), two-sided Lite-Wide (section 2).
7. Fiducials: three on the top (FID1 to FID3, layout only), **none on the bottom** for Lite-Wide's second side.
8. Autorouted nets are electrically clean in DRC but untidy: many short segments, corners and detours. Hand cleanup
   in KiCad is worthwhile.

## 10. Bench checks

| Check | Where |
|---|---|
| CBTLV3253 switching overlap at 54 MHz | TP902 / 903 (`LO_S1`, `LO_S0`), TP501 (`QSD_IN`), TP502 to 505, TP601 to 604 |
| BICK 24.576 MHz into the CH32V305 | TP704, TP707, TP708, TP703, ground TP711; 33 ohm R728 to R730 |
| Si5351A at 216 MHz | TP901, TP904 / 905, ground TP906; `LO_DIRECT` high, or move the 0 ohm links R908 / R909 to R910 / R911 |
| Image rejection before and after calibration | I/Q baseband test points |
| LPF branch response and stop band (parallel inductors, partial screen) | `LITE_RF` to TP501 |
| Boost spurs in the baseband spectrum, boost on and off | Lite, `AVDD_A` |
| MCU and I2C spurs through the stack, with and without the screen | ADC output |
| Fit: header mating, standoffs, H3 washer, toroid and underside clearance | assembled stack |

## 11. How it is made

```
python3 kicad/tools/pcblite_gen.py            # placement, hand routes, router, finisher, trim, board, BOM / CPL
kicad-cli pcb drc ... --refill-zones --save-board   # see kicad/tools/pcblite_kicad.sh (DRC, ERC, renders, probe)
python3 kicad/tools/fab_export.py lite
```

* Placement and the hand routes (RF, LO, I/Q) are tables in `kicad/tools/pcblite_layout.py`.
* The main router is the main board's, imported unchanged. It is time limited and left 8 nets open here;
  `pcblite_finish.py` (rip-up and reroute) closed them and `pcblite_trim.py` removed unused copper.
* The main-router result is cached in `output/route-cache.json`. A change to the layout or model files forces a new
  run (about 16 minutes), which may not end the same way.
* **After the first manual edit in KiCad, stop running the generator.**
