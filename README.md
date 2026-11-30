# Omi DK2 enclosures

> **Not tested.** None of these designs has been printed, assembled or used yet. The fits, the wiring and the acoustics are checked in the CAD model only. Check everything, the wiring and the battery polarity above all, before you rely on it. Use at your own risk.

3D printable enclosures for the [Omi](https://github.com/BasedHardware/omi) DK2 build (Seeed XIAO nRF52840 Sense with the Adafruit Audio BFF). Three case shapes, six variants, all with a snap fit lid, a lanyard tab and a two colour faceplate.

**Showcase, sizes, wiring and downloads: https://crxssrazr93.github.io/omi-devkit2-designs/**

![The six variants](docs/img/hero.jpg)

## The designs

| Folder | Design | Size with the tab (mm) |
| --- | --- | --- |
| [`triangle/`](triangle) | Triangle v2 plus, arc reactor face | 46.9 x 48.5 x 13.4 |
| [`triangle_tron/`](triangle_tron) | Triangle v2 plus, Tron Ares face | 46.9 x 48.5 x 13.4 |
| [`circle/`](circle) | Circle, arc reactor face | 43.5 x 50.0 x 15.5 |
| [`circle_tron/`](circle_tron) | Circle, Tron Legacy face | 43.5 x 50.0 x 15.5 |
| [`circle_smooth_pod/`](circle_smooth_pod) | Smooth pod (the current pod): a round pod with the boards end to end that twists into a watch frame (20 mm or NATO strap) or a pendant frame and is released with a button on the frame; three faces on the same pod: stock, arc reactor and Tron Legacy; print in PETG ([zip](https://github.com/crxssrazr93/omi-devkit2-designs/releases/latest/download/circle-smooth-pod.zip)) | pod 51.9 across, 13.7 thick; 64.2 x 64.2 in the watch frame |
| [`circle_pod/`](circle_pod) | Circle pod, arc reactor face (legacy), twists into a pendant ring, a wrist ring or a ring with a spring clip; print the rings and clip in PETG ([zip](https://github.com/crxssrazr93/omi-devkit2-designs/releases/latest/download/circle-pod.zip)) | 48.7 x 55.2 x 15.5 on the pendant ring |
| [`circle_tron_pod/`](circle_tron_pod) | The same pod with the Tron Legacy face (legacy) ([zip](https://github.com/crxssrazr93/omi-devkit2-designs/releases/latest/download/circle-tron-pod.zip)) | 48.7 x 55.2 x 15.5 on the pendant ring |
| [`rectangle/`](rectangle) | Rectangle, spider web face, 502030 battery | 40.5 x 66.8 x 7.4 |
| [`rectangle_502040/`](rectangle_502040) | Rectangle, spider web face, 502040 battery | 40.5 x 76.8 x 7.4 |

Each folder has a README (how the case works, how to print it, how to fit the parts) and `export/` with the print files as STL and STEP. [`compare/`](compare) has the side by side comparison, the showcase renders, the dimension sheets with mm rulers and the wiring and assembly sheets.

## Downloads

Zips are on the [releases page](https://github.com/crxssrazr93/omi-devkit2-designs/releases/latest): one per variant, one per shape with both variants, and one with everything. Each zip has the print files, the README, the dimension sheet and the assembly sheet.

## Parts

The same parts as Omi's Triangle v2 with memory (see [Omi's guide](https://github.com/BasedHardware/omi/tree/main/omi/hardware/triangle%20v2%20w%20memory) for the full list and links): Seeed XIAO nRF52840 Sense, Adafruit Audio BFF (5769), OWS-091630W50A-8 speaker, 502030 LiPo (502040 for the long rectangle), 4 x 4 x 1.5 mm button, 28 to 30 AWG solid core wire, a microSD card.

## Printing

Start with [PRINTING.md](PRINTING.md): a beginner's guide covering material, OrcaSlicer presets for the Bambu Lab A1 and A1 mini, Creality Ender-3 V3 SE and V2 and Prusa MK4S (in [`print_settings/orca/`](print_settings/orca)), the two colour face with or without an AMS, print times, and finishing. The parts are already oriented for printing (lids top face down) and need no supports.

## Changing a design (SolidCraft)

Each design folder has `solidcraft/` with the case as a [SolidCraft](https://github.com/tangency-labs/solidcraft) design (`.sc`, SolidCraft 0.50) that keeps its feature history, driven by named parameters such as the lid fit, the wall and floor thicknesses, the tab and the faceplate grooves. These designs are the source of the print files: change a parameter, then run `python3 tools/solidcraft/export.py <folder>` from the repo root and it rewrites that folder's `export/`. The rectangle and circle are rebuilt in full. The triangle is Omi's own case, published as STEP files without history, so Omi's shapes come in as solids and our additions (tab, grille, snap bumps, faceplate) are the features. Each `solidcraft/README.md` lists the parameters; the generators that wrote the designs are in [`tools/solidcraft/`](tools/solidcraft).

The designs started as FreeCAD Python scripts (FreeCAD 1.0), which are still in each folder for reference but are no longer kept in step. The renders and sheets were made from them in FreeCAD, with the makers' board models, which are not included here (see [NOTICE.md](NOTICE.md)).

## Licence

MIT, see [LICENSE](LICENSE). The triangle is built from Omi's MIT licensed files; see [NOTICE.md](NOTICE.md) for that and the other notices.
