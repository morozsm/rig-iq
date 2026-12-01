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
| P3 | VHF/UHF strip = coupled-microstrip coupler on the JLC 4-layer controlled-impedance stack; target coupling ≈ −30 dB at 144 MHz, ≤ −20 dB at 450 MHz, insertion loss < 0.2 dB | Ferrite tandem match does not work at 144/430 MHz; a short coupled line needs no parts. Coupling rising with frequency is acceptable for an RX tap (flat within each band) |
| P4 | Both taps go through an on-board diplexer into ONE PE42540 input (RF3), so one external SDR sees both bands at once | Removes "one SDR, two boards"; keeps RF2 for RX ANT and RF4 free |
| P5 | Separate FWD detector per strip, diode-OR into the existing comparator; both FWD levels to MCU ADC pins | Keeps the hardware safety invariant; firmware knows which band is transmitting |
| P6 | Assembly variants: HF only; VU only; Dual (four connectors, for radios with separate HF and VHF/UHF jacks, e.g. FTX-1, FT-991); Dual-1-jack (internal link RADIO→HF strip→link→VU strip→ANT, middle connectors not fitted, e.g. IC-705) | One PCB, product chosen by what is fitted |
| P7 | MCU moves to WCH CH32V305/307 now (USB HS with PHY, I2S, internal flash, ≈$1.5–2) | Needed for Lite anyway; one firmware for every variant; same toolchain and wchisp |
| P8 | Fail-safe SDR port in all variants: NC signal relay with a ≤5 nH path to ground + BAT85-class Schottky pair at the SMA (sim/failsafe) | Unpowered PE42540 leaks (bring-up 2026-11-05) |
| P9 | Lite receiver NOT on rev 0.7. Reserve RF4 → internal U.FL/pad plus an I2S/I2C/3.3 V analog header for a Lite daughterboard | The QSD breadboard is not validated yet; a plug-in lets 0.7 test Lite without another main-board spin |
| P10 | Power class: ≤100 W on HF/6 m and 2 m, ≤75 W on 70 cm; prototype connectors SMA everywhere; product connectors decided later (SO-239 HF; SO-239 or N for VHF/UHF) | Target radios; SMA is NanoVNA-friendly |

## Phases

1. **Design studies (cloud, simulation)** — running from 2026-11-30.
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
- Product connectors and whether 70 cm needs N-type.
