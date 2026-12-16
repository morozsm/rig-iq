# BOM resolve, 2026-12-16: main board (D4-Lite) and Lite made orderable at JLC

Decisions of the coordinator (2026-12-16) recorded as plan item L24 in `docs/rev07-dual-band-plan.md`.
Stock checks: JLCPCB parts library, 2026-12-16 (stock moves daily: re-check in the cart).
Sources: [DS] datasheet, [SIM] simulation, [DIST] distributor listing, [EST] estimate. No prices in this file.

## 1. What changed

The LCSC numbers now live in the generators, so the fab BOMs under `kicad/*/fab/` are orderable as generated:

* main board: `kicad/tools/rev07_design.py` (part tables), BOM export `pcb07_kio.py`;
* Lite / Lite-Wide: new `kicad/tools/lite_lcsc.py` (LCSC number + MPN per reference and value, applied by
  `lite_sch_gen.py`; the Lite-Wide value overrides are looked up the same way), BOM export `pcblite_out.py`.

Export rules (both boards):

* A part without JLC stock is a Global Sourcing line: LCSC column empty, the MPN in the Comment as
  `value [MPN]`, listed in `fab/missing-lcsc.txt` ("Global Sourcing, MPN ...").
* Hand-soldered through-hole parts (main J1101, J701; Lite J1) are no longer in the JLC BOM; they were never in the CPL.
  `missing-lcsc.txt` ends with the list.
* The Lite-Wide BOM now takes LCSC and MPN of the variant (before, a value changed by the variant, e.g. C502-C505
  560 pF, kept the LCSC number of the Lite value).
