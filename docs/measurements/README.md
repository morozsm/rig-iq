# Measurements

Raw data behind `docs/bringup-rev06.md`.

- `2026-11-05-nanovna-bringup.xlsx`: NanoVNA results (coupling,
  directivity, insertion loss), with formulas.
- `2026-11-05-usb-status-log-1.txt`, `2026-11-05-usb-status-log-2-5-25-50W.txt`:
  USB CDC status lines during TX into the dummy load. Log 2 holds the
  5/25/50 W steps used for the first forward-power detector points.
- `photos/`: screen and setup photos, named
  `date_instrument_what.jpg`.
  - "A" = signal from the antenna side (P1 on ANT, 50 Ω on RADIO).
  - "B" = from the radio side.
  - "tx-antenna" / "tx-dummy" = IC-7300 transmitting into the antenna or
    the dummy load, with the RSPdx on the SDR port behind 20 dB unless
    noted.
  - RF POWER was 50 W in the RSPdx TX photos unless the name says 5W.
