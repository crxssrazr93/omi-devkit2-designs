# Circle, Tron Legacy faceplate (alternative)

> **Not tested.** None of these designs has been printed, assembled or used yet. The fits, the wiring and the acoustics are checked in the model only. Treat everything here as a starting point and check it before you rely on it.

The same round case as `../circle`, with a faceplate in the style of the Tron Legacy identity disc instead of the arc reactor.

![Faceplates](../compare/faceplates.png)

![Views](renders/contact_sheet.png)

## The faceplate

The lights are the case colour left standing in a dark inlay:

* an outer light ring near the edge
* an inner light ring, split at the top (the side the lanyard tab is on, so it is up when worn)
* two straight lines on each side running up and down between the rings, and a thin circle round the dark centre

The button's flex groove runs along the middle of the inner light ring, so the lid still flexes over the button (it stops at the split; the small bridge there makes no real difference to the press). Every hole is exactly where it is in `../circle` (mic, the two LEDs, reset), each with a rim of case colour.

With a white case the lights are white on black. The inverted colours (black case, white inlay) work too; see `../compare/showcase/inverted/`.

## Printing

Print it like `../circle`. On a multi colour printer (AMS, MMU), load the lid and `lid_inlay` together as one object and give the inlay the second filament; the inlay is the top 0.4 mm of the lid. On a single colour printer, see the two colour section of `../PRINTING.md` (one filament swap gives the pattern).

## Files

* `solidcraft/circle_tron.sc` is the design and the source of the print files (`python3 tools/solidcraft/export.py circle_tron` from the repo root rewrites `export/`).
* `export/` holds the print files: `base`, `lid_high_tolerance`, `lid_low_tolerance`, `speaker_back_cover`, `lid_inlay` (STEP and STL, lids already turned top face down). Only the lid and the inlay differ from `../circle`.
* `build.py` and `omi_circle_tron.FCStd` are the FreeCAD script and model this version started from, kept for reference and no longer kept in step with the `.sc` design.

The faceplate is drawn for this case from scratch, inspired by the disc's look; no geometry from other models is used.
