# Circle smooth pod (watch and pendant frames)

> **Not tested.** Nothing here has been printed, assembled or worn yet. The fit of the boards, the twist lock, the click and the strength of the frames are checked in the model and the slicer only. Print the base and one frame first and check them before you build the rest.

A plain round pod, 51.9 mm across and 13.7 mm thick, with a flat top plate and a rounded edge. The pod itself is a simple flat sided puck: a flat back, a straight round side with three small lugs, and the top plate. It twists into one of two frames, and the frame gives it its round, soft look:

* a **watch frame** with two strap loops for a 20 mm strap, curved slightly under so it sits on the wrist;
* a **pendant frame** with one loop for a cord, in the same style.

![Views](renders/sheet.png)

## How it locks

* The pod has three lugs on its side, 3 mm wide, 3 mm tall and 0.8 mm proud. They are spaced unevenly, so the pod goes into a frame only one way round.
* Each frame has three small notches in its front edge and a pocket inside behind each one, and a **release button** on its side: a pill flush with the frame, the same shape as the microSD and USB-C openings.
* **To put it in:** hold the pod face up, line the lugs up with the notches, drop it in, then turn it **anticlockwise** (seen from the front) about 20 degrees until it clicks. You do not touch the button.
* **To take it out:** take the watch off (or hold the pendant frame), press and hold the button, turn the pod clockwise about 20 degrees and lift it out the front. You only need to hold the button for the first millimetre or two of the turn.
* Locked, the pod can move about 0.2 mm up or down before the lugs bear. Pressing the button without turning does nothing; let go and it stays locked.
* The notches, pockets and button keep clear of the openings: the USB-C port, the speaker grille and the microSD slot stay open in both frames, so you can charge it, hear it and change the card without taking it out.

![The release button](renders/watch_button_close.png)

### How the latch works

* **In the pod:** a spring arm is cut into the side wall (10 mm long, 1 mm thick) with a small tooth at its free end, 0.6 mm proud. A hidden 0.8 mm gap behind the arm lets it flex inward; the wall behind that stays solid, so the case is still closed.
* **In the frame:** the button is a spring strip cut free on three sides by a 0.5 mm slit, tapering from 1.2 mm thick where it joins the frame to 0.9 mm at its free end. A small nub on its inside rests 0.1 mm off the pod's tooth.
* **Locking:** as the pod turns in, the tooth rides along the frame's inner wall (the pod's arm flexes 0.4 mm) and snaps into a notch behind the button. Its locking face is square, so the pod cannot turn back on its own; forcing it out without the button would take an estimated 4 N·m, more than ten times a firm twist.
* **Releasing:** pressing the button pushes the tooth back into the pod, clear of the notch. A ledge inside the frame stops the button at 0.85 mm of travel (with or without the pod in), enough to release with a margin, so a hard press cannot over bend it.
* **Strength (estimates):** the strip bends at most 1.5 % at the stop and about 1.1 % in a normal release press, within what printed PETG takes for thousands of presses. Both springs bend along the print layers, which is the strong direction.

### First use: snap the two print ties

Each spring is printed with a tiny tie (about 0.4 by 0.5 mm) across the slit at its free end, so the printer can bridge its underside instead of laying it in the air. Break both before the first use:

* **Pod:** push the tooth in firmly with a fingernail until you feel the tie give. If it does not, run a craft knife blade down the narrow slit at the tooth's end.
* **Frame:** with the pod out, press the button firmly once; the tie behind its free end snaps. If it does not, cut it from the inside of the frame with a craft knife.

Then trim any stub so the arm and the button move freely.

## Board layout

The boards lie **end to end** instead of folded: the XIAO with its USB-C port at the wall, and the Audio BFF face up beyond the XIAO's far end with its microSD socket at the opposite wall. This makes the pod 1.8 mm thinner than the folded circle and puts both ports in the middle of the wall. The speaker box sits beside the two boards and the 30 x 20 mm battery lies underneath them.

The circuit is the same as the circle's and the triangle's. The boards are joined by **11 wires** instead of the circle's short vertical links:

| Edge | Wires |
| --- | --- |
| XIAO D0 to D6 row | D0 to A0, D1 to A1, D2 to A2, D3 to A3, D4 to SDA, D5 to SCL |
| XIAO 5V to D7 row | GND to G, 3V3 to 3V, D10 to MO, D9 to MI, D8 to SCK |
| Not wired between the boards | XIAO 5V, XIAO D7, BFF RX, and the D6 / TX pair |
| On the BFF | Short jumper from 5V to 3V, as in the triangle guide |

