# Omi DK2 Circle

> **Not tested.** None of these designs has been printed, assembled or used yet. The fits, the wiring and the acoustics are checked in the model only. Treat everything here as a starting point and check it before you rely on it.

A round enclosure for the [Omi Triangle v2 with memory](https://github.com/BasedHardware/omi/tree/main/omi/hardware/triangle%20v2%20w%20memory) build. It uses exactly the same parts.

| | Triangle v2 | Circle |
| --- | --- | --- |
| Footprint | 47 x 42 mm | 43.5 mm diameter |
| Thickness | 13.4 mm | 15.5 mm |
| Board layout | XIAO and Audio BFF side by side | Audio BFF folded under the XIAO |

## Why the boards are stacked

In the triangle build the two boards lie flat next to each other. The pads on their touching edges are soldered directly, and the far edges are joined by five 34 mm wires. That arrangement is really the Audio BFF backpack unfolded like a book.

A circle cannot hold the flat 36 x 21 mm pair well. The USB-C port sits 9 mm off centre on that pair, so on a round wall it ends up 4 to 8 mm inside the shell. Fold the BFF back under the XIAO (back to back) and the stack is only 17.8 x 21 mm with the USB-C port on the centre line, pointing straight out through the wall. Every pin still lines up, because folding is what the original layout undoes.

## Starting point: the triangle v2 model

All vertical numbers come from measuring the triangle v2 STEP files, which are known to fit the parts:

| Feature | Triangle v2 | Circle |
| --- | --- | --- |
| Floor | 0.6 | 0.8 (stronger under the battery) |
| Battery bay | 0.6 to 5.6 | 0.8 to 6.0 (0.2 mm room for the cell to swell with age) |
| XIAO board bottom | 7.6 (support ledges) | 9.9 (on top of the folded BFF) |
| USB-C notch bottom | board bottom + 1.3 | board bottom + 1.3 |
| Lid underside | board bottom + 4.6 | board bottom + 4.6 |
| Lid skin / rim / tongue | 1.0 / 1.5 / 1.3 | same |
| Wall (tongue + fit + rim) | about 2.0 | 1.95 |

The only added height is the BFF layer (SD socket 1.45, PCB 1.57) plus a 0.8 mm gap for the battery wires, minus the 2.0 mm wire gap the triangle needed under its side by side boards. The thicker floor and the swelling room add 0.4 mm. That is why the circle is 2.1 mm thicker.

## Component models

`parts/` holds the official board models, used for the fit checks and renders:

* `xiao_nrf52840_v15.step` from Seeed's [XIAO nRF52840 Sense wiki](https://wiki.seeedstudio.com/XIAO_BLE/) (3D model download)
* `audio_bff_5769.step` from [Adafruit_CAD_Parts](https://github.com/adafruit/Adafruit_CAD_Parts/tree/main/5769%20Audio%20BFF)

They confirmed the stack: BFF board 1.57 mm, SD socket 1.45 mm, XIAO 4.21 mm from board bottom to the top of the USB-C. The battery, speaker and button are simplified models built in the script.

## Files

* `solidcraft/circle.sc` is the design and the source of the print files. Change its parameters in [SolidCraft](https://github.com/tangency-labs/solidcraft), then run `python3 tools/solidcraft/export.py circle` from the repo root to rewrite `export/`. See [`solidcraft/README.md`](solidcraft/README.md) for the parameters.
* `omi_circle.py` is the FreeCAD script the design started from, and `omi_circle.FCStd` its FreeCAD model with reference blocks for the battery, boards, speaker, button and SD card. Both are kept for reference and are no longer kept in step with the `.sc` design.
* `export/base.step|stl`
* `export/lid_high_tolerance.step|stl` (0.10 mm fit, friction fit)
* `export/lid_low_tolerance.step|stl` (0.25 mm fit, glue in place)
* `export/speaker_back_cover.step|stl` (closes the speaker box, like the triangle "speaker seal")

The STL lids are already flipped so the top face goes on the print bed. Print the base with the floor on the bed. Neither part needs supports. The original Bambu profile (0.16 mm Optimal) is a good starting point. Print both lids, as recommended for the triangle.

## Measure before printing

Only a few values are not taken from the triangle. Check them with calipers on your parts, change the parameters in `solidcraft/circle.sc`, and export the print files again.

* `stack_gap`: space between the two board backs for the battery wires
* `bat_t`, `bat_swell`: battery thickness and the room left for it to swell
* Nothing else: the mic, reset button and LED positions come from Seeed's XIAO model

Everything else is inherited from the triangle.

A cheap way to check the fit is to print only the base with a 0.3 mm layer height and dry fit the battery and board stack.

## Board assembly

![Board assembly](docs/board_assembly.png)

The circuit is identical to the triangle v2. Only the way the two boards are joined changes: instead of lying flat side by side, the Audio BFF is folded face down under the XIAO and the pads are joined with short vertical wire links. Do not solder the edges flat first, because folding would crack those joints.

Pin map (XIAO pin over BFF pin once stacked):

| Edge | Links |
| --- | --- |
| Joined edge (6) | D0 over A0, D1 over A1, D2 over A2, D3 over A3, D4 over SDA, D5 over SCL |
| Far edge (5) | GND over G, 3V3 over 3V, D10 over MO, D9 over MI, D8 over SCK |
| Not linked between boards | XIAO 5V, XIAO D7, BFF RX, and the D6 / TX pair (the button legs go on the SDA-D4 and SCL-D5 links, as in the original Step 3) |
| On the BFF | Short jumper from 5V to 3V, as in the current triangle guide |

This is read from the triangle circuit diagram and photos ("top 6 pins" on the joined edge, five long wires on the far edge). Compare it with `pics/circuit.jpg` in the Omi repo before soldering.

Steps:

1. **Prepare the BFF** (triangle Step 1). Cut the top off the PicoBlade connector. Solder the 5V to 3V jumper. Solder the speaker wires to the speaker pads now, leaving about 45 mm. These pads end up on the underside of the stack.
2. **Prepare the XIAO** (triangle Step 6, done early). Solder the battery to the BAT+ (red) and BAT- (black) pads on the XIAO underside. Lay both wires flat along the back so they leave the board at a side edge. Leave them long and trim at fitting.
3. **Insulate.** Put one layer of kapton tape over the XIAO back (covering the battery joints) and over the BFF back.
4. **Stack.** Place the BFF face down. Place the XIAO face up on top of it with the USB-C end over the PicoBlade end. The XIAO D0 to D6 row should sit over the BFF A0 to TX row, and the XIAO 5V to D7 row over the BFF 5V to RX row. Hold the two together with a small clamp or a dot of thin double sided tape. The gap between the two backs should be about 0.8 mm, just the wires and tape. Use thin (30 AWG or thinner) battery wire if yours is thicker.
5. **Link the pads.** Cut 11 pieces of the solid core wire, about 4 mm each, and strip them fully. Lay one in each pair of lined up half holes and solder it at the XIAO pad and at the BFF pad. Do the 6 joined edge links first, then the 5 far edge links.
6. **Button** (triangle Step 3). Glue the button on the XIAO shield next to the joined edge, exactly as in the original photos. Solder one leg to the SDA-D4 link and the other to the SCL-D5 link (the DevKit firmware drives D4 high and reads the button on D5).
7. **Check.** With a multimeter, check each link for continuity to its partner and for no short to its neighbours. Clean off flux (triangle Step 7).
8. **Test before closing.** Power it over USB-C, flash or run the firmware, and check Bluetooth, the mic, the speaker and the SD card.

## Fitting into the case

1. Drop the battery between the floor ribs (long side across the case, PCM end towards the open side) and tape it down. The ribs stop it sliding.
2. Tape the board stack on top of the battery with the USB-C in the wall notch. Tuck the battery wires down beside the battery.
3. Insert the microSD card through the slot (see below).
4. **Speaker** (triangle Step 9). The speaker sits in a closed box under the lid. Lay the wires in the small notch at the bottom edge of the box wall (no threading), peel the adhesive rim and press the speaker, port side up, into the box so the rim seals all round on the seat. Glue the back cover onto the box with cyanoacrylate around the whole edge, then fill what is left of the wire notch with a drop of glue. Both must be airtight. Keep the side grille clear of glue.
5. **Mic** (triangle Step 10). Same as the original. The ring under the lid mic hole has the same height above the board as on the triangle, so the single foam layer seals the same way.
6. **Close** (triangle Step 11). Line the lid up with the USB-C notch and press until the four snap bumps click into the groove inside the lid rim. To open it again, put a fingernail or spudger in the pry notch on the side and lift. If the snug lid does not fit, use the low tolerance lid with small dots of hot glue (its snaps are only light).

## microSD access slot

The triangle has no way to reach the card once the lid is on. The circle has a 12.6 x 1.9 mm slot in the wall opposite the USB-C port. It sits on the straight part of the side, above where the bottom edge starts to curve, so it reads as a clean horizontal slot. Its mouth is flared at 45 degrees (1.2 mm all round) so a card, a nail or a tool finds the slot easily. A ramp level with the battery top guides the card from the slot to the BFF socket, which faces down after folding.

The socket sits about 11 mm inside the wall, so the card ends up recessed in a short tunnel. A fingernail cannot reach that far, so either push and pull it with tweezers or a thin strip of plastic, or stick a small tab of tape on the card's end before inserting it and pull it out by the tab. The slot also lets in some sound and dust, so cover it with a piece of tape if that matters.

## Lid openings

| Opening | Position | Notes |
| --- | --- | --- |
| Mic | over the XIAO mic (Seeed model) | 1.5 mm hole, as on the triangle, with a ring under it pressing the foam gasket onto the mic |
| Reset | over the XIAO reset button | 1.2 mm pin hole with a short guide tube; press with a SIM tool or paperclip (about 3.9 mm deep) |
| LEDs | over the RGB user LED and the charge LED | two 1.5 mm holes |
| Button | flex ring over the glued button | no hole, the lid flexes |
| Speaker | phone style hole grille on the side wall, above the microSD slot | see below, no holes in the face |

The mic uses a single small port, like the triangle, not a grille. A sealed single port with a foam gasket is what keeps case noise and speaker sound away from a MEMS mic; a multi-hole grille would let in more wind noise and dust. If dust is a concern, stick a small acoustic mesh or vent membrane over the hole on the inside.

## Sound isolation (speaker and mic)

Why the triangle has a speaker chamber: a speaker pushes air out of its front and back at the same time, in opposite directions. If both sides open into the same air, the two waves largely cancel, so the sound is quiet, thin and distorted (an "acoustic short circuit"). Sealing the back side and giving the front its own path to the outside fixes that. The chamber also keeps speaker sound and vibration out of the case, where the mic is. The circle has its own version of it.

The circle copies the triangle v2 speaker chamber principle: two sealed chambers, and the speaker sound leaves through the side, never through the face that has the mic.

How the triangle does it (measured from its STEP file and build photos): the speaker sits face down on a ledge 5.2 mm above the floor. The pit under it is the front chamber, which vents only through a thin slit (about 0.75 mm tall) at the bottom of the side wall. The "speaker seal" plate glued on top closes the back chamber, and the wire inlet is glued shut.

The circle cannot use a floor pit, because the battery and the SD ramp sit under the speaker. Instead the box hangs from the lid:

* **Front chamber.** The speaker faces up. Its adhesive rim seals against a continuous 0.6 mm seat in the box. Above the seat, a 1.0 mm duct runs out over the base wall and turns down into a hidden air pocket inside the wall (between 1.15 mm of wall on the inside and 0.9 mm on the outside). The pocket opens through a phone style grille on the straight part of the side wall, just above the microSD slot: a 10.4 x 2.8 mm pill recess with thirteen 0.9 mm holes in two staggered rows. Nothing sticks out of the rounded lid edge. The grille is the only way out for the sound.
* **Back chamber.** About 260 mm3 behind the speaker, closed by the printed `speaker_back_cover`. The wires leave through a notch the cover closes; seal it with a drop of glue.
* **Mic.** It stays on the face (lid hole with the foam gasket ring). The lid has no speaker holes any more.

The model was checked by computing the air spaces: with the wire notch glued, the back chamber is a closed pocket, and the front chamber connects only to the outside through the grille (the model checks the air path is open from the chamber to the holes). With the lanyard tab at the battery end, the grille faces sideways when the device hangs (it used to face up).

The speaker body is still about 5 mm from the mic, as in the triangle. Isolation depends on the rim seal, the back cover glue and the mic gasket being airtight.

![Speaker chamber section](docs/acoustic_combined.png)

## Faceplate (arc reactor) and edges

The lid top carries an arc reactor style face: an outer ring with 24 segments, an inner ring, a large upside down triangle with its corners on the inner ring, and a small core triangle in the middle. The large triangle groove is 0.5 mm deep and replaces the small ring round the button: the button sits inside it, so the whole triangle is the flex panel you press. Everything else is 0.4 mm deep, and every line that meets a hole ends at a ring groove round it (the two LEDs share one capsule ring). The rings are 0.5 mm deep and no line crosses them, so each stays one clean band. The triangles point away from the lanyard tab, so they point down when worn. A separate dark part, `lid_inlay`, fills two recessed areas for contrast: the segmented band and the big triangle round the core. Print it with the lid on a multi colour printer, or fill the recesses with paint.

Both edges print without supports. The bottom edge curves in 3 mm over 5.5 mm of height and the lid edge is a quarter round, and in both the last part next to the print bed is a straight 45 degree line instead of a flat overhang (a teardrop edge). A deeper pebble curve is not possible without supports: the battery corners sit 18.2 mm from the centre right at the floor. Inside, the floor follows the curve, keeping the wall at least 0.8 mm.

## Improvements over the triangle

| Change | Why |
| --- | --- |
| microSD slot | swap the card without opening the case |
| Short vertical board links | no 34 mm wires, no flexing flat joints |
| Floor 0.8 mm instead of 0.6 | four printed layers between the battery and the outside |
| 0.2 mm battery swelling room | LiPo pouches grow slightly with age |
| Floor ribs round the battery | the cell cannot slide or rub its PCM corner |
| Speaker wire notch instead of a hole | easier to wire, the back cover closes it, less chance of an air leak |
| Snap fit lid (4 bumps) and pry notch | opens again for repair or a new battery, no glue needed |
| Lanyard tab | the shared tab (10 x 6.5 x 3 mm, 5.5 x 2.6 mm slot, 2 mm wall all round, on the print bed), pointing +Y in the files |
| Reset pin hole, both LED holes | reset and see charge state with the lid on |
| Soft edges (1 mm wider, 43.5 mm) | the base curves in over 5.5 mm up the side and the lid is one quarter round, both printable without supports. Inside, the base follows the curve so the wall stays at least 0.8 mm |

## Known risks

* The stacked build is not tested on real hardware yet. Check the radio and audio first with the lid off.
* The battery diagonal is only 0.2 mm inside the cavity. Oversized cells will not fit, so measure yours.
* The XIAO antenna now has the folded BFF and the battery close underneath it. Compare Bluetooth range against the boards lying flat before closing the case.
* The snap bumps stand 0.2 mm proud of the high tolerance rim. If the lid will not click on, sand the bumps lightly.
* The speaker and mic are close together. Isolation depends on the speaker box and mic gasket being airtight.
