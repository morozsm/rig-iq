# Rig IQ — Architecture v1

Status: accepted (2026-10-05). Supersedes the "high-Z tap, 1.8–500 MHz,
MCU in the loop" sketch from the initial commit.

## Goal

Fast, reliable, fail-safe protection of an SDR panadapter that shares the
station antenna with a transceiver. The SDR input is connected to the
antenna on receive and isolated within microseconds when RF power is
detected — no PTT wire, no firmware in the protection path.

## Decisions

| # | Decision | Rationale |
|---|---|---|
| D1 | Frequency range v1: **1.8–54 MHz** (HF + 6 m). VHF/UHF is a separate board later (stripline coupler). | Ferrite tandem-match couplers are flat and directive on HF/6 m, not on 144/430 MHz. |
| D2 | Power class: **≤ 200 W**. Install **between the radio and an amplifier**, never on the amplifier output. | On RX the amp is in bypass, so the antenna signal still reaches the box; on TX it sees only barefoot power. No kW design needed. |
| D3 | Sampling: **tandem-match directional coupler** in a straight-through 50 Ω line. FWD port → TX detector; REV port → SDR path. | FWD sees only TX (RX leaks only via directivity). REV sees the antenna→radio wave, i.e. the RX signal; TX reaches it mainly via antenna reflection, 10–15 dB less stress than a non-directional tap. |
| D4 | The 100 W path is **never switched**. Only the mW-level SDR path is. | Zero risk to the transceiver path; insertion loss < 0.1 dB. |
| D5 | **Hardware-only protection path**: detector → comparator with hysteresis → ISO = comparator OR one-shot (hang time, triggered on the **end** of TX) → RF switch all-off. **No MCU in v1.** | Nothing to hang, nothing to flash; deterministic sub-µs response. |
| D6 | **Defence in depth**: passive two-stage diode clipper before the switch (silicon, then Schottky; always in circuit — PIN limiters do not limit at low HF), absorptive switch to 50 Ω on TX, Schottky limiter (BAT54S) only on the SDR/LNA side after the BCB high-pass — never ahead of the switch (SPICE: −48 dBc IM3 at −10 dBm tones). Unpowered: the passive clippers guarantee survival (switch power-off isolation to be measured). | Each layer covers a failure of the previous one (first µs, switch failure, power loss). |
| D7 | **Second input for a separate RX antenna** (Loop on Ground, K9AY, Beverage). Switch: 2× absorptive SPDT in cascade — A selects TAP / RX ANT, B selects A / reserved TX-monitor; B all-off = isolate (all ports 50 Ω). | Nearby RX antennas couple strongly to the TX antenna and need the same protection. |
| D8 | Power: **USB-C, 5 V**. In v1 used for power only, but a full 16-pin USB 2.0 receptacle is fitted and D+/D− are routed to the reserved MCU footprint (see D10). Threshold by trimmer, hang time by jumper. | Simplest, the host computer / Pi is always nearby; no connector/enclosure change for v2. |
| D9 | Prototype uses an **external SDR via SMA** (RTL-SDR Blog V4 / RSPdx). Integrated SDR + USB hub is v2. | Validate the RF part in isolation first. |
| D10 | **v1 PCB carries v2 provisions as DNP footprints** (see below). One board, two assembly variants. | No re-spin for v2 control/metering; DNP footprints cost only board area. |
| D11 | **Two RX tap modes on one board, jumper-selected.** A: tandem-match REV port (N = 10, −20 dB). B: **4:1 transmission-line transformer tap (200 Ω : 50 Ω)** — SPICE: radio −1.0 dB, SDR −7.1…−7.6 dB, flat 1.8–54 MHz (`sim/`) — disconnected on TX by a **normally-open high-voltage reed relay** (Standex KT05-1A class, 1 kV, release ≤ 0.1 ms) — energized on RX, released by ISO; unpowered = open. | B gains ~13 dB for the SDR at ~1 dB cost to the radio (a resistive tap would give only −13 dB at the same radio loss — rejected); requires a TX keying ramp ≥ 0.5 ms or the PTT/SEND input (D13); reed relays hold off hundreds of volts at mW, are fast enough vs 2–8 ms TX rise, cheap, and fail-safe. Product default decided after on-air measurements. |
| D12 | **Connectors**: prototype — SMA edge-launch everywhere (machine-assembled, NanoVNA-friendly). Product — SO-239 on the through path, SMA for the SDR, BNC/SMA for RX ANT. Through-path board ends are laid out so a panel SO-239 centre pin lands directly on a PCB pad (no coax pigtails). | SMA is electrically fine at 200 W HF, but users have PL-259 on heavy coax; adapters lever and break SMA. |
| D13 | **Optional PTT/SEND input** (RCA or 3.5 mm, opto-isolated or open-collector tolerant), OR-ed into ISO. | Radios assert SEND before RF (TX delay); makes Mode B safe with any keying ramp and gives isolation before any RF appears. RF-sense remains the always-on backstop. |

