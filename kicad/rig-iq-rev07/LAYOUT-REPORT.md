# rig-iq rev 0.7 main board: layout report (after fix round 4: wide VU through segments, 50 W VU class)

Date 2026-12-08. Schematic: `SCHEMATIC-REPORT.md`. Reviews answered: `docs/reviews/2026-12-07-layout-review.md`,
`docs/reviews/2026-12-08-layout-recheck.md`.
**Verdict: draft for review, NOT ready to order** (section 9). Nothing was ordered.
`kicad/rig-iq/`, `kicad/rig-iq-lite/` and `mechanical/` are unchanged.

## 1. Result

| Item | Value |
|---|---|
| Board | 100 x 100 mm, 4 layers, 1.6 mm, ENIG |
| Footprints / track segments / vias | 279 / 2996 / 1611 |
| KiCad 10 DRC (`--severity-all --schematic-parity`, zones refilled) | **0 errors, 0 unconnected, 0 parity issues, 7 silkscreen warnings** (`output/drc.txt`) |
| ERC | 0 violations; netlist check 719 pins, 137 nets, 0 differences |
| CPL against `kicad-cli pcb export pos` + rotation table | 12 variants, 0 differences |

**Warnings:** J101 silk clipped by the board edge (2, as rev 0.6); J801 / J1001 silk over the pads of R804 / R1011,
which sit on the SMA launches (4); U701 silk touching R705 (1). The Gerber export subtracts the mask from the silk.

**Rules** (`rig-iq-rev07.kicad_dru`): 0.127 mm at the PE42540 pads; 1.0 mm around the HF through line (now 2.0 mm wide); 0.4 mm
RF-to-pour (including the HF forward port); VU through line and coupon 1.05 mm to the L1 pour and 0.4 mm to other
copper; the 0.35 mm coupler gap is the exception. Minimum via 0.45 / 0.2 mm (20 holes: MCU escapes and under the
PE4239 bodies).

## 2. Fix round 4 (wide VU segments, 50 W class), fix round 3 (N2, wide HF line) and fix round 2

### Round 4: VU through segments widened to 50 ohm, VU power class 50 W (plan P10, L26)

Owner decision 2026-12-16: the VHF / UHF class is **50 W on 2 m and 70 cm, with margin**; design target 50 W,
verified at 75 W (coordinator). Everything of the VU through path outside the 41.2 mm coupled section is now the same
grounded coplanar line over L3 as the HF line (generator: `pcb07_layout.py` `VU_*`, `routes()`, `VU_VOIDS`;
`pcb07_gen.py`, `pcb07_kio.py`, `pcb07_probe.py`):

| | Before | After (outside the coupled section) |
|---|---|---|
| ANT_VU, J401 to the coupler (x 5.1 to 42) | 0.34 mm over L2 | launch pad 1.2 mm, steps 1.5 / 1.8 mm (1 mm each), **2.0 mm** from x 7.1 to 39.2, step 1.0 mm x 0.8 mm, 0.34 mm for the last 2.0 mm |
| RADIO_VU, coupler to the R308 / R309 junction (x 83.2 to 89.5) | 0.34 mm | 0.34 mm for 1.8 mm, step 1.0 mm x 0.8 mm, **2.0 mm** from x 85.8 into the selector pad |
| RADIO_VU_J, R309 pad 2 to the J402 launch | 0.34 mm | 1.5 mm (only 1.6 mm of copper between the pad and the launch), launch 1.2 mm |
| Reference | L2, h 0.2104 mm | L3, h 1.2906 mm: L2 void zones x 0 to 40.0 and x 85.0 to 100, y 91.7 to 96.3 (half width w / 2 + 1.3 mm) |
| L1 pour to strip edge | 1.05 mm | 1.05 mm (DRU rule of the VU through line) |
| Z0 [SIM] | 50.1 ohm | **50.4 ohm** (w 2.0, void half width 2.3 mm; 50.44 ohm with 3.6 mm: the L1 pour screens the L2 edge) |
| Coupled section, bridge caps, coupon, TAP_VU, FWD_VU | w 0.337, gap 0.350, 41.2 mm, pour 1.05 mm | **unchanged** (same pads, tracks and pour keep-out; the L2 under it is solid) |

