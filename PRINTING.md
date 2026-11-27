# Printing guide

> **Not tested.** None of these designs has been printed yet. The settings below come from the printer makers' own profiles, published tests and a slicer check of every part on five printers (OrcaSlicer 2.5.2). They are a strong starting point, not a guarantee.

This guide is written for a first time printer. Follow it from top to bottom the first time; after that the short version is enough.

## The short version

1. Material: **PETG** for the case you will wear, **PLA** for a first test print. Same brand and type for both colours.
2. Plate: **textured PEI** (the face gets an even matte grain that hides small flaws).
3. Slicer: OrcaSlicer, with the preset for your printer from [`print_settings/orca/`](print_settings/orca).
4. Do not rotate the parts, do not add supports, do not add a brim. The files are already the right way up.
5. Print the base first and check that your parts fit before you print the lid.

## 1. Install the preset

1. Install OrcaSlicer and add your printer (the setup wizard does this). Pick the maker's own filament profile for your material, for example *Bambu PETG HF* or *Generic PETG*.
2. Download the preset for your printer from [`print_settings/orca/`](print_settings/orca):

   | Printer | Preset file |
   |---|---|
   | Bambu Lab A1 | `Omi DK2 enclosure @Bambu Lab A1.json` |
   | Bambu Lab A1 mini | `Omi DK2 enclosure @Bambu Lab A1 mini.json` |
   | Creality Ender-3 V3 SE | `Omi DK2 enclosure @Creality Ender-3 V3 SE.json` |
   | Creality Ender-3 V2 | `Omi DK2 enclosure @Creality Ender-3 V2.json` |
   | Prusa MK4S | `Omi DK2 enclosure @Prusa MK4S.json` |

3. In OrcaSlicer: **File > Import > Import Configs**, pick the file, then choose *Omi DK2 enclosure* in the process list. It is your printer's own 0.20 mm profile with the changes below, so everything else (temperatures, retraction, start code) stays the maker's.

Other printers: start from your printer's 0.20 mm profile and copy the settings in the next table by hand.

## 2. What the preset changes, and why

| Setting | Value | Why |
|---|---|---|
| Layer height | 0.16 mm | Finer layer lines on the curved sides and the small grille holes. Strength is the same as 0.2 mm. |
| First layer height | 0.24 mm | With 0.16 mm layers above it, a layer ends at exactly 0.40 mm: the depth of every inlay and faceplate groove, so the colour boundary is crisp. |
| Wall loops | 3 | The 1 to 2 mm walls come out as solid perimeters, the strongest way to print thin walls. |
| Top / bottom layers | 5 / 4 | Solid lid and floor. |
| Infill | 20 % gyroid | Only the thicker spots (lanyard tab, ribs) have infill at all. |
| Wall generator | Arachne | Varies the line width so the 0.6 mm grooves and thin ribs print without gaps. |
| Precise outer wall | On | Better size accuracy for the snap fit. |
| Seam | Back | Hides the seam on the lanyard tab side. |
| Elephant foot compensation | 0.1 mm | Stops the first layer spreading, which would make the face edge flare and the lid fit tight. |
| Supports | Off | No part needs them (see section 6). |
| Brim | None | The parts are flat bottomed and stick on their own. |
| Outer / inner wall / first layer speed | per printer, below | Slower outer walls give the best visible surface. On parts this small it costs only a few minutes. |

| Printer | Outer wall | Inner wall | First layer |
|---|---|---|---|
| A1, A1 mini | 80 mm/s | 150 mm/s | 30 mm/s |
| Ender-3 V3 SE | 45 mm/s | 70 mm/s | 25 mm/s |
| Ender-3 V2 | 28 mm/s | 40 mm/s | 18 mm/s |
| MK4S | 45 mm/s | 80 mm/s | 25 mm/s |

## 3. Material

