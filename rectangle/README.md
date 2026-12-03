# Omi DK2 Rectangle (thin)

> **Not tested.** None of these designs has been printed, assembled or used yet. The fits, the wiring and the acoustics are checked in the model only. Treat everything here as a starting point and check it before you rely on it.

40.5 x 60.3 x 7.4 mm (66.8 mm long with the lanyard tab). Same parts as the Omi Triangle v2 with memory. Both long edges (under the base and round the lid top) print without supports: where each round meets the print bed it turns into a 45 degree line.

There is also a longer version for a bigger battery (502040, about 1.6 times the battery life) in `../rectangle_502040`. It is built from this same script.

![Views](renders/contact_sheet.png)

## Why it is thin

The triangle and the circle both put the battery under the boards, so their thickness is battery plus boards. Here the battery sits beside the boards, so the case is only as thick as the tallest single part: the XIAO with its USB-C (4.2 mm above its board), plus floor, wire gap and lid.

| Layer | z (mm) |
| --- | --- |
| Floor | 0 to 0.8 |
| Wire gap under the boards | 0.8 to 1.8 |
| Boards (both flat) | from 1.8 |
| Lid underside (board + 4.6, as the triangle) | 6.4 |
| Top | 7.4 |
| Battery (beside) | 0.8 to 5.8, plus 0.2 swelling room |

## Layout

* **Boards**: XIAO and Audio BFF lie flat and are joined edge to edge exactly as in the triangle guide (Steps 1 to 7). The USB-C points out of the short wall.
* **Battery**: in the column under the XIAO, held by floor ribs, protection board end towards the boards so the wires reach the XIAO back pads.
* **microSD door (on the back)**: the top stays one clean piece. In the back, under the empty lane next to the card, a small drawer door (14 x 16 mm) slides out of the side wall. Put your thumb on the grip grooves and slide it out; it clicks shut on a small detent. With it open, the end of the card is right there: push it in if the socket is push to eject, or slide it out with a nail if it is push pull, and it drops out through the opening. Inside, two rails with grooves hold the door's edges so it cannot fall out or be pushed in. The model checks that the door slides all the way out without catching (only the detent rubs), and that the card can slide 13 mm without touching anything.
* **Speaker chamber** (same idea as the triangle): the speaker sits face down on a ledge over a 1.0 mm pit. The pit is the front chamber and vents only through a phone style grille on the end wall: a 7.4 x 2.4 mm pill recess with nine 0.8 mm holes in two staggered rows. A hidden air pocket inside the wall joins the grille to the pit, so nothing but the grille shows. A printed seal plate closes the back chamber; the wires leave through a notch under the plate. Seal it with a drop of glue.
* **Mic**: 27 mm from the speaker, with the foam gasket ring under the lid hole.
* **Antenna**: nothing metal underneath the XIAO.

## Faceplate

A spider web is cut into the lid top as grooves 0.6 mm wide and 0.4 mm deep. The button's flex ring is the hub: 16 spokes run out from it, and 9 rings of threads bow in towards the hub like a real web. Every line ends in another groove: a frame runs round the flat top, the mic and reset holes each have a ring, and the frame curves round the two LED holes (they sit too close to the edge for a ring of their own), so no line just stops. Change `WEB_SPOKES`, `WEB_RINGS` or `WEB_SAG` in `tools/solidcraft/rect_build.py` (the generator that writes `solidcraft/rectangle.sc`) to change the look, or `web_hole_r` in the design. To make it stand out, a separate black part, `lid_inlay`, fills the web grooves (frame, threads, spokes and hole rings). On a multi colour printer (AMS, MMU), load the lid and `lid_inlay` together as one object and give the inlay black filament; they are already in the same print orientation (top face down), so the inlay is just the first two layers. On a single colour printer, print the lid alone and fill the grooves with black paint or a paint marker. The button's flex ring is left open so the lid still flexes there.

## Wiring

A thin printed wire guide holds the board to board wires and the battery leads in round bottomed channels under the boards (it lies between the base's board rails and the boards rest on it), so nothing crosses the bottom loose. A printed `button_seat` locates the button: it drops in between the BFF's microSD socket and the XIAO's shield, and lips over the shield's front and back edges hold it in one place, so the button sits right under the lid's flex ring; the button's leads run in its grooves and down to the D4 and D5 bridges. [BUILD.md](BUILD.md) has the cut list (every wire's cut length and how much to strip) and the assembly, step by step.

## Files

* `solidcraft/rectangle.sc` is the design and the source of the print files. Change its parameters in [SolidCraft](https://github.com/tangency-labs/solidcraft), then run `python3 tools/solidcraft/export.py rectangle` from the repo root to rewrite `export/`. See [`solidcraft/README.md`](solidcraft/README.md) for the parameters.
* `omi_rect.py` is the FreeCAD script the design started from, kept for reference and no longer kept in step with the `.sc` design.
* `export/base`, `lid_high_tolerance`, `lid_low_tolerance`, `speaker_back_cover`, `sd_door`, `lid_inlay` (STEP and STL; lids and the inlay are flipped for printing; the door prints as it is, outside face on the bed), `wire_guide` (STL, prints as it is) and `button_seat` (STL, flat top on the plate).

## Assembly differences from the triangle guide

1. Cut the top off the PicoBlade connector (triangle Step 1). The lid is only 4.6 mm above the boards, as in the triangle.
2. Wire the boards on the wire guide ([BUILD.md](BUILD.md)): it fills the 1.0 mm gap under the boards, and the battery leads come in through a gap in the far XIAO rail.
3. Press the speaker face down onto its ledge, glue the seal plate on, glue the wire notch.
4. Lay the guide between the rails and the boards on it, USB-C in the notch. Put the battery in its column.
5. Snap the lid on (four bumps). To open, use the pry notch on the side.
6. Slide the microSD door into its slot in the side wall, grip grooves outwards, until it clicks.

## Measure when the parts arrive

`wire_gap` (battery wire thickness), the battery size (`bat_l`), the PicoBlade height after trimming, and whether the microSD socket is push to eject (the door suits both kinds). If the door slides too stiffly or rattles, change `proud` (the click bump) or `c` (the door's clearance). Change them in `solidcraft/rectangle.sc` and export again (`python3 tools/solidcraft/export.py rectangle`).
