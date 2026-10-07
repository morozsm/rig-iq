# Rig IQ

Automatic RF-sensing protection switch for SDR panadapters — a modern take
on the MFJ-1708B-SDR concept: no relay, no PTT wire required, no firmware
in the protection path.

## What it does

Sits between the antenna and the transceiver. A tandem-match directional
coupler in the straight-through 50 Ω line feeds the SDR on receive (REV
port) and senses transmit power (FWD port). When TX power appears, a
hardware detector → comparator chain forces the SDR switch into its
all-off (50 Ω) state in under a microsecond. An 8-pin MCU only adds the
hang time and RX-input selection; it cannot override the detector.

Key design points (details: [docs/architecture.md](docs/architecture.md)):

- The 100 W path (ANT ↔ RADIO) is straight through — **never switched**.
- **1.8–54 MHz** (HF + 6 m), **≤ 100 W**; with an amplifier, install
  between the radio and the amp.
- Defence in depth: silicon diode clippers, absorptive SP2T switch,
  Schottky clamp at the SDR port. Unpowered = clippers protect.
- Second input for a separate RX antenna (Loop on Ground, K9AY, Beverage).
- Minimal v1: 48 parts, no logic ICs; threshold by fixed divider, hang
  time and input by solder jumpers; CH32X035 USB MCU (status, power
  meter, firmware update over USB; firmware in `firmware/`).
- USB-C 5 V power and data. External SDR via SMA.

## Product story

Positioning: add-on module for **RigStation** (the RigPlane station-side
appliance) — "panorama for any radio".

1. **Protection switch** — MFJ-1708B-SDR replacement (MFJ ceased
   production in May 2024; the mid-range segment is empty).
2. **USB panadapter** (v2) — the same RF board with an SDR and USB hub
   inside, one cable to the computer.

Pricing to be revisited after the prototype (minimal v1: ≈ $6–7 of
machine-assembled parts + ≈ $3 hand-wound coupler per board).

## Status

- [x] Architecture v1 (decisions, level budget, timing)
- [x] Functional BOM draft
- [x] Datasheet-driven part selection (`docs/bom.md`)
- [x] Schematic (KiCad), minimal v1 rev 0.2, ERC clean (`kicad/rig-iq/`)
- [x] Firmware draft, host-tested (`firmware/`)
- [x] PCB layout v1 (80 × 56 mm, 2 layers, DRC clean, JLC files in
      `kicad/rig-iq/fab/`, see `docs/pcb.md`)
- [x] SPICE: tap modes, limiter, IMD, detector threshold & timing (`sim/`)
- [ ] Prototype / measurements (insertion loss, directivity, isolation,
      response time, RX sensitivity per band)
- [ ] Open-source decision (CERN-OHL-S candidate; one-way door — decide later)

## Docs

- `docs/architecture.md` — architecture v1, decisions, level budget
- `docs/bom.md` — BOM of the minimal v1 and cost estimate
- `docs/schematic-plan.md` — net list, jumper decoding, override check
- `docs/pcb.md` — PCB floor plan, rules, fabrication and coupler assembly
- `docs/ideas-ru.md` — все идеи обсуждения (на русском)
