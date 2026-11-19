# Rig IQ — Architecture v1

Status: accepted (2026-10-05), **reduced to the minimal v1 on 2026-10-06**
(schematic rev 0.6, 57 parts, 0 logic ICs; PCB laid out, see `pcb.md`). Supersedes the "high-Z tap,
1.8–500 MHz, MCU in the loop" sketch from the initial commit.

Design goal of the minimal v1: **reliable operation with the smallest
part count.** Everything that is not needed to prove the concept on the
air (mode B reed tap, LNA, filters, SWR metering) moved to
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
| D2 | Power class: **≤ 100 W** (decided 2026-10-06). Install **between the radio and an amplifier**, never on the amplifier output. | Target radios are those without a USB panorama; 200 W class radios mostly have one. On RX the amp is in bypass, so the antenna signal still reaches the box; on TX it sees only barefoot power. Lower stress on coupler cores, terminations and clippers. |
| D3 | Sampling: **tandem-match directional coupler** (two toroids, N = 10, −20 dB) built on the board. T1 (current): through line RADIO→ANT as 1 turn, N-turn winding GND→TAP. T2 (voltage): N-turn winding RADIO→GND, 1 turn TAP→FWD_PORT. FWD_PORT → TX detector (R1‖R2 = 50 Ω); TAP → SDR path (50 Ω via the switch). Topology verified in SPICE (`sim/tandem_match.cir`). | FWD sees only TX (RX leaks only via directivity). TAP sees the antenna→radio wave, i.e. the RX signal; TX reaches it mainly via antenna reflection, 10–15 dB less stress than a non-directional tap. |
| D4 | The 100 W path is **never switched**. Only the mW-level SDR path is. | Zero risk to the transceiver path; insertion loss < 0.1 dB. |
| D5 | **Protection is hardware, timing is firmware.** Detector → comparator (fixed threshold ≈ 0.5 W, resistor divider) → **open-cathode diode override (BAT54C) pulls both switch control lines low** the moment TX is detected (V1 = V2 = 0 → RF1, a 50 Ω load = isolate). A USB MCU (WCH CH32X035, ~$0.5) drives V1/V2 through 100 kΩ and adds hang time, RX-input select, USB status/configuration, a forward-power meter and firmware update over USB. (Rev 0.2–0.3 used an ATtiny202 without USB.) (Rev 0.1 used 12 logic packages + supervisor for the same function — replaced.) | The comparator wins over the MCU electrically, so a hung or buggy MCU cannot connect the SDR during TX. Hang/config in firmware cost 1 part instead of ~10. |
| D6 | **Defence in depth**: silicon antiparallel clipper (2× BAV99) on each switch input (always in circuit — PIN limiters do not limit at low HF), absorptive switch to 50 Ω on TX, BAT54S clamp after the switch at the SDR connector. Unpowered: the passive clippers guarantee survival (switch power-off isolation to be measured). | Each layer covers a failure of the previous one (first µs, switch failure, power loss). IMD of the BAT54S at RX levels after −20 dB coupling (≤ −30 dBm) is far below the −48 dBc measured in SPICE at −10 dBm tones. |
| D7 | **Second input for a separate RX antenna** (Loop on Ground, K9AY, Beverage). Switch: **one** absorptive SP4T **pSemi PE42540** (10 Hz–8 GHz, in production, LCSC stock): RF1 = 49.9 Ω load (isolate), RF3 = coupler tap, RF2 = RX ANT, RF4 = 49.9 Ω load (spare), RFC = SDR. Decode V1V2: 00 RF1, 10 RF2, 01 RF3, 11 RF4; CTL1 drives V2 (tap) and CTL2 drives V1 (RX ANT) — swapped for a clean PCB layout — the all-low state used by the override and by the reset pull-downs is isolation. RF pins held at 0 V DC (bleed resistors / loads), VSS_EXT grounded (internal negative-voltage generator). (Rev 0.2 used Axiro F2912 SP2T with a native all-off state — dropped 2026-10-06: no stock anywhere, Farnell discontinued, 10 pcs on order at RFMW.) | Nearby RX antennas couple strongly to the TX antenna and need the same protection. Trade-offs of PE42540: +$7.5/board, 5–8 µs switching (still ≫ faster than 2–8 ms TX rise), max +20 dBm into a terminated port below 6 MHz (clippers limit to +12…15 dBm), internal charge-pump spurs to be checked on the panorama. |
| D8 | Power and data: **USB-C 5 V** (16-pin receptacle, D+/D− to the MCU through USBLC6 ESD) → 3.3 V LDO. Threshold fixed by resistors; hang time and RX-input select by two solder jumpers on MCU GPIOs. Pull-downs hold V1/V2 low while the MCU is in reset, in its USB bootloader or unprogrammed → isolate. Firmware update: hold BOOT (PC17 high) at power-up → WCH USB ISP; SWD header (WCH-LinkE) for recovery. Two LEDs: TX (hardware, on CMP_N) and power. | One cable; field firmware updates; no supervisor. |
| D9 | **Receiver (revised 2026-11-05; replaces the RTL-SDR plan).** The SDR SMA feeds any external SDR the user owns; RigPlane Core reads it through SoapySDR (measured with an SDRplay RSPdx). The product with a built-in receiver is **rig-iq Lite**: a Tayloe (QSD) receiver on the same PCB (MS5351M LO, analog switch, op-amps, 96–192 kHz audio ADC) streamed as USB audio, ≈±48…96 kHz around the operating frequency. **rig-iq Switch** is the same PCB without the receiver parts. No RTL-SDR module inside the enclosure and none bundled. | Target users have no SDR and no IQ-capable radio and want a panorama at a low price; users who want a full SDR pair the Switch with their own. The RTL-SDR Blog V4 is end-of-life (V4L is a limited run) and librtlsdr is GPL. A direct-sampling ADC3544 + STM32U5A5 receiver costs ≈$120 at 100 pcs, level with an RSPdx at retail: archived. The QSD parts are in production, cheap and machine-assembled. |
| D10 | **No DNP provisions.** v2 functions that need only firmware (status, configuration, forward power) are in v1 via the CH32X035; SWR needs extra RF hardware (see "Next revision"); the built-in receiver (D9, revised) is a separate assembly variant of the next board, not a v1 provision. | Avoid area and nets for unvalidated features. |
| D11 | **Tap mode A only** in v1: tandem-match REV port (N = 10, −20 dB). Mode B (4:1 transmission-line transformer tap + KT05-1A reed relay; SPICE: radio −1.0 dB, SDR −7.1…−7.6 dB) moved to "Next revision". | Mode B needs the reed relay, a driver and the PTT input to be safe with any keying ramp; first prove mode A on the air and measure whether the extra 13 dB is needed. |
| D12 | **Connectors**: prototype — SMA edge-launch everywhere (NanoVNA-friendly). All four SMA are BWSMA-KE-P001 (LCSC C496550), placed by JLC. Product — SO-239 on the through path, SMA for the SDR, BNC/SMA for RX ANT. Through-path board ends are laid out so a panel SO-239 centre pin lands directly on a PCB pad (no coax pigtails). | SMA is electrically fine at 200 W HF, but users have PL-259 on heavy coax; adapters lever and break SMA. |
| D13 | **No PTT/SEND input** (removed 2026-10-06). Switching is by RF sense only. | The concept is "insert into the coax, works with any radio, no wiring". RF-sense isolates in < 1 µs at 0.5 W, long before full power; a SEND line would add almost nothing. Bring back only together with mode B (slow reed relay). |

