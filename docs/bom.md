# BOM and cost estimate

Single-unit prototype pricing (retail, USD). Estimates, Oct 2026.

| Part | Example | ~Price |
|---|---|---|
| Directional coupler (toroid FT37-43 + wire) | Amidon FT37-43 | $3 |
| RF detector | SMS7630 Schottky (option: AD8318 log detector, ~$14) | $2 |
| RF switch | Peregrine PE4259 (DC–3 GHz) | $4 |
| PIN limiter | Skyworks SMP1331 | $2 |
| MCU | ATTiny202 / STM32G030 | $2 |
| LDO 3.3 V | e.g. AMS1117-3.3 / TLV1117 | $1 |
| Passives, 3× SMA edge connectors | — | $8 |
| PCB (JLCPCB, 1 of 5) | — | $2 |
| Enclosure (3D-printed) | — | $3 |

**Total: ~$25** (Schottky detector) / **~$37** (AD8318).

At 100+ units: ~$15–20 per board assembled.

Reference: MFJ-1708B-SDR listed at $139.95, out of stock everywhere
(MFJ ceased production May 2024).
