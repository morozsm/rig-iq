# rig-iq Lite / Lite-Wide daughterboard: layout report (draft C, 2026-12-08)

**Status: a draft. Do not order.** Nothing has been built or measured. The bench-gated risks of
`SCHEMATIC-REPORT.md` section 8 come first. Draft B worked through the findings of
`docs/reviews/2026-12-08-lite-layout-review.md` (fix log in section 12). **Draft C re-places the Lite-Wide section
and closes M3** (section 15; it also lists what the re-placement cost). Draft C has not been independently reviewed.
**Decisions that are not the layout's to take are in section 14.**

![floorplan](output/floorplan.png)

| Top | Bottom |
|---|---|
| ![top](output/render-top.png) | ![bottom](output/render-bottom.png) |

## 1. Result

| Check | Result |
|---|---|
| DRC (`kicad-cli pcb drc --severity-all --schematic-parity --refill-zones`, 10.0.6) | **0 errors, 0 unconnected, 0 parity issues**, 2 warnings: J1 silk reaches past the board edge, as in draft A (`output/drc.txt`) |
| ERC | **0 violations** (`output/erc.rpt`) |
| Probe of the filled board (`output/probe.txt`) | sections 4 to 6; review items in section 12 |
| Mating, re-checked against the merged `main` board file (rev 0.7 with silk labels) | J1 / J1101 24 pins and H1 to H3 / H1101 to H1103: **0.000 mm**; pin 19 is the spare (`HDR_P19` there, unconnected here) |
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

* H3: L4 carries only ground pour within 3.2 mm of the hole centre (review N5). The inner-layer `LEG_P0` under it
  has no contact with the standoff.
* Toroid clearance is set by the outline, which stays inside the main board's keep-out (1.2 mm, main report).
* Bottom-side part height of Lite-Wide was checked by the review: about 7.5 mm of vertical gap, worst case. Draft C
  moved the bottom parts but changed none of them.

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
| Bottom-side pads under RF | **14** (was 0): C811, C812, R811, R812, R821, C855, C856 under the `LPF_IN` run, with L2 and L3 ground between. Lite-Wide parts; bare pads in Lite |
| L3 / L4 copper in the U.FL and mixer keep-out boxes | none |
| L2 under RF | solid except via antipads: the two bus hops (and 0.15 to 0.23 mm2 of the neighbouring LPF1 / LPF6 strips), and the `Q1` / `Q2` layer changes |

**Deviation: tracks do pass under RF and LO lines.** No clock, I2C, SPI or I2S net does. What does:

* on L4 under RF (L2 and L3 between): static controls `LPF_S0`, `LPF_S1`, `LPF_OEA_N`, `LPF_OEB_N`; rails
  `3V3_QSD`, `VOPA`; bias `VREF_Q`; op-amp outputs `LEG_P0`, `P2`, `P3` on their way to the Lite-Wide filter; and
  **Lite-Wide filter nodes** (`W2_P*`, `W3_P3`, several RC and op-amp input nodes). These are analog nodes behind two
  planes, but they are signals, not DC. No ADC input node (`W_A*`, `W_B*`) is among them any more;
* next to `Q2` and `LO_S1` on L3 / L4: ground, `LO_I2`, `VBIAS`, `VCC25` and one filter node
  (`Net-(C824-Pad1)`) (list in `output/probe.txt`).

**RF option stubs:** the DNP resistors R303 (pad bypass) and R308 / R309 / R311 (3 dB pad) leave pad stubs of
about 1.5 to 2 mm on four RF nets, the same in both variants. At 54 MHz they are electrically negligible.

**LPF inductors are parallel**, not orthogonal as the spec's layout rules suggest (marked EST there). Coupling
between branches can limit stop-band rejection: measure it.

## 5. LO and I/Q symmetry

Shortest copper path, pad centre to pad centre:

| LO path | mm | vias |
|---|---|---|
| `LO_S0` R909 to U2 / `LO_S1` R908 to U2 | **29.74 / 29.73** | 0 / 0 |
| `LO_Y2` / `LO_Y1`, mux to series R | **1.43 / 1.43** | 0 / 0 |
| `Q1` / `Q2`, flip-flop to mux | **11.96 / 11.78** | 2 / 2 |
| `LO4F` to U8 clock 1 / clock 2 | 11.72 / 17.07 | 0 |

