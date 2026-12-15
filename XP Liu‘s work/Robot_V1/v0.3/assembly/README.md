# PROTO1 assembly bench documents

Chinese printable assembly aids for the **manufactured v0.3-PROTO1 PCB**, frozen
on 2026-10-22. These documents do not change the native hardware design.

- `output/pdf/Robot_V1_PROTO1_Component_Placement_Mats_CN.pdf`: seven US Letter
  landscape sheets, six labeled bins each. Each bin gives the specification,
  footprint, complete reference list, quantities for one/three boards, and a
  separate blank area for labeled bags or component tape.
- `output/pdf/Robot_V1_PROTO1_Soldering_and_Checks_CN.pdf`: six US Letter portrait
  pages covering omissions, assembly, polarity, inspection, staged bring-up,
  external wiring, connector/wire availability notes, and a blank three-board
  acceptance record.
- `Robot_V1_v03_PROTO1_Soldering_Guide.xlsx`: the previously generated workbook,
  preserved unchanged from the local output directory for reference.
- `population.json`: all 157 PCB references (153 BOM references plus four
  mounting holes), grouped by population decision and specification. There are
  127 fitted PCB positions per board. Jumpers, off-board capacitors and modules
  are separate; paired two-position terminal blocks change the physical count.

## Print and use

Print the mats **single-sided**, Letter landscape, actual size. Print the manual
Letter portrait; duplex is optional. For A4, use fit-to-page and check that no
edges are cropped. The mats are sorting labels, **not a board-scale placement
template**. Keep ICs in their tape or antistatic bags; paper is not an ESD mat.
Populate and qualify one board before repeating the other two.

## Assembly variant

One Wi-Fi camera per vehicle. Defer U10 and optionally its R38/R40/C31 passives;
retain R39. Omit camera B's J23/JP2/C40 and unused camera UART selector JP3.
Original R11-R14 and R44/R45 remain DNP. Keep the voltage monitors, power-domain
isolation and C35. C29 uses the selected 47 uF prototype substitute; U13 uses
the selected TECHPUBLIC alternative. These substitutions require physical
verification. The original stencil is not automatically updated for this
variant; inspect/mask newly omitted paste apertures.

Without U10, independent detection of an ESP hang is absent. Host-command
timeouts must be implemented and measured; the documents do not claim that
firmware or hardware bench testing has passed. Keep the main power switch.

The PDF instructions express this assembly variant; older release notes describe
the full dual-camera/watchdog population. In any conflict, verify the actual
board and variant before soldering. Nothing here authorizes unreviewed PCB cuts
or substitutes for an actual component datasheet or the listed bench tests.

The connector availability notes use the 2026-10-13 self-service inventory
snapshot: `Inventory!A95:D95` lists 1715721 in cabinet 1, drawer 8;
`Inventory!A92:D92` lists the 900590009 shunt in cabinet 1, drawer 5;
`Cabinet List!A6:C6` only identifies the Berg Headers / Jumpers category.
No exact 1715747 four-position terminal or ready-made Dupont jumper-wire entry
was found. Long single-row male header stock remains unconfirmed. These were
not among the original request's 17 populated lines (`Order Form!B17:C33`,
2026-10-05). Inventory listings do not establish current physical availability.

## Rebuild

Requires Python 3 and ReportLab. Fonts must support Chinese and permit embedding.
The defaults use Microsoft YaHei installed on Windows; font files are not
redistributed. Other systems can supply compatible TTF/TTC paths:

```text
python build_printables.py --font /path/to/chinese.ttf --bold-font /path/to/chinese-bold.ttf
```

Use `--only manual` or `--only mats` to regenerate just one document.

The builder checks the SHA-256 hashes of the BOM, PCB, Connections.csv and
review/Netlist.xml, normalized to LF line endings, before writing outputs. If
the hardware changes, review the population and text rather than just updating
the hashes. It also verifies unique reference counts and layout bounds. After
generation, render and visually inspect every page; automated layout checks do
not replace visual inspection.

Additional wiring/bring-up sources are `../review/Harness_Pinout.csv`,
`../review/Test_Points.csv`, and `../review/Assembly_and_Bringup.txt`.