* Use thin insulated wire (30 AWG) and lay it flat along the tops of the boards. Check each pad's label on the boards themselves before you solder: once the BFF lies face up beyond the XIAO, its pins are no longer directly opposite their partners, so some wires cross the board.
* Compare the table with `pics/circuit.jpg` in the Omi repo before soldering.
* The battery wires run under the boards. There is 1 mm between the battery and the boards, so use 30 AWG (or thinner) battery wire and one layer of kapton tape.
* The boards rest on two end ledges, and a shelf carries the microSD card from the BFF's socket to the slot in the wall.

## Button

The lid flexes in a ring round its centre (the groove in the top plate is the hinge), as on the circle. With the boards end to end, the lid's centre is over the gap between the XIAO's far end and the BFF, not over the XIAO's shield as in the folded circle.

* Glue the button at the centre of the board pair, across the gap.
* The button then sits lower than on the shield. Before you close the lid, raise it on one or two layers of foam tape until it just touches the underside of the lid (press the lid on: you should feel the button click when you press the centre, and not before).
* Solder one leg to the D4 to SDA wire and the other to the D5 to SCL wire, as in the original Step 3.

## Printing

Read `../PRINTING.md` first; everything there applies. These numbers are for a **Bambu Lab A1 or A1 mini** with a 0.4 mm nozzle (the repo's tested presets in `../print_settings`, or Bambu Studio's 0.20 mm Standard profile). Every part fits the A1 mini's 180 mm plate.

| File | On the plate | Supports | Time, A1 | Weight |
| --- | --- | --- | --- | --- |
| `base` | as exported, back down | none | 17 min | 6.6 g |
| `lid_high_tolerance` | as exported, top face down | none | 15 min | 5.4 g |
| `lid_low_tolerance` | as exported, top face down | none | 15 min | 5.3 g |
| `speaker_back_cover` | as exported | none | 1 min | 0.3 g |
| `frame_watch` | as exported, front edge down | tree, on build plate only | 30 min | 7.9 g |
| `frame_pendant` | as exported, front edge down | tree, on build plate only | 23 min | 6.7 g |

* All files are already the right way up. Do not rotate them.
* **The pod's parts need no support.** The lid's rounded edge is a 45 degree bevel rounded at both ends, so it prints top face down with no support. The lugs and the latch tooth have a 45 degree underside, and the latch arm has a 45 degree underside and a print tie (see First use).
* **The frames need support only outside.** Turn supports on with type **Tree (auto)** and tick **On build plate only** (Bambu Studio and OrcaSlicer both have these under *Support*). That puts small trees under the strap loops (or the cord loop) and under the tops of the three openings. Nothing goes inside the lock pockets or the button: its slits have 45 degree faces and the strip has a print tie, so they print without support. Snap the trees off and clean the spots with a knife.

### Material: PETG for everything

* Print **every part in PETG** (PCTG is even tougher, if you can get it). This includes the first test print: `../PRINTING.md` suggests PLA for a first test, but here the latch's springs would behave differently in PLA and may crack, so the test would tell you little. Do not use PLA: the latch's two springs flex every time you lock or unlock, and PLA cracks and slowly loses its spring; it also softens at about 55 °C (a car in the sun), where PETG holds to about 70 °C.
* **What to buy for an A1:** a 1 kg spool of **Bambu PETG HF** (the A1 has a ready profile for it; a generic PETG works too, with its own profile). The whole set is about 35 g, so one spool lasts a long time. For the two tone look in the renders, get two colours; the A1 prints one part at a time, so no AMS is needed.
* **Keep it dry.** PETG takes up moisture from the air, and damp PETG strings and prints weak. Store it in a dry box with desiccant, or dry it (65 °C for 4 to 6 hours) if it starts to string.
* **Plate:** the **Textured PEI** plate. PETG releases from it cleanly. On a smooth PEI plate PETG can bond too hard and tear the surface; use glue stick there.

### Settings that matter for the latch

Start from Bambu Studio's **0.20 mm Standard** profile with the PETG HF filament profile, and change these:

* **Wall loops: 4.** The springs (1 mm and 0.9 to 1.2 mm thick) are then made of wall lines only, with no infill inside, which is what makes them strong and springy.
* **Seam position: Back** (or Aligned), so the seam does not land on the button or the tooth. Check in the preview that it is away from them.
* **Elephant foot compensation: 0.15 mm** (Quality tab). The frames print front edge down; a squashed first layer would make the pod tight at the front.
* Keep **infill at 15 % or more**; the thin parts are walls only anyway.