| Material | Softens at about | Good for | Watch out for |
|---|---|---|---|
| PLA | 55 to 60 °C | First test prints, crispest grooves, easiest to print | Warps if left on a car dashboard in summer; snaps rather than bends |
| **PETG** (recommended) | 70 °C | The case you wear: tougher snap fit, handles sweat and skin oils | Strings a little; on a smooth or Creality PC plate use glue stick as a release layer |
| PCTG | 75 °C | Best drop toughness | Not every brand is easy to find |
| ASA | 95 °C | Only if it will sit on a hot dashboard | Fumes, warps on open printers; not a beginner material |

A pocket or a car seat stays under 55 °C; a dashboard in the sun can reach 70 °C. Never mix PLA and PETG in one lid: they do not bond.

**Dry your filament.** Wet PETG strings and leaves blobs in the speaker grille. PLA 45 °C for 6 hours, PETG 55 to 65 °C for 6 hours. Store spools in a sealed bag with desiccant.

## 4. First prints and calibration

* **A1, A1 mini, MK4S:** they calibrate themselves. Leave flow dynamics / auto calibration on.
* **Ender-3 V3 SE, Ender-3 V2:** in OrcaSlicer's *Calibration* menu run, in this order: temperature tower, flow rate, pressure advance (check your firmware supports linear advance first), then the tolerance test. On the V2, level the bed carefully first; everything else depends on it.

Then:

1. Print the **base** alone in PLA and dry fit the battery, the boards and the speaker. Fix any parameter (section 9) before you print the rest.
2. Print the **0.10 mm lid** (`lid_high_tolerance`). If it closes with a firm click, keep it. If it will not close without real force, print the **0.25 mm lid** (`lid_low_tolerance`) instead; it is looser and can be glued.
3. Print the wear case in PETG.

## 5. Plates and print times

Print one case per colour group:

* **Plate 1, case colour:** base, speaker cover (`speaker_back_cover` or `speaker_seal`), and on the rectangle the `sd_door`.
* **Plate 2, the lid** with its inlay (section 7).

Several parts on one plate print better than one tiny part alone: each layer gets more time to cool.

Slicer estimates for one whole case (base, lid, inlay and the small parts), with the preset:

| Printer | Time | Filament |
|---|---|---|
| A1, A1 mini | about 30 min | 8 to 10 g |
| Ender-3 V3 SE | about 40 min | 8 to 9 g |
| MK4S | about 55 min | 8 to 10 g |
| Ender-3 V2 | about 80 min | 8 to 10 g |

## 6. Warnings you can ignore

OrcaSlicer may show two yellow warnings. Both are expected:

* **"floating regions" on a base.** It points at short bridges: the roof of the microSD slot (circle), the roof of the microSD door slot (rectangle) and the roof of the speaker channel (triangle). Each is held at both ends and spans 7 to 16 mm, which every printer here bridges without support. The preset prints them slowly with the fan at full. Do not turn supports on: support inside these slots is very hard to remove.
* **"floating cantilever" or "floating regions" on a lid printed alone.** That is the layer that bridges over the empty inlay recess. It is fine; with the inlay printed it does not appear.

## 7. The two colour face

The face is the first two layers of the lid (0.40 mm). `lid_inlay` fills the recess in the second colour. A dark inlay in a light lid reads best: 0.4 mm of black hides what is behind it, 0.4 mm of white does not quite.

**With an AMS lite (A1, A1 mini) or an MMU3 (MK4S).** Best result, about 15 minutes.

1. Drag `lid_high_tolerance.stl` and `lid_inlay.stl` in together and answer **Yes** when OrcaSlicer asks whether to load them as one object with several parts.
2. In the object list, give the lid filament 1 and the inlay filament 2.
3. A1 and A1 mini: in the process settings, *Multimaterial*, turn **Prime tower off**. The A1 purges into its chute, so the tower only wastes filament. MMU3: keep the prime tower.
4. Leave the flush volumes at the default: the first lines after a colour change are on the visible face.
5. Several lids on one plate share the same colour changes, so the waste per lid drops.

**Single colour printers (Ender-3 V3 SE, Ender-3 V2, A1 without AMS, MK4S without MMU).** Easiest:

