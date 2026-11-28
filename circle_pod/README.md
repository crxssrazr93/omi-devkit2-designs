# Circle pod (twist lock rings)

> **Not tested.** None of these designs has been printed, assembled or used yet. The bayonet fit, the click and the strength of the rings are checked in the model and the slicer only. Treat everything here as a starting point and check it before you rely on it.

The round case from `../circle` (arc reactor face) as a closed pod, with no lanyard tab of its own. It twists into a ring: a **pendant ring** with the cord loop, or a **wrist ring** for a 20 mm strap. The idea is the Fieldy pendant's: the cord pulls on a cheap ring you can reprint, not on the case, and you can change how you wear it without opening the case.

![Pendant ring](renders/pendant.png)

![Wrist ring](renders/wrist.png)

## How it locks

* The pod has three small lugs on its side, 120 degrees apart, 4 mm wide and 1 mm proud.
* Each ring has three L shaped slots inside. Hold the pod face up, drop it into the ring with the lugs in the three notches on the ring's front face, then turn the pod **clockwise** (seen from the front) about 20 degrees.
* Near the end of the turn each lug rides over a small bump (0.2 mm) and clicks into place. Turn it back the other way to take the pod out.
* Locked on the pendant ring, the pod sits exactly as the circle does on its own tab: the cord loop at the top, the USB-C port on one side and the microSD slot on the other.

The rings cover the microSD slot. Take the pod out of the ring to change the card. The USB-C port and the speaker grille stay open.

## Printing

Read `../PRINTING.md` first; everything there applies. On top of it:

* `base`, `lid_*`, `lid_inlay` and `speaker_back_cover` print exactly like the circle's. The lugs have a 45 degree underside, so the base still needs no support.
* `ring_pendant` and `ring_wrist` are already turned **front face down**, as they print. Do not flip them: printed this way the slot floors are 45 degree slopes and the click bumps stand up, so no support is needed.
* Print the rings in PETG (or PCTG). A PLA ring may crack at the click or the cord loop.
* About 6 minutes and 1.7 g for the pendant ring, 8 minutes and 2.2 g for the wrist ring on an A1 (slicer estimates).

## Tuning the fit

All in `solidcraft/circle_pod.sc`; run `python3 tools/solidcraft/export.py circle_pod` from the repo root after a change.

| Parameter | Now | Change it when |
|---|---|---|
| `ring_fit` | 0.2 mm | The pod is tight or loose in the ring (gap per side) |
| `click` | 0.2 mm | The click is too stiff (smaller) or the pod turns out too easily (larger) |
| `lug_w`, `lug_p` | 4 mm, 1 mm | Lugs break or are too small to hold |
| `strap_w` | 20 mm | Your strap is another width |
| `ring_t` | 2.4 mm | The ring is too flexible or too bulky |

## Files

* `solidcraft/circle_pod.sc` is the design and the source of the print files, written by `tools/solidcraft/circle_build.py reactor pod`.
* `export/` holds the print files as STEP and STL: `base`, `lid_high_tolerance`, `lid_low_tolerance`, `lid_inlay`, `speaker_back_cover` (as in `../circle`, apart from the base), `ring_pendant` and `ring_wrist`. The STEP files keep the assembled position; the lid, inlay and ring STLs are turned over for printing.
* The electronics, wiring and assembly are the circle's: see `../circle/README.md`.
