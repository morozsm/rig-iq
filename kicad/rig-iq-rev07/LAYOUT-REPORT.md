# rig-iq rev 0.7 main board: layout report (after fix round 2)

Date 2026-12-08. Schematic: `SCHEMATIC-REPORT.md`. Reviews answered: `docs/reviews/2026-12-07-layout-review.md`,
`docs/reviews/2026-12-08-layout-recheck.md`.
**Verdict: draft for review, NOT ready to order** (section 9). Nothing was ordered.
`kicad/rig-iq/`, `kicad/rig-iq-lite/` and `mechanical/` are unchanged.

## 1. Result

| Item | Value |
|---|---|
| Board | 100 x 100 mm, 4 layers, 1.6 mm, ENIG |
| Footprints / track segments / vias | 279 / 2980 / 1602 |
| KiCad 10 DRC (`--severity-all --schematic-parity`, zones refilled) | **0 errors, 0 unconnected, 0 parity issues, 7 silkscreen warnings** (`output/drc.txt`) |
| ERC | 0 violations; netlist check 719 pins, 137 nets, 0 differences |
| CPL against `kicad-cli pcb export pos` + rotation table | 12 variants, 0 differences |

**Warnings:** J101 silk clipped by the board edge (2, as rev 0.6); J801 / J1001 silk over the pads of R804 / R1011,
which sit on the SMA launches (4); U701 silk touching R705 (1). The Gerber export subtracts the mask from the silk.

**Rules** (`rig-iq-rev07.kicad_dru`): 0.127 mm at the PE42540 pads; 1.0 mm around the HF through line; 0.4 mm
RF-to-pour (including the HF forward port); VU through line and coupon 1.05 mm to the L1 pour and 0.4 mm to other
copper; the 0.35 mm coupler gap is the exception. Minimum via 0.45 / 0.2 mm (20 holes: MCU escapes and under the
PE4239 bodies).

## 2. Fix round 2: finding, change, measured result

| Re-check finding | Change | Measured |
|---|---|---|
| **N1** tracks and rails under the J401, J801, J1001 launches | Keep-out on L3 and L4 within 1.5 mm of **every** SMA centre pad (tracks and signal vias). TP204 to TP207 moved north of the VU line, so their nets no longer go around J401; nothing is auto-placed south of it any more. 3V3A may use the DC gates | All 8 launches: **0 foreign tracks, 0 signal vias, L3 ground 100 %** under the centre pad |
| **N3** probe missed pads | `pcb07_probe.py` now checks the launches, signal vias near RF pads, tracks under RF pads and near through-hole RF pads. Router: no signal via within 0.65 mm of an RF pad | What is left is listed in section 5 |
| **N2** HF line heating | **No layout change** (decision): see below | |
| **N4** FID3 2.0 mm from the edge | moved to (30, 96.5) | 3.5 mm from the edge |
| **N5** selector part | R306 to R309: LCSC **C2988666** (see section 9, item 1: current rating not seen on a datasheet) | |
| **N5** other TBD lines | filled: relay **C47190** (G6K-2F-Y-TR DC5), crystal **C2682775** (8 MHz, 12 pF, ESR 180 ohm) | lines without LCSC: 6 (HF) / 8 (others), was 9 to 12 |
| **N6** bypass hop ground | one ground via beside each transition via | 0.85 mm centre to centre, both |
| **N7** silk names one variant | table of all four builds beside the selectors; title moved to the bottom edge | |
| new DRC error found on the way | a via 0.120 mm from a PE42540 pad (rule 0.127): the model ignores the 0.05 mm pad stroke. A post-routing step now moves such vias | DRC 0 errors |

### N2: HF through line on 6 m (decision, 2026-12-08)

The line stays **0.34 mm**.

* **Firmware requirement** (not implemented here): on 6 m, full duty up to SWR 2. Above SWR 2, limit to 50 % duty
  or warn and ask for less power.
* **Bench gate on the first board:** 100 W CW at 54 MHz into SWR 3, measure the line near the toroids (IR or
  thermocouple, 3 minutes). Accept **at most 40 K** rise.
* Widening is a possible later spin for HF and D4 builds only. D1 sends VHF / UHF through the same line and needs
  50 ohm.