## Next revision (moved out of the minimal v1)

| Item | Why it was removed | Bring back when |
|---|---|---|
| Mode B reed tap (4:1 TLT + KT05-1A) | 3 parts + driver, needs a PTT/SEND input for safety | On-air tests show mode A (−20 dB) is too deaf on 15–6 m |
| LNA PHA-13LN+ (5 V, 139 mA) | $11.7, thin stock, noise only matters on quiet high bands | Same as above, or with mode B |
| BCB high-pass / 54 MHz low-pass | The external SDR has its own front-end filtering | Overload seen in practice; revisit for the QSD receiver (rig-iq Lite) |
| TX self-monitor path | Not needed for the panorama | TX self-monitor wanted (RF4 of the PE42540 is free for it) |
| Reflected-power detector (SWR meter) | The REV port is shared with the SDR feed and clipped at ≈ +5…+15 dBm, so it cannot measure reflected power above ≈ 0.3 W | Separate SWR bridge / third transformer (decision pending); ADC pin PA6 reserved |
| Built-in receiver: Tayloe (QSD) receiver + audio ADC, USB audio (rig-iq Lite, D9) | Not needed to prove the RF part; v1 works with any external SDR on the SDR SMA | After a QSD prototype confirms panorama quality, I/Q balance and TX behaviour (`TODO.md`) |
| Polyfuse, ferrites, supervisor, trimmer, logic gates | Replaced by LDO current limit, MCU reset + pull-downs, fixed divider, firmware | — |

### Safety invariant (all revisions)

**The MCU can only force isolation; it can never connect the SDR path
while the hardware detector reports TX.** Enforced by topology: the
comparator output pulls V1 and V2 to ≈ 0.15 V through the BAT54C
against the MCU's 100 kΩ series resistors (≤ 0.25 V worst case; PE42540 VIL max 0.4 V). During reset, brown-out or
an unprogrammed MCU the pins are high-Z and 100 kΩ pull-downs hold
V1 = V2 = 0 (RF1 50 Ω load = isolate). The watchdog resets a hung MCU into that
state. Firmware never drives V1 and V2 high together; if it did, RF4 is also
a 50 Ω load.

## Block diagram

