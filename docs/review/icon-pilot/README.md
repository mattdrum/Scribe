# Package C2 field icon pilot

[Follow-up review of filled map markers, tube and RF schematics, and site equipment](../map-site/README.md)

**[Review all 57 paired ham drawings and their stroke sweeps](HAM.md)** · [Re-grade of all 49 waypoint symbols and nine badges](REGRADE.md) · [Design guide](../../design/ICON-SYSTEM.md) · [Identity proposal](../../adr/proposed-field-icon-families.md)

The 1xx drawings, schematic bodies and weather glyphs supply the reference line language. The filled waypoint set uses a second language built around fixed fills, dark edging and initials. The pilot compares the new artwork against the existing drawings at the same origin. Every normal proof starts with the specified WIDTH 1. Each sheet reads **before on the left, after on the right**, light above dark, with 13, 26 and 44 px in each cell.

Open the decoder-ready [ham equipment drawing](ham.sbrd) or [incident drawing](incident.sbrd) to inspect the pilot independently of the sheets. Both carry their own local definitions.

The individual byte deltas accompany the drawings. For legacy USEs, compare the 6-byte installed reference with the new local definition plus first USE. Later placements reuse their definition. For badges, count expanded drawing ops with an empty reference, excluding palette setup. Schematic paint is resolved by the receiver, so its payload delta is zero. Costs use origin (0,0), exclude file framing and use no compression. [Exact costs](costs.csv)

New equipment has no previous registered drawing. The ham page lists its first-placement cost and both varieties; the before/after sheets below cover every changed existing symbol, including every distinct IEC body.

[Ham radio](#ham-radio) · [SAR and ICS](#sar-and-ics) · [Starter badges](#starter-badges) · [Schematic](#schematic) · [Reproduce](#reproduce)

## Ham radio

![Ham radio, USE 128 · Self-supporting lattice through USE 541 · Repeater, before and after](sheets/ham-radio-01.png)

![Ham radio, USE 544 · Dish through USE 560 · Amateur television, before and after](sheets/ham-radio-02.png)

## SAR and ICS

The NAPSG guideline reserves a diamond for an incident hazard, a triangle for an issued public warning, a rounded rectangle for infrastructure and deployable resources, and a circle for fixed incident resources. Compare the fire and danger diamonds, the hospital and police infrastructure frames, and the EOC and field-aid circles. The eye and person are observations. A helicopter remains the vehicle even though its GPX export names a helipad. The candidate symbols do not assign severity or dispatch status. [NAPSG guideline, sections III–VI](https://www.napsgfoundation.org/wp-content/uploads/2015/10/IncidentSymbol_Guideline_20160830_v2.0_PDF.pdf)

![SAR and ICS, USE 527 · Helicopter through USE 545 · Person, before and after](sheets/sar-and-ics-01.png)

![SAR and ICS, USE 546 · Ambulance through USE 557 · Eyewitness, before and after](sheets/sar-and-ics-02.png)

## Starter badges

These are standalone authored badges. The version-1 transmitted template keeps its original drawing and checksum. An absent reference takes no space in the new badge. A supplied reference is printed below the emblem.

![Starter badges, Badge · POTA through Badge · XMAS, before and after](sheets/starter-badges-01.png)

## Schematic

145 types and 45 distinct IEC bodies. Thin details and pin positions are the existing geometry. Compare the dark cells to see the change to component and wire ink.

![Schematic, SCHEM 0 IEEE · resistor through SCHEM 5 IEEE · led, before and after](sheets/schematic-01.png)

![Schematic, SCHEM 5 IEC · led through SCHEM 11 IEEE · switch, before and after](sheets/schematic-02.png)

![Schematic, SCHEM 12 IEEE · opamp through SCHEM 18 IEEE · lamp, before and after](sheets/schematic-03.png)

![Schematic, SCHEM 19 IEEE · potentiometer through SCHEM 25 IEEE · trimpot, before and after](sheets/schematic-04.png)

![Schematic, SCHEM 25 IEC · trimpot through SCHEM 31 IEEE · inductor_ferrite, before and after](sheets/schematic-05.png)

![Schematic, SCHEM 32 IEEE · inductor_tapped through SCHEM 40 IEEE · ferrite_bead, before and after](sheets/schematic-06.png)

![Schematic, SCHEM 41 IEEE · resonator through SCHEM 48 IEC · relay_coil, before and after](sheets/schematic-07.png)

![Schematic, SCHEM 49 IEEE · relay_spst through SCHEM 53 IEEE · photodiode, before and after](sheets/schematic-08.png)

![Schematic, SCHEM 53 IEC · photodiode through SCHEM 57 IEC · scr, before and after](sheets/schematic-09.png)

![Schematic, SCHEM 58 IEEE · njfet through SCHEM 62 IEEE · nmos_depl, before and after](sheets/schematic-10.png)

![Schematic, SCHEM 62 IEC · nmos_depl through SCHEM 68 IEEE · tetrode, before and after](sheets/schematic-11.png)

![Schematic, SCHEM 69 IEEE · pentode through SCHEM 76 IEEE · opamp_pwr, before and after](sheets/schematic-12.png)

![Schematic, SCHEM 76 IEC · opamp_pwr through SCHEM 80 IEC · gate_nor, before and after](sheets/schematic-13.png)

![Schematic, SCHEM 81 IEEE · gate_xor through SCHEM 85 IEEE · ic, before and after](sheets/schematic-14.png)

![Schematic, SCHEM 86 IEEE · reg_fixed through SCHEM 92 IEEE · ground_chassis, before and after](sheets/schematic-15.png)

![Schematic, SCHEM 93 IEEE · ground_signal through SCHEM 100 IEEE · meter_a, before and after](sheets/schematic-16.png)

![Schematic, SCHEM 101 IEEE · meter_ma through SCHEM 109 IEEE · antenna_loop, before and after](sheets/schematic-17.png)

![Schematic, SCHEM 110 IEEE · antenna_yagi through SCHEM 118 IEEE · jack_mono, before and after](sheets/schematic-18.png)

![Schematic, SCHEM 119 IEEE · jack_stereo through SCHEM 127 IEEE · filter_bp, before and after](sheets/schematic-19.png)

![Schematic, SCHEM 128 IEEE · tube_rect_fw through SCHEM 135 IEEE · circulator, before and after](sheets/schematic-20.png)

![Schematic, SCHEM 136 IEEE · spark_gap through SCHEM 143 IEEE · vsrc_pulse, before and after](sheets/schematic-21.png)

![Schematic, SCHEM 144 IEEE · earphone through SCHEM 144 IEEE · earphone, before and after](sheets/schematic-22.png)

## Reproduce

The command below uses a separate checkout of the reviewed audit for the original renderer and starter block. Run with the project’s Python rendering dependencies, Pillow and DejaVu Sans. Each specimen passes through SCRIBE encode, decode and the Cairo reference renderer. Pillow arranges the resulting pixels and adds labels.

~~~sh
git worktree add --detach /tmp/scribe-c2-before aceb8cc219c05fbc388338e0cb2c9e5801de992d
PYTHONPATH=/tmp/scribe-c2-before/scribe python tools/render_icon_pilot.py before /tmp/scribe-c2-before-png
PYTHONPATH=scribe python tools/render_icon_pilot.py after /tmp/scribe-c2-after-png
PYTHONPATH=scribe python tools/assemble_icon_pilot.py /tmp/scribe-c2-before-png /tmp/scribe-c2-after-png docs/review/icon-pilot
python tools/check_slot_budgets.py
~~~