* CPL files, Gerbers and every copper layer are **unchanged** (no routing, no placement change). The committed
  KiCad-saved boards got only their Value / LCSC / MPN / Note / Spec text fields updated
  (`kicad/tools/pcb_fields_patch.py`; for Lite the whole flow is `kicad/tools/lite_regen.sh`'s steps).
  Because no copper moved, the Gerber zips were not regenerated.

Checks after the change: main ERC 0 violations, DRC 7 silkscreen warnings (the same 7 as before), 0 unconnected,
0 schematic-parity issues; Lite ERC 0, DRC 2 silkscreen warnings (as before), 0 unconnected, 0 parity issues;
`netlist check: 719 pins, 137 nets, 0 errors` on the main board.

### Substitutions approved by the coordinator (same value, package, dielectric; C0G stays C0G, +-5 % or better)

The long list is in the BOMs. In short: every Lite passive got its JLC part (C0G / NP0 for LPF, QSD and baseband
caps), ICs keep their TI / NXP / AKM / Silicon Labs parts. Two differences from a pure copy:

* **C803, C1003 (DC blocks, main)**: 100 nF **X7R** 50 V, C14663 (CC0603KRX7R9BB104). A 100 nF C0G 0603 does not exist at JLC.
  They now share the BOM line of C801.
* **L901 (LNA bias choke, main)**: 1 uH multilayer MPL1608S1R0MHT, C98326, **bench-check item**: SRF and Q differ
  from a wire-wound part, check the LNA gain and match with the choke on the first board.

## 2. Bridge capacitors C402 / C405 (and the unfitted 0.1 / 0.3 pF positions)

The 0.2 pF 50 V part was **not approved**. Requirement: >= 200 V rating, or >= 100 V with a margin argument.

* Line voltage: about 100 V peak at 100 W into 50 ohm, up to about 150 V peak at SWR 3 [EST, coordinator].
* Choice (all Murata, 0402, C0G, **200 V**, +-0.1 pF) [DIST]: **GQM1555C2DR20BB01D** (0.2 pF, fitted),
  GQM1555C2DR10BB01D (0.1 pF) and GQM1555C2DR30BB01D (0.3 pF) for the trim positions C401/C403/C404/C406.
* Margin: 200 V against 150 V peak is 1.33x (2x at the matched 100 V). C0G ceramic has no DC-bias loss. The
  distributor pages give no separate RF-voltage rating, so this is a DC-rating margin argument only.
* The earlier repo note `GJM1555C2ER20WB01` (250 V) could not be found; every GJM1555 listing seen is 50 V. The 100 V
  parts of the GRM1555C2A family are below the 150 V peak and are not used.
* Not at JLC: no LCSC number found for the three values. They are **Global Sourcing** lines (MPN in the BOM comment).
  Backup if a quote fails: Johanson QSCF-series 0.1 / 0.2 / 0.3 pF (voltage rating of the 0.2 pF listing is
  ambiguous on the maker's page: confirm before use). Prefer the +-0.05 pF suffix (`...WB01`) of the same Murata
  series when the quote offers it.
* **Unverified**: the 200 V rating of the GQM1555C2D series and the stock were read from distributor listings
  (DigiKey), not from the Murata datasheet; check the datasheet table when the quote arrives. The 0.2 pF part had a
  long lead time on that listing.

## 3. PE4239 (U901, U902, U1001)

* Orderable MPN: **PE4239A-Z** (pSemi / Murata), SC-70-6 (SOT-363), tape and reel [DS pe4239ds, ordering table,
  rev 06/2026]. It is the only ordering code in the datasheet besides the evaluation kit; `-Z` is the green
  (RoHS) package suffix. A 2020 pSemi PCN looks like a fab transfer; its text was **not read**, so "same part,
  same specification" is likely but not confirmed.
* Specification: DC to 3 GHz; the datasheet notes degraded linearity below 10 MHz (the HF use here).
  The datasheet is inconsistent about the supply (table conditions 5 V, supply row 2.7 to 3.3 V, abs max 4.0 V):
  the design runs it at 3.3 V.
* **PE4259 stays rejected**: it is specified from 10 MHz only.
* No LCSC number: Global Sourcing. The only factory pack is a 3000-piece reel, so ask for cut tape.
  Ordering string: `PE4239A-Z, pSemi (Murata), SC-70-6, cut tape, qty N`.

## 4. Global Sourcing list (no JLC stock; per board, D4-Lite main + Lite + Lite-Wide)

| MPN | Reference | Per board | Note |
|---|---|---|---|
| SMS7630-079LF | main D602, D604 | 2 | package mark = anode (opposite of the footprint bar) |
| SMS7621-005LF | main D601, D603; Lite D301 | 2 / 1 | possible last-time-buy, section 5 |
| BAT1503WE6327HTSA1 (BAT15-03W) | main D801-D808, D1001, D1003-D1005 | 12 | |
| PE4239A-Z | main U901, U902, U1001 | 3 | section 3 |
| GQM1555C2DR20BB01D | main C402, C405 | 2 | section 2; trim positions: R10 / R30 variants |
| SN74AUC2G79DCTR | Lite U8 | 1 | the DCUR package is not footprint-compatible |
| TPS7A2025PDBVR (TI) | Lite U14 | 1 | the third-party clone is **not approved** |
| 3670473 (Wuerth shield frame) | Lite SH1 | 1 | tray-packed: ask whether JLC places it; else hand solder |

Low stock at JLC (not Global Sourcing, but watch): PE42540G-Z (3 pcs on 2026-12-16), TPS7A2050PDBVR (4),
Si5351A-B-GT (45), AK5552VN (46). Use Global Sourcing for any of them if the count is below the order.

## 5. SMS7621-005LF: second source for D601, D603, D301 (not swapped)

Findings [DIST, DS]:

* Lifecycle is unclear: one DigiKey regional page shows a last-time-buy date of 2026-10-28, another says obsolete,
  another active; the Skyworks series page says the series is being discontinued; no PCN naming -005LF was found.
  Skyworks datasheet 200041AH (06/2024) still lists it. Treat it as a possible last-time buy.
* Pin-out: the -005LF is a **series pair** in SOT-23; the design ties pins 1 and 2 to make the antiparallel pair to
  pin 3 (as drawn in `rev07_design.py` and `sim/vu/skyworks/RESULTS.md`).
* **No SOT-23 part with LCSC stock exists that is a pin-compatible second source.** Checked on the JLC library
  2026-12-16: SMS7621 only as SMS7621-040LF (0402, a single diode); SMS7630-006LF (SOT-23) has 3 pieces; BAT15 only as
  BAT15-02ELE (TSLP-2) and BAT15-04W (SOT-323 series pair); HSMS-286x: no listing, and DigiKey shows it obsolete.
* Candidates and verdict (all from the existing simulation `sim/vu/skyworks/RESULTS.md`, 2026-12-07, which uses
  the published SPICE tables; **I did not re-run it**; the BAT15 parameters there are fits to datasheet points, no
  published SPICE table):

| Candidate | Same pin-out? | Clamp result at +29 dBm in (limit +20 dBm) | Verdict |
|---|---|---|---|
| SMS7621-006LF (same family, reverse series pair) | pins 1+2 tied also gives the antiparallel pair | same die as -005LF | electrical equivalent, same discontinued series: Global Sourcing or lifetime buy only |
| SMS7630-005LF (SOT-23) | yes | +21.3 dBm, fails (IS 5 uA leaks) | rejected as a clamp |
| HSMS-2860 / HSMS-2862 | yes | +16.7 dBm | works, but obsolete and no LCSC stock |
| 2 x antiparallel BAT15-03W (4 SOD-323) | **no**, four SOD-323 instead of one SOT-23 | +10.2 ... +12.8 dBm nominal, +13.0 ... +14.5 dBm with maximum VF | works; this is the design's own RF3 and fail-safe clamp, and the cost option S4; needs a layout change at D601/D603 |

Result with the detector (VU, 144 MHz) from the same file: output at 0.2 / 0.5 / 1 / 5 / 100 W with the SMS7621
clamp 31 / 63 / 100 / 176 / 249 mV; with BAT15 clamp pairs about 27 / 54 / 82 / 136 / 195 mV, which restores the
0.50 W trip with R_S 2.1 k instead of 2.2 k.

**Recommendation** (nothing is swapped in this change): buy the lifetime quantity of -005LF (or -006LF) through
Global Sourcing now, enough for the prototypes plus spares; for the next revision plan BAT15-03W clamp pairs at
D601 / D603 (S4 with R_S about 2.1 k and a new footprint). D301 (Lite) is not in the existing simulation; its role
as a clamp should be checked the same way before a BAT15 replacement.

## 6. Lite LPF: LPF0, LPF1, LPF2 redesigned around stocked inductors

No JLC part exists for 5.1, 2.4 and 1.1 uH (1008 wire-wound, +-5 % or better). The 180 nH position needs no
redesign: Murata LQW18ANR18G00D (wire-wound, +-2 %, 0603, C98091, stock 9466) replaces the +-10 % part with the same value.
All inductors are extended parts; JLC has no basic or preferred wire-wound inductor.

New values (footprints unchanged: 1008 / 0603 / 0402):

| Branch | Before (C1 L2 C3 L4 C5 L6 C7) | After |
|---|---|---|
| LPF0 160 m, fc 2.3 MHz | 1.6n 5.1u 3n 5.6u 3n 5.1u 1.6n | 1.6n **4.7u 3.3n 4.7u 3.3n 4.7u** 1.6n, L401-L403 AHW2520C-4R7JTF (C7427077); C402/C403 TCC0603COG332J500CT (C20416441) |
| LPF1 80 m, fc 4.5 MHz | 820p 2.4u 1.5n 2.7u 1.5n 2.4u 820p | 820p **2.2u 1.8n 2.2u 1.8n 2.2u** 820p, L411-L413 AHW2520C-2R2JTF (C6808065); C412/C413 GRM1885C1H182JA01D (C97878) |
| LPF2 60-30 m, fc 10.7 MHz, trap | 270p 1.2u 470p 1.1u 470p 1.2u 270p, Ct 75p | 270p 1.2u 470p **1.0u** 470p 1.2u 270p, **Ct 100p**; L421/L423 AHW2520C-1R2JTF (C6364739), L422 AHW2520C-1R0JTF (C6364738), C425 0402CG101J500NT (C1546, the part of C701-C704) |

Each branch now uses one inductor part (LPF2: two). Capacitors C0G / NP0 +-5 %. The new trap frequency is 15.9 MHz
(was 17.5 MHz); 3 x the lower band edge is 16.05 MHz.
Model: `python3 sim/qsd/lpf_bank.py` (new values) and `--before` (old values); 300 Monte-Carlo trials, C +-2 %,
L +-5 %, 6 ohm mux Ron, mux capacitances, inductor Q as in the model (Q 40 / 40 / 50 for LPF0 / LPF1 / LPF2) [SIM].
The "Monte-Carlo" here is the existing Python nodal model, not an ngspice Monte-Carlo; ngspice agrees with it to
0.001 dB (`python3 sim/lite/lpf_spice_check.py`, band centre and 3 x band centre, before and after) [SIM].
Return loss is new in this report (input S11, worst over the pass band).

| Branch | | In-band loss, nominal / MC worst | Rejection at 3f, nominal / MC worst | Return loss, nominal / MC worst |
|---|---|---|---|---|
| LPF0 | before | 1.86 / 2.01 dB | 72.2 / 70.5 dB | 16.8 / 11.6 dB |
| LPF0 | **after** | 1.81 / 1.94 dB | 70.7 / 69.0 dB | 16.9 / 11.8 dB |
| LPF1 | before | 1.81 / 1.99 dB | 69.5 / 67.9 dB | 19.0 / 12.9 dB |
| LPF1 | **after** | 1.82 / 1.96 dB | 69.3 / 67.7 dB | 21.4 / 14.0 dB |
| LPF2 | before | 1.94 / 2.17 dB | 50.9 / 46.6 dB | 13.6 / 11.2 dB |
| LPF2 | **after** | 2.01 / 2.35 dB | 55.1 / 52.5 dB | 14.6 / 11.1 dB |

LPF3, LPF4 and LPF6 are unchanged (values and results as before). LPF2 trades 0.07 dB (0.18 dB worst case) of loss for
4 to 6 dB more rejection at 3f.

**Sensitivity, not in the repo model**: the model's Q is a modelling choice. The datasheet DC resistance of the
chosen parts (AHW2520C: 4.7 uH 4.0 ohm, 2.2 uH 2.8 ohm, 1.2 uH 2.0 ohm, 1.0 uH 1.8 ohm; Q 20 to 35) is much larger than wL/Q
at the low branches. With R = max(DCR, wL/Q) the in-band loss is LPF0 3.2 dB (MC worst 3.3), LPF1 2.7 (2.8),
LPF2 2.4 (2.9 dB) with rejection and return loss as in the table [SIM, datasheet DCR]. Any 1008 wire-wound
part for 5 uH has a comparable DCR, so the old values would have been in the same range; the conclusion is that the
real loss of the 160 m / 80 m branches is about 3 dB, still noise-limited at those frequencies. Bench-check it.
A lower-DCR alternative exists (Aiclo AISC-1008F series, e.g. 5.6 uH 2.65 ohm, 2.7 uH 1.3 ohm) but its footprint
size and the stock of the 5.6 uH (83 pieces) were not verified, so it is not used.

Documents that quote the old values: `kicad/rig-iq-lite/SCHEMATIC-REPORT.md` (updated here);
`docs/spec/lite-daughterboard-schematic-spec.md` (design-time spec, left as it is: it records the original ideal values).

## 7. Fewer unique extended parts

Free merges done (not RF, filter, QSD, coupler or detector values):

* Lite R905 (1 k, 0603): the basic part C21190 instead of the extended Yageo C22548.
* Lite R207 / R208 (VBIAS divider, equal pair at AVDD/2): 4.99 k replaced by 5.1 k (basic C25905); the ratio is
  unchanged, source impedance +2 %.
* Main and Lite C0G / X7R DC blocks merged with existing lines (C803 / C1003 with C801).
* LPF branches: one inductor part per branch (LPF0 and LPF1: from two to one each, no stocked part for the old values).

Unique LCSC lines / unique extended lines in the BOM (Global Sourcing lines are not counted, so the main-board drop
mostly reflects the diodes, PE4239 and bridge caps moving to Global Sourcing, not a saving):

| BOM | before (proposed BOM of 2026-12-16) | after |
|---|---|---|
| main D4-Lite | 73 / 40 | 69 / 36 |
| Lite | 68 / 49 | 67 / 46 |
| Lite-Wide | 64 / 48 | 64 / 46 |

Candidates **not** merged, for the coordinator: main R1009 2.2 M (extended, gate pull-down, value has a design note),
R609 / R612 9.1 k (detector feedback), C705 47 nF, R726 20 ohm (ADC reference filter), Lite R202 806 k (boost feedback).

## 8. Open items

* All Global Sourcing MPNs are from distributor listings; confirm exact MPN, package and tape form in the quote.
* GQM1555C2D 200 V rating: confirm in the Murata datasheet (section 2).
* PE4239 PCN text not read (section 3).
* The 1 uH multilayer L901 and the real in-band loss of LPF0 / LPF1 are bench checks.
* CPL rotation offsets are still unverified at JLC (unchanged by this work).
