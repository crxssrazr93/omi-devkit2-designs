# Omi DK2 enclosures

> **Not tested.** None of these designs has been printed, assembled or used yet. The fits, the wiring and the acoustics are checked in the CAD model only. Check everything, the wiring and the battery polarity above all, before you rely on it. Use at your own risk.

3D printable enclosures for the [Omi](https://github.com/BasedHardware/omi) DK2 build (Seeed XIAO nRF52840 Sense with the Adafruit Audio BFF). A triangle, a 7.4 mm thin rectangle in two lengths, and the smooth pod that twists into a watch or pendant frame; each with a snap fit lid, a two colour faceplate and a step by step build guide.

**Showcase, sizes, build guides and downloads: https://crxssrazr93.github.io/omi-devkit2-designs/**

![The designs, closed](docs/img/hero.jpg)

## The designs

| Folder | Design | Size with the tab (mm) |
| --- | --- | --- |
| [`triangle/`](triangle) | Triangle v2 plus, arc reactor face | 46.9 x 48.5 x 13.4 |
| [`triangle_tron/`](triangle_tron) | Triangle v2 plus, Tron Ares face | 46.9 x 48.5 x 13.4 |
| [`circle_smooth_pod/`](circle_smooth_pod) | Smooth pod (the current pod): a round pod with the boards end to end that twists into a watch frame (20 mm or NATO strap) or a pendant frame and is released with a button on the frame; three faces on the same pod: stock, arc reactor and Tron Legacy; print in PETG ([zip](https://github.com/crxssrazr93/omi-devkit2-designs/releases/latest/download/circle-smooth-pod.zip)) | pod 51.9 across, 13.7 thick; 64.2 x 64.2 in the watch frame |
| [`rectangle/`](rectangle) | Rectangle, spider web face, 502030 battery | 40.5 x 66.8 x 7.4 |
| [`rectangle_502040/`](rectangle_502040) | Rectangle, spider web face, 502040 battery | 40.5 x 76.8 x 7.4 |

Each folder has a README (how the case works, how to print it), a `BUILD.md` build guide and `export/` with the print files as STL and STEP. [`compare/`](compare) has the side by side comparison, the faceplate sheet, the showcase renders and the dimension sheets with mm rulers. The earlier circle cases are retired; they are no longer kept or published.

## Downloads

Zips are on the [releases page](https://github.com/crxssrazr93/omi-devkit2-designs/releases/latest): one per variant, one per shape with both variants, one for the smooth pod, and one with everything. Each zip has the print files, the README, the build guide with its pictures and the dimension sheet.

## Parts

The same parts as Omi's Triangle v2 with memory (see [Omi's guide](https://github.com/BasedHardware/omi/tree/main/omi/hardware/triangle%20v2%20w%20memory) for the full list and links): Seeed XIAO nRF52840 Sense, Adafruit Audio BFF (5769), OWS-091630W50A-8 speaker, 502030 LiPo (502040 for the long rectangle), 4 x 4 x 1.5 mm button, 30 AWG solid core wire, a microSD card, plus flux, UV glue, double sided tape and kapton. Each build guide has the full bill of materials.

## Build guides

Each design folder has a `BUILD.md`, its build guide: the parts to print (with every printed part laid out), the bill of materials, the numbered cut list (every wire's length and how much to strip), and the assembly step by step with pictures. Printed wire guides keep the wires between the boards and the battery leads in channels.

## Printing

Start with [PRINTING.md](PRINTING.md): a beginner's guide covering material, OrcaSlicer presets for the Bambu Lab A1 and A1 mini, Creality Ender-3 V3 SE and V2 and Prusa MK4S (in [`print_settings/orca/`](print_settings/orca)), the two colour face with or without an AMS, print times, and finishing. The parts are already oriented for printing (lids top face down). The cases need no supports; the smooth pod's frames need tree supports on the build plate.

## Changing a design (SolidCraft)

Each design folder has `solidcraft/` with the case as a [SolidCraft](https://github.com/tangency-labs/solidcraft) design (`.sc`, SolidCraft 0.50) that keeps its feature history, driven by named parameters such as the lid fit, the wall and floor thicknesses, the tab and the faceplate grooves. These designs are the source of the print files: change a parameter, then run `python3 tools/solidcraft/export.py <folder>` from the repo root and it rewrites that folder's `export/`. The rectangle is rebuilt in full. The triangle is Omi's own case, published as STEP files without history, so Omi's shapes come in as solids and our additions (tab, grille, snap bumps, faceplate) are the features. Each `solidcraft/README.md` lists the parameters; the generators that wrote the designs are in [`tools/solidcraft/`](tools/solidcraft).

The designs started as FreeCAD Python scripts (FreeCAD 1.0), which are still in each folder for reference but are no longer kept in step. The renders and sheets were made from them in FreeCAD, with the makers' board models, which are not included here (see [NOTICE.md](NOTICE.md)).

## Licence

MIT, see [LICENSE](LICENSE). The triangle is built from Omi's MIT licensed files; see [NOTICE.md](NOTICE.md) for that and the other notices.
