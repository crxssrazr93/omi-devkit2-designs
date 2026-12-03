# Triangle v2 plus, Tron Ares faceplate (alternative)

> **Not tested.** None of these designs has been printed, assembled or used yet. The fits, the wiring and the acoustics are checked in the model only. Treat everything here as a starting point and check it before you rely on it.

The same triangle as `../triangle`, with a faceplate in the style of the Tron Ares MCP identity disc instead of the arc reactor triangle.

![Faceplates](../compare/faceplates.png)

![Views](renders/contact_sheet.png)

## The faceplate

The lights are the case colour left standing in a dark inlay:

* an outer light bar following the outline, broken round each hole and in the middle of the one side without a hole
* the land between Omi's two triangle grooves is the inner light band (Omi's grooves are untouched, so the button panel flexes exactly as before)
* a small core outline in the middle of the dark button panel

Every hole is exactly where it is in `../triangle` (mic, RGB LED, reset), each with a rim of case colour.

With a white case the lights are white on black. The inverted colours (black case, white inlay) work too; see `../compare/showcase/inverted/`.

## Printing

Print it like `../triangle`. On a multi colour printer (AMS, MMU), load the lid and `lid_inlay` together as one object and give the inlay the second filament; the inlay is the top 0.4 mm of the lid. On a single colour printer, see the two colour section of `../PRINTING.md` (one filament swap gives the pattern).

## Wiring

The same wire guide and button seat as the triangle's. [BUILD.md](BUILD.md) is the build guide.

## Files

* `solidcraft/triangle_tron.sc` is the design and the source of the print files (`python3 tools/solidcraft/export.py triangle_tron` from the repo root rewrites `export/`).
* `export/` holds the print files: `base`, `lid_high_tolerance`, `lid_low_tolerance`, `speaker_seal`, `lid_inlay` (STEP and STL, lids and inlay in Omi's print orientation), `wire_guide` and `button_seat` (STL). Only the lids and the inlay differ from `../triangle`.
* `build.py` and `omi_triangle_tron.FCStd` are the FreeCAD script and model this version started from, kept for reference and no longer kept in step with the `.sc` design.

The faceplate is drawn for this case from scratch, inspired by the disc's look; no geometry from other models is used.
