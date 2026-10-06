# Bill of materials — v1 (parts selected 2026-10-05)

Datasheet-driven selection for Architecture v1 (`architecture.md`).
Prices: LCSC qty-1 unless noted, checked 2026-10-05; stock is volatile.
JLC class: B = basic, E = extended (feeder fee $3.07 per unique part on
JLC Economic PCBA).

## On-board parts (machine-assembled)

| Block | Part | Why | Pkg | LCSC / JLC | ~Price |
|---|---|---|---|---|---|
| RF switch ×2 | **Axiro (ex-IDT) F2912** SP2T, cascade A→B | Specified 9 kHz–9 GHz; single 3.3 V, 3.3 V logic; absorptive; **CTL1=CTL2=L terminates all ports (isolate)**; ~84–90 dB isolation and ~0.3 dB IL at 30–54 MHz (plots); toff 0.5 µs typ | VFQFPN-20 4×4 | C1511998 / E — **out of stock** | $1.48 (LCSC), $4.48 (DigiKey) |
| RF switch fallback ×2 | pSemi PE42521 SPDT; B throw 2 → external 50 Ω = isolate | 9 kHz–13 GHz, 3.3 V, absorptive, 500/700 ns; **no all-off**; isolation 42 dB min (10 MHz–3 GHz); max operating input ≈ +15 dBm at 1.8 MHz | QFN-16 3×3 | C3304153 / E | $6.77 |
| Mode-B tap relay (line side) | Standex-Meder KT05-1A-40L-SMD (NO reed, 5 V) | 1 kV switching across contacts, 0.5 pF (≈ −40 dB @30 MHz, calc.), release 0.1 ms; energized on RX; unpowered = open | SMD | not at LCSC (Mouser) | $7.39 |
| Mode-B 2nd stage (optional) | Standex-Meder CRF05-1A or Coto 9814-05-20 (RF reed, 50 Ω coax-shielded) | 0.1–0.2 pF, release 20–50 µs; adds ~45–50 dB (calc.) behind the series resistor | SMD | CRF05: LCSC C575271 (out of stock) / Mouser | $9.7–11.6 |
| Mode-B tap transformer | 4:1 transmission-line (200:50 Ω), bifilar on a small 43/61 binocular or toroid, k ≥ 0.997 | SPICE: radio −1.0 dB, SDR −7.1…−7.6 dB, 1.8–54 MHz; hand-wound | THT | — | $1 |
| Tap-mode jumper | Mode A (coupler REV) / Mode B (reed tap) select | 0 Ω links or RF jumper | — | B | — |
| Detector diode | 1N5711W-7-F | 70 V reverse (sees ~28 V reverse at 200 W), 2 pF; divide DC **after** the diode | SOD-123 | C154843 / E | $0.18 |
| Comparator | TLV3201AIDBVR (alt. MCP6561T-E/LT) | 43–50 ns delay, RRI, push-pull, 2.7–5.5 V; add external hysteresis | SOT-23-5 | C105188 / E (alt. C144221) | $0.98 (alt. $0.54) |
| Hang timer | SN74LVC1G123DCTR | Retriggerable monostable, t ≈ R·C (K≈1 at 3.3 V); falling-edge trigger on A; Cext 1 µF, Rext ≈30 kΩ / ≈200 kΩ via jumper | SSOP-8 | C123302 / E | $0.76 |
| ISO OR | 2× SN74LVC1G332 / 74LVC1G32 tree | ISO = comparator OR Q OR PTT/SEND OR MCU(reserved) | SOT-23-6 | TBD / E | ~$0.15 |
| Switch control logic | 74LVC1G97/1G08 (CTL = SEL AND NOT ISO) | Forces F2912 B into all-off on ISO; pull-downs hold CTL low at power-up | SOT-23-6 | C128411 / E | $0.13 |
| Limiter stage 1 (×2 paths) | 4× BAS16J (two antiparallel pairs) per path — or 3× BAV99 (Basic) | Worst case +33 dBm CW: ~0.27 A pk, ~0.1 W per diode; clamps ≈ +12…+15 dBm | SOD-323F | C282360 / E (BAV99 C2500 / **B**) | $0.07 |
| Series element | 10 Ω or filter series L between stages | Current sharing / stage isolation | 0805 | B | — |
| Limiter stage 2 (×1) | BAT54S — on the SDR/LNA side after the BCB HPF only | SPICE: +33 dBm in → +4.5…+5.6 dBm out; IM3 −48 dBc at −10 dBm tones, so not in the RX path ahead of the switch | SOT-23 | C47546 / E | $0.03 |
| LNA (optional, DNP on Lite) | Mini-Circuits PHA-13LN+ | Specified from 1 MHz: 24 dB gain, NF 1.2 dB @20 MHz, OIP3 +37…+40 dBm; 5 V/139 mA from VBUS; max continuous input +6 dBm (1–10 MHz); bias choke 33–47 µH; 3–6 dB pad after | SOT-89 | C3008204 / E (303 pcs) | $11.71 |
| PTT/SEND input | RCA or 3.5 mm jack + PC817-class opto (or NPN + pull-up), ESD | Optional isolation before RF (D13) | THT | B | ~$0.50 |
| USB-C | HRO TYPE-C-31-M-12 (16-pin, USB 2.0), 2× 5.1 kΩ CC | Data routed to DNP MCU | SMD | C165948 / E | $0.19 |
| LDO 3.3 V | TPS7A2033PDBVR (7 µVrms) — or XC6206P332MR (Basic) | Low noise near the RF path | SOT-23-5 | C2862740 / E (C5446 / **B**) | $0.22 |
| Polyfuse | Littelfuse 1206L050YR | 0.5 A hold | 1206 | C163512 / E | $0.07 |
| VBUS TVS | SMF5.0A | 5 V standoff | SOD-123FL | C193402 / E | $0.03 |
| USB data ESD | USBLC6-2SC6 | **DNP in v1** | SOT-23-6 | C7519 / E | $0.18 |
| MCU (v2) | STM32C071KBU6(N) — crystal-less USB FS | **DNP in v1** (footprint + SWD pads) | UFQFPN-32 | C42116634 / E | $2.28 |
| FWD termination | 2× 100 Ω 2 W thick film/MELF in parallel | ≥ 3 W at 200 W TX | 2512 | TBD | $0.40 |
| Filters | BCB HPF (~1.6 MHz) + 7th-order LPF (~60 MHz), lumped LC | Values from SPICE (ngspice / kicad-happy) | 0805/1206 | B/E | ~$1.00 |
| Misc | Passives (~50), trimmer, jumper headers, SMA edge | — | — | mostly B | ~$1.50 |
| RF connectors (prototype) | 4× SMA edge-launch (ANT, RADIO, RX ANT, SDR) | Machine-assembled; product uses panel SO-239 landing directly on the same pads | THT/edge | B/E | ~$2 |