### First print: test the fit

Print the **base and the pendant frame** first (about 40 minutes together). Snap the ties (see First use), then twist the empty base into the frame a few times: it should drop in freely, click at the end of the turn, hold firmly, and come out with the button pressed. Press the button 100 or so times and look where the strip joins the frame: if the plastic turns white there, it is bending too far (see Tuning). Then print the rest.

* The times and weights are the slicer's estimates. The A1 mini is within a minute of the A1 on every part.

## Tuning the fit

The pod is `solidcraft/circle_smooth_pod.sc`, written by `python3 tools/solidcraft/circle_build.py plain pod`. The frames are written by `tools/smooth_frame/sdf_frame.py`. After a change, rebuild and run the checks (see Files).

| Where | Value | Now | Change it when |
| --- | --- | --- | --- |
| `sdf_frame.py` | `FIT` | 0.2 mm | The pod is tight or loose in the frame (gap per side) |
| `sdf_frame.py` | `BTN_RIN` | 28.0 mm (strip 1.2 mm thick at its root) | The button is too stiff (larger, thinner strip) or too soft (smaller) |
| `sdf_frame.py` | `BTN_STOP` | 0.85 mm | The button does not release the pod (more) or the strip turns white where it joins the frame (less) |
| `sdf_frame.py` | `BTN_END` | `curve` | Another look for the button's end: `half`, `ring` or `wrap` (see the comments) |
| `circle_build.py` | `LATCH` | on | Set `LATCH=0` for the twist lock with click ramps instead (then use `CLICK` in `sdf_frame.py`) |
| `circle_build.py` | `lug_w`, `lug_p`, `lug_z0`, `lug_z1` | 3 mm, 0.8 mm, 6 to 9 mm | Lugs break or the notches look too big (change the frame's `LUG_` values to match) |
| `sdf_frame.py` | `strap_loop(strap=...)` | 20 mm | Your strap is another width |
| `sdf_frame.py` | `LOOP_DROP`, `P_LOW`, `Z_PEAK` | 1.8 mm, 1.7, 7 mm | The watch frame should curve under more or less |

## Files

* `solidcraft/circle_smooth_pod.sc` is the pod's design and the source of its print files. Its build steps are in `solidcraft/build/`.
* `export/` holds the print files: `base`, `lid_high_tolerance`, `lid_low_tolerance` and `speaker_back_cover` as STEP and STL, and `frame_watch` and `frame_pendant` as STL (the frames are meshes made from a distance field, so there is no STEP).
* `renders/` holds the product renders, made in Blender with `tools/smooth_frame/render_pod.py`.
* `tools/smooth_frame/` makes and checks the frames:
  * `sdf_frame.py` builds a frame (`regen_frames.sh` builds both with the settings above);
  * `frame_fit.py` checks the pod in a frame: it drops in clear, turns with only the latch tooth touching, sits clear when locked, and how far it lifts;
  * `latch_probe.py` checks the button inside the frame (the stop ledge's gap, the nub, the tie) and works out the strip's bending strain;
  * `overhang.py` finds surfaces steeper than 45 degrees in the print orientation, by angle round the pod, so a latch change that would need support shows up;
  * `components.py` counts the separate pieces in a mesh (a button cut free of its frame would show as a second piece);
  * `winding.py` checks that a mesh's faces point outward (`overhang.py` relies on it);
  * `lug_angles.py` finds lug positions clear of the openings;
  * `export_smooth.py` writes `export/` (the frames turned front edge down);
  * `render_pod.py` and `run_render.sh` render the pod in its frames.

## Known risks

* Not printed or assembled yet. Check the boards, battery and speaker in a printed base before you print the lid.
* The 11 wires along the boards are longer than the circle's vertical links. Keep them flat and tidy so the lid closes, and check each one for continuity and for shorts to its neighbours.
* The button height depends on your button; shim it as described above.
* The XIAO antenna lies next to the BFF and over the battery. Check Bluetooth range with the lid off first.
* The latch's feel and strength are estimates from beam sums and published PETG data, not tests. Check the first print as described under Printing, and tune `BTN_RIN` and `BTN_STOP` if needed.
* The print ties are small on purpose; if your printer fuses a slit shut beside a tie, cut it free with a craft knife.
* Not water resistant: the openings and the button's slit let water in. Fine for daily wear, not for swimming or the shower.
* A watch strap must be 20 mm wide and at most about 3 mm thick to pass through the loops (a single pass or NATO style strap).
