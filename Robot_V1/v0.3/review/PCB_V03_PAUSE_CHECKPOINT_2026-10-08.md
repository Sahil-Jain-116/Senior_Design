Historical restart checkpoint. Work resumed and the routed DRAFT is now
Robot_V1/v0.3/Robot_V1.kicad_pcb. For current results see PCB_Review_Report.txt.
The work boards below remain historical and must not be fabricated.

# Robot V1 v0.3 PCB pause checkpoint

Status: **DRAFT / WORK IN PROGRESS / DO NOT FABRICATE**

Paused at the user's request on 2026-10-08 for a computer restart. The task is
not complete. No fabrication submission or purchase has been made. All work is
saved locally on branch `UILPX`; this checkpoint has not been committed or pushed.

## Resume entry point

Read `AGENTS.md`, `PCB_V03_Agent_Handoff.txt`, then this file. Work only from
`Robot_V1/v0.3`. The root `Robot_V1/Robot_V1.kicad_pcb` is historical v0.2.
Communicate in Chinese; write team files, comments, silk and commits in English.
Do not discard existing changes or run schematic generators without checking
their manifest guard and reviewing inputs. Do not spawn additional agents.

User decisions already received:

- Use generic connection terminals; use documented vendor interfaces where
  datasheets establish them. Preserve signal integrity and document custom harnesses.
- Proceed with the recommended 100 x 100 mm, two-layer outline, four M3 holes,
  outward connectors and edge-mounted ESP32 antenna. No additional mechanical
  constraints were supplied.
- Commit the completed scoped work and push `UILPX`. Keep unreleased outputs DRAFT.

## Saved board checkpoints

`PCB_WIP_CHECKPOINT/` contains copies independent of the temporary directory:

- `eco.kicad_pcb`, `eco.kicad_pro`, `eco.dsn`, `eco-drc.json`: **latest working
  board**, synchronized to the latest ADC capacitor/net and resistor ECO. Ground
  pours are intentionally removed for the next routing pass. C6/C11 were moved
  closer to the drivers. Explicit short VCP routes and power-pin escapes are present.
  This is not the final deliverable board.
- `pass2.kicad_pcb`, `pass2.kicad_pro`, `pass2-drc.json`: earlier routed checkpoint
  with ground planes, before the latest ADC ECO. Useful for comparison only;
  its C25/C26 connections and R48/R49 values are stale. Do not release it.
- `fp-lib-table`: points to the v0.3 local footprint library two directories up.
- `SHA256SUMS.txt`: checkpoint hashes. The copy comparison was verified at pause.

Working originals and route inputs remain under `temp/pcb-v03/`. No relevant
KiCad CLI, routing or Python process was running when the pause was recorded.
The canonical `Robot_V1/v0.3/Robot_V1.kicad_pcb` has not yet been produced.

Latest ECO DRC before another routing pass:

- 37 unconnected items (pours absent and affected nets intentionally ripped up).
- No copper clearance, short, crossing, track-width or hole-clearance violations.
- 149 temporary-project library lookup issues, 11 malformed courtyard reports,
  69 silk overlaps, 13 silk-over-copper reports and 16 dangling vias remain.
- These counts are checkpoint diagnostics, not a final manufacturing verdict.

Earlier pass2 DRC had three unconnected reports after pours (two VCP pins and a
ground island); it also had thin necks and silk/courtyard issues. The ECO addresses
VCP escape topology and thin necks but requires another route/fill/check cycle.

## Schematic and electrical changes implemented

The generated current design has 149 schematic components and 473 connected
physical pins, plus four board-only mounting holes. Thirteen functional sheets
plus the cover retain external converters, N16, dual DRV8874, hardware stop,
watchdog/latch, two UWB, two ToF and the optional independent camera interface.

- U14 TMUX1511PWR isolates battery/current ADCs from an unpowered MCU rail;
  select pins use RESET_OK. R46 holds the enable low when the MCU supply is off.
- U15/U16 TMUX1511PWR isolate UWB UART, I2C and debug UART paths. U17
  TLV803EA30DBZR supervises peripheral power; U18 SN74LVC1G08DBVR combines
  peripheral and MCU reset readiness into IO_READY. Rail and UART bleeders added.