Estimates at SWR 3, full duty: mine 41 to 49 K, the re-check 40 to 70 K; at SWR 2 about 32 K. **Both ranges reach
past 40 K, so the bench gate can fail.**

## 3. Fix round 1: finding, change, measured result

Numbers are from the filled board (`output/probe.txt`, `output/gerber-dfm.txt`), not from the generator's model.

| Finding | Change | Measured |
|---|---|---|
| **M1** digital under RF (incomplete at the SMA launches until round 2) | Router keep-out on L3 and L4 under hand-routed RF, 0.65 mm edge to edge (3h = 0.63 mm) for every track width; no signal via inside it; J1101 next to the MCU; RF all on L1 except one 4.8 mm bypass hop on L4 | 0 signal vias within 0.65 mm of RF lines. No clock, data, I2C, USB, SWD or crystal net crosses RF. 22 DC / static nets cross on L4 in six declared gates (section 5) |
| **M1** L2 reference | no voids added under RF | Only voids are the pads of the through-hole parts on the line (toroids), the SMA cut-outs and the via antipads of the bypass hop |
| **M2** stubs | 0 ohm selectors R306 / R307 on the HF line and R308 / R309 on the VU line (schematic change) | Dead copper on ANT_HF, RADIO_VU, link and jack branches: **0.00 mm** in all 12 variants. Largest elsewhere: 1.01 mm (RF3_IN to the unfitted R501 pad, VU) |
| **M3** pour beside the coupler | pour keep-out and DRU rule | **1.050 / 1.055 mm** each side of the pair; 1.050 mm along ANT_VU, RADIO_VU, coupon |
| 0.4 mm on every RF line | DRU | minimum 0.400 mm (HF through line 1.000) |
| **M3** re-check | `sim/vu/t6_coplanar.py` (new numpy 2-D solver; `fdsolver.py` needs scipy, not available) | section 4 |
| **M4** fab assumptions | published JLC stackup; inputs listed for the web calculator; Gerbers read back and rendered | sections 4 and 6 |
| LNA on every variant | LNA, bypass, SDR select and soft-start parts now fitted on all variants | fitted parts in the schematic: HF 170, VU 165, D4 189, D1 187 (Lite / Wide +10) |
| Paste on DNP bridge pads | `C_0402_CoupledBridge_NoPaste` for C401, C403, C404, C406 | paste 0.000 mm2 there; 0.270 mm2 on C402 / C405 |
| USB pair | w 0.21, gap 0.15 | 89.7 ohm (solver). Coupled at that gap for only about 3 mm: the connector, ESD array and MCU pad pitch force the rest apart. DP / DM from the connector: 13.94 / 13.69 mm (B pads), 14.88 / 17.02 mm (A pads): mismatch **0.25 / 2.14 mm** (about 1.5 / 14 ps) |
| PE42540 ground tracks | 0.3 mm (0.2 mm on the corner dummy pads) | |
| Crystal OSC_OUT | hand-routed on L1 | 5.8 mm, no vias |
| C206 | moved | 1.6 mm from pin 48; C204 / C205 hand-routed, 1.6 mm from pins 19 / 32 |
| PTT near 100 W lines | J701 moved to the top; C708 100 pF | PTT_IN / PTT_RAW at least 3.6 / 4.4 mm from the HF lines, PTT_RAW 10.7 mm from ANT_VU |
| LPF / PTT under the VU line | covered by the keep-out | no foreign track under the VU strip |
| OUT_HF buffer | **not moved.** The comparator now sits at the HF detector, so the TX-trip path is short; C601 (100 pF) holds the node. Only the ADC op-amp input is at the far end | OUT_HF 62 mm (was 95 mm). Check ADC noise on the bench |
| Coupon environment | same pour clearance as the VU through line | |
| CPL rotations | table below | |
| BOM / CPL | all 12 variants; J1101 and J701 (through-hole) out of the CPL | `fab/` |
| Fiducials | three added | (34, 3), (96.5, 52), (30, 98) |
| HF line heating | recomputed (`sim/vu/t7_hf_line_heat.py`), not widened | see below |

**HF through line at 100 W, SWR 3 (2.12 A), w 0.34 mm.** At 1.8 MHz: 8.7 W/m, rise 15 K (2-D conduction) or
18 K (IPC-2152-style fit with a plane). At 54 MHz the same method gives 41 to 49 K. Decision: section 2, N2.

