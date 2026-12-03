# Omi Triangle v2 plus

> **Not tested.** None of these designs has been printed, assembled or used yet. The fits, the wiring and the acoustics are checked in the model only. Treat everything here as a starting point and check it before you rely on it.

Omi's own Triangle v2 with memory enclosure, unchanged except for a snap fit lid. 47 x 42 x 13.4 mm.

![Views](renders/contact_sheet.png)

## What changes

| Added | Why |
| --- | --- |
| Four snap bumps on the base tongue (spread round the case) | the lid clicks on, no glue needed |
| Snap groove all round inside both lids | catches the bumps |
| Pry notch on the lid edge | open it again with a fingernail or spudger |
| Phone style speaker grille on the 30 degree side wall (pill recess with 17 small holes, hidden air pocket behind it) | replaces Omi's open D shaped speaker outlet, so only a tidy grille shows |

Everything else (walls, battery bay, speaker pit, board ledges, mic ring, holes) is Omi's file as it is. Build it exactly as the [Omi guide](https://github.com/BasedHardware/omi/tree/main/omi/hardware/triangle%20v2%20w%20memory) says, but skip the hot glue in Step 11.

With the lid able to come off, the microSD card is easy to reach: in the triangle the card faces up at the top of the build, so pop the lid and pull the card out.

## Speaker grille

Omi vents the speaker's front chamber (the pit under the speaker) through a D shaped tunnel, 4.8 mm wide and 1.8 mm tall, cut through the rounded bottom edge of the side wall. That tunnel is filled back in: the whole rounded bottom band of that wall panel is rebuilt as one smooth surface, so no patch or outline shows. The vent moves to a phone style grille higher up on the flat part of the same wall (the wall that faces 30 degrees, on the speaker side of the case):

![Speaker grille](renders/views/21_speaker_grille.png)

* A pill shaped recess, 8.4 x 4.0 mm and 0.3 mm deep, centred on the straight band of the wall, 5.4 mm above the bottom. It holds 17 round holes of 0.85 mm in staggered rows (1.2 mm pitch), about 9.6 mm2 in total, against about 6.4 mm2 for Omi's tunnel.
* Behind the holes a hidden air pocket (1.4 mm deep, 0.9 mm of outer skin in front, 1.6 mm of wall left behind it) joins a channel that runs through the wall into the pit. It stays clear of the speaker bay and the case interior, so nothing but the grille shows from outside.
* Omi's small round hole (1.25 mm, high on the same wall) is filled. It opened the sealed speaker back chamber to the outside right beside the front vent, which only leaks sound; Omi seals that chamber everywhere else. Drill it out with a 1.2 mm bit to restore it.
* Omi's lanyard loop (halfway up the wall, so it needed supports) is replaced by the shared lanyard tab on the print bed, in the same place: 10 mm wide, 6.5 mm out, 3 mm thick, 5.5 x 2.6 mm cord slot. The model is saved with the tab pointing +Y.

## Faceplate (arc reactor triangle)

Omi's lid already has two nested upside down triangle grooves round the button panel. They are left exactly as they are, because they let the panel flex when you press the button. Added in the same 0.6 mm wide, 0.4 mm deep grooves: a frame groove following the lid edge, and a small core triangle in the middle of the button panel.

For contrast, two bands are recessed 0.4 mm and filled by a separate dark part, `lid_inlay`: the band between the frame and Omi's outer triangle, and the button panel round the core triangle. A small ring of lid colour stays round each hole. On a multi colour printer (AMS, MMU), load the lid and `lid_inlay` together as one object and give the inlay a dark filament; they are already in the same print orientation. On a single colour printer, print the lid alone and fill the recesses with dark paint or nail varnish. Without the inlay the button panel is 0.4 mm thinner, so the button presses a little more easily.

## How the files are combined

`omi_triangle_plus.py` loads the STEP files from `omi-src/` and adds the features. The lid files are drawn upside down and turned 240 degrees relative to the base; the script finds that by matching the outlines and the USB-C gap in the lid rim to the USB-C notch in the base. In that position Omi's original snug lid already overlaps the base by 0.19 mm3 (its friction fit); with the groove the overlap is 0.01 mm3.

## Board position and lid holes

The wall with the USB-C notch runs at 30 degrees, so the XIAO sits turned to face it. Placing Seeed's XIAO model that way puts its mic, RGB LED and reset button under Omi's mic ring and two lid holes, each within 0.8 mm:

| Feature | Board model | Omi lid hole | Difference |
| --- | --- | --- | --- |
| Mic | (-3.66, 37.56) | (-4.06, 38.18) | 0.74 mm |
| RGB LED | (-18.59, 30.21) | (-18.50, 29.77) | 0.45 mm |
| Reset | (-13.68, 19.86) | (-13.37, 19.65) | 0.37 mm |

So the triangle lid already has a reset hole (press it with a SIM tool or paperclip), and no new hole is added. The XIAO model is included in the FreeCAD file as a reference. If your build shows the holes off, adjust `XIAO_E` and `XIAO_ANGLE` in the script.

## Wiring

A thin printed wire guide holds the board to board wires and the battery leads in round bottomed channels under the boards, so nothing crosses the bottom loose, and a printed seat drops in between the BFF's microSD socket and the XIAO's shield, hooks lips over the shield's front and back edges so it sits in one place only, and holds the button right under the lid's button panel (0.15 mm under the lid). [BUILD.md](BUILD.md) is the build guide: the parts to print and buy, the numbered cut list, and the assembly step by step with pictures.

## Files

* `export/base`, `lid_high_tolerance`, `lid_low_tolerance` (in Omi's print orientation), `lid_inlay` (dark second colour, same orientation as the lids), `speaker_seal` (unchanged), `wire_guide` and `button_seat` (STL, see [BUILD.md](BUILD.md)). The base now carries the speaker grille.
* `solidcraft/triangle.sc` is the design and the source of the print files (`python3 tools/solidcraft/export.py triangle` from the repo root rewrites `export/`). See [`solidcraft/README.md`](solidcraft/README.md) for what can be changed in it.
* `omi_triangle_plus.py` is the FreeCAD script the design started from, kept for reference and no longer kept in step with the `.sc` design.
