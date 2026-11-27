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

## Differences from the STEP files

Checked by volume and bounding box against `../export/*.step` (the low tolerance lid with
`fit` set to 0.25 mm):

| Part | SolidCraft | Published STEP |
|---|---|---|
| Base | 6051.08 mm3 | 6068.50 mm3 |
| Speaker cover | 167.80 mm3 | 167.80 mm3 |
| Lid, arc reactor (high tolerance) | 1791.67 mm3 | 1791.71 mm3 |
| Lid, arc reactor (low tolerance) | 1769.08 mm3 | 1769.11 mm3 |
| Lid inlay, arc reactor (26 pieces) | 134.62 mm3 | 134.69 mm3 |
| Lid, Tron (high tolerance) | 1704.22 mm3 | 1704.08 mm3 |
| Lid, Tron (low tolerance) | 1681.62 mm3 | 1681.48 mm3 |
| Lid inlay, Tron (4 pieces) | 221.31 mm3 | 221.46 mm3 |

The lids, the cover and the inlays match. The base is 17.42 mm3 lighter because the published
base has a mistake that this one does not: a lump of the lanyard tab (10 mm wide, about 1 mm
deep, 0.8 to 3 mm up) is left standing inside the battery bay, next to the wall at the tab.
It sits about 2.7 mm from the battery and does not get in the way, but it should not be there.
It comes from the FreeCAD script, where the cavity profile under the tab is built with its top
below the end of its curve.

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