## Hand-assembled parts (not done by the fab)

| Part | Note | ~Price |
|---|---|---|
| Tandem-match coupler: 2× FT37-43 (or FT50-43) + RG-316 | Hand-wound, N = 7–10 turns | $3 |
| Product only: 2× SO-239 panel (centre pin soldered to PCB pad), 1× BNC panel (RX ANT) | Chassis-mounted; not needed on SMA prototypes | $5–8 |
| Enclosure | Prototype: FR4 panel box (ordered with the PCB) or 3D print + copper tape. Product: extruded aluminium | $1–10 |

## Board-level parts cost (machine-assembled part only)

| Variant | Switch | LNA | ~Parts / board |
|---|---|---|---|
| Lite | 2× F2912 | DNP | **≈ $9–10** |
| Full | 2× F2912 | PHA-13LN+ | **≈ $21–22** |
| Full, fallback switch | 2× PE42521 | PHA-13LN+ | ≈ $32–33 |

## Sourcing risks

- **F2912**: product line moved Renesas → Axiro (2026); 0 stock at LCSC
  and DigiKey on 2026-10-05. Confirm availability before layout freeze;
  PE42521 is the drop-in-topology fallback (needs external 50 Ω isolate throw).
- PHA-13LN+: thin stock (303 at LCSC). STM32C071 (DNP) low stock — irrelevant for v1.
- Unpowered isolation of the switch is not specified — the clippers are
  the guaranteed protection.

## Reducing JLC fees

Every unique Extended part costs $3.07 per order. Prefer Basic where it
is technically equal: BAV99 for stage 1, XC6206 LDO, 1N4148W-class where
possible. Hand-solder the LNA (SOT-89) on selected prototypes instead of
paying a feeder fee for it.

Reference: MFJ-1708B-SDR listed at $139.95 (MFJ ceased production in
May 2024).