Deferred to v2: MCU + USB telemetry and configuration, FWD/REV power &
SWR metering, TX self-monitor (−60 dB path so the SDR shows the own
transmitted signal), TX frequency counter, integrated SDR with USB hub,
bias-T powering from the SDR. The first three are prepared on the v1
board; the integrated SDR + hub is expected to need a new board.

## v2 provisions on the v1 PCB

All items below are routed on the v1 board and **not populated (DNP)**
unless stated otherwise.

| Provision | v1 assembly | v2 assembly |
|---|---|---|
| MCU footprint with native USB (STM32G0-class or CH32V203-class, TBD) + SWD pads | DNP | Populated |
| USB-C 16-pin receptacle, D+/D− routed to MCU, 5.1 kΩ CC pull-downs | Populated (power only) | Same part, data used |
| Isolation control: **3-input OR** (74LVC1G332) — comparator, one-shot Q, MCU GPIO | Populated; MCU input pulled low by resistor | MCU input driven |
| Threshold source select: trimmer **or** MCU DAC/PWM (RC filtered), via 0 Ω option | Trimmer | MCU |
| Hang-time source select: jumper RC **or** MCU, via 0 Ω option | Jumper | MCU |
| FWD log/power detector → MCU ADC | DNP (comparator detector only) | Populated |
| REV power detector: high-Z divider tap **before** the limiter → MCU ADC | DNP | Populated |
| TX frequency counter: comparator output → MCU timer input | Trace only | Used |
| TX self-monitor path: switch B port RF2 + −60 dB pad from a weak tap | Port terminated, pad DNP | Populated |

### Safety invariant (v2 and later)

**The MCU can only force isolation; it can never connect the SDR path
while the hardware detector reports TX.** This is enforced by topology
(OR gate on the isolate signal), not by firmware. A hung, crashed or
buggy MCU cannot defeat the protection path.

### Layout rules for the provisions

- Digital zone (MCU, USB data) placed away from the RF path, on its own
  ground region joined to the RF ground at one controlled point.
- USB shield bonded to the enclosure/chassis ground; common-mode choke
  footprint on USB data lines (DNP in v1).
- Unpopulated provisions must not leave stubs on RF nets: the REV
  detector tap uses a series resistor placed right at the RF trace.

## Block diagram

```
ANT ═════╦════════ tandem-match coupler ════════╦═════ RADIO
(SO-239) ║   straight-through 50 Ω line,        ║  (SO-239)
         ║   never switched, IL < 0.1 dB        ║
     REV port (ANT→RADIO wave)             FWD port (RADIO→ANT wave)
         │                                      │
         ▼                                      ▼
  ┌──────────────┐                      ┌──────────────────┐
  │ Si clipper   │ passive, always on   │ 50 Ω term (≥3 W) │
  └──────┬───────┘                      │ + divider        │
         │                              │ → detector       │
RX ANT ─►┌───────────────────────┐      │ → comparator     │
(BNC) ──►│ Si clipper            │      │   (hysteresis,   │
         └──────┬────────────────┘      │    threshold     │
                ▼                       │    trimmer)      │
         ┌───────────────────────┐      │ → retriggerable  │
         │ 2× SPDT F2912 cascade │◄─────│   one-shot       │
         │ B all-off = isolate   │ ctl  │   (hang jumper)  │
         └──────┬────────────────┘      └──────────────────┘
                ▼                         input-select jumper/switch
         Schottky clipper → HPF/LPF (BCB reject, 54 MHz LPF) → LNA (opt.) → pad/clipper → SDR (SMA)

Switch control: ISO = comparator OR one-shot Q OR PTT/SEND OR MCU (MCU input
reserved for v2; every input can only force isolation) → switch B all-off (CTL1 = CTL2 = L).
Power: USB-C 5 V (16-pin receptacle, data routed to the DNP MCU
footprint) → LDO 3.3 V. Unpowered → switch state not specified by the datasheet (measure);
the passive clippers protect regardless.
```

