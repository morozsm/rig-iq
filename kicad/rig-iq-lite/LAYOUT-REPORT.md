# rig-iq Lite / Lite-Wide daughterboard: layout report (draft B, 2026-12-08)

**Status: a draft. Do not order.** Nothing has been built or measured. The bench-gated risks of
`SCHEMATIC-REPORT.md` section 8 come first. Draft B works through the findings of
`docs/reviews/2026-12-08-lite-layout-review.md` (fix log in section 12; **M3 is only partly fixed, do not build
Lite-Wide**) and adds the silk labels and assembly
drawings (section 13). **Decisions that are not the layout's to take are in section 14.**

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
* Bottom-side part height of Lite-Wide was checked by the review: about 7.5 mm of vertical gap, worst case.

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
  `3V3_QSD`, `VOPA`; bias `VREF_Q`, `VCOM`; and **Lite-Wide filter and ADC nodes** (`W_AN` under 7 RF / LO nets,
  `W2_P*`, `W3_P*`, `U17` / `U18` inputs). These are analog nodes behind two planes, but they are signals, not DC;
* 11 other crossings on L3 / L4 next to `LO4F`, `LO_S1` and `Q2`: ground, `LO_DIRECT`, `LO_I2`, `VBIAS`, `VCC25`,
  `VOPA` and one `U17A` input (list in `output/probe.txt`).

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
| BICK / `ADC_CLK` | 3.2 mm | 45.8 mm |
| SDTO / `ADC_D0` | 2.5 mm | 45.5 mm |
| LRCK / `ADC_D1` | 2.5 mm | 35.8 mm |

BICK and SDTO differ by 1.0 mm in total (spec: within 5 mm).

`AK_MCLK` is 9.6 mm.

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
unfitted part in a CPL; Lite has no bottom paste; outline 59.0 x 54.7 mm. Holes: 256 x 0.2 mm, 423 x 0.25 mm, one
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
5. The review fixes have not had a second independent review.
6. Section 14: decisions for the coordinator.
7. Autorouted nets are clean in DRC but untidy: many short segments, corners and detours. Hand cleanup in KiCad is
   worthwhile, and most of all on the Lite-Wide nets (section 12, M3).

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
| Lite-Wide: spurs synchronous with the SPI readout (M3 residue) | AD7380 data, inputs terminated |

## 11. How it is made

```
python3 kicad/tools/pcblite_gen.py            # placement, hand routes, frozen route, finisher, silk, board, BOM / CPL
sh kicad/tools/pcblite_kicad.sh               # DRC, ERC, renders, assembly drawings, layer images, probe
python3 kicad/tools/fab_export.py lite
```

* Placement and hand routes are tables in `kicad/tools/pcblite_layout.py`. The positions the first draft's auto
  placer chose are frozen in `pcblite_placed.py`; the review fixes move only the parts listed in `MOVES`.
* `output/route-cache.json` is now the **frozen routing**: the generator takes it, drops what collides with a change,
  and `pcblite_finish.py` reconnects. It no longer runs the main router. A regeneration after a change can take 1 to
  2 hours, mostly in the finisher.
* `CONFINE` in the layout tables keeps `W_AP` and `W3_P3` inside a window so the finisher cannot send them round the
  board. Adding `W_AN` to it left another net open.
* The finisher changed in two ways: it first tries every open net without disturbing others, and ripped nets go to
  the back of the queue. Before, two nets could rip each other forever while the rest never got a turn.
* The last edits of this draft (C848, C822 positions and similar sub-0.2 mm nudges) are in the layout tables, so a
  regeneration contains them.