`LO4F` grew by 7 mm on both branches (it now goes over C908, review N1); their difference is unchanged at 5.35 mm,
about 35 ps or 0.7 degrees at a 54 MHz LO, inside the spec's skew budget.

**Deviation: the I/Q baseband is not length matched.** The op-amp cells are identical, the connections between the
blocks are not.

| Leg | mixer to sampling cap | to coupling cap | op-amp to ADC resistor |
|---|---|---|---|
| I+ (`P0`) | 5.0 | 24.0 (2 vias) | 13.4 |
| I- (`P3`) | 3.8 | 11.1 | 13.3 |
| Q+ (`P2`) | 3.5 | 31.0 (2 vias) | 11.0 |
| Q- (`P1`) | 4.0 | 10.7 (2 vias) | 19.3 |

By my estimate this does not matter at baseband (under 0.01 degree at 200 kHz, tens of milliohms against kiloohm
level resistors), but pickup is not equal on the legs. Check image rejection on 40 m and 6 m.

## 6. ADC digital lines

| Line | source pin to 33 ohm | 33 ohm to J1 |
|---|---|---|
| BICK / `ADC_CLK` | 3.2 mm | 39.5 mm |
| SDTO / `ADC_D0` | 2.6 mm | 44.7 mm |
| LRCK / `ADC_D1` | 2.5 mm | 35.8 mm |

BICK and SDTO differ by **4.6 mm** in total (spec: within 5 mm; draft B had 1.0 mm). `ADC_CLK`, `ADC_CS` and
`ADC_D0` were re-routed in draft C and have 5, 4 and 6 vias.

`AK_MCLK` is 6.6 mm.

## 7. Shielding

The fence is footprint SH1: ground strips (mask open, no paste) around the RF / LPF / mixer / LO area, with 24
ground vias beside them.

**It is partial: 46 % of the perimeter.** Strips are cut wherever other copper or a screw head is in the way; the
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
unfitted part in a CPL; Lite has no bottom paste; outline 59.0 x 54.7 mm. Holes: 260 x 0.2 mm, 389 x 0.25 mm, one
0.33 mm, 24 x 1.0 mm, 3 x 2.7 mm non-plated. The 0.2 mm drills (via 0.45 / 0.2) may cost extra, and there are more of
them than in draft A.

**CPL rotation offsets** (added to the KiCad angle; community JLCKicadTools table, **not verified against JLC**):
SOT-23 -90, SOT-353 180, SOT-363 180, TSSOP / SSOP / SOIC / VSSOP / MSOP / QFN / VQFN 270, tantalum (CP_EIA) 180.
No offset for chip R / C / L, crystals, U.FL. **Check every polarised part in the placement preview**, and the
bottom-side parts of Lite-Wide in particular.

## 9. Open items

1. Bench gates below, before any order.
2. LCSC numbers: 160 (Lite) / 155 (Lite-Wide) parts have none. Stock risks are in `SCHEMATIC-REPORT.md` section 10.
3. X1, X2, Y1: no part chosen; footprints assume the usual 3225 pinout.
4. JLC impedance calculator, DFM upload, placement preview, a Gerber viewer pass.
5. The review fixes and draft C have not had a second independent review.
6. Section 14: decisions for the coordinator.
7. Autorouted nets are clean in DRC but untidy: many short segments, corners and detours. Hand cleanup in KiCad is
   worthwhile.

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
| Fit: header mating, standoffs, toroid and underside clearance | assembled stack |
| Ripple at f_LO on U2 pin 16 and on the `VREF_Q` returns (M1, M2) | C501, the island under C502 to C505 |
| Image rejection against frequency on 6 m (M2) | I/Q baseband |
| Supply ripple at U10 and U9 (N1) | C909, C908 |
| Lite-Wide: spurs synchronous with the SPI readout (M3) | AD7380 data, inputs terminated |
| Lite-Wide: LO-related spurs in direct mode and divider mode (section 15, LO lines beside filter nodes) | AD7380 data |

## 11. How it is made

```
python3 kicad/tools/pcblite_gen.py            # placement, hand routes, frozen copper, silk, board, BOM / CPL
sh kicad/tools/pcblite_kicad.sh               # DRC, ERC, renders, assembly drawings, layer images, probe
python3 kicad/tools/fab_export.py lite
```

* Placement and hand routes are tables in `kicad/tools/pcblite_layout.py`. The positions the first draft's auto
  placer chose are frozen in `pcblite_placed.py`; the review fixes are in `MOVES`, the draft C positions in `WIDE_C`.
