# Rig IQ — Architecture v1

Status: accepted (2026-10-05), **reduced to the minimal v1 on 2026-10-06**
(schematic rev 0.2, 48 parts, 0 logic ICs). Supersedes the "high-Z tap,
1.8–500 MHz, MCU in the loop" sketch from the initial commit.

Design goal of the minimal v1: **reliable operation with the smallest
part count.** Everything that is not needed to prove the concept on the
air (mode B reed tap, LNA, filters, metering, USB data) moved to
"Next revision" below.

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
| D5 | **Protection is hardware, timing is firmware.** Detector → comparator (fixed threshold ≈ 0.5 W, resistor divider) → **open-cathode diode override (BAT54C) pulls both switch CTL lines low** the moment TX is detected. An 8-pin MCU (ATtiny202) drives CTL1/CTL2 through 22 kΩ and only adds hang time and RX-input select. (Rev 0.1 used 12 logic packages + supervisor for the same function — replaced.) | The comparator wins over the MCU electrically, so a hung or buggy MCU cannot connect the SDR during TX. Hang/config in firmware cost 1 part instead of ~10. |
| D6 | **Defence in depth**: silicon antiparallel clipper (2× BAV99) on each switch input (always in circuit — PIN limiters do not limit at low HF), absorptive switch to 50 Ω on TX, BAT54S clamp after the switch at the SDR connector. Unpowered: the passive clippers guarantee survival (switch power-off isolation to be measured). | Each layer covers a failure of the previous one (first µs, switch failure, power loss). IMD of the BAT54S at RX levels after −20 dB coupling (≤ −30 dBm) is far below the −48 dBc measured in SPICE at −10 dBm tones. |
| D7 | **Second input for a separate RX antenna** (Loop on Ground, K9AY, Beverage). Switch: **one** absorptive SP2T (F2912): RF1 = coupler tap, RF2 = RX ANT, COM = SDR; CTL1 = CTL2 = L is all-off (isolate, all ports 50 Ω). | Nearby RX antennas couple strongly to the TX antenna and need the same protection. One switch instead of a cascade: same isolation function, half the parts. |
| D8 | Power: **USB-C, 5 V, power only** (D+/D−/SBU not connected) → 3.3 V LDO. Threshold fixed by resistors, hang time and RX-input select by solder jumpers read by the MCU ADC (one pin). Pull-downs hold CTL1/CTL2 low while the MCU is in reset/brown-out → isolate during power ramp (F2912 requirement) without a supervisor. | Simplest; no trimmer to drift, no supervisor, no USB data in v1. |
| D9 | Prototype uses an **external SDR via SMA** (RTL-SDR Blog V4 / RSPdx). Integrated SDR + USB hub is v2. | Validate the RF part in isolation first. |
| D10 | **No DNP provisions in the minimal v1.** v2 control lives in the ATtiny202 firmware; v2 metering / USB data / integrated SDR get a new board. | Rev 0.1 carried an STM32 footprint, USB ESD, a second switch and DNP detectors: area and nets for features not yet validated. |
| D11 | **Tap mode A only** in v1: tandem-match REV port (N = 10, −20 dB). Mode B (4:1 transmission-line transformer tap + KT05-1A reed relay; SPICE: radio −1.0 dB, SDR −7.1…−7.6 dB) moved to "Next revision". | Mode B needs the reed relay, a driver and the PTT input to be safe with any keying ramp; first prove mode A on the air and measure whether the extra 13 dB is needed. |
| D12 | **Connectors**: prototype — SMA edge-launch everywhere (machine-assembled, NanoVNA-friendly). Product — SO-239 on the through path, SMA for the SDR, BNC/SMA for RX ANT. Through-path board ends are laid out so a panel SO-239 centre pin lands directly on a PCB pad (no coax pigtails). | SMA is electrically fine at 200 W HF, but users have PL-259 on heavy coax; adapters lever and break SMA. |
| D13 | **No PTT/SEND input** (removed 2026-10-06). Switching is by RF sense only. | The concept is "insert into the coax, works with any radio, no wiring". RF-sense isolates in < 1 µs at 0.5 W, long before full power; a SEND line would add almost nothing. Bring back only together with mode B (slow reed relay). |

## Next revision (moved out of the minimal v1)

| Item | Why it was removed | Bring back when |
|---|---|---|
| Mode B reed tap (4:1 TLT + KT05-1A) | 3 parts + driver, needs a PTT/SEND input for safety | On-air tests show mode A (−20 dB) is too deaf on 15–6 m |
| LNA PHA-13LN+ (5 V, 139 mA) | $11.7, thin stock, noise only matters on quiet high bands | Same as above, or with mode B |
| BCB high-pass / 54 MHz low-pass | RTL-SDR V4 has its own front-end filtering | Overload seen in practice |
| Second F2912 (cascade, TX-monitor throw) | One SP2T already gives TAP / RX ANT / isolate | TX self-monitor wanted |
| MCU with USB (STM32C071), USB ESD, metering detectors | No host software yet | RigStation integration of power/SWR |
| Polyfuse, ferrites, supervisor, trimmer, logic gates | Replaced by LDO current limit, ATtiny BOD + pull-downs, fixed divider, firmware | — |

