# Rig IQ

Automatic RF-sensing TR switch for SDR panadapters — a modern take on the
MFJ-1708B-SDR concept: no relay, no PTT wire.

## What it does

Sits between the antenna and the transceiver. On receive, an SDR (RTL-SDR,
SDRplay, …) sees the antenna through a high-impedance tap. On transmit,
an RF detector senses forward power via a directional coupler and
disconnects/grounds the SDR tap in nanoseconds — before 100 W can reach it.

Key design points:

- The 100 W path (ANT ↔ RADIO) is straight through — **never switched**.
  Only the milliwatt-level SDR tap is switched.
- PIN-diode / SOI RF switch (no relay chatter, QSK-safe on CW).
- PIN-diode limiter as a second line of defence in front of the SDR.
- Directional coupler senses **forward** power only — immune to strong
  received signals.
- Fail-safe default: tap disconnected (SDR protected).
- MCU (ATTiny / STM32G0): threshold, hysteresis, hang time in software,
  configurable over USB.
- One board covers 1.8 MHz – 500 MHz (HF / 50 / 144 / 430 MHz).

## Product story

Two SKUs from one PCB:

1. **TR switch alone** (~$50 retail, ~$25 BOM) — direct MFJ-1708B-SDR
   replacement. MFJ ceased production in May 2024; the $139.95 original is
   out of stock everywhere. The mid-range segment is empty.
2. **USB panadapter** (~$150–200) — the same board with an SDR dongle
   inside, one USB cable to the computer. No integrated product like this
   exists on the market.

Positioning: part of / add-on module for **RigStation**
(the RigPlane station-side project).

## Status

- [x] Block diagram
- [x] BOM / cost estimate (~$25–37 prototype, ~$15–20 at 100+)
- [x] Market check (MFJ dead, Chinese no-names $30–60, mid segment empty)
- [ ] Schematic (KiCad)
- [ ] PCB layout
- [ ] Firmware (threshold / hang / USB config)
- [ ] Prototype / measurements
- [ ] Open-source decision (CERN-OHL-S candidate; one-way door — decide later)

## Docs

- `docs/ideas-ru.md` — все идеи обсуждения (на русском)
- `docs/block-diagram.md` — block diagram
- `docs/bom.md` — bill of materials and cost estimate
