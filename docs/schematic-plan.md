# Schematic — minimal v1 (rev 0.2)

Single flat A3 sheet: `kicad/rig-iq/rig-iq.kicad_sch`. 48 parts,
33 nets, ERC 0 errors / 0 warnings (kicad-cli, 2026-10-06). Nets are
connected by name (local labels); see `architecture.md` for rationale.

## Nets

| Net | Pins | Note |
|---|---|---|
| ANT | J1, M1.ANT | Through line, never switched |
| RADIO | M1.LINE, J2 | |
| FWD_PORT | M1.FWD, R1, R2 (2× 100 Ω 2 W → 50 Ω), D10 anode | TX wave only |
| TAP | M1.REF, R7 100k bleed, D1/D2 BAV99 (pin 3), U1.RF1 | RX wave, −20 dB |
| RXANT | J3, R8 100k bleed, D3/D4 BAV99 (pin 3), U1.RF2 | Separate RX antenna |
| SW_OUT | U1.RF_COM, D5 BAT54S (pin 3), C5 | |
| SDR_OUT | C5 100 nF, J4 | DC block (SDR bias-T safe) |
| DET | D10 cathode, C10 1 nF, R20 | Peak detector |
| DET_DIV | R20 100k / R21 22k, U10 IN− | 100 W ≈ 1.7 V, 0.5 W ≈ 70 mV |
| VTH | R24 150k from 3V3 / R25 3.3k, U10 IN+ | 71 mV ≈ 0.5 W |
| CMP_N | U10 OUT, LED1 cathode, D11 common cathode, U30.PA6 | Low = TX |
| LED_A | R40 1k, LED1 anode | |
| MCU_CTL1/2 | U30.PA7 / PA1 → R41 / R42 22k | |
| CTL1 / CTL2 | R41 / R42, R43 / R44 100k pull-down, D11 anodes, U1.CTL1 / CTL2 | Override node |
| UPDI | U30.PA0, J7.2 | Programming |
| CFG | U30.PA3 (ADC), R45 10k from 3V3, JP1, JP2 | Jumper ladder |
| CFG_A / CFG_B | JP1 → R46 10k / JP2 → R47 20k to GND | |
| CC1 / CC2 | J6, R30 / R31 5.1k to GND | 5 V sink |
| +5V | J6 VBUS, D20, U20 IN + EN, C33 | |
| +3V3 | U20 OUT, C34, U1, U10, U30, R24, R40, R45, J7.1, decoupling | |

F2912 straps: LogicCTL (18) = GND (3.3 V logic), ModeCTL (19) = GND
(2-pin mode). Not connected: USB D+/D−/SBU, LDO NC, U30.PA2 (pull-up in firmware).

## CFG jumper decoding (ADC, VDD reference, 10-bit)

| JP1 CW_HANG | JP2 RX_ANT | V(CFG) | ADC | Meaning |
|---|---|---|---|---|
| open | open | 3.30 V | 1023 | Tap input, hang 200 ms |
| closed | open | 1.65 V | 512 | Tap input, hang 30 ms |
| open | closed | 2.20 V | 682 | RX ANT input, hang 200 ms |
| closed | closed | 1.32 V | 409 | RX ANT input, hang 30 ms |

## Override check (worst case)

MCU drives CTL high (3.3 V) through 22 kΩ, comparator output low:
I ≈ 0.14 mA, BAT54 Vf ≈ 0.15–0.2 V → CTL ≈ 0.2 V (F2912 logic low).
MCU high, comparator high: CTL = 3.3 V × 100k / 122k ≈ 2.7 V (logic high).

## Open items before layout

- Footprint for M1 (tandem-match sub-assembly, THT).
- Verify F2912 exposed-pad size against the Axiro package drawing
  (provisional QFN-20 4×4 EP 2.7 mm with thermal vias).
- Confirm F2912 VIL/VIH against the override levels above.
- Schematic readability: blocks are grouped, nets connect by label;
  final cosmetic pass by hand in KiCad if needed.
