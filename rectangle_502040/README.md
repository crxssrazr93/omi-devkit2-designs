# Rectangle, 502040 battery (alternative)

> **Not tested.** None of these designs has been printed, assembled or used yet. The fits, the wiring and the acoustics are checked in the model only. Treat everything here as a starting point and check it before you rely on it.

The same thin rectangle as `../rectangle`, built around a 502040 LiPo (5.0 x 20 x 40 mm, typically 400 to 500 mAh) instead of the 502030 (about 250 to 300 mAh). That is roughly 1.6 times the battery life.

![Views](renders/contact_sheet.png)

## What changes

| | Rectangle (502030) | This version (502040) |
| --- | --- | --- |
| Outside | 40.5 x 60.3 x 7.4 mm | 40.5 x 70.3 x 7.4 mm |
| Battery | 502030, 30.5 mm with the protection board | 502040, 40.5 mm with the protection board |
| Layout | boards at the USB end, battery and speaker below | the same; the battery and the speaker chamber move 10 mm further down |

Everything else is identical: the thickness, the spider web faceplate with its black inlay, the microSD door in the back, the phone style speaker grille in the end wall, the snap fit lid and the lanyard tab. Assembly is the same as in `../rectangle/README.md`.

Measure the actual battery before printing. 502040 cells vary by about 1 mm in length depending on the protection board; if yours is longer than 40.5 mm, change `bat_l` in `solidcraft/rectangle_502040.sc` and export again (`python3 tools/solidcraft/export.py rectangle_502040`).

## Wiring

A thin printed wire guide holds the board to board wires and the battery leads in round bottomed channels under the boards (it lies between the base's board rails and the boards rest on it), so nothing crosses the bottom loose. A printed `button_seat` locates the button: it drops in between the BFF's microSD socket and the XIAO's shield, and lips over the shield's front and back edges hold it in one place, so the button sits right under the lid's flex ring; the button's leads run in its grooves and down to the D4 and D5 bridges. [BUILD.md](BUILD.md) has the cut list (every wire's cut length and how much to strip) and the assembly, step by step.

## Files

* `solidcraft/rectangle_502040.sc` is the design and the source of the print files (`python3 tools/solidcraft/export.py rectangle_502040` from the repo root rewrites `export/`).
* `export/` holds the print files: `base`, `lid_high_tolerance`, `lid_low_tolerance`, `speaker_back_cover`, `sd_door`, `lid_inlay` (black web inlay; STEP and STL, lids already turned top face down), `wire_guide` and `button_seat` (STL).
* `build.py` and `omi_rect_502040.FCStd` are the FreeCAD script and model this version started from, kept for reference and no longer kept in step with the `.sc` design.
