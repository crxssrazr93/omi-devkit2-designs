# Omi DK2 enclosures: three options

> **Not tested.** None of these designs has been printed, assembled or used yet. The fits, the wiring and the acoustics are checked in the model only. Treat everything here as a starting point and check it before you rely on it.

All three hold the same parts as the Omi Triangle v2 with memory (XIAO nRF52840 Sense, Adafruit Audio BFF, 502030 LiPo, 16 x 9 speaker, button).

![Comparison](comparison.png)

Inside each case, lid off, with the microSD card inserted and removed. The XIAO and the Audio BFF are the makers' own 3D models in their own colours (USB-C, shield, chips, connectors, microSD socket), placed exactly as each design places them. The battery, speaker, button and card are simple blocks with the colours in the legend. The triangle file only models the XIAO, so there its battery, speaker and Audio BFF are placed from Omi's build photos and fitted to its base (approximate):

![Components, card in](components_sd_in.png)

![Components, card out](components_sd_out.png)

The images are made by `render_compare.py` (in the FreeCAD GUI) and `composite.py` (plain Python with Pillow).

There is also a fourth option, **Rectangle (502040)** in `rectangle_502040/`: the rectangle 10 mm longer (40.5 x 70.3 x 7.4 mm) to take a 502040 battery, about 1.6 times the battery life. Everything else matches the rectangle column below.

| | Triangle v2 plus | Circle | Rectangle |
| --- | --- | --- | --- |
| Folder | `triangle/` | `circle/` | `rectangle/` |
| Size | 47 x 42 mm | 43.5 mm diameter | 40.5 x 60.3 mm (66.8 with the tab) |
| Thickness | 13.4 mm | 15.5 mm | 7.4 mm |
| Volume (approx.) | 19 cm3 | 22 cm3 | 18 cm3 |
| Board layout | flat, side by side | BFF folded under the XIAO | flat, side by side |
| Battery | under the boards | under the boards | beside the boards |
| Board joining | original guide (long wires) | 11 short vertical links | original guide (edge to edge) |
| Lid | snap fit, pry notch | snap fit, pry notch | snap fit, pry notch |
| Faceplate | edge frame and core triangle round Omi's own grooves, dark inlay bands | arc reactor face: segmented ring, triangle (also the button flex groove), core triangle, dark inlay band and triangle | spider web centred on the button |
| microSD | pop the lid off | slot in the side wall with a flared mouth (tweezers or a tape pull tab) | sliding door in the back with grip grooves (top stays clean) |
| Reset hole | yes (Omi's, confirmed against the board model) | yes | yes |
| LED holes | RGB LED (Omi's) | RGB and charge LED | RGB and charge LED |
| Speaker | original chamber, port in the side | two sealed chambers, phone style side grille | triangle style pit, phone style end grille |
| Mic to speaker | about 5 mm | about 5 mm | 27 mm |
| Antenna | battery below | folded BFF and battery close below | nothing below (best) |
| Status | Omi's proven body plus snaps | new body | new body |

## Which to pick

* **Rectangle** if thin matters most. Half the thickness of the others, mic and speaker far apart, and the antenna has nothing under it. The cost is a longer footprint, about the size of a car key fob.
* **Triangle v2 plus** if you want the least risk. The body is Omi's tested design; only snap bumps, a snap groove and a pry notch are added.
* **Circle** if you want the smallest outline and a round look. It is the thickest, and the folded board stack is the least tested idea of the three.

## Consumer features common to all three

* Snap fit lid with four bumps and a groove, plus a pry notch, so no glue is needed and the case opens for repairs or a new battery.
* Rounded edges top and bottom (the circle's are the softest, and print without supports).
* Lanyard tab. The lanyard tab is the same on every design: 10 mm wide, 6.5 mm out from the wall, 3 mm thick, flat on the print bed (no supports), with rounded top edges and a 5.5 x 2.6 mm cord slot with 2 mm of wall all round. In the FreeCAD files and the exports, every design is turned so the tab points +Y (north).
* Sealed speaker chambers with the sound leaving through the side, never through the face with the mic.
* Foam gasket ring over the mic.

## Fine tuning once the parts arrive

Measure these on the real parts and change the values in each script:

* Battery size (all three), including the protection board end.
* Thickness of the battery wires between the boards (`STACK_GAP` in the circle, `WIRE_GAP` in the rectangle).
* Height of the PicoBlade connector after cutting its top off (rectangle).
* Snap fit: if a lid will not click on, sand the bumps lightly; if it is loose, print the bumps 0.1 mm prouder (`SNAP_PROUD`).

Print a base at a coarse layer height first and dry fit the parts before printing the final set.

## Showcase renders

`showcase/` holds product style shots of every design (`render_showcase.py`, run in the FreeCAD GUI after the builds). For each design there is a sheet (`<design>_sheet.png`) and the single images:

| File | View |
| --- | --- |
| `<design>_1_closed.png` | closed case, three quarter view |
| `<design>_2_open.png` | lid off, with the parts inside |
| `<design>_3_exploded.png` | vertical exploded stack: base, battery, speaker, boards, lid, inlay |
| `<design>_4_exploded_line.png` | the same parts laid out in a line, on a dark background |
| `<design>_5_exploded_shell.png` | the printed parts only, exploded |

The XIAO and the Audio BFF use the makers' own models and colours. On the triangle, the battery, speaker and Audio BFF positions are approximate (see above).

## Faceplates and inverted colours

`faceplates.png` shows every design closed, in a white case with a black inlay and inverted (black case, white inlay). The circle and the triangle each have a second faceplate in its own folder: `../circle_tron` (Tron Legacy disc style) and `../triangle_tron` (Tron Ares disc style). Their shots are in `showcase/` with the others (`circle_tron_*`, `triangle_tron_*`). Running `render_showcase.py` with `SHOWCASE_INVERT=1` in the environment writes the inverted set to `showcase/inverted/`; `faceplates.py` then builds the overview.

## Real colours

`part_colours.py` holds the colour rules for every component, checked against the product photos: the Seeed XIAO nRF52840 (black board, gold pads, steel shield with the white label, steel USB-C, blue chip antenna) and the Adafruit Audio BFF (black board, gold pads, steel microSD socket, cream JST connector; Adafruit's own file has it olive with a grey connector). The XIAO's pin headers are left out, since the build solders wires instead. The battery, speaker, button and card are built up like the real parts. The comparison, the showcase and the per design sheets all use these rules.

`colour_models.py` (run in the FreeCAD GUI after the builds) stores the same coloured components in every design's FreeCAD file as the group `components_coloured`, and colours the printed parts. The plain `components_reference` group stays for the fit checks and is hidden.
