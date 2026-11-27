# Circle enclosure in SolidCraft

Parametric versions of the circle case for [SolidCraft](https://github.com/tangency-labs/solidcraft)
(built and checked with SolidCraft 0.50). Unlike the STEP files, these keep the full feature
history: revolved profiles, sketches, extrudes, lofts, fillets, patterns and moves, all driven by
named parameters.

| File | Face |
|---|---|
| `circle.sc` | Arc reactor |
| `../../circle_tron/solidcraft/circle_tron.sc` | Tron Legacy |

Each design holds the `Base`, the `Lid`, the `Speaker cover` and the `Lid inlay` pieces, already
placed where the published STEP files have them (lanyard tab pointing +y). The arc reactor inlay
is 26 pieces (the core triangle, the outer band and 24 hole ring segments), the Tron inlay 4.

## Parameters worth knowing

| Parameter | What it does |
|---|---|
| `fit` | Lid fit: 0.10 mm is the high tolerance lid, 0.25 mm the low tolerance lid |
| `floor_t`, `bat_t`, `bat_swell`, `bff_comp`, `bff_pcb`, `stack_gap` | The stack under the XIAO; the case height follows |
| `lid_skin` | Lid top thickness |
| `r_in` | Inner radius; the wall, tongue and rim are added to it to give `r_out` |
| `tongue_t`, `rim_t`, `rim_h`, `fit_hi` | Snap joint |
| `bot_a`, `bot_b`, `edge_r_top` | Bottom edge (a round that turns into 45 degrees at the bed, so it prints without supports) and top edge round |
| `spk_l`, `spk_w`, `spk_t`, `spk_cy` ... | Speaker box under the lid and its duct |
| `grille_l`, `grille_h`, `grille_d` ... | Side grille, its recess and the air pocket behind it |
| `mic_x`, `led_x`, `reset_x` ... | XIAO features under the lid holes |
| `groove_w`, `groove_d`, `inlay_d` | Faceplate grooves and the inlay depth |
| `reactor_r`, `core_r`, `hole_ring_r` | Arc reactor face |
| `tron_rim_in`, `tron_inner_r`, `tron_gap`, `tron_rail_y` ... | Tron face |

## Against the FreeCAD version

These designs are now the source of the print files in `../export/`. When they replaced the
FreeCAD script, every part matched its FreeCAD export to within 0.5 mm3 (volume and bounding box,
both measured by SolidCraft). Since then one change: `inlay_d` went from 0.3 to 0.4 mm, so the
inlay is exactly two 0.2 mm layers (or a 0.24 mm first layer plus one 0.16 mm layer) and sits
flush in every slicer. That moved 44.9 mm3 (arc reactor) and 73.8 mm3 (Tron) from each lid to its
inlay; nothing else changed.

Rebuilding the circle here also turned up a mistake in the
FreeCAD script, since fixed: a 17 mm3 lump of the lanyard tab was left standing inside the
battery bay, because the cavity cut under the tab was built with its top below the end of its
curve. The print files from 2026-11-28 on do not have it.

## Limits

* The tab edge round is 0.5 mm. The 0.8 mm the shared tab asks for does not fit round the cord
  slot; the FreeCAD script fell back to 0.5 mm too.
* The faceplate is drawn for this lid size. Its grooves follow the parameters above, but a much
  larger `r_in` leaves the face pattern where it is.
* Not printed or tested on hardware.

## Rebuilding

The designs are generated, not drawn by hand:

    python3 tools/solidcraft/circle_build.py          # arc reactor, into circle/solidcraft/build
    jq -s add circle/solidcraft/build/[0-9]*.json > all.json
    solidcraft-cli run all.json --save circle.sc

    python3 tools/solidcraft/circle_build.py tron     # Tron Legacy, into circle_tron/solidcraft/build
    jq -s add circle_tron/solidcraft/build/[0-9]*.json > all.json
    solidcraft-cli run all.json --save circle_tron.sc

The generator writes one command script per stage (`build/01_params.json` to `build/07_face.json`),
so a stage can also be replayed on its own.
