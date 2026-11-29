# Circle pod, Tron Legacy face

> **Not tested.** None of these designs has been printed, assembled or used yet. The bayonet fit, the click, the clip's grip and the strength of the rings are checked in the model and the slicer only. Treat everything here as a starting point and check it before you rely on it.

The pod from `../circle_pod` with the Tron Legacy faceplate of `../circle_tron` instead of the arc reactor. Everything else is the same: the closed pod with three bayonet lugs, the pendant ring, the wrist ring, the clip ring and the spring clip. Read `../circle_pod/README.md` for how the lock and the clip work, how to print the rings and how to tune the fit, and `../circle_tron/README.md` for the faceplate.

![Views](renders/contact_sheet.png)

## Files

* `solidcraft/circle_tron_pod.sc` is the design and the source of the print files, written by `tools/solidcraft/circle_build.py tron pod`. After a change run `python3 tools/solidcraft/export.py circle_tron_pod` from the repo root.
* `export/` holds the print files as STEP and STL: `base`, `lid_high_tolerance`, `lid_low_tolerance`, `lid_inlay`, `speaker_back_cover`, `ring_pendant`, `ring_wrist`, `ring_clip` and `clip`, oriented as in `../circle_pod`.
* `renders/` holds the previews, made by `python3 compare/previews.py views circle_tron_pod`.
* The electronics, wiring and assembly are the circle's: see `../circle/README.md`.
