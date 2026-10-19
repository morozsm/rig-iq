# PCB — v1 prototype (schematic rev 0.6)

`kicad/rig-iq/rig-iq.kicad_pcb` — 80 × 56 mm, 2 layers, 1.6 mm FR4.
DRC: 0 errors, 0 unconnected, 0 schematic-parity issues; 2 cosmetic
warnings (USB-C footprint silkscreen clipped by the board edge).
Status 2026-10-19: boards delivered assembled by JLCPCB, ENIG; T1, T2, J7
not fitted (hand-solder). Bring-up next, T1/T2 first; not tested yet.

## Floor plan

```
 RADIO (SMA) ═══════ 2.5 mm through line ═══ T1 (current) ═══════ ANT (SMA)
      │ T2.N ↓ from RADIO                       │ T1.N → TAP
   T2 (voltage)  ── TAP (y = 28) ──────────────┴──── clippers ── U1 PE42540 ── SW_OUT ── SDR (SMA)
   │ FWD                                                          │ RF2
 R1–R4, detector, comparator       CH32X035 + override              └── RXANT ── C6 ── RX ANT (SMA)
 LEDs   USB-C   LDO              SWD   BOOT
```

- Top: components, RF and HV traces, GND pour (priority 1).
- Bottom: solid GND plane; only short digital crossings in the MCU area.
- Open Source Hardware logo (KiCad `Symbol:OSHW-Logo2_9.8x8mm_SilkScreen`,
  board-only footprint LOGO1, not in BOM/CPL) on the top silkscreen
  between T1 and the SDR jack.
- Freerouting output differs between runs and can leave a GND pour
  fragment (top, or a top/bottom pair) not tied to the main planes.
  `pcb_finish.py` checks KiCad's connectivity after the pour; if anything
  is unconnected it adds one GND via per isolated fragment group, placed
  inside the poured copper of both layers (so it keeps the pours'
  clearance), and repeats until nothing is unconnected. Tested on a real
  failing route (1 unconnected → 0, no new DRC errors).
- 4 × M3 mounting holes (plated, GND, board-only H1–H4) at (20, 4),
  (60, 4), (4, 24), (76, 24) mm (board coordinates: origin top-left,
  y down).
- 0.5 mm track/via keep-out frame along the board edge (four rule areas),
  because Freerouting ignores the 0.2 mm copper-to-edge setting.
- ~170 GND stitching vias on a 3 mm grid outside component bodies, 5 vias
  ("+" pattern) in the PE42540 exposed pad.
- PE42540 exposed pad: windowpane stencil, 4 × 1.1 mm paste windows
  (≈ 51 % coverage); the vias sit in the gaps between windows, so no
  paste wicks into them and the LGA does not float.

## Rules (`rig-iq.kicad_dru` + net classes)

| Net class | Nets | Track | Clearance |
|---|---|---|---|
| HV | ANT, RADIO | 2.5 mm | 1.0 mm (≈ 300 V peak, 100 W at high SWR) |
| RF | TAP, RXANT, RXANT_IN, SW_OUT, SDR_OUT, FWD_PORT, ISO_TERM1/4 | 0.8 mm, necked to 0.25 mm at U1 | 0.2 mm |
| PWR | +5V, +3V3 | 0.5 mm | 0.2 mm |
| Default | everything else | 0.25 mm | 0.2 mm |

Exceptions: 0.127 mm (JLC standard 5 mil) for PE42540 pads (0.5 mm pitch LGA),
0 mm edge clearance for the edge-launch SMA pads, solid (not thermal)
zone connection for U1 and the USB-C shield.

## Regenerating

```
kicad/tools/pcb_all.sh        # placement + spine, Freerouting, pours, DRC
python3 kicad/tools/fab_export.py
```

`pcb_build.py` holds the placement table, the mounting holes, the edge
keep-out and the hand-routed RF/HV spine (including the TAP clipper
drops); Freerouting 2.5 (needs Java) routes the rest; `pcb_finish.py`
adds the top pour, the logo, stitching vias and island tie vias;
`pcb_cleanup.py` deletes router leftovers that KiCad's DRC reports as
dangling. Once the board is edited by hand
in KiCad, use KiCad's "Update PCB from Schematic" instead.

## Fabrication (JLCPCB)

`kicad/rig-iq/fab/`: `rig-iq-gerbers.zip`, `rig-iq-bom-jlc.csv`,
`rig-iq-cpl-jlc.csv` (origin = board lower-left corner).

