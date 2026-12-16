# rig-iq enclosure (3D-printed, concept v1)

Two-part printed case for the rig-iq v1 PCB (80 x 56 mm), plus a printable
PCB mock for a fit check before the real boards arrive.

All geometry is driven from `kicad/rig-iq/rig-iq.kicad_pcb`: board outline,
mounting holes, SMA/USB/LED/BOOT positions and component courtyards are read
from the board file, so re-running the script after a layout change moves the
cut-outs with the parts.

```
python3 enclosure.py ../../kicad/rig-iq/rig-iq.kicad_pcb out/   # STEP + STL, clearance report
python3 render.py out/                                         # PNG previews
```

Requires `cadquery` (2.x); `render.py` also needs `trimesh`, `pyvista`, `matplotlib`.

## Concept

| | |
|---|---|
| Outer size | 88.1 x 61.4 x 26.6 mm |
| Parts | base (tray, 9.2 mm) + lid (19 mm), seam at board-top height |
| Board support | 4 base standoffs (4 mm, 9 mm OD on a 13 mm cone foot) under H1..H4; a +/-45 deg rib web (13 mm pitch) and a 1.5 mm ledge along the walls carry the rest of the board bottom, cut back 2 mm around every THT lead and around the SMA ground legs |
| Clamp | 4 lid pillars (8 mm) press on the same pads from above; one set of 4 x M3 screws from the bottom goes standoff -> PCB -> heat-set insert in the lid pillar and holds the whole stack. 4 hold-down pins (3.5 mm, 0.1 mm above the board) on free spots of the board top keep the far side from lifting; spots are picked automatically from the courtyards |
| Lid stiffening | 3 mm deep +/-45 deg rib lattice under the top, cut away over the toroids and the vents |
| Alignment | half-lap joint between base and lid; SMA flanges sit against the inner wall, so the walls locate the board in X |
| SMA (x4) | edge-launch threads pass through half-slots split between base and lid; the board drops into the base from above |
| USB-C | through opening for the shell + outside pocket (12.8 x 7.2) for the cable overmold, 0.6 mm web |
| LEDs | two merged tubes (OD 3.8 mm, 1.9 mm bores) from the lid top down to 0.6 mm above LED1/LED2, ribs to the left/front walls above the parts; light pipes are 1.75 mm clear filament pieces cut to ~17.5 mm. `rig-iq-pipe-coupon.stl` has bores 1.80..2.00 mm to tune `PIPE_BORE` |
| BOOT | 2.2 mm guide tube (OD 5 mm) for a pin, down to 1.0 mm above SW1, 3.6 mm lead-in funnel on the top face |
| Cooling | 3 slots in the lid (1.6 mm, 3.4 mm pitch) and 4 in the left wall next to the 1 W FWD termination (R1..R4) |
| Labels | debossed 0.6 mm, DejaVu Sans Bold: connectors 4.5 mm, TX/PWR/BOOT 3.5 mm, logo `RigIQ` 10 mm; USB is on the front wall above the port; `rig-iq-lid-labels.stl` fills them for a two-colour print |
| Edges | 3 mm vertical corners, 2 mm fillet around the lid top and the base bottom, 0.5 mm chamfer on both sides of the seam |
| Feet | 4 recesses, 10 mm x 0.8 mm, for adhesive bumpers |

Clearance report (component envelopes from courtyards x height table vs both
printed parts, lid vs base, PCB mock vs both parts): all zero.

## Bill of materials

- 4 x M3 x 10 socket head screw (ISO 4762 / DIN 912)
- 4 x M3 heat-set insert, M3 x 5.7, OD ~4.6 (hole 4.0 mm, 6.5 mm deep)
- 4 x adhesive rubber foot, up to 10 mm diameter
- ~40 mm of 1.75 mm clear/natural filament for the two light pipes

## Printing (Bambu Lab H2D)

- Material: PETG or ASA (the termination resistors dissipate up to ~1 W during TX; avoid PLA in a hot shack).
- Base: floor down. Lid: top face down. No supports needed for either. The 2 mm
  fillets on the bed side start nearly horizontal, so the first ~0.3 mm of the
  rounding can droop slightly; it is cosmetic.
- 0.2 mm layers, 4 walls, 4 top/bottom layers, 15-20 % gyroid.
- Two-colour labels: load `rig-iq-lid-print.stl` and `rig-iq-lid-labels-print.stl` (already flipped top-down) together as one object (parts), assign the labels to the second nozzle. Sliced H2D job: `slice/rigiq-lid-petgcf-grey.gcode.3mf` (PETG-CF left nozzle from AMS HT, grey PETG letters right nozzle).
- Light pipes: a black or dark lid keeps TX and PWR (2.6 mm apart) from bleeding into each other.
- PCB mock (`rig-iq-pcb-mock.stl`): flat, with tree supports (SMA barrels and the toroids hang below/over the board plane).

## Assembly

1. Press the four heat-set inserts into the lid pillars (lid upside down).
2. Push the two light-pipe pieces into the lid bores, flush with the top.
3. Drop the PCB into the base: SMA threads into the half-slots, mounting holes over the standoffs.
4. Put the lid on and drive the four M3 x 10 screws from the bottom.
5. Stick the feet into the recesses.

## Open points

- **SMA axis height.** The BAT WIRELESS sheet has no drawing, so the axis
  height above the board top is unknown. The slots are obround and cover
  -0.8 mm (board mid-plane) to +0.6 mm. Once a real board is here, measure the
  axis height and set `SMA_AXIS_DZ = (dz, dz)` to get round holes.
- Toroid height is assumed to be <= 15 mm above the board (`HEADROOM` = 17 mm
  gives ~2 mm margin). Check after hand-winding T1/T2.
- The case is not shielded. If the SDR port picks up noise, conductive paint
  or copper tape inside the lid tied to the GND mounting pads is the first step.
- CERN-OHL-S-2.0 section 4: add the source location (debossed on the base
  bottom) once the repository is public.
- v2 (RTL-SDR V4 module inside + USB hub) needs a taller or longer case; the
  script is parametric, but the internal module mount is not designed yet.
