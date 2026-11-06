# Firmware releases

Pre-built images for rig-iq rev 0.6 (CH32X035F7P6). Flash with
`wchisp flash <file>` (BOOT held at power-up), then unplug and replug USB
without BOOT to start the application.

| File | Source commit | Notes |
|---|---|---|
| rigiq-fw-0.2.0.bin | afa2f38 | USB CDC (VER/GET/TX/HANG, status lines), forward-power ADC; verified on hardware 2026-11-05 |
