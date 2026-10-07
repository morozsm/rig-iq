# Bill of materials — minimal v1 (schematic rev 0.6, 2026-10-07)

Matches `kicad/rig-iq/rig-iq.kicad_sch` (57 parts, 43 nets, ERC clean; schematic rev 0.6).
Prices: LCSC qty-1, checked 2026-10-05 unless noted; stock is volatile.
JLC class: B = basic, E = extended ($3.07 feeder fee per unique E part
on JLC Economic PCBA). LCSC numbers verified 2026-10-07 for every machine-assembled part (`kicad/tools/set_lcsc.py`).

## Machine-assembled

| Ref | Qty | Part | Function | Pkg | LCSC / class | ~Price ea |
|---|---|---|---|---|---|---|
| U1 | 1 | pSemi PE42540G-Z SP4T absorptive, 10 Hz–8 GHz | RF1 = 50 Ω (isolate), RF3 = tap, RF2 = RX ANT, RF4 = 50 Ω | LGA-32 5×5 | C17553633 / E (83 pcs on 2026-10-06) | $8.93 |
| R10, R11 | 2 | 49.9 Ω 1 % | RF1 / RF4 loads (isolate state) | 0603 | B | — |
| R9 | 1 | 100 kΩ | Holds RFC at 0 V DC (PE42540 requirement; C5 blocks the SDR side) | 0603 | B | — |
| U10 | 1 | MCP6561T-E/LT comparator, push-pull | TX detect, ≈ 50 ns | SC-70-5 | C144221 / E | $0.54 |
| U30 | 1 | WCH CH32X035F7P6 | Hang timer, input select, USB, power meter ADC | TSSOP-20 | C56121189 / E | $0.51 |
| U31 | 1 | USBLC6-2SC6 | USB D+/D− ESD | SOT-23-6 | C7519 / E | $0.18 |
| SW1, R48 | 1+1 | Tactile switch + 1 kΩ | BOOT (USB ISP entry) | SMD | C221895 / C22548 | $0.05 |
| LED2, R49 | 1+1 | LED 0603 + 2.2 kΩ | Power indicator | 0603 | B | $0.01 |
| U20 | 1 | TPS7A2033PDBVR LDO (alt. XC6206P332MR, basic C5446) | 5 V → 3.3 V | SOT-23-5 | C2862740 / E | $0.22 |
| D1–D4 | 4 | BAV99 | Antiparallel Si clippers, 2 per switch input | SOT-23 | C2500 / **B** | $0.02 |
| D5 | 1 | BAT54S | SDR-side clamp | SOT-23 | C47546 / E | $0.03 |
| D10 | 1 | 1N5711W-7-F | TX detector (70 V) | SOD-123 | C154843 / E | $0.18 |
| D11 | 1 | BAT54C | Hardware override: CMP_N pulls CTL1/CTL2 low | SOT-23 | C2135 | $0.03 |
| D20 | 1 | SMF5.0A | VBUS TVS | SOD-123FL | C193402 / E | $0.03 |
| LED1 | 1 | LED 0603 | TX indicator (on while CMP_N low) | 0603 | B | $0.01 |
| R1–R4 | 4 | 200 Ω 1 W | FWD port 50 Ω termination (1 W matched, ≤ 4 W open/short antenna) | 2512 | C25474 (5 %) | $0.04 |
| R, C | 27 | 0603 passives | Bleeds, divider, threshold, pull-downs, decoupling, DC blocks (C5, C6) | 0603 | B | ~$0.3 total |
| J1–J4 | 4 | SMA edge-launch (Amphenol 132289 footprint) — **hand-soldered** | ANT, RADIO, RX ANT, SDR | edge | — | ~$0.5 |
| J6 | 1 | HRO TYPE-C-31-M-12 | USB-C power + data | SMD | C165948 / E | $0.19 |
| J7 | 1 | 2.54 mm header | SWD (4-pin, WCH-LinkE) | THT | B | — |
| JP1, JP2 | 2 | Solder jumpers (PCB only) | CW_HANG, RX_ANT | — | — | $0 |

Machine-assembled parts ≈ **$14–15 per board** (PE42540 is the most expensive part). Expect ≈ 10 unique
extended parts → ≈ $30 feeder fees per order (one-off, not per board).

## Hand-assembled

| Ref | Part | Note | ~Price |
|---|---|---|---|
| T1, T2 | Tandem-match toroids: FT50-43 (or FT37-43), 10 turns 26 AWG, coax piece through each core | Stand on edge on the board; see `pcb.md` for wiring | $3 |
| J1–J4 | Edge-launch SMA | Soldered by hand (not placed by JLC) | ~$2 |
| — | Enclosure | Prototype: FR4 panel box or 3D print + copper tape | $1–10 |

## Removed vs rev 0.1 (146 parts)

12 logic packages (74LVC1G14/02/04/17/332), TPS3839 supervisor, trimmer,
peak-hold hang RC, second F2912, PHA-13LN+ LNA and bias network, BCB
HPF / 54 MHz LPF, mode-B reed relay + 4:1 transformer, STM32C071 footprint, polyfuse, ferrites, test points, PTT/SEND input. Rationale and
"bring back when" criteria: `architecture.md` → "Next revision".

## Sourcing risks

- **F2912 dropped** (rev 0.2 → 0.3): 0 at LCSC/DigiKey, RFMW 0 with 10
  pcs on order for 2026-12-04, Farnell discontinued.
- **PE42540**: in production; LCSC stock is small (83 pcs) — buy the
  prototype quantity early. DigiKey also stocks it.
- CH32X035F7P6: 327 pcs at LCSC (flux.ai listing, 2026-10-06), $0.51; WCH is single-source.
