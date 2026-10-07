# PCB — v1 prototype (schematic rev 0.5)

`kicad/rig-iq/rig-iq.kicad_pcb` — 80 × 56 mm, 2 layers, 1.6 mm FR4.
DRC: 0 errors, 0 unconnected, 0 schematic-parity issues; 2 cosmetic
warnings (USB-C footprint silkscreen clipped by the board edge).

## Floor plan

```
 RADIO (SMA) ═══════ 2.5 mm through line ═══ T1 (current) ═══════ ANT (SMA)
      │ T2.N ↓ from RADIO                       │ T1.N → TAP
   T2 (voltage)  ── TAP (y = 28) ──────────────┴──── clippers ── U1 PE42540 ── SW_OUT ── SDR (SMA)
   │ FWD                                                          │ RF2
 R1||R2, detector, comparator      CH32X035 + override              └──── RXANT ── RX ANT (SMA)
 LEDs   USB-C   LDO              SWD   BOOT
```

- Top: components, RF and HV traces, GND pour (priority 1).
- Bottom: solid GND plane; only short digital crossings in the MCU area.
- 181 GND stitching vias on a 3 mm grid outside component bodies, 3×3
  vias in the PE42540 exposed pad.

## Rules (`rig-iq.kicad_dru` + net classes)

| Net class | Nets | Track | Clearance |
|---|---|---|---|
| HV | ANT, RADIO | 2.5 mm | 1.0 mm (≈ 300 V peak, 100 W at high SWR) |
| RF | TAP, RXANT, SW_OUT, SDR_OUT, FWD_PORT, ISO_TERM1/4 | 0.8 mm, necked to 0.25 mm at U1 | 0.2 mm |
| PWR | +5V, +3V3 | 0.5 mm | 0.2 mm |
| Default | everything else | 0.25 mm | 0.2 mm |

Exceptions: 0.12 mm inside the PE42540 courtyard (0.5 mm pitch LGA),
0 mm edge clearance for the edge-launch SMA pads, solid (not thermal)
zone connection for U1 and the USB-C shield.

## Regenerating

```
kicad/tools/pcb_all.sh        # placement + spine, Freerouting, pours, DRC
python3 kicad/tools/fab_export.py
```

`pcb_build.py` holds the placement table and the hand-routed RF/HV
spine; Freerouting 2.5 (needs Java) routes the rest; `pcb_finish.py`
adds the top pour and stitching vias. Once the board is edited by hand
in KiCad, use KiCad's "Update PCB from Schematic" instead.

## Fabrication (JLCPCB)

`kicad/rig-iq/fab/`: `rig-iq-gerbers.zip`, `rig-iq-bom-jlc.csv`,
`rig-iq-cpl-jlc.csv` (origin = board lower-left corner).

- Check part rotations in the JLC placement preview (LGA-32, SOT-23,
  TSSOP-20 often need a 90°/180° correction).
- BOM lines without an LCSC number (passives, LEDs, BAT54C, 2512
  resistors, SW1) are matched by value and footprint in the JLC tool.
- Not assembled by JLC (soldered by hand): T1, T2, J1–J4 (edge-launch
  SMA), J7 (SWD header, optional). JP1/JP2 are solder jumpers.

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

## Open items

- Verify the LGA-32 footprint (EasyEDA import) against the pSemi package
  drawing before ordering.
- Product version: SO-239 panel connectors land on the ANT/RADIO pads
  (D12) — needs an enclosure decision.