* **`output/route-cache.json` now holds all copper of the board.** The generator replays it and routes nothing, so a
  regeneration takes seconds and gives the committed board. A part moved in the tables does not drag its copper.
* `pcblite_wide.py` (input `output/wide-base.json`) is the record of how the Lite-Wide section was routed. The result
  was touched up afterwards (section 15), so running it again does not reproduce the board.
* `pcblite_finish.py` now uses negotiated congestion. The earlier one-victim rip-up queue did not converge on the new
  placement.
* `pcblite_wtable.py` makes the table of section 15, `pcblite_cudiff.py` lists which nets' copper differs between
  two board files.
* Silk is `pcblite_silk.py` (rules and geometry of the main board's `pcb07_tp.py` / `pcb07_refs.py`), assembly
  drawings `pcblite_assembly.py`.
* **After the first manual edit in KiCad, stop running the generator.**

## 12. Review fix log

Numbers from `output/probe.txt` (section "REVIEW"), shortest copper path unless said otherwise.

| ID | Status | What changed | Before -> after |
|---|---|---|---|
| M1 | **fixed** | C501 beside U2 pins 15 / 16 with its own ground via; fed from C303 by a direct 0.35 mm track (2 vias, L4, outside the mixer box); all of `3V3_QSD` 0.35 mm | pin 16 to nearest capacitor 77.1 mm / 5 vias -> 1.4 mm / 0; C303 to C501 11.6 mm; narrowest 0.15 -> 0.35 mm |
| M2 | **fixed; the four returns are paired, not identical** | one 0.9 mm L1 `VREF_Q` island joins the returns of C502 to C505 and C218 (now under them, 2 ground vias). P1 and P2 drop to inner / bottom layers above their capacitors so nothing crosses the island. C217 (10 uF) moved from 30 mm away to 9 mm | 6.4 to 10.6 mm with 2 to 4 vias -> C503 / C504 2.2 mm, C502 / C505 3.8 mm to C218, no vias, all L1 |
| M3 | **fixed in draft C** (section 15) | Lite-Wide section re-placed and re-routed | `W_AN` 128.9 mm / 19 vias -> 7.9 / 0 |
| N1 | **mostly fixed** | C909, C908, C709, C714, C304, C853 at their pins; LO4F, AIN2 and the ADC escapes moved to make room | U10 11.0 -> 1.4; U9 8.3 -> 1.5; U5 pin 3 4.4 -> 1.2; U5 pin 19 6.5 -> 2.3; U7 pin 7 7.0 -> 3.2; U18 9.4 -> 2.1 mm; no vias. The review asked for under 2 mm: C714, C304 and C853 miss it. C713 (4.7 uF) is 10.9 mm from pin 19 (was 9.3) |
| N2 | **fixed except at the U2 pins** | LO_S1 run moved west, P3 moved down and left; both LO selects kept equal | 11.0 mm within 0.4 mm, gap 0.31 -> 2.3 mm within 1 mm, only at the neighbouring U2 pins (gap 0.42 mm) |
| N3 | **improved** (draft C: 12 of 44 digital vias without a ground via within 1.5 mm) | L2 zone clearance 0.25 -> 0.18 mm, so the web between neighbouring vias survives; ground vias beside digital vias where there is room | largest void below U5 6.1 x 2.45 mm -> 2.3 x 2.3 mm (2.7 mm2). **16 digital vias still have no ground via within 1.5 mm** (no room) |
| N4 | **ground vias done, rotation left** | a ground via within 2 mm of every LPF inductor (10 added). Not done: rotating the middle inductor of each branch. It re-does the 50 ohm geometry of all six columns for a coupling that is only estimated | 12 of 18 without a via -> 0. Stop-band stays a bench gate |
| N5 | **fixed** | 3.2 mm copper keep-out on L4 around H3; `LEG_P1` and the autorouted legs moved out | `LEG_P2` 1.8 mm from the centre -> only ground pour inside 3.2 mm |
| N6 | **fixed** | FID4 to FID6 on the bottom, opposite FID1 to FID3 | 0 -> 3 |

Observations (O1 to O12) of the review: O1 is in section 14. O2 to O5, O7, O9 to O12 need no layout change or are
bench / process items. O6 (`VCOM` bypass) is a schematic change, section 14. O8 (stitching) is not worked on
separately. O7 (floating Wide copper in Lite) is
much reduced with draft C (Wide filter and input nets: 378 mm in draft B, 182 mm now), but the `LEG_P*` branches to
the Wide filter grew (section 15).

## 13. Silk labels and assembly drawings

All texts 0.8 or 1.0 mm high, 0.15 mm stroke, 0 or 90 degrees; off pads, mask openings, bodies, RF and LO lines and
other silk; inside the board. Counts from `output/silk.txt`:

| Class | On silk | Not on silk |
|---|---|---|
| Test points (all 37 labelled with net / function) | 37 / 37 | none |
| ICs | 20 / 20 | none |
| Connectors | 2 / 2 | none |
| Crystals / oscillators | 3 / 3 | none |
| Diodes | 1 / 1 | none |
| Inductors / ferrites | 19 / 23 | L421, L422, L423, L432 |
| Resistors | 33 / 104 | 71, listed in `output/silk.txt` |
| Capacitors | 42 / 135 | 93, listed in `output/silk.txt` |
| LEDs, transistors, transformers | none on this board | |

* **Four filter inductors have no designator: L421, L422, L423, L432.** Their branches are packed so that no 0.8 mm
  text fits beside them without covering a neighbouring body or the 50 ohm line. Use the assembly drawing.
* Short forms on the silk: `QSD` = `QSD_IN`, `S0` / `S1` = `LO_S0` / `LO_S1`, `LP0` to `LP3` = `LEG_P0` to `LEG_P3`,
  `VREFQ` = `VREF_Q`, `AVDD` = `AVDD_A`, `MCLK` / `BICK` / `LRCK` / `SDTO` / `TESTO` = the `AK_` nets.
* Leader lines: FB201, FB202, FB204, L401, L403, L431, TP102, TP803, U12, U15, U9.
* Pin-1 / polarity: every IC, diode, connector, crystal, oscillator and polarised capacitor carries its library
  footprint's mark; the check found none that needed an added dot. This board has no LEDs.
* Resistors and capacitors are named where there is clean room; the dense clusters are left to the drawing.

Every reference, including the unnamed ones, is on the assembly drawings:
[`output/assembly-top.pdf`](output/assembly-top.pdf) / `.png` and
[`output/assembly-bottom.pdf`](output/assembly-bottom.pdf) / `.png` (bottom seen from below).

![silk labels, close-up](output/render-top-labels.png)

## 14. Open decisions for the coordinator

None of these was done. Item 2 is layout work that I could not finish; the others need a decision outside the layout.

1. **J1 at the board edge (review O1).** Pins 23 / 24 are 0.21 mm from the edge and the header body overhangs it;
   this is the source of the two DRC warnings. Options: (a) leave it, and let JLC DFM judge; (b) move the lower edge
   0.5 mm down (59.0 x 55.2 mm), which needs the main board's keep-out (main y 90.5 to 91.0) confirmed.
2. **Lite-Wide (M3): the layout defect is closed in draft C** (section 15). Still to decide before a Lite-Wide build:
   an independent review of draft C, and whether the costs listed in section 15 are acceptable. Ordering Lite only is
   unaffected either way: Lite stays single-sided.
3. **`VCOM` bypass (review O6).** Add 100 nF at the U3 / U4 non-inverting inputs: schematic change.
4. **Local bypass per sampling capacitor (alternative in review M2)** and a second 100 nF at U2 pin 15 (review M1):
   schematic additions. Not needed if the bench ripple check passes.
5. **R902 only in direct-mode builds (review O5):** a BOM variant change.
6. **Shield screen and orthogonal LPF inductors (N4, section 7):** both want more board area. Decide after the
   stop-band measurement.

## 15. Draft C: the Lite-Wide section re-placed (M3)

All op-amp stages, their R / C, the AD7380 input network and TP801 to TP804 were re-placed as one chain above U6
(stage 1 U17 / U19, then stage 2 U18 / U20, then 33 ohm and capacitors at the ADC pins). The outline, the Lite
parts and U6 are where they were; C844 moved 0.3 mm. The placement was found by simulated annealing against draft B's
vias and clock lines, then routed with the rest of the board held.

| Goal | Result |
|---|---|
| `W_AN`, `W_BN`, `W_AP`, `W_BP` under 15 mm and at most 3 vias | **met**: longest pad-to-pad 10.8 / 6.9 / 11.4 / 4.0 mm, vias 0 / 2 / 2 / 0 |
| `W3_P2`, U20 to R823 under 15 mm | **met**: 11.8 mm, 2 vias (draft B 21.2) |
| No test-point stub over 5 mm | **met**: 1.8 to 2.5 mm |
| No SPI / I2S / clock net of the ADCs on L3 / L4 within 0.5 mm of a `W*` node | **met** on every filter node for `ADC_*`, `AD_SDO*`, `AK_BICK` / `LRCK` / `SDTO` / `MCLK` / `TESTO`, I2C, `XO24_OUT` and `OVF`. **Not for the LO clock inputs**, below |
| Solid L3 ground under the AD7380 input network | **met**: no signal track in x 25.0 to 34.4, y 41.0 to 48.0; 89 % filled (rest is via antipads; draft B 23 %) |
| C844 and C845 at their pins, own ground via | **met**: 1.5 and 1.4 mm, no vias in the signal path, one ground via each |
| Lite single-sided | **met**: 0 bottom parts in the Lite CPL |
| DRC / ERC | **0 errors, 0 unconnected, 0 parity**, the 2 J1 silk warnings; ERC 0 |

Op-amp supply pins, which draft B had left as far as 119 mm from their capacitors (`VOPA`): the 100 nF is now 2.0 to
2.4 mm from U17 to U20 pin 8, the 1 uF 4.1 to 4.7 mm, no vias.

**What it cost, and what is not clean**

* **LO clock lines pass near filter nodes.** `LO_I1`, `LO_I2` and `SI_CLK1` were not touched (Lite LO copper), and
  the filter now sits over parts of them. Within 0.5 mm on L3 / L4: `LO_I1` by `W2_P2` 1.8, `Net-(C801-Pad1)` 2.0,
  `Net-(C821-Pad1)` 2.4 mm; `LO_I2` by `W2_P0` 3.3, `W2_P1` 1.3, `Net-(U17A-+)` 0.6, `Net-(C801-Pad1)` 0.1 mm;
  `SI_CLK1` by `Net-(C831-Pad1)` 2.3 mm (about 14 mm in all; draft B about 27 mm). `LO_I1` is driven at 4f even in
  divider mode (review O5). None of this reaches an ADC input node.
* `W2_P1` and `W2_P3` (stage 1 outputs, op-amp driven) are 19.5 and 19.1 mm from end to end. The 15 mm goal was not
  set for them. `W3_P2` is 15.5 mm to its far end, the feedback capacitor.
* **14 bottom pads now lie under the `LPF_IN` run** (section 4).
* **The `LEG_P0` to `LEG_P3` branches to the Wide filter are longer**: total copper per net 23.5 / 39.1 / 32.7 / 30.5
  -> 48.6 / 69.9 / 47.9 / 45.4 mm. In Lite these are open stubs on the op-amp outputs (a few pF, EST). The path
  op-amp to AK5552 resistor is unchanged.
* **Other Lite nets were re-routed to make room**: 34 nets differ from draft B, among them supplies, I2C, the AK5552
  straps, `ADC_CLK` / `ADC_CS` / `ADC_D0`, `VBIAS`, `VCOM` and one op-amp feedback node (`Net-(C612-Pad1)`).
* **Unchanged copper, checked segment by segment and via by via** (`pcblite_cudiff.py`): all RF, LO, quadrature and
  select nets, `P0` to `P3`, `VREF_Q`, `3V3_QSD`, the Si5351 and crystal nets, the AK5552 inputs. M1 and M2 probe
  numbers are identical to draft B (U2 pin 16 to C501 1.4 mm; `VREF_Q` returns 2.2 / 3.8 mm, no vias). Ground
  stitching vias were redone below y = 23.9 mm only.
* The routing was finished by script with several targeted repairs; it is DRC clean but not tidy.

**Every Lite-Wide node, draft B (before) and draft C (after)**

| net | copper mm / vias, before | after | longest pad-to-pad mm / vias, before | after | digital within 0.5 mm on L3 / L4, before | after |
|---|---|---|---|---|---|---|
| `W_AN` | 128.9 / 19 | 7.9 / 0 | 131.5 / 19 | 10.8 / 0 | AK_MCLK 2.4, I2C_SCL 11.3, I2C_SDA 3.7 | none |
| `W_AP` | 15.8 / 2 | 8.1 / 2 | 15.7 / 2 | 11.4 / 2 | none | none |
| `W_BN` | 16.4 / 3 | 7.0 / 2 | 14.8 / 2 | 6.9 / 2 | none | none |
| `W_BP` | 10.9 / 3 | 3.2 / 0 | 9.8 / 3 | 4.0 / 0 | none | none |
| `W2_P0` | 18.3 / 0 | 4.8 / 0 | 22.6 / 0 | 6.6 / 0 | none | none |
| `W2_P1` | 18.9 / 3 | 15.5 / 0 | 19.5 / 2 | 19.5 / 0 | I2C_SCL 1.9, I2C_SDA 5.6 | none |
| `W2_P2` | 11.7 / 4 | 6.3 / 0 | 16.5 / 4 | 10.9 / 0 | I2C_SCL 2.1 | none |
| `W2_P3` | 15.7 / 0 | 16.3 / 2 | 20.4 / 0 | 19.1 / 2 | none | none |
| `W3_P0` | 18.6 / 5 | 9.5 / 0 | 23.1 / 5 | 13.5 / 0 | AK_MCLK 0.5, I2C_SDA 4.8 | none |
| `W3_P1` | 27.5 / 5 | 11.7 / 2 | 24.0 / 5 | 14.3 / 2 | I2C_SCL 1.4, I2C_SDA 2.4 | none |
| `W3_P2` | 21.9 / 2 | 11.1 / 2 | 23.9 / 2 | 15.5 / 2 | I2C_SCL 3.0, I2C_SDA 4.6 | none |
| `W3_P3` | 26.9 / 2 | 10.8 / 2 | 28.3 / 2 | 14.9 / 2 | I2C_SCL 1.5, I2C_SDA 2.0 | none |
| `Net-(C801-Pad1)` | 2.3 / 0 | 2.9 / 2 | 2.7 / 0 | 3.5 / 2 | none | none |
| `Net-(C804-Pad1)` | 21.6 / 3 | 10.6 / 2 | 23.5 / 3 | 12.4 / 2 | none | none |
| `Net-(C811-Pad1)` | 2.6 / 0 | 1.7 / 0 | 3.6 / 0 | 2.9 / 0 | none | none |
| `Net-(C814-Pad1)` | 5.3 / 0 | 7.0 / 2 | 6.9 / 0 | 8.8 / 2 | none | none |
| `Net-(C821-Pad1)` | 2.4 / 0 | 2.9 / 0 | 3.9 / 0 | 4.1 / 0 | I2C_SDA 1.7 | none |
| `Net-(C824-Pad1)` | 3.6 / 0 | 6.3 / 2 | 5.1 / 0 | 6.2 / 2 | I2C_SCL 1.0, I2C_SDA 4.3 | none |
| `Net-(C831-Pad1)` | 5.8 / 2 | 4.7 / 2 | 7.7 / 2 | 6.4 / 2 | I2C_SCL 0.6 | none |
| `Net-(C834-Pad1)` | 2.8 / 0 | 6.8 / 0 | 4.1 / 0 | 8.9 / 0 | none | none |
| `Net-(U17A-+)` | 15.0 / 2 | 2.8 / 0 | 17.2 / 2 | 4.7 / 0 | none | none |
| `Net-(U17B-+)` | 12.3 / 0 | 3.5 / 0 | 14.0 / 0 | 5.4 / 0 | none | none |
| `Net-(U18A-+)` | 10.6 / 0 | 2.4 / 0 | 9.2 / 0 | 4.4 / 0 | none | none |
| `Net-(U18B-+)` | 30.6 / 2 | 3.8 / 0 | 33.6 / 2 | 4.9 / 0 | none | none |
| `Net-(U19A-+)` | 8.1 / 0 | 2.7 / 0 | 9.4 / 0 | 4.7 / 0 | I2C_SDA 2.9 | none |
| `Net-(U19B-+)` | 14.3 / 2 | 1.9 / 0 | 17.1 / 2 | 3.7 / 0 | I2C_SDA 7.5 | none |
| `Net-(U20A-+)` | 7.4 / 0 | 6.0 / 2 | 9.2 / 0 | 7.7 / 2 | none | none |
| `Net-(U20B-+)` | 12.6 / 0 | 3.5 / 0 | 14.6 / 0 | 5.5 / 0 | I2C_SCL 2.2 | none |
