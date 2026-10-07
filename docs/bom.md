# Bill of materials — minimal v1 (schematic rev 0.2, 2026-10-06)

Matches `kicad/rig-iq/rig-iq.kicad_sch` (48 parts, 33 nets, ERC clean).
Prices: LCSC qty-1, checked 2026-10-05 unless noted; stock is volatile.
JLC class: B = basic, E = extended ($3.07 feeder fee per unique E part
on JLC Economic PCBA). "TBD" = LCSC number not yet looked up.

## Machine-assembled

| Ref | Qty | Part | Function | Pkg | LCSC / class | ~Price ea |
|---|---|---|---|---|---|---|
| U1 | 1 | F2912 (Axiro, ex-Renesas) SP2T absorptive | RF1 = tap, RF2 = RX ANT, both CTL low = isolate | QFN-20 4×4 | C1511998 / E — **out of stock** | $1.48 |
| U10 | 1 | MCP6561T-E/LT comparator, push-pull | TX detect, ≈ 50 ns | SC-70-5 | C144221 / E | $0.54 |
| U30 | 1 | ATtiny202-SSN | Hang timer, input select, watchdog | SOIC-8 | TBD / E | ~$0.6 |
| U20 | 1 | TPS7A2033PDBVR LDO (alt. XC6206P332MR, basic C5446) | 5 V → 3.3 V | SOT-23-5 | C2862740 / E | $0.22 |
| D1–D4 | 4 | BAV99 | Antiparallel Si clippers, 2 per switch input | SOT-23 | C2500 / **B** | $0.02 |
| D5 | 1 | BAT54S | SDR-side clamp | SOT-23 | C47546 / E | $0.03 |
| D10 | 1 | 1N5711W-7-F | TX detector (70 V) | SOD-123 | C154843 / E | $0.18 |
| D11 | 1 | BAT54C | Hardware override: CMP_N pulls CTL1/CTL2 low | SOT-23 | TBD | $0.03 |
| D20 | 1 | SMF5.0A | VBUS TVS | SOD-123FL | C193402 / E | $0.03 |
| LED1 | 1 | LED 0603 | TX indicator (on while CMP_N low) | 0603 | B | $0.01 |
| R1, R2 | 2 | 100 Ω 2 W | FWD port 50 Ω termination | 2512 | TBD | $0.20 |
| R, C | 26 | 0603 passives | Bleeds, divider, threshold, pull-downs, decoupling, DC block | 0603 | B | ~$0.3 total |
| J1–J4 | 4 | SMA edge-launch (Amphenol 132289 footprint) | ANT, RADIO, RX ANT, SDR | edge | TBD | ~$0.5 |
| J6 | 1 | HRO TYPE-C-31-M-12 | USB-C power only | SMD | C165948 / E | $0.19 |
| J7 | 1 | 2.54 mm header | UPDI (3-pin) | THT | B | — |
| JP1, JP2 | 2 | Solder jumpers (PCB only) | CW_HANG, RX_ANT | — | — | $0 |

Machine-assembled parts ≈ **$6–7 per board**. Expect ≈ 10 unique
extended parts → ≈ $30 feeder fees per order (one-off, not per board).

## Hand-assembled

| Ref | Part | Note | ~Price |
|---|---|---|---|
| M1 | Tandem-match coupler: 2× FT37-43 (or FT50-43) + RG-316, N = 10 | Through-hole sub-assembly; footprint still to be drawn | $3 |
| — | Enclosure | Prototype: FR4 panel box or 3D print + copper tape | $1–10 |

## Removed vs rev 0.1 (146 parts)

12 logic packages (74LVC1G14/02/04/17/332), TPS3839 supervisor, trimmer,
peak-hold hang RC, second F2912, PHA-13LN+ LNA and bias network, BCB
HPF / 54 MHz LPF, mode-B reed relay + 4:1 transformer, STM32C071 and
USB ESD footprints, polyfuse, ferrites, test points, PTT/SEND input. Rationale and
"bring back when" criteria: `architecture.md` → "Next revision".

## Sourcing risks

- **F2912**: 0 stock at LCSC and DigiKey on 2026-10-05 (product line
  moved Renesas → Axiro). PE42521 (C3304153, $6.77) is the fallback but
  has no all-off state — it would change the isolate logic. Resolve
  before layout.
- ATtiny202: widely stocked; ATtiny212/402 are pin- and code-compatible.