**Where I disagree with the review**

* USB: it estimates about 105 ohm for w 0.22 / gap 0.15 and suggests w 0.30. The 2-D solver gives 88.3 ohm for
  0.22 / 0.15 and 78.7 ohm for 0.30 / 0.15. Widening would have made it worse.
* Heating: it estimates 50 K matched and 80 K at SWR 3. My 54 MHz figure at SWR 3 is 41 to 49 K.

**CPL rotation offsets** (added to the KiCad angle; from the community JLCKicadTools table, **not verified against
JLC**): SOT-23 -90, SOT-353 180, SOT-363 180, TSSOP / SSOP / SOIC / LQFP 270, G6K-2F-Y relay 270. USB-C stays 0
because the rev 0.6 JLC preview showed 0 (the table says 180). No offset for SOD-323 / SOD-523, LEDs, chip R / C,
crystal, U.FL, SMF, fuse. ERA-3SM+ and PE42540 are custom footprints. **Check every polarised part in the JLC
placement preview.**

## 4. Stackup and impedances

JLC **JLC04161H-7628** (select it in the order form).

| Layer | Use | Copper | Dielectric below |
|---|---|---|---|
| L1 | signal, RF, ground pour | 35 um | prepreg 7628, 0.2104 mm, er 4.4 |
| L2 | **solid ground**, no tracks | 15.2 um | core 1.065 mm, er 4.6 |
| L3 | ground, two 3V3D areas, some signals | 15.2 um | prepreg 0.2104 mm |
| L4 | signal, ground pour | 35 um | |

The JLC calculator needs JavaScript and was **not run**. Inputs to paste: layers 4, 1.6 mm, JLC04161H-7628, trace
on L1 referenced to L2, mask on (1.2 mil on laminate, 0.6 mil on copper, er 3.8), trace top 0.7 mil narrower than
the base.

| Calculator case | Inputs | This solver, drawn width | With JLC etch profile |
|---|---|---|---|
| Single-ended microstrip | w 0.34 mm | 49.99 ohm (no mask 51.85) | 50.66 |
| Same, coplanar ground 1.05 mm | w 0.34 | 49.95 | 50.61 (1.0 mm) |
| Same, coplanar ground 0.4 mm | w 0.34 | 48.97 | 49.65 |
| Coupled microstrip | w 0.337, gap 0.35 | Ze 54.93, Zo 45.03; sqrt(Ze Zo) 49.75 with the 1.05 mm pour | Ze 55.57, Zo 45.82, 50.46 |
| Differential (USB) | w 0.21, gap 0.15 | 89.7 | 92.5 |

Effect of the old 0.306 mm pour on the coupler: sqrt(Ze Zo) 48.78 and k 0.0929, against 49.75 and 0.0985 now
(no pour: 49.77, 0.0990).

L2 is cut only under the two R401 pads (L2 and L3) and under the centre pad of each SMA (L2 only).

## 5. Layout

![placement](output/layout-top.png)

* HF strip on the top edge, VU strip (41.2 mm coupled line, right to left) on the bottom edge, core between.
* J1101 at (39.4, 61.5), next to the MCU. Its pads are 1.1 mm from TAP_VU.
* The diplexer is re-laid so that R501 / R502 sit on the filter pads. TAP_HF reaches it on L1.
* LNA bypass: one L4 hop (BYP_LINE) with L3 ground as its reference.
* 3V3D: two L3 areas (MCU side, logic side) joined by a 0.5 mm L4 track at y = 88.

### Crossings under RF: a deviation from the instruction

The brief asked for keep-outs under every RF route. Both strips span the board and the tap lines join them, so the
RF copper cuts L1 into closed areas and DC lines cannot go around. They cross **on L4 only**, with two ground
planes (L2, L3) between them and the line:

| Gate | Nets |
|---|---|
| TAP_HF, upper | 3V3D, CMP_HF_N, LED_SPARE, LED_ST, OUT_HF, V_REF |
| TAP_HF, at the switch (and ISO50_4) | 3V3D, CTL1, CTL2, FWD_HF_ADC |
| TAP_VU | 3V3D, CMP_N_MCU, CMP_VU_MON, CTL1_MCU, CTL2_MCU, FWD_VU_ADC, REV_HF_ADC |
| SDR chain, east (RXOUT_RAW) | 3V3D, CMP_HF_MON, FWD_HF_ADC, PTT_RAW |
| SDR chain, relay (FS_NODE) | +5V, +5V_RF, 3V3A, LED_SPARE, LNA_EN, RLY_COIL |
| RX antenna line | 3V3D, CMP_HF_MON, LED_SPARE, PTT_RAW |

No track within 0.65 mm of an RF line outside the gates. What the pad checks still find (all DC, accepted):

* T301 pin 4 (TAP_HF, the low-level tap): PTT_RAW on L3 at 0.27 mm and 3V3D on L4 at 0.32 mm;
* SW_CTL on L4 under the LNA output lead (U903.3), with L2 and L3 between;
* one 3V3D via 0.60 mm from the test pad TP1001 (RXOUT).

### Other things the router did

* 40 mm of 3V3D track is 0.15 mm wide, used where 0.2 mm did not fit.
* Autorouted nets are electrically checked but untidy (many corners and detours).

## 6. Gerbers

Read back from the exported files and rendered (`output/gerber-*.png`, `gerber-dfm.txt`): all 16 files present and
non-empty, outline 100 x 100 mm, no hole-to-hole under 0.25 mm, no copper narrower than 0.127 mm, no paste outside
mask openings. A JLC DFM check may flag:

* 5 mask dams under 0.10 mm, at the U.FL J1002 and at R804 / R1011 on the SMA launches;
* copper gaps under 0.127 mm (10 on L1, 2 on L2, 5 on L4). DRC clearance between nets is clean, so I infer these
  are notches within one net;
* 0.2 mm holes (possible extra cost), and the five open vias in the PE42540 exposed pad.

No third-party Gerber viewer and no JLC DFM upload was used.

## 7. How it is made

```
python3 kicad/tools/pcb07_gen.py      # placement, RF routes, router, board, rules, BOM/CPL (about 7 min)
sh kicad/tools/pcb07_kicad.sh         # zone fill, DRC, renders, layer images, checks, probe
python3 kicad/tools/fab_export.py rev07
<KiCad python> kicad/tools/pcb07_gerber.py
```

Floorplan and hand routes are tables in `kicad/tools/pcb07_layout.py`. The router's search is now C
(`pcb07_astar.c`, built on demand with `cc`), and runs are reproducible. It is **sensitive**: a small floorplan
change can leave a few nets open. It stops by itself (20 repair steps without progress, 10 minutes in all) and
prints the open nets; try another `HEURISTIC_WEIGHT` in `pcb07_route.py` or move parts.
**After the first manual edit in KiCad, stop running the generator.**

## 8. Connectors, holes, Lite daughterboard

Positions in mm from the top-left corner (for the enclosure):

| Item | x, y | Item | x, y |
|---|---|---|---|
| J302 RADIO_HF | left edge, 10 | J301 ANT_HF | right edge, 10 |
| J801 RX ANT | left edge, 42 | J403 / J404 coupon | right edge, 22 / 33 |
| J1001 SDR | left edge, 59.5 | J402 RADIO_VU | right edge, 94 |
| J101 USB-C | left edge, 75 | M3 holes | (20, 3.8), (80, 3.8), (4.2, 84.5), (95.8, 76) |
| J401 ANT_VU | left edge, 94 | J701 PTT | (68, 19) |

Daughterboard: J1101 pin 1 (39.4, 61.5); H1101 / H1102 / H1103 (M2.5) (33, 38.5) / (85, 38.5) / (85, 80); outline
x 29.5 to 88.5, y 35.8 to 90.5. Keep clear of the standing toroids above y = 35.8. Relative positions:
`docs/spec/lite-header-pinout.md`.

## 9. Open items

### Decide or check before ordering

1. **Selector part, C2988666** (Milliohm HoLLR1206-1W-0R, metal alloy, 1 W). The LCSC page shows 0 ohm and 1 W but
   no current rating, and the datasheet could not be read; a community parts index lists 70 A. My inference: 1 W at
   5 A allows up to 40 mohm, far above any metal 0 ohm part. Confirm the datasheet and stock (the index showed none).
   Alternative: Vishay CRCW12060000Z0EAHP (distributor listing: 10 A), not found at LCSC.
