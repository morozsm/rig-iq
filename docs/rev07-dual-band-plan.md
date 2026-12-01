# rig-iq rev 0.7: one PCB for HF and VHF/UHF (plan)

Status: planning started 2026-11-30 (Sergey: "plan and develop"). Owner of
decisions below: coordinator agent; Sergey reviews. Replaces D1 of
`docs/architecture.md` ("VHF/UHF is a separate board later").

## Goal

One board design that covers HF + 6 m and 2 m + 70 cm through assembly
variants, so there is one schematic, one layout, one firmware and one
stencil. Rev 0.7 is a real step (dual band, new MCU, fail-safe), not a
fix-only respin of 0.6.

## Board concept

```
 HF strip (edge A)          common core (middle)                VHF/UHF strip (edge B)
 ANT_HF ─T1/T2─ RADIO_HF    MCU CH32V305, USB-C, LDO, LEDs      ANT_VU ─microstrip coupler─ RADIO_VU
   │ TAP_HF   │ FWD_HF      PE42540 SP4T ── fail-safe ── SDR SMA        │ TAP_VU   │ FWD_VU
   └───────┐  └──────┐      (NC relay + BAT85 pair)                     │          │
           └─ diplexer ─────► RF3 (combined tap)  ◄─────────────────────┘          │
              LPF ~60 MHz / HPF ~120 MHz                                           │
           FWD_HF ── detector ─┐                                                   │
           FWD_VU ── detector ─┴─ diode-OR ─ comparator ─ override (BAT54C) ◄──────┘
                                   └─ MCU ADC: FWD_HF, FWD_VU (power, band)
 RF2 = RX ANT (unchanged), RF1 = 50 Ω isolate, RF4 = internal Lite feed (U.FL / pad)
```

## Decisions (proposed 2026-11-30)