```
ANT ═════╦════════ tandem-match coupler (N=10) ═════╦═════ RADIO
         ║   straight-through 50 Ω, never switched   ║
     REV port (RX wave)                         FWD port (TX wave)
         │                                          │
   100k bleed + 2× BAV99 clip                 4× 200 Ω 1 W (50 Ω, 4 W)
         │                                          │
         ▼                                     1N5711W → 1 nF → 100k/22k
RX ANT ─►2× BAV99 clip (also static drain) → 100 nF DC block          │
         │                                   MCP6561 (VTH ≈ 71 mV ≈ 0.5 W)
         ▼                                          │ CMP_N (low = TX)
   ┌───────────────────────┐   V1/V2          ┌─────┴──────────────┐
   │ PE42540 SP4T          │◄─────────────────│ BAT54C override    │
   │ RF3 = TAP, RF2 = RXANT│ 100k from MCU,   │ CH32X035: hang,    │◄── DET_DIV (power meter)
   │ 00 = RF1 50Ω = isolate│  100k pull-down  │ select, USB        │◄── jumpers, USB D+/D−
   └──────────┬────────────┘                  └────────────────────┘
              ▼
       BAT54S clamp → 100 nF DC block → SDR (SMA)

Power: USB-C 5 V (CC 5.1k, SMF5.0A) → TPS7A2033 → 3.3 V.
Note: SMF5.0A clamps at ≈ 9.2 V, above the TPS7A20 abs-max input
(6.5 V). It stops ESD and hot-plug spikes; a sustained over-voltage
source (wrong charger) can still kill the LDO. Acceptable for v1.
```

## Coupler stress (`sim/tandem_stress.py`, 100 W, 14 MHz)

The FWD port carries 1 % of the *forward* wave only; SWR does not change
it. With a 50 Ω-source radio it stays at ≈ 1 W for any load (open, short,
SWR 3, SWR 10). The TAP port carries 1 % of the reflected wave: up to
≈ 1 W with the antenna open or shorted, absorbed by the D1/D2 clippers
(≈ 0.12 W per BAV99, rated 0.25 W). The ideal-source model can show much
more (tens of W) for a PA with a very low or high source impedance and
no current/voltage limit; a real 100 W PA saturates and modern radios
fold back on high SWR, so those numbers are not reachable. The FWD
termination (4 × 1 W) keeps a 4× margin; the TAP clippers are the most
stressed parts on the board (≈ 2× margin).

There is nothing to switch off on the board itself: the through line is
never interrupted by design (a relay opening 100 W under load creates the
very fault it should prevent). A second protection stage belongs in the
radio: its own SWR fold-back, plus — once a reflected-power detector
exists (PA6 reserved) — an alarm over USB so RigStation unkeys the radio
over CAT (see TODO).

**DC on the coax.** T2's 10-turn winding is a DC short from the through
line to ground (it also drains static). rig-iq must not sit on a coax that
carries DC (coax-powered remote tuners, antenna switches, mast preamps):
put it on the radio side of the bias-T injector.

## Level budget (to be verified on the prototype)

Coupler coupling C = −20 dB (N = 10 turns) as baseline; N = 7 (≈ −17 dB)
to be evaluated for better RX sensitivity.

| Condition | Line power | REV port (SDR path) | FWD port (detector) |
|---|---|---|---|
| TX 100 W, SWR 1.5 | +50 dBm | ≈ +16 dBm | +30 dBm |
| TX 100 W, SWR 2 | +50 dBm | ≈ +20 dBm | +30 dBm |
| TX 100 W, SWR 3 | +50 dBm | ≈ +24 dBm | +30 dBm |
| TX 100 W, antenna open/short (worst case) | +50 dBm | +30 dBm (1 W) | +30 dBm |
| TX 1 W (threshold region) | +30 dBm | — | +10 dBm |
| Strong RX signal | ≈ −10 dBm | ≈ −30 dBm | ≈ −55 dBm (via directivity) |

Requirements derived from the budget:

- Limiter stage before the switch survives **+30 dBm CW indefinitely**
  (antenna disconnected at 100 W); flat leakage ≤ +10 dBm.
- The switch never sees more than ≈ +15 dBm; isolation ≥ 50 dB at 30 MHz.
- SDR connector level on TX ≤ −30 dBm (target), ≤ 0 dBm (absolute,
  switch failed, limiters only, with output pad).
- FWD termination: 1 W at 100 W into a matched load, up to ≈ 4 W with
  an open/shorted antenna → 4 × 200 Ω 1 W (2512) in parallel
  (0.25 W each when matched, rated 4 W total). Detector threshold fixed at ≈ 0.5 W.
- RX/TX discrimination at the detector > 60 dB → strong RX signals
  cannot trigger a false TX.

## Timing

- Detector + comparator + diode override + switch: **< 1 µs** to
  isolation (SPICE: detector t_on 0.18 µs; MCP6561 ≈ 50 ns; PE42540
  5 µs typ / 8 µs max). No firmware in this path.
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
   — removed from v1, add if overload is seen (and for the QSD receiver).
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
8. ~~F2912 stock~~ — replaced by PE42540 (D7). Verify the EasyEDA LGA-32
   footprint against the pSemi package drawing; check the internal
   negative-voltage-generator spurs on the panorama (if visible: feed
   VSS_EXT externally).
9. Exact threshold: VTH = 71 mV ≈ 0.5 W at the FWD port divider;
   adjust R25 after measuring on the prototype.