2. **Still without LCSC numbers** (`fab/missing-lcsc.txt`): 0.2 pF 200 V bridge caps (only a 50 V part found: not
   acceptable), 100 nF C0G 0603 (none found), 1 uH choke (needs a choice by self-resonance), three PE4239
   (PE4259-63, C470892, is **not** a drop-in: not specified below 10 MHz). Skyworks and Infineon diodes are consigned.
3. **Crystal ESR 180 ohm** is high for 3225 parts; check start-up (bench item 7) or pick a lower one.
4. **Schematic change to confirm:** R901, R1003 and R1004 were removed (round 1), so the "0 ohm prototype option"
   without the LNA is gone. The LNA input level against the RF3 clamp now matters on every board.
5. **Coupler gap 0.35 mm** is under the IPC-2221 figure of 0.4 mm (kept, because the simulation uses it).
6. **JLC:** impedance calculator (section 4) and an impedance-controlled order; DFM upload; placement preview of
   every IC, LED and diode (SMS7630 mark = anode); solder the bottom SMA legs; no rails on the SMA edges. J1101 is
   in the BOM but not in the CPL: it is soldered by hand, say so in the order.
7. The silkscreen carries the call sign: confirm that is wanted.
8. T302 footprint against the wound part; toroid clearance to the daughterboard is 1.2 mm.

### Review minors left as they are

SMA cut-out still equals the pad outline (measure the coupon, widen if return loss at 450 MHz is under 28 dB);
relay pole B sits 7 mm down the line; open vias in the PE42540 pad; fences on RF3_IN and RXANT_IN were partial
in the review (not re-measured); irregular M3 hole pattern.

### Verify on the bench

1. Coupon: S11 and S21; line impedance and launch return loss at 450 MHz.
2. VU coupler: coupling and isolation without caps, then pick 0.1 / 0.2 / 0.3 pF.
3. Through loss and return loss of both strips; D1 chain at 144 and 450 MHz.
4. Fail-safe unpowered: SDR port level at 54, 144, 450 MHz.
5. RF3 and SDR clamp levels at +29 dBm.
6. LNA gain, stability and bypass isolation.
7. USB HS enumeration and error rate; crystal start-up.
8. SDR spurs from MCU and ADC clock, with and without the daughterboard.
9. **Gate:** HF line rise at 100 W CW, 54 MHz, SWR 3: at most 40 K (section 2, N2).

## 10. Test points

Each of the 25 test pads has its net name on the top silk (all are top-side, 1.0 mm round). Stroke 0.15 mm; height
1.0 mm, or 0.8 mm where 1.0 did not fit (TP103, TP201, TP202, TP203, TP601, TP801, TP1002). The labels come from
`kicad/tools/pcb07_tp.py`, which places them at generation time; they cause no routing or placement change.
x / y are the pad centre in mm from the top-left board corner. **L** = under the Lite daughterboard outline, so
probably not reachable with the daughterboard fitted.

![test point labels, lower left of the board](output/render-tp-labels.png)