| # | Decision | Why |
|---|---|---|
| P1 | Two through-line strips on opposite board edges, common core in the middle, ground fence between the strips | Shared core is most of the design effort; edge separation limits coupling from the standing HF toroids into the VHF/UHF coupler |
| P2 | HF strip = rev 0.6 tandem match (FT50-43, N = 10), both cores stacked per the T2 thermal finding | Measured and working on 0.6 |
| P3 | VHF/UHF strip = coupled microstrip on L1 over L2 (JLC 4-layer stack), w 0.337 mm, gap 0.40 mm, ≈50 mm long, with bridge caps 0.1/0.2/0.3 pF (pick on the NanoVNA) at both ends for directivity. Sim (`sim/vu`): −30 dB at 144 MHz, ≈−21.5 dB at 420–450 MHz, loss 0.05–0.15 dB, directivity ≈30 dB for an ideal 50 Ω line (8–11 dB without the caps). 3-D openEMS check + independent review 2026-12-01 (`sim/vu/em3d`, `sim/vu/REVIEW-em3d-vs-qs.md`): coupling confirmed within 0.2 dB; design for D ≈25 dB typical / ≈20 dB worst case (null is very sensitive to line Z and prepreg h); keep 0.2 pF nominal, pads to trim 0.1–0.25 pF per board; caps at the physical end of the parallel run; add a 50 Ω test coupon | Ferrite tandem match does not work at 144/430 MHz; a short coupled line needs no parts. Coupling rising with frequency is acceptable for an RX tap (flat within each band) |
| P4 | Both taps go through an on-board diplexer into ONE PE42540 input (RF3), so one external SDR sees both bands at once | Removes "one SDR, two boards"; keeps RF2 for RX ANT and RF4 free |
| P5 | Separate FWD detector per strip, OR-ed at one hold node into the existing comparator; both FWD levels to MCU ADC pins. VU detector: HSMS-2850 behind 2.2 kΩ with an HSMS-2860 clamp pair, 49.9 Ω 2512 termination; trips at ≈0.5 W on 2 m and 70 cm | Keeps the hardware safety invariant; firmware knows which band is transmitting |
| P6 | Assembly variants: HF only; VU only; Dual (four connectors, for radios with separate HF and VHF/UHF jacks, e.g. FTX-1, FT-991); Dual-1-jack (internal link RADIO→HF strip→link→VU strip→ANT, middle connectors not fitted, e.g. IC-705) | One PCB, product chosen by what is fitted |
| P7 | MCU moves to WCH CH32V305/307 now (USB HS with PHY, I2S, internal flash, ≈$1.5–2) | Needed for Lite anyway; one firmware for every variant; same toolchain and wchisp |
| P8 | Fail-safe SDR port in all variants: NC signal relay with a ≤5 nH path to ground (−23 dB at 54 MHz, only −6 dB at 450 MHz) + an antiparallel **HSMS-286x** pair at the SMA (BAT85 is unusable above ≈100 MHz: 1.3 dB loss at 144, ≈7 dB at 450) | Unpowered PE42540 leaks (bring-up 2026-11-05) |
| P9 | Lite receiver NOT on rev 0.7. Reserve RF4 → internal U.FL/pad plus an I2S/I2C/3.3 V analog header for a Lite daughterboard | The QSD breadboard is not validated yet; a plug-in lets 0.7 test Lite without another main-board spin |
| P10 | Power class: ≤100 W on HF/6 m and 2 m, ≤75 W on 70 cm | Target radios |
| P12 | Switch-input clamp at RF3 (after the diplexer) with the same low-capacitance HSMS-286x pair instead of BAV99; must hold ≤ +20 dBm (PE42540 abs-max) at +29 dBm reflected tap | 0.6's BAV99 clippers are too capacitive at 450 MHz |
| P13 | Diplexer: LPF 150/220/150 nH with 68/68 pF; HPF 24/15/24 pF with 47/47 nH (0603). Sim: ≤0.45 dB HF, ≤0.39 dB VU, ≥43 dB between branches | One SDR sees both bands |
| P11 | **SMA on every port, prototype and product** (Sergey, 2026-11-30); replaces D12's SO-239 plan. Product: SMA anchored to the enclosure wall (bulkhead nut or a board-edge launch clamped by the case) so a heavy PL-259 adapter cannot lever the PCB joint | Rated for 100 W on HF and 75 W at 450 MHz; NanoVNA-friendly; one connector type |

## Phases

1. **Design studies (cloud, simulation)** — done 2026-11-30, `sim/vu/RESULTS.md`. Open: clamp level of the HSMS-286x pair at +29 dBm.
   VHF/UHF coupler geometry and performance on the JLC stack, diplexer,
   VHF/UHF detector, how the HF strip behaves up to 450 MHz (needed for
   Dual-1-jack), PE42540 and fail-safe parts at 450 MHz. Output: `sim/vu/`.
2. **Bench checks on rev 0.6 (Sergey, NanoVNA-H to 900 MHz)**: HF through
   line ANT→RADIO S21/S11 from 1.8 to 450 MHz; SDR path at 144/430 MHz.
3. **Schematic rev 0.7** in KiCad through the repo generators: core on
   CH32V305, VU strip, diplexer, dual detector, fail-safe, Lite header.
   ERC clean; review by a separate agent.
4. **Layout, DRC, fab outputs** (kicad-jlcpcb-production skill), ENIG or
   leaded HASL, BOM with package-width/lifecycle/stock checks
   (rf-electronics-dev skill). Sergey places the order.
5. **Firmware port** to CH32V305 (USB CDC protocol unchanged, dual FWD
   ADC), then bring-up of 0.7 with the same measurement set as 0.6 plus
   144/430 MHz.

## Open questions

- 220 MHz (1.25 m) and 6 m on the VU strip instead of the HF strip?
- Enclosure: the mechanical work in `mechanical/enclosure/` must grow to
  four connectors for the Dual variant (coordinate with that session).
