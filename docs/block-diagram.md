# Block diagram

```
ANT ─────┬── directional coupler ──┬──────► RADIO
          │   (straight through,    │
          │    100 W never switched)│
          │                         │ fwd sample (~−25 dB)
          │                         ▼
          │              ┌───────────────────────┐
          │              │ RF detector           │
          │              │ (Schottky / AD8318)   │
          │              └───────────┬───────────┘
          │                          ▼
          │              ┌───────────────────────┐
          │              │ MCU: threshold +      │
          │              │ hysteresis + hang     │
          │              └───────────┬───────────┘
          │                          │ control
          │                          ▼
          └── tap ──► ┌───────────────────────┐ ┌───────────┐
          (high-Z,    │ RF switch (PIN/SOI),  │ │ PIN       │    ┌─────┐
           mW level)  │ default: OPEN         ├─► limiter  ├────► SDR  │
                      └───────────────────────┘ └───────────┘    └─────┘
```

Logic: detector quiet for N ms → MCU closes the tap → SDR sees the
antenna. Forward power appears → tap opens in nanoseconds; the limiter
absorbs the first microseconds.

Frequency coverage: one board, 1.8 MHz – 500 MHz (full FTX-1 range:
HF / 50 / 144 / 430 MHz). The coupler is a toroid on 43 material;
at VHF/UHF its directivity degrades but the RX/TX power gap (47+ dB)
leaves huge threshold margin, so protection still works.

Board size estimate: 50–60 × 35–45 mm (connectors dominate; electronics
fits ~30 × 30 mm). Pi-HAT-compatible form factor possible later.
