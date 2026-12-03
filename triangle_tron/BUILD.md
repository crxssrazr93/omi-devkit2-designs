# Build guide: Triangle v2 plus, Tron Ares face

> **Not tested.** Nothing here has been printed or built yet. The guides, the wire paths and the lengths are checked in the model only (every wire clears the parts and the other wires, and none bends tighter than a 1 mm radius). Lay each wire in place and check it before you cut the next.

The Tron Ares triangle is built exactly like the arc reactor triangle: the same base, boards, wire guide and seat; only the lid and its inlay differ. The pictures are the arc reactor triangle's.

1. [Prepare](#1-prepare)
2. [Print the parts](#2-print-the-parts)
3. [Bill of materials](#3-bill-of-materials)
4. [Cut the wires](#4-cut-the-wires)
5. [Assembly](#5-assembly)

## 1. Prepare

**Tools:** a soldering iron with a fine conical or 1 mm chisel tip, thin solder (0.5 mm), flux, solder wick, a fine wire stripper with a 30 AWG (0.25 mm) slot, flush cutters, fine tweezers, a steel rule or calipers, a fine marker, UV glue with a UV torch, isopropyl alcohol and a small brush, kapton tape. A USB-C cable to test.

**Work area:** a heat proof mat, good light, a third hand or a lump of Blu Tack to hold the boards. Work on one wire at a time and tick it off in the cut list (section 4).

**Before you print:** read [`../PRINTING.md`](../PRINTING.md) and measure your speaker and battery against its section 9. The triangle keeps Omi's own fit, so nothing to change there.

## 2. Print the parts

All the files are in `export/` (STL). Print everything in **PETG** (PLA is fine for a first fit test), on a textured PEI plate, with the preset from [`../print_settings`](../print_settings). Do not rotate the parts unless the table says so.

| File | Qty | Colour | On the plate | Supports |
| --- | --- | --- | --- | --- |
| `base` | 1 | case colour | as exported | none |
| `lid_high_tolerance` (or `lid_low_tolerance`, see below) | 1 | case colour | as exported (face down) | none |
| `lid_inlay` | 1 | dark second colour | with the lid, as one object | none |
| `speaker_seal` | 1 | case colour | as exported | none |
| `wire_guide` | 1 | any (light shows the wires) | as exported, channels up | none |
| `button_seat` | 1 | any | turned over, its flat top on the plate | none |

![Every printed part, laid out](../triangle/renders/build/k1_printed.png)

* **The lid:** print `lid_high_tolerance` (0.10 mm fit) first. If it will not close without real force, print `lid_low_tolerance` (0.25 mm).
* **Two colour face:** load the lid and its inlay together as one object with two parts, one filament each (section 7 of `../PRINTING.md`), or print the lid alone and paint the recess.
* **The wire guides and the seat:** 0.12 mm layers (Bambu Studio's **0.12 mm Fine**) so the channels and holes come out round. Check each channel before wiring: a wire should press in and sit just below the top face; if one is tight, run a wire end along it once.
* **After printing:** twist a 1.2 to 1.5 mm drill by hand through the mic, LED and reset holes in the lid, clear the speaker grille with a needle, and close and open the empty case about ten times.

## 3. Bill of materials

What you buy, the same parts as Omi's own DevKit 2:

| Part | Qty | What it is for |
| --- | --- | --- |
| Seeed Studio XIAO nRF52840 Sense | 1 | the brain: Bluetooth, mic, battery charger |
| Adafruit Audio BFF for QT Py and XIAO | 1 | speaker amplifier and microSD socket |
| microSD card | 1 | goes in the BFF's socket |
| LiPo cell 502030 (5 x 20 x 30 mm, about 250 mAh) | 1 | with its protection board and two short leads |
| Micro speaker, 16 x 9 x 3 mm | 1 | with its two 60 mm leads |
| Tactile button, 4 x 4 mm | 1 | SMD, about 1.5 mm tall |
| Wire, 30 AWG solid core, 0.55 mm over the insulation (PTFE, silver plated) | 45 cm | every board to board wire, the button's leads and the jumper (335 mm cut, plus spare) |
| Kapton tape | a strip | between the battery and the guide and the boards |
| UV glue | a drop at a time | holds the wires in their channels and the button in its seat |

![The bought parts](../triangle/renders/build/k2_bought.png)

## 4. Cut the wires

Every wire has a number. Cut them all first, lay them out in order on a strip of tape with their numbers, and take them one at a time as the assembly calls for them.

| No. | From | To | Cut (mm) | Insulation (mm) | Ends |
| --- | --- | --- | --- | --- | --- |
| **W1** | GND | G | 55 | 34 | both ends through holes |
| **W2** | 3V3 | 3V | 55 | 34.5 | both ends through holes |
| **W3** | D10 | MO | 55 | 34.5 | both ends through holes |
| **W4** | D9 | MI | 55 | 34 | both ends through holes |
| **W5** | D8 | SCK | 55 | 34 | both ends through holes |
| **W6** | button leg | D4 bridge | 15 | 2.5 | 1.5 at the leg |
| **W7** | button leg | D5 bridge | 20 | 5 | 1.5 at the leg |
| **J1** | BFF 5V | BFF 3V | 25 | 5 | the jumper, on top of the BFF |

![The numbered wires, cut and stripped](../triangle/renders/build/k3_cut.png)

**How to cut a board to board wire** (the method of Omi's own Step 4; it makes every length exact):

1. Cut a piece to the **Cut** length. The spare is what you hold while stripping; you trim it off after soldering.
2. Mark the middle. From the middle, mark half the **Insulation** length each way.
3. Strip both ends back to the marks. The insulation left on is now exactly the length in the table.
4. Bend each bare end at a right angle where the insulation stops. It goes through its pad hole; the joint is made on the other side and trimmed flush.

**Button leads:** strip the given length at one end for the leg; the other end is stripped like a board wire and trimmed after soldering.

**Battery leads** are the battery's own wires. Shorten each to the **Cut** length **measured from where it leaves the battery's protection board** (under the tape), then strip the end:

| No. | Lead | Pad | Cut, from the battery (mm) | Strip (mm) |
| --- | --- | --- | --- | --- |
| **B-** | black | BAT- | 25.5 | 1 |
| **B+** | red | BAT+ | 26.5 | 1 |

The leads leave the protection board at one corner. Turn the cell so that corner is on the XIAO's side.

**Speaker leads (S1, S2)** are the speaker's own 60 mm leads, shortened: **S1** to the pin nearer the amplifier chip, 35 mm; **S2** to the other pin, 39 mm, both measured from the speaker; strip 1.5 mm. Hold the speaker where it sits in the case and check against it before you cut.

## 5. Assembly

1. **Prepare the BFF.** Cut the top off the PicoBlade connector with flush cutters, level with its pins; the lid only clears what is left.

   ![The BFF with the connector top cut off](../triangle/renders/build/s01_s0_bff.png)

2. **Join the boards.** Lay both boards face up, side by side, edges touching, and solder the six edge pairs into bridges: D0 to A0 ... D5 to SCL. Keep the bridges flat underneath; they sit over the groove down the middle of the guide.

   ![The six bridges along the joint](../triangle/renders/build/s02_s1_bridges.png)

3. **Tin the battery pads.** Turn the boards face down. Clean the two BAT pads, put flux on them and tin them.

   ![The two BAT pads on the XIAO's back](../triangle/renders/build/s03_s6_battery_pads.png)

4. **Wires into the guide.** Lay the guide on the bench, channels up. Press W1 to W5 into their channels, GND nearest the USB-C end; the bent ends stand up in the round pockets. Dot UV glue every 8 to 10 mm along each channel, clear of the pockets, and cure.

   ![W1 to W5 in the guide](../triangle/renders/build/s04_s2_wires.png)

5. **Battery leads through the guide.** Hold the guide over the boards' backs, channels toward the boards. Push **B+** and **B-** up through the guide's pocket and solder them flat onto the tinned BAT pads. **Check the + and - marks beside the XIAO's two battery pads before you solder.** Red goes to **+**. A battery the wrong way round destroys the XIAO at once. Then press each lead into its channel in the guide and glue it there, so the guide stays put when it goes on the boards. From here on the board is live: keep the iron and loose ends away from the BAT pads, and do not let the battery's bare tabs touch the boards.

   ![B+ and B- through the guide's pocket, on the BAT pads](../triangle/renders/build/s05_s3_battery_leads.png)

6. **Guide onto the boards.** Lower the guide onto the boards' backs so the ten bare ends go through their pad holes: the short straight wall at each end, across the joint, drops over the boards' ends and squares it on them, no lining up by eye. Check that it lies flat all over (if a corner rises, a wire is out of its channel), then glue the guide to the boards at its corners and cure.

   ![The guide on the boards](../triangle/renders/build/s06_s4_boards.png)

7. **Solder from the top.** Turn the boards face up. Put flux on the ten pads, solder the ten joints (2 to 3 s each) and trim flush.

   ![The ten joints](../triangle/renders/build/s07_s5_solder.png)

   ![A section through one joint](../triangle/renders/build/s07_s7_section.png)

8. **The jumper, J1.** Only now, with the ten joints done: solder **J1** on top of the BFF from its 5V hole to its 3V hole (it bridges over G, insulated). Flux the pads first.

   ![J1 on the BFF](../triangle/renders/build/s08_s8_jumper.png)

9. **Button and its leads.** Off the board, solder **W6** to a leg on one side of the button and **W7** to a leg on the other (the switch joins its two sides). Feed both leads down through the seat's two holes, put a drop of UV glue in the recess, set the button in it actuator up, square, and cure.

   ![The button glued in its seat, leads through the holes](../triangle/renders/build/s09_t1_button.png)

10. **Leads to D4 and D5.** Hold the seat just above its place and solder W6 onto the **D4** bridge and W7 onto the **D5** bridge, flux first, and trim.

   ![The two leads on the bridges](../triangle/renders/build/s10_t2_solder.png)

11. **Seat down.** Lower the seat into place: its block drops between the microSD socket and the XIAO's shield, and its plate hooks a lip over the shield's front edge and one over its back edge, so it sits in one place only, with the button right under the lid's button. Press it flush to the board and put a dot of UV glue at its corners. Cure.

   ![The seat located on the shield](../triangle/renders/build/s11_t3_seat.png)

12. **Speaker leads.** Solder **S1** to the cut connector's pin nearer the amplifier chip and **S2** to the other pin. Angle them toward the shield, glue them to the board with UV glue, run them down beside the button over the seat, and glue them again at the board's edge by the end of the shield, so they are tucked in neatly. Then clean all the flux off with isopropyl alcohol (gently near the mic hole).

   ![S1 and S2, glued down](../triangle/renders/build/s12_c0_speaker_leads.png)

13. **Test** over USB-C before you close anything: the board should start, the light show, the button respond and the speaker play.

14. **Speaker into the base,** face down on its ledge. Run a thin bead of glue round the edge of its ledge first, and keep the leads toward the boards' end.

   ![The speaker in the base](../triangle/renders/build/s14_c1_speaker.png)

15. **Close the speaker** with `speaker_seal`: seat it over the speaker, put UV glue on its corners and round its edge, seal the wire notch with a drop, and cure. The box must be airtight for good sound.

   ![The speaker closed](../triangle/renders/build/s15_c1b_cover.png)

16. **Into the base.** Put double sided tape on the battery's underside. Lower the battery, guide and boards in together, USB-C into its notch, and press the battery down onto the base.

   ![Into the base](../triangle/renders/build/s16_c2_into_base.png)

17. **Lid.** Line it up with the USB-C notch and press until it snaps in. For a permanent seal, run glue round its edge before you snap it shut and cure it with the UV torch once it is closed. Without glue, the pry notch on the side opens it.

   ![The lid going on](../triangle/renders/build/s17_c3_lid.png)

![Finished](../triangle/renders/build/c4_done.png)

## Made by

The wire paths, lengths and guides come from `tools/wire_guide/build.py`, the pictures from `tools/wire_guide/guide3d/render.mjs <design>`, and this page from `tools/wire_guide/make_docs.py`. Change a path there and all three follow.
