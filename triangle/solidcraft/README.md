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

Checked by volume and bounding box against `../export/*.step`:

| Part | SolidCraft | Published STEP |
|---|---|---|
| Base | 4778.28 mm3 | 4778.28 mm3 |
| Speaker seal | 175.42 mm3 | 175.42 mm3 |
| Lid, arc reactor (high tolerance) | 1212.74 mm3 | 1212.86 mm3 |
| Lid, arc reactor (low tolerance) | 1193.32 mm3 | 1194.66 mm3 |
| Lid inlay, arc reactor | 179.74 and 84.17 mm3 | 178.99 and 83.66 mm3 |
| Lid, Tron (high tolerance) | 1235.44 mm3 | 1235.45 mm3 |
| Lid, Tron (low tolerance) | 1216.03 mm3 | 1217.25 mm3 |
| Lid inlay, Tron | 189.41, 74.79 and 12.08 mm3 | 188.67, 74.31 and 12.08 mm3 |

The base and the seal match. The inlay bands end at Omi's own groove walls; drawn exactly
there, the recess cut's side faces would lie on Omi's and the kernel refuses the cut, so those
edges sit 0.02 mm into Omi's grooves. The inlay pieces are that much bigger (under 1 mm3) and, on
the low tolerance lid, whose grooves sit a little differently, the recess takes up to 1.3 mm3
more. The lid and its inlay are cut from the same bodies, so they still fit each other.
The Tron light bars are a thin extrude of each bar's centre line with round end caps; the
FreeCAD script grew the line with round joints, so their corners can differ slightly.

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