* Silk is `pcblite_silk.py` (rules and geometry of the main board's `pcb07_tp.py` / `pcb07_refs.py`), assembly
  drawings `pcblite_assembly.py`.
* **After the first manual edit in KiCad, stop running the generator.**

## 12. Review fix log

Numbers from `output/probe.txt` (section "REVIEW"), shortest copper path unless said otherwise.

| ID | Status | What changed | Before -> after |
|---|---|---|---|
| M1 | **fixed** | C501 beside U2 pins 15 / 16 with its own ground via; fed from C303 by a direct 0.35 mm track (2 vias, L4, outside the mixer box); all of `3V3_QSD` 0.35 mm | pin 16 to nearest capacitor 77.1 mm / 5 vias -> 1.4 mm / 0; C303 to C501 11.6 mm; narrowest 0.15 -> 0.35 mm |
| M2 | **fixed; the four returns are paired, not identical** | one 0.9 mm L1 `VREF_Q` island joins the returns of C502 to C505 and C218 (now under them, 2 ground vias). P1 and P2 drop to inner / bottom layers above their capacitors so nothing crosses the island. C217 (10 uF) moved from 30 mm away to 9 mm | 6.4 to 10.6 mm with 2 to 4 vias -> C503 / C504 2.2 mm, C502 / C505 3.8 mm to C218, no vias, all L1 |
| M3 | **only partly fixed; `W_AN` is worse than in draft A** | see below | |
| N1 | **mostly fixed** | C909, C908, C709, C714, C304, C853 at their pins; LO4F, AIN2 and the ADC escapes moved to make room | U10 11.0 -> 1.4; U9 8.3 -> 1.5; U5 pin 3 4.4 -> 1.2; U5 pin 19 6.5 -> 2.3; U7 pin 7 7.0 -> 3.2; U18 9.4 -> 2.1 mm; no vias. The review asked for under 2 mm: C714, C304 and C853 miss it. C713 (4.7 uF) is 10.9 mm from pin 19 (was 9.3) |
| N2 | **fixed except at the U2 pins** | LO_S1 run moved west, P3 moved down and left; both LO selects kept equal | 11.0 mm within 0.4 mm, gap 0.31 -> 2.3 mm within 1 mm, only at the neighbouring U2 pins (gap 0.42 mm) |
| N3 | **improved** | L2 zone clearance 0.25 -> 0.18 mm, so the web between neighbouring vias survives; ground vias beside digital vias where there is room | largest void below U5 6.1 x 2.45 mm -> 2.3 x 2.3 mm (2.7 mm2). **16 digital vias still have no ground via within 1.5 mm** (no room) |
| N4 | **ground vias done, rotation left** | a ground via within 2 mm of every LPF inductor (10 added). Not done: rotating the middle inductor of each branch. It re-does the 50 ohm geometry of all six columns for a coupling that is only estimated | 12 of 18 without a via -> 0. Stop-band stays a bench gate |
| N5 | **fixed** | 3.2 mm copper keep-out on L4 around H3; `LEG_P1` and the autorouted legs moved out | `LEG_P2` 1.8 mm from the centre -> only ground pour inside 3.2 mm |
| N6 | **fixed** | FID4 to FID6 on the bottom, opposite FID1 to FID3 | 0 -> 3 |

**M3 in detail**

**Lite-Wide should not be built from this board.** `W_AN` (AD7380 pin 7, an ADC input) went from 23.2 mm / 5 vias to
**128.9 mm / 19 vias**. R813 is 2.2 mm from the pin, but C813, C841 and TP802 hang behind about 128 mm of track, so
that input has no capacitor near it. `I2C_SCL` runs 26.2 mm within 1 mm of it, `AK_MCLK` 4.0 mm, and `I2C_SDA` passes
under it for 0.8 mm. Confining `W_AN` to a window left `W3_P3` open, and a local re-route only traded places with
`W_AP`. The fitted Lite parts do not use these nets.

| Item | Draft A | Draft B |
|---|---|---|
| `W3_P2` copper / vias (U20 to R823: 21.2 mm; the review asked for under 15) | 164.5 / 22 | 21.9 / 2 |
| `W_BN` copper / vias (TP804 stub now 1.8 mm) | 92.6 / 10 | 16.4 / 3 |
| `W_BP` | 35.8 / 4 | 10.9 / 3 |
| `W_AP` (`ADC_CS` runs 4.1 mm within 1 mm of it) | 20.1 / 6 | 15.8 / 2 |
| `W_AN` | 23.2 / 5 | **128.9 / 19** |
| `W3_P3` | 30.2 / 3 | 26.9 / 2 |
| `Net-(C804-Pad1)` | 50.7 / 8 | 21.6 / 3 |
| All Wide-only filter and input nets | 545 / 70 | 378 / 53 |

`REFIO` and `REGCAP` capacitors are now 1.7 and 1.4 mm from their pins with no vias. `ADC_D0` no longer runs under
`W_BP`.

Observations (O1 to O12) of the review: O1 is in section 14. O2 to O5, O7, O9 to O12 need no layout change or are
bench / process items. O6 (`VCOM` bypass) is a schematic change, section 14. O8 (stitching) is not worked on
separately. O7 (floating Wide copper in Lite) is reduced with M3 but not gone.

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
| Resistors | 24 / 104 | 80, listed in `output/silk.txt` |
| Capacitors | 38 / 135 | 97, listed in `output/silk.txt` |
| LEDs, transistors, transformers | none on this board | |

* **Four filter inductors have no designator: L421, L422, L423, L432.** Their branches are packed so that no 0.8 mm
  text fits beside them without covering a neighbouring body or the 50 ohm line. Use the assembly drawing.
* Short forms on the silk: `QSD` = `QSD_IN`, `S0` / `S1` = `LO_S0` / `LO_S1`, `LP0` to `LP3` = `LEG_P0` to `LEG_P3`,
  `VREFQ` = `VREF_Q`, `AVDD` = `AVDD_A`, `MCLK` / `BICK` / `LRCK` / `SDTO` / `TESTO` = the `AK_` nets.
* Leader lines: FB202, FB204, L401, L403, L431, TP102, TP804, U12, U15, U9.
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
2. **Do not build Lite-Wide from these Gerbers (M3).** `W_AN` is a layout defect that I could not close. Options:
   (a) order Lite only and record M3 as a known defect of the shared Gerbers, as the review allows (**my
   recommendation**); (b) first re-place the AD7380 input R / C network by hand and re-route it in KiCad (draft A had
   `W_AN` at 23 mm, so a short route exists in some placement); (c) a larger outline or a separate Lite-Wide PCB, which
   also gives the anti-alias filter room (main board changes too).
3. **`VCOM` bypass (review O6).** Add 100 nF at the U3 / U4 non-inverting inputs: schematic change.
4. **Local bypass per sampling capacitor (alternative in review M2)** and a second 100 nF at U2 pin 15 (review M1):
   schematic additions. Not needed if the bench ripple check passes.
5. **R902 only in direct-mode builds (review O5):** a BOM variant change.
6. **Shield screen and orthogonal LPF inductors (N4, section 7):** both want more board area. Decide after the
   stop-band measurement.