- ToF shutdown gate pull-ups R18/R19 moved to the MCU supply.
- ADC resistor network now uses R22=100k, R23=49.9k, R47=100k; R5/R7=2.87k;
  R26/R27=10k; R48/R49=8.2k; R50/R51=100k (all 1%).
- C25/C26 moved to CURRENT_L_FILTER / CURRENT_R_FILTER, before U14, so the
  capacitors do not retain charge directly on the unpowered MCU ADC pins.
- D1 selected as Vishay SSC54-E3/57T in SMC. Actual in-board temperature/current
  capability still needs measurement. Default camera population remains DNP.
- New TP7..TP12 expose MCU rail, reset/readiness and ADC signals.
- Local footprint copies are used. DRV8874 and ESP exposed-pad via-in-pad holes
  removed; thermal vias are outside solder lands. TI latch land pattern corrected.
  The latest local U4 courtyard is fixed, but the working PCB graphics still need
  synchronization. The driver STEP model path was corrected to an installed model.

`review/Verification.txt` records the last netlist check: 176 critical assertions,
149 footprints with pin-number coverage and zero ERC violations at that check.
It predates the last value/courtyard-only regeneration: rerun all final checks.
Existing ignored ERC categories are recorded there; no individual exclusions added.

`review/Power_Bounds.json` was freshly regenerated after the latest resistor ECO.
Its netlist SHA256 is
`6f127d5c30861e29ffc21a8a04c309b13de38aaa2d102c178806ea614061994b`.
It passes only the stated DC arithmetic and 1% resistor corners: current-switch
input worst-case off 3.41645 V at the datasheet 3 mA IPROPI bound; battery raw off
2.83370 V at 8.4 V; MCU-side off leakage bound 0.202 V at 2 uA. Nominal current
limit is approximately 1.49 A and ADC gain approximately 0.479 V/A. It does not
prove transient, timing, RF, thermal, motor or physical hardware performance.
The historical 24 SPICE / 51 ideal-logic results are not validation of this ECO.

## Tools and reproducibility

- KiCad 10.0.6 CLI: `C:/Program Files/KiCad/10.0/bin/kicad-cli.exe`
- KiCad pcbnew Python: `C:/Program Files/KiCad/10.0/bin/python.exe`
- English CLI configuration: set KICAD_CONFIG_HOME to the absolute path of
  `temp/kicad-english`. Do not alter the user's normal KiCad language settings.
- Normal Python 3.12 has PyMuPDF, Pillow and openpyxl for document inspection.
- `tools/build_v03.py`: guarded schematic/native-library generator. Current
  generated sources and manifest agree. It now preserves the current v0.3 project
  settings instead of copying the old v0.2 project settings.
- `tools/check_v03.py`, `tools/check_v03_power.py`: netlist/assertion and DC checks.
- `tools/build_v03_pcb.py`: creates a temporary seed, never overwrites a final PCB.
- `tools/refine_v03_routes.py`: second-pass driver-neck seed preparation.
- `tools/import_v03_routes.py`: imports SES and creates/fills front/back ground pours.
- `tools/finish_v03_pcb.py`: applies the latest ECO to pass2, writes eco board/DSN.
  Inspect it before rerunning; it replaces that temporary ECO checkpoint.
- Freerouting 2.5 JAR: `temp/pcb-v03/freerouting.jar` with portable Java at
  `temp/pcb-v03/jre/jdk-25.0.4.1+1-jre/bin/java.exe`.
  The native CLI crashed; the 2.1 JAR performed poorly. Use the 2.5 JAR.

Working router options from the successful prior pass:

```text
-Xmx4g -Djava.awt.headless=true -jar temp/pcb-v03/freerouting.jar
-de temp/pcb-v03/eco.dsn -do temp/pcb-v03/eco-routed.ses
--router.autorouter.max_passes=30 --router.optimizer.max_threads=4
--router.fanout.enabled=false --gui.enabled=false --api_server.enabled=false
-da --user_data_path=temp/pcb-v03/router-config25
```

This next ECO routing pass has NOT been started. Consider protecting the reviewed
short driver necks in DSN before routing; validate the result in KiCad regardless.
Do not treat router completion as a passed DRC. In pcbnew scripts, cache track
objects before removing zones; some SWIG calls returned unusable generic objects
after removals. Removing footprint graphic objects caused an access violation;
prefer a controlled native-file/footprint synchronization with saved checkpoints.