1. Load `lid_high_tolerance.stl` alone.
2. In the preview, drag the layer slider to the layer at **0.56 mm** (the third layer), right click the **+** and choose *Add color change*.
3. Start with the face colour. When the printer stops, swap to the second colour and resume.

The pattern then shows as clean 0.4 mm deep recesses in the second colour, instead of flush. It is one swap and almost impossible to get wrong.

For a flush face on a single colour printer, slice the lid and inlay as in the AMS steps, then in the printer settings turn on *Manual filament change* (the printer pauses with M600 at each colour change). That is two swaps per plate, on the first and second layers. The MK4S and an Ender-3 V2 with the Professional Firmware handle M600 well; on the A1 use Bambu Studio's *Multi-color with external* option; on the Ender-3 V3 SE test M600 on a scrap print first.

**Paint** works too: print the lid alone on a smooth plate, dab acrylic into the recess, wipe the face with a dry cloth, clean the rest with isopropyl alcohol, then seal with a clear water based varnish.

## 8. After printing

1. Let the plate cool, then flex it. PETG lets go best when cold.
2. Clean the face edge with a deburring tool or a blade held at 45°.
3. Twist a 1.2 to 1.5 mm drill bit by hand through the mic, LED and reset holes. Clear the speaker grille with a needle, not a drill.
4. Test the snap fit **before** you fit the electronics: close and open the lid about ten times.
   * Too tight: sand the tongue lightly with 400 to 600 grit, or print the 0.25 mm lid.
   * Too loose: print the 0.10 mm lid, or glue the lid.
5. Glue: superglue for PLA, epoxy for PETG (superglue does not hold on PETG for long). Remember that a glued lid means no battery access.

## 9. Measure your parts first

These values depend on your exact parts. Check them with calipers, change them in the design's `.sc` file, and run `python3 tools/solidcraft/export.py <folder>` to rewrite the print files.

| Design | Measure | Parameter (now) |
|---|---|---|
| All | Speaker length, width, thickness | `spk_l` 16, `spk_w` 9, `spk_t` 3 mm |
| Circle | Battery thickness | `bat_t` 5 mm (plus `bat_swell` 0.2 mm) |
| Circle | Gap between the two stacked board backs (battery wires) | `stack_gap` 0.8 mm |
| Rectangle | Battery length | `bat_l` (30.5 mm for 502030, 40.5 mm for 502040) |
| Rectangle | Battery wire thickness under the boards | `wire_gap` 1 mm |
| Rectangle | PicoBlade connector height after trimming | (check the lid clears it) |
| Rectangle | microSD door: stiff or rattling after printing | `proud` 0.2 mm, `c` 0.15 mm |
| Triangle | Nothing: it keeps Omi's own fit | |

## Sources

* OrcaSlicer settings and calibration: the [OrcaSlicer wiki](https://github.com/OrcaSlicer/OrcaSlicer/wiki) and the stock printer profiles in its source.
* Strength against layer height and wall count: CNC Kitchen tests on [layer height](https://www.cnckitchen.com/blog/the-influence-of-layer-height-on-the-strength-of-fdm-3d-prints) and [extrusion width](https://cnckitchen.com/blog/the-effect-of-extrusion-width-on-strength-and-quality-of-3d-prints).
* Car temperatures: [Arizona State University](https://news.asu.edu/20180516-discoveries-asu-study-hot-cars-can-hit-deadly-temperatures-within-one-hour).
* Drying: [Prusa knowledge base](https://help.prusa3d.com/article/drying-filament_332086). Gluing PETG: [Hackaday](https://hackaday.com/2025/01/30/comparing-adhesives-for-gluing-petg-prints).
* Colour opacity: [Prusa HueForge transmission values](https://help.prusa3d.com/article/hueforge-filament-transparency-values-and-hexcodes_762314).
* Manual colour changes: [Prusa colour change](https://help.prusa3d.com/article/color-change_1687), the [mriscoc Professional Firmware](https://github.com/mriscoc/Ender3V2S1) for the Ender-3 V2.

To check the presets yourself: `python3 tools/print_profiles.py` writes them and `python3 tools/print_check.py --omi` slices every part on all five printers.