## Level budget (to be verified on the prototype)

Coupler coupling C = −20 dB (N = 10 turns) as baseline; N = 7 (≈ −17 dB)
to be evaluated for better RX sensitivity.

| Condition | Line power | REV port (SDR path) | FWD port (detector) |
|---|---|---|---|
| TX 100 W, SWR 1.5 | +50 dBm | ≈ +16 dBm | +30 dBm |
| TX 100 W, SWR 2 | +50 dBm | ≈ +20 dBm | +30 dBm |
| TX 100 W, SWR 3 | +50 dBm | ≈ +24 dBm | +30 dBm |
| TX 200 W, antenna open/short (worst case) | +53 dBm | +33 dBm (2 W) | +33 dBm |
| TX 1 W (threshold region) | +30 dBm | — | +10 dBm |
| Strong RX signal | ≈ −10 dBm | ≈ −30 dBm | ≈ −55 dBm (via directivity) |

Requirements derived from the budget:

- Limiter stage before the switch survives **+33 dBm CW indefinitely**
  (antenna disconnected at 200 W); flat leakage ≤ +10 dBm.
- The switch never sees more than ≈ +15 dBm; isolation ≥ 50 dB at 30 MHz.
- SDR connector level on TX ≤ −30 dBm (target), ≤ 0 dBm (absolute,
  switch failed, limiters only, with output pad).
- FWD termination rated ≥ 3 W; detector threshold adjustable 0.5–5 W.
- RX/TX discrimination at the detector > 60 dB → strong RX signals
  cannot trigger a false TX.

## Timing

- Detector + comparator + switch: **< 1 µs** to isolation.
- Transmitter envelopes rise in 2–8 ms (CW shaping, ALC), so the switch
  opens long before full power; the limiter covers only the first µs
  and any malfunction.
- Hang time (retriggerable one-shot, jumper): ~30 ms (CW/QSK) or
  ~200 ms (SSB/digital). Triggered on the falling edge of the comparator
  (end of TX) and OR-ed with the comparator output, so isolation is
  immediate and the hang counts from TX release regardless of TX length.

## RX sensitivity trade-off

With C = −20 dB the SDR path noise figure is ≈ 20–22 dB even with an
LNA. Acceptable on 160–20 m (band noise dominates), noticeable on quiet
15–6 m. Acceptable for a panadapter (band activity view), to be
quantified on the prototype. See D11 for the higher-sensitivity mode B.
Rejected: plain T-connection of the SDR (MFJ-1708SDR style) — ≈3.5 dB
loss to both the radio and the SDR; tight N=3 tandem match — voltage
transformer core heating 6–20 W at 200 W and 0.6–1 dB main-line loss
(model on Fair-Rite 43 data).

## Open questions

1. Coupling factor: N = 10 (−20 dB) baseline, N = 7 (−17 dB) as a build
   variant. Tight coupling (N = 3) rejected, see "RX sensitivity trade-off".
2. ~~Concrete parts~~ — selected 2026-10-05, see `bom.md`.
3. Filtering on the SDR path: BCB high-pass and 54 MHz low-pass
   (RTL-SDR V4 overload behaviour).
4. ~~Connectors~~ — decided, see D12. Verify SO-239 direct-landing
   geometry against the chosen enclosure.
5. Enclosure: metal for the product (connector load from heavy coax,
   short shield path ANT↔RADIO, station ground lug, RX noise shielding,
   repeatable directivity) — extruded aluminium ($3–5 at volume).
   Prototype: FR4 panel box ordered with the PCB, or 3D print + copper tape.
6. Assembly variants from the same board: Lite (no RX ANT input, no LNA)
   vs Full — pricing decision pending.
7. PCB stack-up: **2-layer** (1.6 mm FR4, solid bottom ground, CPWG on
   top) — sufficient up to 54 MHz. 4-layer only if the v2 integrated
   SDR/USB hub board needs it.
