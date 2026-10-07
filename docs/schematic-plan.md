# Schematic — v1 (rev 0.6)

Single flat A3 sheet: `kicad/rig-iq/rig-iq.kicad_sch`. 54 parts,
42 nets, ERC 0 errors / 0 warnings (kicad-cli, 2026-10-06). Nets are
connected by name (local labels); see `architecture.md` for rationale.

## Nets

| Net | Pins | Note |
|---|---|---|
| ANT | J1, T1 pad 2 | Through line, never switched |
| RADIO | J2, T1 pad 1, T2 pad 3 (voltage winding) | |
| FWD_PORT | T2 pad 2, R1–R4 (4× 200 Ω 1 W → 50 Ω, 4 W), D10 anode | TX wave only |
| TAP | T1 pad 4 (current winding), T2 pad 1, R7 100k bleed, D1/D2 BAV99 (pin 3), U1.RF3 | RX wave, −20 dB |
| RXANT_IN | J3, D3/D4 BAV99 (pin 3), C6 | RX antenna input; the clippers also drain static, since C6 blocks DC |
| RXANT | C6 100 nF DC block, R8 100k bleed, U1.RF2 | Keeps RF2 at 0 V DC (PE42540 requirement) |
| SW_OUT | U1.RFC, R9 100k to GND, D5 BAT54S (pin 3), C5 | R9 holds RFC at 0 V DC |
| ISO_TERM1 / ISO_TERM4 | U1.RF1 / U1.RF4, R10 / R11 49.9 Ω to GND | Isolate loads |
| SDR_OUT | C5 100 nF, J4 | DC block (SDR bias-T safe) |
| DET | D10 cathode, C10 1 nF, R20 | Peak detector |
| DET_DIV | R20 100k / R21 22k, U10 IN−, U30.PA4 (ADC ch4) | 100 W ≈ 1.7 V, 0.5 W ≈ 70 mV; power meter |
| VTH | R24 150k from 3V3 / R25 3.3k, U10 IN+ | 71 mV ≈ 0.5 W |
| CMP_N | U10 OUT, LED1 cathode, D11 common cathode, U30.PA0 | Low = TX |
| LED_A | R40 2.2k, LED1 anode | ≈ 0.6 mA into CMP_N, keeps the comparator VOL low |
| MCU_CTL1/2 | U30.PA1 / PA2 → R41 / R42 100k | |
| CTL1 / CTL2 | R41 / R42, R43 / R44 100k pull-down, D11 anodes, U1.V2 / U1.V1 | Override node; CTL1 → V2 → RF3 (tap), CTL2 → V1 → RF2 (RX ANT) |
| CFG_CW / CFG_RX | U30.PA5 / U30.PC1 (internal pull-ups), JP1 / JP2 to GND | Jumpers |
| USB_DP / USB_DM | J6 A6+B6 / A7+B7, U31 USBLC6, U30.PC17 / PC16 | USB FS |
| BOOT | R48 1k from 3V3 → SW1 → USB_DP | Hold at power-up = USB ISP |
| SWDIO / SWCLK | U30.PC18 / PC19, J7.2 / J7.3 | WCH-LinkE |
| PWR_LED_A | R49 2.2k, LED2 anode | Power LED |
| CC1 / CC2 | J6, R30 / R31 5.1k to GND | 5 V sink |
| +5V | J6 VBUS, D20, U20 IN + EN, C33, U31 VBUS | |
| +3V3 | U20 OUT, C34, U1, U10, U30, R24, R40, R48, R49, J7.1, decoupling | |

PE42540: VSS_EXT (31) = GND (internal negative-voltage generator), all
GND pins and the exposed pad to GND. Decode V1V2: 00 RF1, 10 RF2, 01 RF3,
11 RF4. Not connected: USB SBU, LDO NC, U30 PA3 (ADC ch3 errata),
PA6 (spare ADC for SWR), PA7, PB1, PB12, PC3, PC14, PC15.

## Jumpers

| JP1 CW_HANG | JP2 RX_ANT | Meaning |
|---|---|---|
| open | open | Tap input, hang 200 ms |
| closed | open | Tap input, hang 30 ms |
| open | closed | RX ANT input, hang 200 ms |
| closed | closed | RX ANT input, hang 30 ms |

## Override check (worst case)

PE42540 control levels: VIH 1.2 V…VDD, VIL 0…0.4 V.
MCU drives high (3.3 V) through 100 kΩ, comparator output low:
I ≈ 0.033 mA per line, BAT54 Vf ≈ 0.10–0.15 V (≈ +0.1 V at −20 °C), plus
the MCP6561 VOL with ≈ 0.6 mA LED current (R40 2.2k) → V ≤ 0.25 V, inside
VIL (0.4 V) with margin. MCU high, comparator high: V = 3.3 V × 100k /
200k = 1.65 V (VIH 1.2 V). Pull-downs stay 100k: the CH32X035 pin
leakage (≤ 1 µA) must not lift a released line above VIL.

## Open items before layout

- ~~Verify the LGA-32 footprint~~ — done, see `pcb.md`.
- Schematic readability: blocks are grouped, nets connect by label;
  final cosmetic pass by hand in KiCad if needed.
