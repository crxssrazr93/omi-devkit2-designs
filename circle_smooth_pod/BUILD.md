# Build guide: Smooth pod (watch and pendant)

> **Not tested.** Nothing here has been printed or built yet. The guides, the wire paths and the lengths are checked in the model only (every wire clears the parts and the other wires, and none bends tighter than a 1 mm radius). Lay each wire in place and check it before you cut the next.

1. [Prepare](#1-prepare)
2. [Print the parts](#2-print-the-parts)
3. [Bill of materials](#3-bill-of-materials)
4. [Cut the wires](#4-cut-the-wires)
5. [Assembly](#5-assembly)
6. [Wearing it](#6-wearing-it-the-watch-and-pendant-frames)

## 1. Prepare

**Tools:** a soldering iron with a fine conical or 1 mm chisel tip, thin solder (0.5 mm), flux, solder wick, a fine wire stripper with a 30 AWG (0.25 mm) slot, flush cutters, fine tweezers, a steel rule or calipers, a fine marker, UV glue with a UV torch, isopropyl alcohol and a small brush, kapton tape, a craft knife. A USB-C cable to test.

**Work area:** a heat proof mat, good light, a third hand or a lump of Blu Tack to hold the boards. Work on one wire at a time and tick it off in the cut list (section 4).

**Before you print:** read [`../PRINTING.md`](../PRINTING.md) and measure your speaker and battery against its section 9.

## 2. Print the parts

All the files are in `export/` (STL). Print everything in **PETG** (the frames' latch springs crack in PLA), on a textured PEI plate, with the preset from [`../print_settings`](../print_settings). Do not rotate the parts unless the table says so.

| File | Qty | Colour | On the plate | Supports |
| --- | --- | --- | --- | --- |
| `base` | 1 | case colour | as exported, back down | none |
| `lid_high_tolerance` or `lid_low_tolerance` | 1 | case colour | as exported, top face down | none |
| or a faceplate lid: `lid_reactor_*` / `lid_tron_*` with its `_inlay` | 1 | lid and a dark inlay | as exported, top face down | none |
| `speaker_back_cover` | 1 | case colour | as exported | none |
| `frame_watch` | 1 | frame colour | as exported, front edge down | tree, build plate only |
| `frame_pendant` | 1 | frame colour | as exported, front edge down | tree, build plate only |
| `wire_guide_1` | 1 | any (light shows the wires) | as exported, flat | none |
| `wire_guide_2` | 1 | any | as exported, flat | none |
| `button_seat` | 1 | any | turned over, its flat top on the plate | none |

![Every printed part, laid out](renders/build/k1_printed.png)

* **The lid:** print `lid_high_tolerance` (0.10 mm fit) first. If it will not close without real force, print `lid_low_tolerance` (0.25 mm).
* **Two colour face:** load the lid and its inlay together as one object with two parts, one filament each (section 7 of `../PRINTING.md`), or print the lid alone and paint the recess.
* **The wire guides and the seat:** 0.12 mm layers (Bambu Studio's **0.12 mm Fine**) so the channels and holes come out round. Check each channel before wiring: a wire should press in and sit just below the top face; if one is tight, run a wire end along it once.
* **The frames:** turn on supports, **Tree (auto)**, **On build plate only**. Snap the trees off the loops and openings afterwards.
* **Wall loops 4, seam at the back** for the base and frames: the latch springs are then solid wall lines.
* **Test the fit first:** print the base and the pendant frame and try the twist lock (section 6) before you print the rest.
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
| Wire, 30 AWG solid core, 0.55 mm over the insulation (PTFE, silver plated) | 90 cm | every board to board wire, the button's leads and the jumper (740 mm cut, plus spare) |
| Kapton tape | a strip | between the battery and the guides |
| UV glue | a drop at a time | holds the wires in their channels and the button in its seat |
| Watch strap, 20 mm (a NATO strap threads through both loops) | 1 | for the watch frame |
| Cord, up to 3 mm thick | 1 | for the pendant frame |

![The bought parts](renders/build/k2_bought.png)

## 4. Cut the wires

Every wire has a number. Cut them all first, lay them out in order on a strip of tape with their numbers, and take them one at a time as the assembly calls for them.

| No. | From | To | Cut (mm) | Insulation (mm) | Ends |
| --- | --- | --- | --- | --- | --- |
| **W1** | D0 | A0 | 60 | 36 | both ends through holes |
| **W2** | D1 | A1 | 60 | 36 | both ends through holes |
| **W3** | D2 | A2 | 60 | 38 | both ends through holes |
| **W4** | D3 | A3 | 60 | 35.5 | both ends through holes |
| **W5** | D4 | SDA | 60 | 36 | both ends through holes |
| **W6** | D5 | SCL | 60 | 36 | both ends through holes |
| **W7** | GND | G | 60 | 36 | both ends through holes |
| **W8** | 3V3 | 3V | 60 | 36 | both ends through holes |
| **W9** | D10 | MO | 60 | 36 | both ends through holes |
| **W10** | D9 | MI | 60 | 36 | both ends through holes |
| **W11** | D8 | SCK | 60 | 36 | both ends through holes |
| **W12** | button leg | D4 hole | 30 | 14 | 1.5 at the leg |
| **W13** | button leg | D5 hole | 25 | 8.5 | 1.5 at the leg |
| **J1** | BFF 5V | BFF 3V | 25 | 5 | the jumper, on top of the BFF |

![The numbered wires, cut and stripped](renders/build/k3_cut.png)

**How to cut a board to board wire** (the method of Omi's own Step 4; it makes every length exact):

1. Cut a piece to the **Cut** length. The spare is what you hold while stripping; you trim it off after soldering.
2. Mark the middle. From the middle, mark half the **Insulation** length each way.
3. Strip both ends back to the marks. The insulation left on is now exactly the length in the table.
4. Bend each bare end at a right angle where the insulation stops. It goes through its pad hole; the joint is made on the other side and trimmed flush.

**Button leads:** strip the given length at one end for the leg; the other end is stripped like a board wire and trimmed after soldering.

**Battery leads** are the battery's own wires. Shorten each to the **Cut** length **measured from where it leaves the battery's protection board** (under the tape), then strip the end:

| No. | Lead | Pad | Cut, from the battery (mm) | Strip (mm) |
| --- | --- | --- | --- | --- |
| **B+** | red | BAT+ | 25.5 | 1 |
| **B-** | black | BAT- | 25 | 1 |

The leads leave the protection board at one corner. Turn the cell so that corner is on the speaker's side.

**Speaker leads (S1, S2)** are the speaker's own 60 mm leads, shortened: **S1** to the pin nearer the amplifier chip, 35.5 mm; **S2** to the other pin, 37 mm, both measured from the speaker; strip 1.5 mm. Hold the speaker where it sits in the case and check against it before you cut.

## 5. Assembly

The boards lie end to end, face down for most of the wiring. Every picture from below shows them that way: it is what you see on the bench with the boards turned over.

1. **Prepare the BFF.** Cut the top off its speaker connector with flush cutters, level with the pins.

   ![The BFF](renders/build/s01_p1_bff.png)

2. **Tin the battery pads.** Lay both boards face down, end to end (the XIAO's far end against the BFF). Clean the XIAO's two BAT pads, flux them and tin them.

   ![The two BAT pads](renders/build/s02_g0_pads.png)

3. **Battery leads.** Solder **B+** and **B-** flat onto the tinned BAT pads, no guides on yet. **Check the + and - marks beside the XIAO's two battery pads before you solder.** Red goes to **+**. A battery the wrong way round destroys the XIAO at once. Bend each lead along the boards to the battery side edge, the way the picture shows, and tape both aside with kapton. From here on the board is live: keep the iron and loose ends away from the BAT pads.

   ![B+ and B- on the BAT pads, bent out to the battery edge](renders/build/s03_g7_battery.png)

4. **First guide onto the boards.** Lay `wire_guide_1` on the boards' backs, its holes over the pad holes. Its short walls drop round the boards' four outer corners and along both sides at the joint, so the two boards sit square and end to end without lining them up by eye. Glue it at its corners: its pocket goes round the two battery joints and the leads stay under it. Cure.

   ![wire_guide_1 glued on the boards](renders/build/s04_g1_guide1.png)

5. **Wires W1 to W6.** Push one bent end of each through its hole, press the wire into its slot, and the other end through its hole: D0 to A0 ... D5 to SCL. Dot UV glue along each slot, clear of the holes, and cure.

   ![W1 to W6 in wire_guide_1](renders/build/s05_g2_wires1.png)

6. **Solder them.** Turn the boards over, flux the pads and solder the twelve joints of W1 to W6 from the top. Trim flush.

   ![The twelve joints](renders/build/s06_g3_solder1.png)

7. **Second guide.** Turn them face down again. Untape the battery leads. Press `wire_guide_2` onto `wire_guide_1` so **B+** and **B-** drop into their slots (they are open slots, running out at the battery side edge), and glue it there. Feed each of W7 to W11 through its hole (they rise through `wire_guide_1`'s short slots), press it into its slot and the other end through its hole. Glue them and cure. Last, press **B+** and **B-** into their slots in `wire_guide_2` and glue them too.

   ![W7 to W11, B+ and B- in wire_guide_2](renders/build/s07_g4_guide2.png)

8. **Solder them.** Turn it over, flux the pads and solder the ten joints of W7 to W11. Trim flush.

   ![The ten joints](renders/build/s08_g5_solder2.png)

   The two guides then fill the 1.3 mm between the boards and the battery:

   ![A section across both guides](renders/build/s08_g6_section.png)

9. **The jumper, J1.** Only now: solder **J1** on top of the BFF from its 5V pad to its 3V pad (its 3V end shares W8's joint). Flux first.

   ![J1 on the BFF](renders/build/s09_g8_jumper.png)

10. **Button seat.** Press the seat onto the XIAO's shield: its lips hook over the shield's front, left and right edges and its foot stands on the board.

   ![The seat on the shield](renders/build/s10_b1_seat.png)

11. **Button and its leads.** Off the board, solder **W12** to a leg on one side of the button and **W13** to a leg on the other (the switch joins its two sides). Lay the leads along the seat's two grooves and down into D4 and D5 (beside W5 and W6's ends), put a drop of UV glue in the recess, set the button in it actuator up, and cure.

   ![The button and its leads in the seat](renders/build/s11_b2_button.png)

12. **Leads to the board.** Solder W12 into D4 and W13 into D5, and trim.

   ![The two joints](renders/build/s12_b3_solder.png)

13. **Speaker.** The leads run from the notch in the speaker box (under the lid) round the box's end, up beside the XIAO, and through the two grooves in the seat's wing over the BFF's left end: **S1** in the groove nearer the XIAO, **S2** in the other. From the wing they cross the cut connector and come down onto its pins from the far side: solder S1 to the pin nearer the amplifier chip and S2 to the other. Glue them in the grooves. The wing stays clear of the XIAO's microphone: keep glue off it. Clean the flux off with isopropyl alcohol.

   ![S1 and S2 on the connector's pins](renders/build/s13_c0_speaker_leads.png)

14. **Test** over USB-C before you close anything.

15. **Speaker into its box.** The box hangs under the lid: turn the lid over and put the speaker in, its face toward the lid and its leads out through the notch in the box's side. A duct in the box carries the sound sideways to the grille in the base's wall.

   ![The speaker going into the box under the lid](renders/build/s15_c1_speaker.png)

16. **Close the speaker:** glue `speaker_back_cover` over the speaker, UV glue at its corners and round its edge, and seal the lead notch with a drop. Cure. The box must be airtight for good sound.

   ![The speaker closed](renders/build/s16_c1b_cover.png)

17. **Into the base.** One layer of kapton on the battery, double sided tape under it, the battery under `wire_guide_2`, and lower the whole stack in, USB-C to its opening.

   ![Into the base](renders/build/s17_c2_into_base.png)

18. **Lid.** Fold the lid over the base, speaker side down, and press it on until it clicks. Press its centre: the button should click then, and not before. For a permanent seal, glue the edge before you press it on and cure it with the UV torch.

   ![The lid going on](renders/build/s18_c3_lid.png)

   ![Done: the speaker grille in the side wall](renders/build/c4_grille.png)

## 6. Wearing it: the watch and pendant frames

**First use:** each latch spring is printed with a tiny tie. Push the pod's latch tooth in firmly with a fingernail until the tie gives, and press the frame's release button firmly once with the pod out. Trim any stub with a craft knife.

**Strap or cord:** thread a 20 mm strap through the watch frame's two loops, or a cord (up to 3 mm) through the pendant frame's loop.

**Put the pod in:**

1. Hold the pod face up over the frame and line its three lugs up with the frame's three notches (they are spaced unevenly, so it fits one way only).

   ![Lugs over the notches](renders/build/sA_m1_watch_drop.png)

2. Drop it in and turn it **anticlockwise** (seen from the front) about 20 degrees until it clicks. You do not touch the button.

   ![Turn it in](renders/build/sB_m2_watch_turn.png)

   ![Locked; the release button](renders/build/sC_m3_watch_locked.png)

**Take it out:**

1. Take the watch off (or hold the pendant frame).
2. **Press and hold the release button**, turn the pod **clockwise** about 20 degrees (you only need to hold it for the first millimetre or two), and lift it out the front.

   ![Press, turn, lift](renders/build/sD_m4_release.png)

The pendant frame works the same way. The USB-C port, the speaker grille and the microSD slot stay open in both frames, so you can charge it and change the card without taking it out.

   ![In the pendant frame](renders/build/m5_pendant.png)

## Made by

The wire paths, lengths and guides come from `tools/wire_guide/build.py`, the pictures from `tools/wire_guide/guide3d/render.mjs <design>`, and this page from `tools/wire_guide/make_docs.py`. Change a path there and all three follow.