| TP | Label | Net | Purpose | x | y | L |
|---|---|---|---|---|---|---|
| TP101 | 3V3D | 3V3D | digital 3.3 V rail (U101) | 32.5 | 64 | L |
| TP102 | 3V3A | 3V3A | analog 3.3 V rail (U102) | 7 | 54.25 | |
| TP103 | +5V | +5V | 5 V from USB, after F101 / FB101 | 32.75 | 66.25 | L |
| TP104 | GND | GND | ground, near the HF strip | 57.5 | 21.75 | |
| TP105 | GND | GND | ground, right side | 86 | 71 | L |
| TP106 | GND | GND | ground, left side | 9.5 | 50.5 | |
| TP201 | BOOT0 | BOOT0 | MCU boot select (10 k down, button to 3V3D) | 11 | 88 | |
| TP202 | BOOT1 | BOOT1 | MCU boot select (10 k down) | 33.75 | 85 | L |
| TP203 | UTX | UART_TX | MCU UART transmit | 33.75 | 82.75 | L |
| TP204 | URX | UART_RX | MCU UART receive | 8.75 | 89.75 | |
| TP205 | MCO | MCO | MCU clock output | 14 | 82 | |
| TP206 | NRST | NRST | MCU reset, for SWD | 11 | 91 | |
| TP207 | PD2 | PD2_SPARE | spare MCU pin | 11.75 | 82 | |
| TP601 | OUT_HF | OUT_HF | HF forward detector output | 19 | 39.75 | |
| TP602 | OUT_VU | OUT_VU | VHF / UHF forward detector output | 74 | 88.75 | L |
| TP701 | VREF | V_REF | TX trip threshold of both comparators | 71.25 | 41 | L |
| TP702 | CMP_N | CMP_N | TX detect: RF or PTT, active low | 76 | 54.5 | L |
| TP703 | CTL1 | CTL1 | RF switch control 1, after the TX override | 67 | 52 | L |
| TP704 | CTL2 | CTL2 | RF switch control 2, after the TX override | 58.5 | 58.75 | L |
| TP705 | TXHOLD | TX_HOLD_N | stretched TX signal, active low (also the TX LED) | 82 | 56.25 | L |
| TP706 | HOLD_RC | HOLD_RC | hold-off timing node (470 k, 47 nF) | 83 | 59.75 | L |
| TP801 | RF3_IN | RF3_IN | RF at the switch RF3 pin, from the diplexer | 47.25 | 64.25 | L |
| TP1001 | RXOUT | RXOUT | RF after the LNA / bypass, before the SDR / Lite select | 26.2 | 58.85 | |
| TP1002 | RLY_G | RLY_G | gate of the fail-safe relay driver | 10 | 66.25 | |
| TP1101 | ADC_CLK | ADC_CLK | ADC clock from the Lite header | 33.75 | 72.75 | L |

**Watch out:** the older "BOOT" caption (it names button SW201) sits right beside the TP207 pad. That pad is **PD2**,
labelled above it. BOOT0 and BOOT1 are TP201 and TP202.

DRC after adding the labels: 0 errors, 0 unconnected, 0 parity issues, the same 7 silkscreen warnings as before.
Gerber read-back: 0 mm2 of silk over mask openings.

## 11. Reference designators, pin-1 marks, assembly drawing

`tools/pcb07_refs.py` places the designators when the board is generated (all parts are on the top side). Text is
1.0 mm high, 0.8 mm where space is short and for all R and C; stroke 0.15 mm; 0 or 90 degrees. A label is kept off
pads, component bodies (F.Fab outline; the courtyard for the toroids), other silk and RF lines. The test point
labels of section 10 did not move.

| Class | On silk | Not on silk |
|---|---|---|
| ICs | 15/15 | |
| Connectors | 13/13 | |
| Relay, transformers, crystal, switch | 1/1, 2/2, 1/1, 1/1 | |
| LEDs | 3/3 | |
| Test point net names | 25/25 | |
| Fuse | 1/1 | |
| Inductors and ferrite beads | 9/11 | FB102, L503 |
| Diodes (without LEDs) | 15/23 | D101, D605, D801, D1001-D1005 |
| Transistors | 3/4 | Q1001 |
| Solder jumpers | 1/2 | JP202 |
| Resistors | 48/96 | in dense clusters |
| Capacitors | 19/67 | in dense clusters |

**Leader lines** (no free place right beside the part, so a short silk line points to it): U101, U701, U901, U902,
U1001, J1001, K1001, F101, FB101, FB103, D102, D602, D803, D807, Q101.

**Pin 1 / polarity:** ICs, diodes, LEDs, the relay, the pin headers and the U.FL have the mark of their library
footprint. A dot was added at pin A1 of the USB-C receptacle J101. The eight SMA connectors have none: a coaxial
edge launch has only one orientation. The board has no polarised capacitors.

**Assembly drawing:** `output/assembly-top.pdf` / `.png` shows every designator on its part (zoom into the PDF for
0402s); `output/assembly-bottom.pdf` shows that the bottom side has no parts. Made by `tools/pcb07_assembly.py`.

DRC after this step: 0 errors, 0 unconnected, 0 parity issues, the same 7 silkscreen warnings. Gerber read-back:
0 mm2 of silk over mask openings. Tracks, vias and zones are identical to the previous board.
