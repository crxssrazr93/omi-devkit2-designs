# Rectangle enclosure in SolidCraft

Parametric versions of the rectangle case for [SolidCraft](https://github.com/tangency-labs/solidcraft)
(built and checked with SolidCraft 0.50). Unlike the STEP files, these keep the full feature
history: sketches, extrudes, chamfers, fillets, patterns and moves, all driven by named
parameters.

| File | Battery |
|---|---|
| `rectangle.sc` | 502030 |
| `../../rectangle_502040/solidcraft/rectangle_502040.sc` | 502040 |
| `sd_door.sc` | The microSD door on its own (the first pilot) |

Each design holds five bodies, already placed where the published STEP files have them:
`Base`, `Lid`, `Lid inlay`, `Speaker cover` and `SD door`.

## Parameters worth knowing

| Parameter | What it does |
|---|---|
| `fit` | Lid fit: 0.10 mm is the high tolerance lid, 0.25 mm the low tolerance lid |
| `floor_t`, `lid_skin`, `wire_gap` | Floor, lid top and the gap under the boards; the case height follows |
| `tongue_t`, `rim_t`, `rim_h`, `fit_hi` | Snap joint; `wall` is worked out from them |
| `er`, `er_top` | Bottom and top edge rounds (each is a 45 degree chamfer rounded at the top, so it prints without supports) |
| `in_x0`, `in_x1`, `in_y0`, `in_y1`, `in_r` | Inner cavity |
| `btn_x`, `btn_y`, `mic_x`, `led_x`, `reset_x` ... | XIAO features under the lid holes; the web is centred on the button |
| `c`, `F`, `grip_n` ... | microSD door clearance, flange width and grip grooves |
| `groove_w`, `groove_d` | Web groove width and depth (the inlay follows) |

## Differences from the STEP files

Checked by volume and bounding box against `../export/*.step`:

| Part | SolidCraft | Published STEP |
|---|---|---|
| Base | 3767.91 mm3 | 3767.86 mm3 |
| Speaker cover | 146.83 mm3 | 146.83 mm3 |
| microSD door | 287.98 mm3 | 287.97 mm3 |
| Lid (high tolerance) | 2286.20 mm3 | 2283.13 mm3 |
| Lid inlay | 206.17 mm3 | 209.19 mm3 |

The base, cover and door match. The lid and inlay differ by about 1 percent. Here the
FreeCAD script merged the tiny slivers of lid left between threads and the frame into the
grooves; SolidCraft cuts the grooves as drawn. The threads are smooth curves
here (the FreeCAD script cut them as six straight pieces). The lid and its inlay are cut
from one sketch, so they still fit each other exactly.

## Limits

* The web is drawn for one battery size. Its threads are clipped to the lid when the
  design is generated, so changing `bat_l` in `rectangle.sc` gives a longer case with a
  502030 web. Use `rectangle_502040.sc` for the longer case.
* The tab edge round is 0.5 mm. The 0.8 mm the shared tab asks for does not fit round
  the cord slot; the FreeCAD script fell back to 0.5 mm too.
* Not printed or tested on hardware.

## Rebuilding

The designs are generated, not drawn by hand:

    python3 tools/solidcraft/rect_build.py          # 502030
    python3 tools/solidcraft/rect_build.py 502040   # 502040
    jq -s add rectangle/solidcraft/build/[0-9]*.json > all.json
    solidcraft-cli run all.json --save rectangle.sc

The generator writes one command script per stage (`build/01_params.json` to
`build/10_place.json`), so a stage can also be replayed on its own.
