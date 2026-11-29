# Circle pod (twist lock rings)

> **Not tested.** None of these designs has been printed, assembled or used yet. The bayonet fit, the click, the clip's grip and the strength of the rings are checked in the model and the slicer only. Treat everything here as a starting point and check it before you rely on it.

The round case from `../circle` (arc reactor face) as a closed pod, with no lanyard tab of its own. It twists into one of three rings: a **pendant ring** with the cord loop, a **wrist ring** for a 20 mm strap, or a plain **clip ring** that carries a separate spring clip for a shirt, a pocket or a bag strap. The idea is the Fieldy pendant's: the cord (or strap, or clip) pulls on a cheap ring you can reprint, not on the case, and you can change how you wear it without opening the case. The same pod with the Tron Legacy face is `../circle_tron_pod`.

![Views](renders/contact_sheet.png)

## How it locks

* The pod has three small lugs on its side, 120 degrees apart, 4 mm wide and 1 mm proud.
* Each ring has three L shaped slots inside. Hold the pod face up, drop it into the ring with the lugs in the three notches on the ring's front face, then turn the pod **clockwise** (seen from the front) about 20 degrees.
* Near the end of the turn each lug pushes past a small round rib on the side of its slot (it reaches 0.2 mm into the lug's way) and clicks into place. The ring gives a little to let it by, and the rib then holds the pod so it cannot turn loose on its own. Turn it back firmly the other way to take the pod out.
* Why a rib on the side and not a bump on the slot's roof (as in earlier versions): the pod has about 0.2 mm of play front to back in the slots, so it simply moved away from a roof bump, and 0.2 mm print layers rounded the bump off. Side to side there is no such play, and the rib prints as part of the walls.
* Locked on the pendant ring, the pod sits exactly as the circle does on its own tab: the cord loop at the top, the USB-C port on one side and the microSD slot on the other.

The rings cover the microSD slot. Take the pod out of the ring to change the card. The USB-C port and the speaker grille stay open.

## The clip

* The clip ring has a small flat on its outside. The clip's C shaped hook goes over the band at that flat, so it cannot slide round the ring.
* Put the clip on the ring **before** you twist the pod in. With the pod in place the hook cannot come off.
* The clip's spring arm runs under the back of the pod, 0.7 mm from it, with a lead in at its tip. Slide fabric (a shirt placket, a pocket edge, a strap) between the arm and the pod's back.

## Printing

Read `../PRINTING.md` first; everything there applies. On top of it:

* `base`, `lid_*`, `lid_inlay` and `speaker_back_cover` print exactly like the circle's. The lugs have a 45 degree underside, so the base still needs no support.
* `ring_pendant`, `ring_wrist` and `ring_clip` are already turned **front face down**, as they print. Do not flip them: printed this way the slot floors are 45 degree slopes and the click ribs stand up, so no support is needed.
* `clip` is already turned to lie **on its side**, so the spring arm's layers run along its length (it would snap along a layer line printed upright). No support.
* Print the rings and the clip in PETG (or PCTG). A PLA ring may crack at the click or the cord loop, and a PLA clip loses its spring.
* Slicer estimates on an A1: pendant ring about 6 minutes and 1.7 g, wrist ring 8 minutes and 2.2 g, clip ring 5 minutes and 1.5 g, clip 10 minutes and 1.5 g.

## Tuning the fit

All in `solidcraft/circle_pod.sc`; run `python3 tools/solidcraft/export.py circle_pod` from the repo root after a change.

| Parameter | Now | Change it when |
|---|---|---|
| `ring_fit` | 0.2 mm | The pod is tight or loose in the ring (gap per side) |
| `click` | 0.2 mm | How far the click ribs reach into the lugs' way. The pod is too hard to turn (smaller, try 0.15) or turns out too easily or does not click (larger, try 0.25; at most 0.3) |
| `lug_w`, `lug_p` | 4 mm, 1 mm | Lugs break or are too small to hold |
| `strap_w` | 20 mm | Your strap is another width |
| `ring_t` | 2.4 mm | The ring is too flexible or too bulky |
| `clip_gap` | 0.7 mm | The clip grips too hard (larger) or slips off thin fabric (smaller) |
| `clip_t`, `clip_w`, `clip_len` | 1.8, 12, 12 mm | The clip is too stiff, too soft or too short |

## Files

* `solidcraft/circle_pod.sc` is the design and the source of the print files, written by `tools/solidcraft/circle_build.py reactor pod`.
* `export/` holds the print files as STEP and STL: `base`, `lid_high_tolerance`, `lid_low_tolerance`, `lid_inlay`, `speaker_back_cover` (as in `../circle`, apart from the base), `ring_pendant`, `ring_wrist`, `ring_clip` and `clip`. The STEP files keep the assembled position; the lid, inlay and ring STLs are turned over for printing and the clip STL lies on its side.
* `renders/` holds the previews (`contact_sheet.png`, `contact_sheet_angles.png` and the single views), made by `python3 compare/previews.py views circle_pod`.
* The electronics, wiring and assembly are the circle's: see `../circle/README.md`.