Differences from the HF line, and why: the void and the keep-out for foreign L3 / L4 copper are **1 h (1.3 mm)** from
the strip edge instead of 2 h (2.6 mm). The 2.6 mm rule closed the MCU corner for the router (the first attempts left
3V3D or REV_HF_ADC open), and the solver gives the same Z0 (50.36 against 50.44 ohm). On L4, which sits behind the solid
L3, the VU keeps the 3 h rule of the narrow lines (0.65 mm). The fence is at 2.3 mm from the axis, pitch 1.8 mm,
gap-filled to at most 3.0 mm; one gap remains (north side, x 21.8 to 25.85, 4.05 mm: the crystal and JP201 are in the
way). Probe result for D4 / VU: 0 foreign tracks and 0 signal vias on L3 / L4 in the corridors, 0 mm2 of 3V3D, L2 copper
left in the voids 0.000 mm2, L3 ground under all launches 100 %. Parts did not move (the placement corridor of the VU
strip keeps its old width): 0 clearance conflicts, 0 courtyard overlaps, the router completes all 129 jobs.

**Thermal, whole VU path** (`sim/vu/t9_vu_heat.py`, output `sim/vu/data/t9_vu_heat.txt`). The reviewer's model: 2-D
conduction across the board with the real stack, the line 6 mm from the south edge, pours at 70 / 90 / 70 % fill, all
conductor loss plus dielectric loss (tan d 0.02 [EST], copper 70 C, roughness x1.1), the standing wave evaluated at
the conductor maximum and at the dielectric maximum (worst of the two), closed box h 6 / 4 W/m2K (x 1.3 on the rise,
the reviewer's "closed"). It reproduces the reviewer's HF numbers (54 MHz, 100 W, SWR 3: 12.1 K at his nominal h
10 / 8, he gave 12.0 K; 16.6 K closed). A = heat of the strip resistance only, B = all conductor loss counted in the
strip (the conservative convention of t7 / t8). Temperature rise of the strip peak, K. The coupled section column
is the 0.337 mm line over L2 (one strip; the tap line is a sink and is left out).

| Case | Wide 2.0 mm (A .. B) | Coupled section (A .. B) | Old 0.34 mm line (B) | Target |
|---|---|---|---|---|
| 144 MHz 50 W matched | 13 .. 14 | 27 .. 34 | 34 | |
| **144 MHz 50 W SWR 3** | **22 .. 23** | **39 .. 53** | 53 | 20 |
| 144 MHz 75 W matched / SWR 3 | 20 .. 22 / 34 | 41 .. 50 / 59 .. 80 | 50 / 80 | |
| 430 MHz 50 W matched | 35 .. 37 | 61 .. 72 | 72 | |
| **430 MHz 50 W SWR 3** | **66** | **81 .. 96** | 96 | 20 |
| 430 MHz 75 W matched / SWR 3 | 52 .. 55 / 98 .. 99 | 91 .. 107 / 121 .. 144 | 107 / 144 | |

Open box (h 10 / 10), for comparison, B: wide 10 / 16 K at 144 MHz 50 W matched / SWR 3 and 26 / 46 K at 430 MHz;
coupled 26 / 42 K and 54 / 74 K. tan d 0.016 instead of 0.020 lowers the wide-line 430 MHz SWR 3 figure from 66 to 53 K.

**The target (at most 20 K at 50 W, SWR 3) is not met.** The widening halves the 430 MHz rise outside the coupler
(72 to 37 K matched) but cannot reach 20 K, because at 430 MHz **dielectric loss dominates**: 1.23 dB/m for the wide
line against 0.28 dB/m of conductor loss, and it is about the same for any width on this FR-4 (1.30 dB/m on the narrow
line). 144 MHz at SWR 3 is at the limit for the wide segments (22 K), and the **coupled section alone exceeds the
target** at both bands (39 to 53 K and 81 to 96 K). Per the brief the coupler was not redesigned. Remaining model
conservatism: 2-D (infinite line, no along-line conduction into the SMA pins and the cooler ends), nothing from the
enclosure walls. The 40 K bench gate remains the arbiter.

**Options for the coordinator** (numbers from the same model, closed box, 430 MHz 50 W SWR 3 unless stated):

1. **Derate the VU class in firmware** (smallest change). For 20 K at the coupled section: 144 MHz about 19 to 25 W
   at SWR 3 and 30 to 37 W matched; 430 MHz about 10 to 12 W at SWR 3 and 14 to 16 W matched. For the 40 K bench
   limit: 144 MHz 38 to 51 W at SWR 3; 430 MHz 21 to 25 W at SWR 3. That is not a 50 W 70 cm class.
2. **Thermal path to the enclosure** (gap pad from the bottom face to a metal lid under the VU strip). With the
   bottom-face h at 4 / 20 / 50 / 100 W/m2K the rise at SWR 3 is: coupled 96 / 70 / 58 / 52 K, wide 66 / 41 / 30 /
   23 K. Useful (about -40 %), not enough alone, and `mechanical/` would have to carry it.
3. **Shorter coupler:** no gain in this model (the rise per metre is set by the cross-section); only the 3-D end
   effect helps, which the 2-D model does not have. Not recommended without a 3-D solve.
4. **Coupler over L3 with new w / gap** (2 mm lines like the wide segments): the rise falls to the wide-line column
   (37 / 66 K matched / SWR 3 at 430 MHz, 14 / 23 K at 144 MHz), half of today and still above 20 K at 430 MHz. It
   needs a new coupler design (gap, length, bridge caps, directivity) and a new simulation round.
5. **A lower-loss laminate** is the only option that moves the 430 MHz dielectric floor (tan d about 0.004 leaves the
   0.28 dB/m conductor loss: about 10 K matched at 430 MHz, 50 W). It means a hybrid stackup or another fab
   process: a cost and schedule decision.

Recommendation: ship D4-Lite with option 1 as the firmware default (SWR fold-back included), keep the bench gates
below, and decide on 2 / 4 / 5 after the first IR measurement at 144 and 430 MHz.

**D1 (6 m, 100 W through the link and the VU strip).** With the same model the 54 MHz, 100 W rise of the 0.34 mm link
and of the 0.337 mm coupled section is 36 K matched, 45 K SWR 1.5, 53 K SWR 2, 64 K SWR 3 (B; A is 28 / 34 / 39 /
47 K), so the reviewer's 54 K nominal at SWR 3 sits in the middle. **LINK_HF is not widened.** The widening would
not help D1, because the 0.337 mm coupled section carries the same 100 W and stays at 36 to 64 K. The link corridor
(2.0 mm strip, 2.3 mm half-width void along 85 mm) would also need the M3 hole at (95.8, 76) kept off the 1.0 mm
rule, the 3V3D L3 area clipped along its diagonal edge (1.4 mm from the link today) and the dense right side
re-routed. **D1 derating (plan L26):** no 100 W CW on 6 m in D1; at most **50 W with SWR up to 2** (20 to 26 K),
folded back to 30 W at SWR 3; 100 W only as SSB or with a duty cycle verified on the bench. D1 is not part of the
D4-Lite order.

**Return loss of the VU through path to 450 MHz** (`sim/vu/t10_vu_rl.py`, `sim/vu/data/t10_vu_rl.txt`; cascaded ABCD
model as in t8, the coupled section as one 41.2 mm line of Z = sqrt(Ze Zo) = 49.75 ohm with the tap ports in 50 ohm,
the 1206 selector as 0.9 nH + 0.25 pF [EST]):

| f MHz | 54 | 144 | 300 | 430 | 450 |
|---|---|---|---|---|---|
| RL before, dB | 46.0 | 38.7 | 38.2 | 52.8 | 45.8 |
| **RL after, dB** | 42.5 | 34.9 | 33.0 | 41.6 | 46.4 |
| IL before / after, dB | 0.050 / 0.038 | 0.098 / 0.078 | 0.168 / 0.139 | 0.221 / 0.184 | 0.229 / 0.191 |

Worst RL between 20 and 450 MHz: 37.0 dB before, **32.6 dB after** (at 255 MHz). The target of 20 dB is met with
12 dB to spare, and the insertion loss improves by 0.04 dB at 450 MHz. The launch pad (1.2 mm, about 33 dB alone) is
the largest single contributor. The step and selector parasitics are [EST]; the bench (items 1 and 3) decides.
**Directivity:** nothing in the coupled section was edited (pads, tracks, bridge caps, pour keep-out and the solid L2
under it are as in round 3), so the coupler's own directivity cannot change. The lead-ins that terminate it
now return 32 dB or better (37 dB before): a reflection at that level can show in a measured directivity at about
-32 dB, so compare the bench directivity (item 2) with the 0.34 mm-only expectation before blaming the coupler.

**Other round 4 changes:** selector jumpers R306 to R309 are now LCSC **C190124**, Vishay CRCW12060000Z0EA (3.5 A
rated, section 9 item 1), replacing C2988666. GND fence vias closer than 0.95 mm to another one are no longer placed
in the HF and VU corridors: the In1 gaps under 0.127 mm fall from 5 to 3 (two are the MCU-area ones that existed
before round 3; one at (26.3, 12.6), the T302 tap gap-fill via, remains). The silk designator count changed slightly
(capacitors 18 / 67, solder jumpers 0 / 2) because the fence vias moved.

### N2 closed: HF through line widened to 2.0 mm, still 50 ohm (round 3, plan L25; numbers corrected in round 4)

The 100 W line J302 to J301 (RADIO_HF, ANT_HF, ANT_HF_J) is now a **grounded coplanar line on L1 referenced to L3**:
L2 is removed in a corridor 7.2 mm wide (y 6.4 to 13.6, full board width), so h = L1 to L3 = 1.2906 mm instead of
0.2104 mm. The cross-section was solved with `sim/vu/t8_hf_wide.py` (numpy, same scheme as `t6_coplanar.py`; on the
old line it gives 50.01 ohm and 1.14 dB/m conductor loss at 450 MHz, against 1.21 in `REVIEW-em3d-vs-qs.md`).
Output: `sim/vu/data/t8_hf_wide.txt`.

| | Before (round 2) | After (round 3) |
|---|---|---|
| Strip width | 0.34 mm | **2.0 mm** (steps of 1.5 and 1.8 mm, 1 mm each, from the 1.2 mm SMA launch pad) |
| Reference | L2, h 0.2104 mm | **L3, h 1.2906 mm**; L2 void half width 3.6 mm (w / 2 + 2.6 mm = 2 h) |
| L1 pour to strip edge | 1.0 mm | 1.0 mm (unchanged, the 300 V rule); fence vias 2.3 mm from the axis |
| Z0 [SIM] | 50.0 ohm | **50.1 ohm** (50.3 with the JLC etch profile) |
| eps_eff [SIM] | 3.39 | 3.17 |
| Loss at 1.8 / 54 / 144 / 450 MHz, dB/m (dielectric tan d 0.02 is an [EST]) | 0.08 / 0.57 / 1.10 / 2.53 | **0.02 / 0.25 / 0.57 / 1.56** |
| Z0 for L2 void margin 1.3 / 2.6 / 4.0 mm | n/a | 50.1 / 50.1 / 50.1 ohm (the L1 pour screens the L2 edge) |
| Width sensitivity | | about 15 ohm per mm: a 0.05 mm etch tolerance is 0.7 ohm |

Temperature rise of the strip at 100 W (50 W at 144 / 430 MHz), 2-D conduction, copper at 70 C, the whole
conductor loss counted as heat in the strip (conservative), same model in both columns [SIM]. Limits: 20 K design,
40 K bench.

| Case | I rms | Before | After |
|---|---|---|---|
| 1.8 MHz matched / SWR 3 | 1.41 / 2.12 A | 6.7 / 15.0 K | 1.0 / 2.3 K |
| 28 MHz matched / SWR 3 | 1.41 / 2.12 A | 12.5 / 28.1 K | 2.7 / 6.0 K |
| **54 MHz matched / SWR 3** | 1.41 / 2.12 A | 17.4 / **39.0 K** | 3.7 / **8.4 K** |
| 144 MHz, 50 W, matched / SWR 3 | 1.00 / 1.50 A | 14.2 / 31.9 K | 3.0 / 6.9 K |
| 430 MHz, 50 W, matched / SWR 3 | 1.00 / 1.50 A | 24.5 / 55.1 K | 5.3 / 11.8 K |

(`t7_hf_line_heat.py` gives 41.2 K for the old line at 54 MHz: it scales the 450 MHz loss with sqrt(f), t8 solves
each frequency. The model has no thermal vias, so the fence only helps; the current is held at its maximum along
the whole line, which is conservative.) The author's 8.4 K for 54 MHz, SWR 3 was optimistic
(review N2, corrected in round 4): it left out the dielectric heat (2.8 to 3.5 W/m at 100 W, as large as the
conductor loss of the wide line) and assumed a symmetric 100 mm board with 10 W/m2K on both faces. The reviewer's
model (`sim/vu/t9_vu_heat.py`) gives **12 K nominal (open box, h 10 / 8; 8 to 18 K over his optimistic to pessimistic
inputs) and 16 K in a closed box (h 6 / 4)** at 54 MHz, 100 W, SWR 3, and 9 K matched / 8 K at 28 MHz, SWR 3 nominal.
Still inside the 20 K design limit and far from the 40 K bench gate; the ambient rise inside the enclosure is not
included.

**Return loss and insertion loss of the PCB part of the through path** (cascaded ABCD model in the same script, not
openEMS: launch pad 1.2 mm over L3, the steps, the T302 tap stub, plated-hole pads, a 1206 selector as 0.9 nH +
0.25 pF [EST], and in the last rows the "nominal" toroid section of `t5_hfstrip.py` [EST]). Old and new line in the
same model:

| f MHz | 54 | 144 | 430 | 450 |
|---|---|---|---|---|
| RL, line and launches only, old / new, dB | 69.5 / 62.0 | 70.1 / 61.2 | 31.2 / 31.1 | 30.0 / 29.8 |
| RL, + T302 tap stub 8.4 mm, open (worst case) | 41.5 / 42.0 | 32.6 / 33.0 | 20.5 / 20.4 | 19.9 / 19.8 |
| RL, + toroid section estimate | 36.0 / 35.8 | 29.2 / 29.0 | 19.3 / 19.6 | 18.8 / 19.1 |
| IL, line and launches only, old / new, dB | 0.040 / 0.019 | 0.078 / 0.044 | 0.181 / 0.119 | 0.189 / 0.125 |
| IL, with tap and toroid estimate | 0.135 / 0.114 | 0.183 / 0.149 | 0.345 / 0.278 | 0.360 / 0.290 |

* RL of 26 dB or better to 54 MHz: **met** (36 dB with everything in). RL of 20 dB to 450 MHz in D1: **met by the
  line and launches (30 dB); 19.8 dB with the open T302 tap stub; 19.1 dB once the toroid estimate is added, so not
  met.** The wide line does not make it worse (19.1 against 18.8 dB before); the limit is the T302 tap and the
  toroid section, which this change does not touch. Insertion loss improves by about 0.07 dB at 450 MHz. The
  toroid values are estimates: bench item 10 in section 9.
* The steps (1 mm, 0.3 mm width change) are well under 1 degree long at 450 MHz. The launch pad (1.2 mm over L3,
  about 60 ohm for 4.8 mm) and the 2.6 mm plated pads over their L3 antipads (8 mm2 of L3 void under the strip at
  each T301 pad) cost under 0.5 dB of return loss in the model.

**Layout** (in the generator: `pcb07_layout.py` `HF_*`, `routes()`, `HF_VOID`; `pcb07_gen.py`; `pcb07_kio.py`):

* L2 keepout zone "L2 void under the HF through line", y 6.4 to 13.6, merging with the SMA cut-outs under J301 and
  J302. Measured (`output/probe.txt`, "HF CORRIDOR"): L2 copper left in the corridor 0.000 mm2; **0 foreign tracks
  and 0 signal vias on L3 and L4 within 2.6 mm of the strip edge, 0 mm2 of 3V3D**; L3 ground under both SMA centre
  pads 100 %; L1 pour 1.000 mm from the strip edge.
* Router: foreign L3 / L4 copper kept 2.6 mm (2 h) from the wide line (0.65 mm, 3 h, for the thin lines).
* Ground via fence on both sides, 2.3 mm from the axis, **median pitch 1.8 mm, at most 3.0 mm** outside the
  branches (review N4c: both statements are true), except where a branch leaves the line: the T302 tap (south side,
  x 26.2 to 31.25: **5.05 mm**, not 4.8), the R306 / R307 selector (x 72.5 to 78.45, south side, 5.95 mm) and the
  span between the toroid pads (no copper strip there).
* The two 2.0 mm tracks at R307 end inside the selector pads, so the two nets keep their 1.0 mm.
* Unchanged: the T302 voltage tap (0.34 mm; its first 3.6 mm lie over the void, so over L3, about 110 ohm for 3.6 mm,
  which is in the tap-stub rows above), VU coupler, coupon, and all other review fixes (M1 to M4, N1, N3 to N6; the
  router again routes all 129 jobs, 0 failures). Connectors, holes and outline did not move.
* **Not widened in round 3 (the VU segments followed in round 4, above):** `LINK_HF` (the D1 link, 85 mm) and the VU
  strip. In **D1 the 100 W HF / 6 m current also flows through them** (RADIO to HF strip to link to VU strip to ANT). The link would need a 2.0 mm strip and a
  3.6 mm corridor along x = 91, which passes the M3 hole at (95.8, 76) with its roughly 6 mm pad (about 0.8 mm from
  a 2 mm strip, under the 1.0 mm rule), and the coupled section cannot be widened at all. **In D1 the 54 MHz heating
  of the link and the 0.337 mm coupled section stays at 36 to 64 K** (round 4 model, matched to SWR 3, 100 W; the
  39 to 41 K quoted here before was optimistic, review N3), so D1 is derated (round 4, plan L26). The HF through line
  of HF, HF-Lite / Wide and D4 builds is closed; the VU path of D4 / VU builds is **not** "closed" (review N1): see
  the round 4 table.

**Fab notes:** JLC calculator input for the new line: coplanar waveguide with ground, trace on L1, reference L3 (L2
removed), w 2.0 mm, gap 1.0 mm, h = 1.2906 mm (0.2104 + 0.0152 + 1.065, JLC04161H-7628), mask on. In1 gaps under
0.127 mm rose from 2 to 5 in the Gerber check. They are **not** L2 pad rings meeting the void edge (review N4a):
they are ring-to-ring gaps (0.06 to 0.08 mm) between adjacent **GND** vias inside the void, where two fence rows of
different strip widths met, near (6.6, 7.7), (6.6, 12.3) and (26.3, 12.6). Both vias of a pair are GND, so a bridge
changes nothing electrically. Round 4 stops placing such close pairs (O5): 3 gaps remain (see round 4).

### Fix round 2

| Re-check finding | Change | Measured |
|---|---|---|
| **N1** tracks and rails under the J401, J801, J1001 launches | Keep-out on L3 and L4 within 1.5 mm of **every** SMA centre pad (tracks and signal vias). TP204 to TP207 moved north of the VU line, so their nets no longer go around J401; nothing is auto-placed south of it any more. 3V3A may use the DC gates | All 8 launches: **0 foreign tracks, 0 signal vias, L3 ground 100 %** under the centre pad |
| **N3** probe missed pads | `pcb07_probe.py` now checks the launches, signal vias near RF pads, tracks under RF pads and near through-hole RF pads. Router: no signal via within 0.65 mm of an RF pad | What is left is listed in section 5 |
| **N2** HF line heating | round 2: no layout change; **round 3 widens the line to 2.0 mm** (above) | 54 MHz SWR 3: 39 K to 8 K |
| **N4** FID3 2.0 mm from the edge | moved to (30, 96.5) | 3.5 mm from the edge |
| **N5** selector part | R306 to R309: LCSC **C2988666** (see section 9, item 1: current rating not seen on a datasheet) | |
| **N5** other TBD lines | filled: relay **C47190** (G6K-2F-Y-TR DC5), crystal **C2682775** (8 MHz, 12 pF, ESR 180 ohm) | lines without LCSC: 6 (HF) / 8 (others), was 9 to 12 |
| **N6** bypass hop ground | one ground via beside each transition via | 0.85 mm centre to centre, both |
| **N7** silk names one variant | table of all four builds beside the selectors; title moved to the bottom edge | |
| new DRC error found on the way | a via 0.120 mm from a PE42540 pad (rule 0.127): the model ignores the 0.05 mm pad stroke. A post-routing step now moves such vias | DRC 0 errors |

### N2 before round 3 (decision 2026-12-08; superseded for HF and D4 by round 3 above)

The line stayed **0.34 mm**. Still valid for the D1 link and the VU strip.

* **Firmware requirement** (not implemented here): on 6 m, full duty up to SWR 2. Above SWR 2, limit to 50 % duty
  or warn and ask for less power.
* **Bench gate on the first board:** 100 W CW at 54 MHz into SWR 3, measure the line near the toroids (IR or
  thermocouple, 3 minutes). Accept **at most 40 K** rise.
* Widening was a possible later spin for HF and D4 builds only (done in round 3, at 50 ohm).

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
| HF line heating | recomputed (`sim/vu/t7_hf_line_heat.py`); widened in round 3 | see section 2 |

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
| L2 | **solid ground**, no tracks (void under the HF line) | 15.2 um | core 1.065 mm, er 4.6 |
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

L2 is cut under the two R401 pads (L2 and L3), under the centre pad of each SMA (L2 only) and, since round 3, in
the 7.2 mm corridor under the HF through line (the line there is referenced to L3, h = 1.2906 mm, section 2).

## 5. Layout

![placement](output/layout-top.png)

* HF strip on the top edge (2.0 mm line over an L2 void, section 2), VU strip (41.2 mm coupled line, right to left) on the bottom edge, core between.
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

1. **Selector part (review O4, closed in round 4).** C2988666 (Milliohm HoLLR1206-1W-0R, metal alloy) has no current
   rating on its LCSC page, and its datasheet link returned only a stub page again (2026-12-16); a 1 W rating cannot
   be turned into a current for 0 ohm. Replaced by **LCSC C190124, Vishay CRCW12060000Z0EA**, a standard 1206
   zero-ohm jumper listed at **3.5 A** rated current (20 mohm max) in the distributor datasheet listings. I could not
   open the Vishay PDF itself here: check the 3.5 A figure in the datasheet before ordering. Margin: 2.12 A at
   54 MHz, 100 W, SWR 3 (HF, D1); 1.84 A at 75 W, SWR 3 on the VU class. Stock of C190124 at LCSC / JLC was not
   checked (extended part). Fallback by consignment: Vishay CRCW12060000Z0EAHP. The footprint is unchanged.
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
9. **Gate:** HF line rise at 100 W CW, 54 MHz, SWR 3: at most 40 K (section 2, N2). Expected 12 K (8 to 18 K) on
   the new 2.0 mm line (HF, D4); still mandatory for **D1** (link and coupled section, expected 36 to 64 K at
   100 W, hence the 50 W derating).
9a. **Gate, VU path (new, review N1):** IR camera, CW, ramp from 25 W: 144 MHz at 50 W matched and SWR 3, and 430 MHz
   at 25 W, 50 W and 75 W matched and SWR 3, stop at 40 K rise. The coupled section is the expected hot spot
   (round 4 table). The firmware derating of option 1 stays until this passes.
10. **Bench, wide HF line and wide VU segments:** S11 / S21 of J302 to J301 and of J401 to J402 to 450 MHz (the model gives 19 dB at 450 MHz with the
    toroid estimate) and a TDR of the 2.0 mm line (expect 50 ohm; a 0.05 mm width error is 0.7 ohm).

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
