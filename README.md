# Rig IQ

Automatic RF-sensing protection switch for SDR panadapters — a modern take
on the MFJ-1708B-SDR concept: no relay, no PTT wire, no firmware in the
protection path.

## What it does

Sits between the antenna and the transceiver. A tandem-match directional
coupler in the straight-through 50 Ω line feeds the SDR on receive (REV
port) and senses transmit power (FWD port). When TX power appears, a
hardware detector → comparator → one-shot chain switches the SDR input to
a 50 Ω termination in under a microsecond.

Key design points (details: [docs/architecture.md](docs/architecture.md)):

- The 100 W path (ANT ↔ RADIO) is straight through — **never switched**.
- **1.8–54 MHz** (HF + 6 m), **≤ 200 W**; with an amplifier, install
  between the radio and the amp.
- Defence in depth: passive PIN limiter, absorptive SP3T switch, output
  limiter/pad. Unpowered = isolated.
- Second input for a separate RX antenna (Loop on Ground, K9AY, Beverage).
- No MCU in v1: threshold by trimmer, hang time by jumper.
- USB-C 5 V power only. External SDR via SMA.

## Product story

Positioning: add-on module for **RigStation** (the RigPlane station-side
appliance) — "panorama for any radio".

1. **Protection switch** — MFJ-1708B-SDR replacement (MFJ ceased
   production in May 2024; the mid-range segment is empty).
2. **USB panadapter** (v2) — the same RF board with an SDR and USB hub
   inside, one cable to the computer.

Pricing to be revisited after part selection (v1 prototype BOM ≈ $50).

## Status

- [x] Architecture v1 (decisions, level budget, timing)
- [x] Functional BOM draft
- [x] Datasheet-driven part selection (`docs/bom.md`)
- [ ] Schematic (KiCad)
- [x] SPICE: tap modes, limiter, IMD, detector threshold & timing (`sim/`)
- [ ] PCB layout (manual RF layout, AI-assisted review)
- [ ] Prototype / measurements (insertion loss, directivity, isolation,
      response time, RX sensitivity per band)
- [ ] Open-source decision (CERN-OHL-S candidate; one-way door — decide later)

## Docs

- `docs/architecture.md` — architecture v1, decisions, level budget
- `docs/bom.md` — functional BOM and cost estimate
- `docs/ideas-ru.md` — все идеи обсуждения (на русском)
