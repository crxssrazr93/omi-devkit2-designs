# Triangle v2 plus in SolidCraft

Versions of the triangle case for [SolidCraft](https://github.com/tangency-labs/solidcraft)
(built and checked with SolidCraft 0.50).

| File | Face |
|---|---|
| `triangle.sc` | Arc reactor |
| `../../triangle_tron/solidcraft/triangle_tron.sc` | Tron Ares |

Each design holds the `Base`, `Lid (high tolerance)`, `Lid (low tolerance)`, `Mic insert`,
`Speaker seal` and the `Lid inlay` pieces (2 for the arc reactor, 3 for Tron), where the published
STEP files have them: the base with its lanyard tab pointing +y, the lids, the inlay and the seal
in Omi's print orientation.

## What is editable

This case is Omi's own, and Omi publishes it as STEP files, which hold solids without history.
So Omi's shapes come into the design as imported solids, and only our additions are features:

| Feature | Parameters |
|---|---|
| Lanyard tab | `tab_w`, `tab_reach`, `tab_t`, `tab_slot_l`, `tab_slot_h`, `tab_slot_off`, `tab_edge_r`, `tab_embed` |
| Filled hole into the speaker back chamber | `back_hole_r`, `back_hole_z`, `wall_t` |
| Phone style speaker grille | `grille_l`, `grille_h`, `grille_zc`, `grille_d`, `grille_recess`, `pocket_*`, `channel_*` |
| Snap bumps on the base tongue | `snap_r` |
| Faceplate: grooves, inlay recess and inlay | `groove_w`, `groove_d`, `inlay_d`, `hole_rim` (Tron: `tron_bar_w`, `tron_core_w`) |

Three of the FreeCAD script's changes are not features. They cut into Omi's own surfaces, whose
edges sit up to 0.024 mm off them, and SolidCraft 0.50's kernel refuses those cuts whatever the
order or margins (it flags coincident vertices, edges off their faces and ellipses it cannot check).
They are made in FreeCAD instead, with the FreeCAD script's own functions, and the design starts
from the results:

| File | What it is |
|---|---|
| `omi_base_outlet_closed.step` | Omi's base with its loop cut away and its D shaped speaker outlet closed |
| `omi_lid_high_tolerance_rim.step` | Omi's high tolerance lid with the snap groove and pry notch, and Omi's mic insert |
| `omi_lid_low_tolerance_rim.step` | Omi's low tolerance lid with the snap groove and pry notch |

The speaker seal is Omi's file as it is.

## Differences from the STEP files

Checked by volume and bounding box against `../export/*.step`, both measured by SolidCraft:

| Part | SolidCraft | Published STEP |
|---|---|---|
| Base | 4778.28 mm3 | 4778.28 mm3 |
| Speaker seal | 175.42 mm3 | 175.42 mm3 |
| Lid, arc reactor (high tolerance) | 1212.74 mm3 | 1212.86 mm3 |
| Lid, arc reactor (low tolerance) | 1194.59 mm3 | 1194.66 mm3 |
| Lid inlay, arc reactor | 178.99 and 83.66 mm3 | 178.99 and 83.66 mm3 |
| Lid, Tron (high tolerance) | 1235.43 mm3 | 1235.45 mm3 |
| Lid, Tron (low tolerance) | 1217.28 mm3 | 1217.25 mm3 |
| Lid inlay, Tron | 188.67, 74.27 and 12.08 mm3 | 188.67, 74.31 and 12.08 mm3 |

Every part matches to within 0.13 mm3. The inlay bands end at Omi's own groove walls, as in the
FreeCAD script. On the high tolerance lid those walls are Omi's, and a recess cut exactly there
would have side faces lying on Omi's, which the kernel refuses. So that lid is cut with a copy of
the inlay field (the `Recess tool` bodies) whose edges sit 0.02 mm into Omi's grooves, where there
is only air, so the lid comes out the same. The low tolerance lid's grooves sit elsewhere, and it is
cut with the inlay itself. The Tron light bars are built from straight pieces with a disc at every
end and corner, so their joints are round, as in the FreeCAD script.

## Limits

* Omi's shapes (the case, the lids' rims and Omi's grooves) cannot be changed here. Change
  Omi's STEP files and rebuild instead.
* The tab edge round is 0.5 mm (as in the FreeCAD script: 0.8 mm does not fit round the slot).
* Not printed or tested on hardware.

## Rebuilding

    exec(open("tools/solidcraft/triangle_measure.py").read())   # in FreeCAD, from the repo root
    python3 tools/solidcraft/triangle_build.py                   # arc reactor
    jq -s add triangle/solidcraft/build/[0-9]*.json > all.json
    solidcraft-cli run all.json --save triangle.sc

    python3 tools/solidcraft/triangle_build.py tron              # Tron Ares
    jq -s add triangle_tron/solidcraft/build/[0-9]*.json > all.json
    solidcraft-cli run all.json --save triangle_tron.sc

The first step writes the three STEP files above and `tools/solidcraft/triangle_measured.json`
(the snap bump spots). The build needs Omi's repository cloned into `omi-src/` (for the speaker
seal) and runs from the repo root, since the scripts name the STEP files by path.