### Safety invariant (all revisions)

**The MCU can only force isolation; it can never connect the SDR path
while the hardware detector reports TX.** Enforced by topology: the
comparator output pulls CTL1 and CTL2 to ≈ 0.2 V through the BAT54C
against the MCU's 22 kΩ series resistors. During reset, brown-out or
an unprogrammed MCU the pins are high-Z and 100 kΩ pull-downs hold
CTL1 = CTL2 = L (isolate). The watchdog resets a hung MCU into that
state. Firmware must never drive CTL1 and CTL2 high together.

## Block diagram

```
ANT ═════╦════════ tandem-match coupler (N=10) ═════╦═════ RADIO
         ║   straight-through 50 Ω, never switched   ║
     REV port (RX wave)                         FWD port (TX wave)
         │                                          │
   100k bleed + 2× BAV99 clip                 2× 100 Ω 2 W (50 Ω term)
         │                                          │
         ▼                                     1N5711W → 1 nF → 100k/22k
RX ANT ─►2× BAV99 clip                              │
         │                                   MCP6561 (VTH ≈ 71 mV ≈ 0.5 W)
         ▼                                          │ CMP_N (low = TX)
   ┌───────────────────────┐   CTL1/CTL2      ┌─────┴──────────────┐
   │ F2912 SP2T            │◄─────────────────│ BAT54C override    │
   │ RF1 = TAP, RF2 = RXANT│  22k from MCU,   │ ATtiny202: hang,   │
   │ both L = all-off      │  100k pull-down  │ input select       │◄── CFG jumpers
   └──────────┬────────────┘                  └────────────────────┘
              ▼
       BAT54S clamp → 100 nF DC block → SDR (SMA)

Power: USB-C 5 V (CC 5.1k, SMF5.0A) → TPS7A2033 → 3.3 V.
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

- Detector + comparator + diode override + switch: **< 1 µs** to
  isolation (SPICE: detector t_on 0.18 µs; MCP6561 ≈ 50 ns; F2912
  t_off 0.5 µs typ). No firmware in this path.
- Transmitter envelopes rise in 2–8 ms (CW shaping, ALC), so the switch
  opens long before full power; the limiter covers only the first µs
  and any malfunction.
- Hang time (firmware, counted from the **end** of TX): 200 ms default
  (SSB/digital), 30 ms with the CW_HANG jumper. Reconnect only after
  CMP_N has been inactive for the full hang time.
- Rejected: hang built into the detector RC (no MCU) — SPICE showed
  7–14 µs attack, hang time varying 2.7× with power and clamp current
  into the 3V3 rail.

## RX sensitivity trade-off

With C = −20 dB the SDR path noise figure is ≈ 20–22 dB even with an
LNA. Acceptable on 160–20 m (band noise dominates), noticeable on quiet
15–6 m. Acceptable for a panadapter (band activity view), to be
quantified on the prototype. Mode B (see "Next revision") is the
higher-sensitivity option.
Rejected: plain T-connection of the SDR (MFJ-1708SDR style) — ≈3.5 dB
loss to both the radio and the SDR; tight N=3 tandem match — voltage
transformer core heating 6–20 W at 200 W and 0.6–1 dB main-line loss
(model on Fair-Rite 43 data).

## Open questions

1. Coupling factor: N = 10 (−20 dB) baseline, N = 7 (−17 dB) as a build
   variant. Tight coupling (N = 3) rejected, see "RX sensitivity trade-off".
2. ~~Concrete parts~~ — selected 2026-10-05, see `bom.md`.
3. Filtering on the SDR path: BCB high-pass and 54 MHz low-pass
   (RTL-SDR V4 overload behaviour) — removed from v1, add if needed.
4. ~~Connectors~~ — decided, see D12. Verify SO-239 direct-landing
   geometry against the chosen enclosure.
5. Enclosure: metal for the product (connector load from heavy coax,
   short shield path ANT↔RADIO, station ground lug, RX noise shielding,
   repeatable directivity) — extruded aluminium ($3–5 at volume).
   Prototype: FR4 panel box ordered with the PCB, or 3D print + copper tape.
6. ~~Assembly variants Lite/Full~~ — v1 is one variant (minimal).
7. PCB stack-up: **2-layer** (1.6 mm FR4, solid bottom ground, CPWG on
   top) — sufficient up to 54 MHz. 4-layer only if the v2 integrated
   SDR/USB hub board needs it.
8. F2912 stock (0 at LCSC on 2026-10-05). PE42521 fallback has no
   all-off state: would need CTL logic change (isolate = select a 50 Ω
   terminated throw) — confirm F2912 supply before layout.
9. Exact threshold: VTH = 71 mV ≈ 0.5 W at the FWD port divider;
   adjust R25 after measuring on the prototype.
