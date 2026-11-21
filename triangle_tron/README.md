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

Print it like `../triangle`. On a multi colour printer (AMS, MMU), load the lid and `lid_inlay` together as one object and give the inlay the second filament; the inlay is the top 0.4 mm of the lid. On a single colour printer, print the lid alone and paint the recessed field.

## Files

* `build.py` builds this version from `../triangle/omi_triangle_plus.py` with the faceplate set to "tron" (`OMI_TRI_FACE`).
* `export/` holds the print files: `base`, `lid_high_tolerance`, `lid_low_tolerance`, `speaker_seal`, `lid_inlay` (STEP and STL, lids and inlay in Omi's print orientation). Only the lids and the inlay differ from `../triangle`.
* `omi_triangle_tron.FCStd` is the FreeCAD model, with the components in their real colours.

The faceplate is drawn for this case from scratch, inspired by the disc's look; no geometry from other models is used.
