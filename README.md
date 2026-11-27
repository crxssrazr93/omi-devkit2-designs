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
| [`rectangle/`](rectangle) | Rectangle, spider web face, 502030 battery | 40.5 x 66.8 x 7.4 |
| [`rectangle_502040/`](rectangle_502040) | Rectangle, spider web face, 502040 battery | 40.5 x 76.8 x 7.4 |

Each folder has a README (how the case works, how to print it, how to fit the parts) and `export/` with the print files as STL and STEP. [`compare/`](compare) has the side by side comparison, the showcase renders, the dimension sheets with mm rulers and the wiring and assembly sheets.

## Downloads

Zips are on the [releases page](https://github.com/crxssrazr93/omi-devkit2-designs/releases/latest): one per variant, one per shape with both variants, and one with everything. Each zip has the print files, the README, the dimension sheet and the assembly sheet.

## Parts

The same parts as Omi's Triangle v2 with memory (see [Omi's guide](https://github.com/BasedHardware/omi/tree/main/omi/hardware/triangle%20v2%20w%20memory) for the full list and links): Seeed XIAO nRF52840 Sense, Adafruit Audio BFF (5769), OWS-091630W50A-8 speaker, 502030 LiPo (502040 for the long rectangle), 4 x 4 x 1.5 mm button, 28 to 30 AWG solid core wire, a microSD card.

## Printing

The lids print top face down. The faceplate is a second colour: on a multi colour printer (AMS, MMU) load the lid and its `lid_inlay` together as one object and give the inlay the second filament; on a single colour printer, print the lid alone and paint the recessed areas. Everything else is in each design's README.

## Rebuilding from the scripts

The designs are FreeCAD Python scripts (FreeCAD 1.0). The FreeCAD model files (`.FCStd`) that the design READMEs mention are not included, because they embed the board models; the scripts rebuild them. The board models are not included (see [NOTICE.md](NOTICE.md)): put Seeed's XIAO nRF52840 STEP and Adafruit's 5769 STEP in `circle/parts/` and `rectangle/parts/` as `xiao_nrf52840_v15.step` and `audio_bff_5769.step`. The triangle also needs Omi's repository cloned into `omi-src/` next to these folders. The scripts were written on one machine and some paths at the top of them point there; change them to your own.

## Parametric versions (SolidCraft)

Each design folder also has `solidcraft/` with the case as a [SolidCraft](https://github.com/tangency-labs/solidcraft) design (`.sc`, SolidCraft 0.50) that keeps its feature history, driven by named parameters such as the lid fit, the wall and floor thicknesses, the tab and the faceplate grooves. The rectangle and circle are rebuilt in full. The triangle is Omi's own case, published as STEP files without history, so Omi's shapes come in as solids and our additions (tab, grille, snap bumps, faceplate) are the features. Each `solidcraft/README.md` lists the parameters and how the design compares with the STEP files; the generators are in [`tools/solidcraft/`](tools/solidcraft). The STEP and STL files in `export/` stay the print files.

## Licence

MIT, see [LICENSE](LICENSE). The triangle is built from Omi's MIT licensed files; see [NOTICE.md](NOTICE.md) for that and the other notices.