- Surface finish: ENIG (preferred) or leaded HASL. Never OSP, never lead-free HASL.
  v1 was ordered with ENIG. Set it in the order form; the offered default may be OSP.
- The CPL already applies the usual KiCad → JLC rotation corrections
  (`ROT_FIX` in `fab_export.py`: SOT-23/-5/-6 −90°, SOT-353 180°,
  TSSOP 270°, HRO USB-C 180°, from the community JLCKicadTools table).
  Still confirm pin 1 of U1, U10, U20, U30, U31, D1–D5, D11 in the JLC
  placement preview before paying. U1 (EasyEDA/LCSC footprint) gets no
  correction.
- LCSC numbers are set for every JLC-assembled part (verified on
  lcsc.com 2026-10-07; 1k uses a Yageo part because the usual Uni-Royal
  one was out of stock). R1–R4: UNI-ROYAL 25121WJ0201T4E (C25474, 5 %);
  1 % alternatives C2904498 (Milliohm) or C2073505 (Vishay 1.5 W).
- Reserve PE42540 (83 pcs at LCSC) when ordering.
- Not assembled by JLC (soldered by hand): T1, T2, J7 (SWD header,
  optional). JP1/JP2 are solder jumpers. J1–J4 (BWSMA-KE-P001, C496550)
  are placed by JLC (Standard PCBA); ask for the bottom GND legs to be
  soldered too.

## Hand assembly: tandem-match coupler

Both toroids stand on edge; a short piece of coax runs along the board
through each core.

| | T1 (current) | T2 (voltage) |
|---|---|---|
| Core | FT50-43 (FT37-43 fits the same pads) | same |
| 1-turn | RG-58 (FT50) / RG-316 (FT37) through the core; centre conductor to pads 1 and 2 | same, carries only the sample |
| Shield | Faraday screen, soldered to pad 5 **only** (one end) | same |
| N-turn | 10 turns 26 AWG, ends to pads 3 and 4 | same |
| Pad 1 / 2 | RADIO / ANT | TAP / FWD_PORT |
| Pad 3 / 4 | GND / TAP | RADIO / GND |

Polarity check with a NanoVNA before the board is powered: signal into
RADIO, 50 Ω on ANT → FWD_PORT ≈ −20 dB, TAP much lower. If it is the
other way round, swap the T1 winding ends (pads 3 and 4).

Directional coupler topology was checked in SPICE (`sim/tandem_match.cir`).

## Layout review (2026-10-07)

Checked by rendering each layer and by script (net lengths/vias per
layer, bottom tracks under RF tracks, decoupling distances, parts near
the edge):

- RF path: TAP, RXANT, SW_OUT, SDR_OUT, ISO_TERM have no vias and run on
  top over an unbroken bottom plane; the through line has a solid plane
  under it. FWD_PORT uses the bottom layer for ≈ 20 mm (1 % sample, not
  critical).
- Decoupling: U30 2.5 mm, U1 3.0 mm, U20 1.9–2.9 mm, U10 4.7 mm from the
  supply pin — fine for this speed.
- USB D+/D− run partly on the bottom with vias — acceptable for 12 Mbit/s.
- Parts closest to the edge: R1/R3 (2512) 0.4 mm and LED1/LED2 0.8 mm
  from the left edge, D20/SW1 1.3–2 mm from the bottom edge. If JLC adds
  breakaway rails, ask for them on the top/bottom edges, not the left one
  (V-cut stress can crack 2512 resistors).
- Fixed in this review: D3/D4 moved to the connector side of C6 (static
  drain for the RX antenna), TAP clipper drops in the hand-routed spine
  (a route had once missed them), stitching vias keep clear of router
  vias (hole-to-hole), router leftovers removed, mounting holes added.

## Open items

- LGA-32 footprint checked against the pSemi drawing (Fig. 22, rev 6.01):
  pitch 0.50, pad rows at ±2.21 mm, exposed pad 3.08 mm — match; pads are
  0.30 × 0.55 mm vs the recommended 0.34 × 0.485 mm (acceptable). Pin 1
  is at a corner and the numbering runs counter-clockwise as in the
  drawing; the footprint is rotated 90° relative to it.
- Product version: SO-239 panel connectors land on the ANT/RADIO pads
  (D12) — needs an enclosure decision.
