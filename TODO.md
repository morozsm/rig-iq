# TODO

## Buy (2026-10-06)

- [ ] Ferrite toroids FT37-43 (25 pcs, ~$7) and FT50-43 (25 pcs, ~$10) —
      https://kitsandparts.com/toroids.php
- [ ] Magnet wire, 26 AWG (0.4 mm), 50–100 ft — Kits and Parts or
      Remington Industries (Amazon)
- [ ] RG-316 coax ~1 m (through conductor for FT37; SMA pigtails are handy)
      and a short piece of RG-58 (for FT50)
- [ ] 4× SMA connectors (edge-launch or panel) for a coupler test fixture
- [ ] WCH-LinkE programmer (~$5–7, AliExpress WCH store or Olimex)
- [ ] CH32X035 development board (WeAct / WCH, ~$3–5)
- [ ] Reserve PE42540G-Z (LCSC C17553633, 83 pcs in stock) via JLC parts
      pre-order when the PCB is ready

## Build and measure

- [ ] Wind one tandem-match coupler (N = 10) on FT37-43; measure with
      NanoVNA: coupling, directivity, through-line SWR/insertion loss,
      1.8–54 MHz
- [ ] Check core heating at 100 W carrier (FT37 vs FT50)

## Design

- [x] PCB layout v1 (docs/pcb.md), coupler on board (two standing toroids)
- [x] Layout review (docs/pcb.md, "Layout review")
- [ ] Check JLC rotations in the placement preview; if rails are added,
      top/bottom edges only
- [x] Verify the LGA-32 footprint (EasyEDA import) against the pSemi drawing
- [x] LCSC numbers for all machine-assembled parts
- [x] Rev 0.6 review fixes: DET_DIV on PA4 (ADC errata), 100k MCU drive,
      RX ANT DC block, 4 W FWD termination, EP windowpane paste, CPL rotations

## Firmware (CH32X035)

- [ ] Minimal: GPIO, tick, watchdog, hang timer, input select (port of
      `firmware/src/rigiq_logic.c`)
- [ ] USB CDC: status, configuration, forward power
- [ ] Power meter calibration (per unit) and PEP/average

## Later

- [ ] SWR meter (needs a separate bridge; PA6 reserved)
- [ ] SWR alarm → USB → RigStation unkeys the radio over CAT (second
      protection stage on top of the radio's own SWR fold-back; needs the
      reflected-power detector above)
- [ ] Check which radios expose a USB panorama (e.g. FTDX101) to refine
      the target list