## Remaining work, in order

1. Route the ECO, refill ground, remove isolated islands and dangling vias, and
   resolve all electrical/physical DRC violations. Synchronize U4 courtyard and
   inspect the extra malformed courtyard report after moving C6/C11.
2. Inspect high-current necks, bulk power widths, via current capacity, charge-pump
   loops and exposed-pad thermal paths. Audit every via against solder lands.
   Review USB pair geometry/return path and avoid claiming controlled impedance
   without a chosen fabrication stackup.
3. Repair silk overlaps/copper collisions, preserve readable references, pin 1,
   polarity, connector functions and test-point labels. Verify antenna clearance
   in copper and in the eventual enclosure. Antenna intentionally overhangs board.
4. Save the canonical PCB/project only after review. Run fresh ERC, schematic
   parity, DRC and independent pin/net checks in the actual v0.3 project directory.
5. Finish BOM enrichment with verified MPNs and honest sourcing status; document
   custom connector pin mapping. Current BOM_draft.csv has the new circuitry but
   is not a final procurement BOM. Verify passive/package voltage and ratings.
6. Update README, current checklists, engineering report, assembly/bring-up and
   harness instructions. Clearly date historical simulation results and proposals.
7. Regenerate BOTH current schematic PDFs after the latest changes. The existing
   PDFs are stale relative to the last ADC ECO. Inspect all pages; earlier page 14
   I2C pull-up label overlap was fixed in source but still needs visual recheck.
   Update functional-sheet dates in v03_layout.py if still 2026-10-05.
8. Export and visually inspect PCB layers, native 3D previews, Gerbers, drill and
   paste files. Team number 55 was verified in the stock-request workbook and
   README; use Team55 and DRAFT in the manufacturing ZIP name. Hash outputs.
9. `git diff --check`, review scoped changes, commit and push UILPX without force.
   Verify remote commit. Preserve the unrelated root project modification.

Physical release blockers include actual converter, fuse/battery harness and
motor-encoder wiring verification; off-rail/transient and stop timing tests;
power/driver thermal tests; sensor/current budgets; USB/RF verification and
camera population review before enabling the DNP option. No board is release-ready.

## Vendor evidence already consulted

Primary URLs and cached PDFs/text are under `temp/pcb-v03/`; vendor originals in
procurement were left intact. Relevant sources for the final report:

- TI: https://www.ti.com/lit/ds/symlink/tmux1511.pdf
- TI: https://www.ti.com/lit/ds/symlink/drv8874.pdf
- TI: https://www.ti.com/lit/ds/symlink/tlv803e.pdf
- TI: https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf
- TI: https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf
- Vishay: https://www.vishay.com/docs/88885/ssc53l.pdf
- Diodes: https://www.diodes.com/assets/Datasheets/AP2112.pdf
- Espressif: https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html
- Espressif: https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf
- Pololu ToF #3692: https://www.pololu.com/product/3692
- DFRobot FIT0450: https://wiki.dfrobot.com/fit0450/
- MaUWB: local original `Robot_V1/procurement/sources/MaUWB_manual.pdf` and .txt.
- Phoenix 2-position 1715721 and 4-position 1715747: MKDS 1,5, pitch 5.08 mm.
  Generic substitutes require matching the entire footprint/body/current rating.
- Panasonic EEUFR1C471 candidate: D8 mm, pitch 3.5 mm, 470 uF/16 V in manufacturer
  FR catalogue. Passive BOM candidates still require a complete final cross-check.

FIT0450's vendor page contains revision/pinout ambiguity: require actual motor
continuity checks, not wire-color assumptions. MaUWB headers are custom adapters,
not a claim that a castellated module directly mates to a 2.54 mm header. ToF
shutdown is open-drain only. Debug reset/boot must be open-drain; external debug
power must support the documented MCU/PER power arrangement. Camera remains DNP.

## Preservation record

The unrelated modified `Robot_V1/Robot_V1.kicad_pro` retains its initial SHA256:
`F9EB4FCB049B2B6341721A40A589D625655B8DB335DA5EC77578800E42E1167B`.
Do not stage it with the v0.3 work. A Git status snapshot is saved beside this file.
Restarting the computer should not lose the saved work; recovery does not depend
on an in-memory Python session, a browser tab or an active router process.
