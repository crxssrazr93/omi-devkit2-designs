"""Build the wire guides (STL), check every wire path, and write the cut lists.

    <python with tools/smooth_frame/requirements.txt> tools/wire_guide/build.py [design ...]

Designs: triangle, triangle_tron, rectangle, rectangle_502040, circle_smooth_pod. Each guide is a
signed distance field meshed with marching cubes (as the smooth pod's frames are):
  * flat guides (under the boards): a plate with round bottomed channels, pockets at the solder joints,
    a groove under the solder bridges where the boards meet, ramps where the battery leads come up;
  * the smooth pod: two stencil plates under the boards (slots through each, every wire lying on the
    layer below it) and the button's seat on the XIAO's shield, with grooves for the button's leads.
Writes <design>/export/wire_guide*.stl (and the smooth pod's button_seat.stl) (in place on the boards, in the frame of the design's
export/base.stl; flat guides print as they are,
channels up) and tools/wire_guide/out/<design>.json (wire paths and lengths, for renders and guides).
Fails if a wire comes closer than its own radius to a part, another wire, or bends steeper than 46 deg.
"""
import json
import math
import os
import sys

import numpy as np
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from stl import mesh as stlmesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths as P  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
VOX = 0.07
R_CH = 0.32            # channel radius (wire 0.275 + 0.045)
HW = 0.9               # strip half width round a wire (walls 0.58 mm beside a channel)
POCKET_R = 0.95
FAIL = []
MESH = [True]
MODEL_FRAME = [False]  # set while building the smooth pod (its export/base.stl has the boards along x)


def dense_wires(wires):
    for w in wires:
        w["dense"] = np.array(P.round_path(w["pts"]))
        w["length"] = P.length(w["dense"].tolist())
    return wires


def plate_sdf(G, plate):
    x0, y0, x1, y1 = plate["outline"]
    r = plate["r"]

    def rrect(a0, b0, a1, b1, rr):
        cx, cy, hx, hy = (a0 + a1) / 2, (b0 + b1) / 2, (a1 - a0) / 2 - rr, (b1 - b0) / 2 - rr
        qx, qy = np.abs(G[0] - cx) - hx, np.abs(G[1] - cy) - hy
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rr
    d2 = rrect(x0, y0, x1, y1, r)
    for (a0, b0, a1, b1) in plate.get("extra", []):
        d2 = np.minimum(d2, rrect(a0, b0, a1, b1, 0.6))
    dz = np.maximum(plate["z0"] - G[2], G[2] - plate["z1"])
    return np.maximum(d2, dz)


def channels_sdf(G, wires, open_up=0.6):
    """Round bottomed channels: within R_CH of the path, and the slot above it up to open_up over the
    wire's centre (so a wire presses in from above; deeper parts, under the pedestal, stay tunnels).
    Battery leads run under the other wires, so their slot opens downwards (grooves in the underside)."""
    d = np.full(G[0].shape, 1e9)
    pts = np.stack([g.ravel() for g in G], axis=1)
    for w in wires:
        down = w["group"] == "battery"
        dn = w["dense"]
        t3 = cKDTree(dn)
        dist3, _ = t3.query(pts, distance_upper_bound=3.0)
        t2 = cKDTree(dn[:, :2])
        dist2, idx = t2.query(pts[:, :2], distance_upper_bound=3.0)
        idx = np.minimum(idx, len(dn) - 1)
        zc = dn[idx, 2]
        if down:
            slot = np.maximum(dist2 - R_CH, np.maximum(pts[:, 2] - zc, (zc - 3.0) - pts[:, 2]))
        else:
            slot = np.maximum(dist2 - R_CH, np.maximum(zc - pts[:, 2], pts[:, 2] - (zc + open_up)))
        tube = dist3 - R_CH
        d = np.minimum(d, np.minimum(tube, slot).reshape(G[0].shape))
    return d


def pockets_sdf(G, pockets, r=POCKET_R):
    d = np.full(G[0].shape, 1e9)
    for (x, y) in pockets:
        d = np.minimum(d, np.hypot(G[0] - x, G[1] - y) - r)
    return d


def box_sdf(G, x0, x1, y0, y1, z0, z1):
    q = [np.maximum(a0 - g, g - a1) for g, a0, a1 in ((G[0], x0, x1), (G[1], y0, y1), (G[2], z0, z1))]
    return np.maximum(np.maximum(q[0], q[1]), q[2])


def mesh_out(sdf, origin, name):
    sdf = np.pad(sdf, 1, constant_values=1.0)                # closed at the grid's edges
    v, f, _, _ = marching_cubes(sdf, 0.0, spacing=(VOX, VOX, VOX))
    v = v + np.array(origin) - VOX
    if MODEL_FRAME[0]:                                      # smooth pod: placed (x, y) to the export's model frame
        v = np.stack([-(v[:, 1] + 0.206), v[:, 0], v[:, 2]], axis=1)
    try:
        import fast_simplification
        v, f = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int64), 0.6)
    except ImportError:
        pass
    m = stlmesh.Mesh(np.zeros(len(f), dtype=stlmesh.Mesh.dtype))
    m.vectors[:] = v[f]
    m.save(name)
    vol = abs(m.get_mass_properties()[0])
    print(f"  {os.path.relpath(name, ROOT)}: {len(f)} triangles, {vol:.1f} mm3, z {v[:, 2].min():.2f}..{v[:, 2].max():.2f}")
    return vol


def fences_sdf(G, fences, z0, z1):
    """The locating walls (paths.corner_fence / side_fence): each a wall FENCE_T thick from the plate's top up to
    FENCE_H over the board's underside, on a wider footing through the plate (z0..z1)."""
    q = np.stack([G[0][:, :, 0].ravel(), G[1][:, :, 0].ravel()], axis=1)
    d = np.full(G[0].shape, 1e9)
    for f in fences:
        for key, half, za, zc in (("wall", f["t"] / 2, z1 - 0.05, f["zb"] + P.FENCE_H), ("foot", f["foot_w"] / 2, z0, z1)):
            line = np.array(f[key], float)
            pts = np.concatenate([np.linspace(a, b, max(2, int(np.hypot(*(b - a)) / 0.03))) for a, b in zip(line[:-1], line[1:])])
            r, _ = cKDTree(pts).query(q)
            d2 = (r - half).reshape(G[0].shape[:2])[:, :, None]
            d = np.minimum(d, np.maximum(d2, np.maximum(za - G[2], G[2] - zc)))
    return d


def fence_extent(fences, lo, hi):
    """Grow a grid's box (lo, hi) to take the walls."""
    if not fences:
        return lo, hi
    xy = np.array([p for f in fences for p in f["wall"] + f["foot"]])
    top = max(f["zb"] for f in fences) + P.FENCE_H
    m = max(f["foot_w"] for f in fences) + 0.6
    return ((min(lo[0], xy[:, 0].min() - m), min(lo[1], xy[:, 1].min() - m), lo[2]),
            (max(hi[0], xy[:, 0].max() + m), max(hi[1], xy[:, 1].max() + m), max(hi[2], top + 0.3)))


def check_fences(design, fences, wires, holes, z1):
    """The walls clear every wire's channel and every pad hole's pocket: the footings (in the plate, up to z1)
    the wires at the plate's level, the walls the wires up to just over their tops."""
    if not fences:
        return
    W = np.concatenate([w["dense"] for w in wires])
    for i, f in enumerate(fences):
        for key, half in (("wall", f["t"] / 2), ("foot", f["foot_w"] / 2)):
            line = np.array(f[key], float)
            pts = np.concatenate([np.linspace(a, b, 40) for a, b in zip(line[:-1], line[1:])])
            t = cKDTree(pts)
            r, _ = t.query(W[:, :2])
            near = (r < half + R_CH + 0.1)
            if key == "wall":
                near &= (W[:, 2] > z1 - R_CH - 0.1) & (W[:, 2] < f["zb"] + P.FENCE_H + R_CH + 0.1)
            else:
                near &= W[:, 2] < z1 + R_CH + 0.1
            if near.any():
                FAIL.append(f"{design}: wall {i} {key} meets a wire at {W[near][0].round(2).tolist()}")
            if holes:
                rh, _ = t.query(np.array(holes)[:, :2])
                if (rh < half + POCKET_R + 0.05).any():
                    FAIL.append(f"{design}: wall {i} {key} meets a pad hole's pocket")
    print(f"  {len(fences)} locating walls clear of the wires and pad holes" if not any(design in x and "wall" in x for x in FAIL) else "  locating walls: see the failures")


def grid(lo, hi):
    xs = np.arange(lo[0], hi[0] + VOX, VOX)
    ys = np.arange(lo[1], hi[1] + VOX, VOX)
    zs = np.arange(lo[2], hi[2] + VOX, VOX)
    return np.meshgrid(xs, ys, zs, indexing="ij"), (xs[0], ys[0], zs[0])


def flat_guide(layout, name):
    pl = layout["plate"]
    x0, y0, x1, y1 = pl["outline"]
    for (a0, b0, a1, b1) in pl.get("extra", []):
        x0, y0, x1, y1 = min(x0, a0), min(y0, b0), max(x1, a1), max(y1, b1)
    G, org = grid(*fence_extent(layout.get("fences", []), (x0 - 0.3, y0 - 0.3, pl["z0"] - 0.3), (x1 + 0.3, y1 + 0.3, pl["z1"] + 0.3)))
    body = plate_sdf(G, pl)
    if layout.get("fences"):
        body = np.minimum(body, fences_sdf(G, layout["fences"], pl["z0"], pl["z1"]))
    cut = channels_sdf(G, layout["wires"])
    cut = np.minimum(cut, pockets_sdf(G, layout["pockets"]))
    px0, px1, py0, py1 = layout["bat_pocket"]                # through the guide: the battery pads, their solder, the leads rising
    cut = np.minimum(cut, box_sdf(G, px0, px1, py0, py1, pl["z0"] - 1, pl["z1"] + 1))
    if layout["groove"]:
        gx, gy0, gy1 = layout["groove"]
        cut = np.minimum(cut, box_sdf(G, gx - 0.8, gx + 0.8, gy0, gy1, pl["z1"] - 0.6, pl["z1"] + 1))
    return mesh_out(np.maximum(body, -cut), org, name)


def stencil_guide(lay, n, name):
    """The smooth pod's guide n: a plate over both boards' outline with a slot through it wherever a
    wire passes through its thickness (its own wires, and the other guide's where they rise to their
    holes), the pad holes, and the battery pads' pocket."""
    z0, z1 = lay["plates"][n]
    x0, y0, x1, y1 = lay["outline"]
    fences = lay.get("fences", []) if n == 1 else []
    G, org = grid(*fence_extent(fences, (x0 - 0.3, y0 - 0.3, z0 - 0.3), (x1 + 0.3, y1 + 0.3, z1 + 0.3)))
    body = plate_sdf(G, {"outline": lay["outline"], "z0": z0, "z1": z1, "r": 2.0})
    if fences:
        body = np.minimum(body, fences_sdf(G, fences, z0, z1))
    r = P.WIRE_D / 2
    pts = np.concatenate([w["dense"] for w in lay["wires"]])
    pts = pts[(pts[:, 2] + r > z0) & (pts[:, 2] - r < z1)]
    q = np.stack([G[0][:, :, 0].ravel(), G[1][:, :, 0].ravel()], axis=1)
    d, _ = cKDTree(pts[:, :2]).query(q)
    cut = (d - R_CH).reshape(G[0].shape[:2])[:, :, None] + 0 * G[2]
    if n == 1:                                           # the pad pockets and the BAT pads' pocket are under the boards,
        cut = np.minimum(cut, pockets_sdf(G, lay["holes"]))   # in guide 1 only; guide 2 has just its slots
        px0, px1, py0, py1 = lay["bat_pocket"]
        cut = np.minimum(cut, box_sdf(G, px0, px1, py0, py1, z0 - 1, z1 + 1))
        for rx, ry in lay["reliefs"]:                    # 0.3 mm deep in the top face (against the boards)
            cut = np.minimum(cut, box_sdf(G, rx - 0.6, rx + 0.6, ry - 1.2, ry + 1.2, z1 - 0.3, z1 + 1))
    return mesh_out(np.maximum(body, -cut), org, name)


def seat_part(seat, name):
    """The smooth pod's button seat (paths.smooth_seat): a block round the button and an arm over the
    shield to the edge above D4 and D5, merged and rounded (a 1 mm closing in plan), a wing over the shield
    on the other side, a recess the button sits in, lips down the shield's front and left faces, a foot."""
    from scipy import ndimage
    wires = seat["wires"]
    allp = np.concatenate([w["dense"] for w in wires])
    z0, z1 = seat["z0"], seat["z1"]
    bx, by = seat["button"]
    sx0, sx1, sy0, sy1 = seat["seat"]
    hx0, hx1, hy0, hy1, ht = seat["shield"]
    G, org = grid((hx0 - 1.0, -10.0, 8.2), (hx1 + 0.3, 5.4, z1 + 0.3))
    q = np.stack([G[0][:, :, 0].ravel(), G[1][:, :, 0].ravel()], axis=1)
    d, _ = cKDTree(allp[:, :2]).query(q)
    dm, _ = cKDTree(np.stack([-allp[:, 0], allp[:, 1]], axis=1)).query(q)       # the arm, mirrored: the wing
    m = (d <= HW) | ((q[:, 0] >= sx0) & (q[:, 0] <= sx1) & (q[:, 1] >= sy0) & (q[:, 1] <= sy1)) \
        | ((dm <= HW) & (q[:, 0] >= hx0 - 0.6) & (q[:, 1] <= hy1 - 0.13))
    m = m.reshape(G[0].shape[:2])
    n = int(round(1.0 / VOX))
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    m = np.pad(m, n + 5)
    m = ndimage.binary_fill_holes(ndimage.binary_closing(m, structure=xx * xx + yy * yy <= n * n))[n + 5:-(n + 5), n + 5:-(n + 5)]
    m = m & (G[0][:, :, 0] <= hx1 + 0.53)                # the arm ends over its lip, just past the shield's edge
    wing = seat.get("wing")
    if wing:                                              # the speaker leads' wing, after the closing (it must not fill)
        X, Y = G[0][:, :, 0], G[1][:, :, 0]
        inb = lambda b: (X >= b[0]) & (X <= b[1]) & (Y >= b[2]) & (Y <= b[3])
        m = m | inb(wing["box"])
        for b in wing["bridge"]:
            m = m | inb(b)
        m = m & ~inb(wing["keep_out"])
    inside = m[:, :, None]
    body = np.where(inside, np.maximum(z0 - G[2], G[2] - z1), 1.0)
    gx, gy = G[0][:, :, :1], G[1][:, :, :1]
    over = inside & (gx >= hx0 - 0.6) & (gy <= hy1 + 0.6)
    front = (gy >= hy1 + 0.08) & (gy <= hy1 + 0.53) & (gx >= hx0) & (gx <= hx1)
    left = (gx <= hx0 - 0.08) & (gx >= hx0 - 0.53) & (gy <= hy1 + 0.53)
    # on the right, along the arm's end (it stops at the shield's edge); the leads' channels notch it
    col = int(np.argmin(np.abs(G[0][:, 0, 0] - (hx1 - 0.05))))
    arm_rows = np.broadcast_to(inside[col:col + 1, :, :], inside.shape)
    right = (gx >= hx1 + 0.08) & (gx <= hx1 + 0.53) & (gy <= hy1 + 0.53) & arm_rows
    lips = (G[2] >= 9.4) & (G[2] <= z0 + 0.05) & ((over & (front | left)) | right)
    body = np.where(lips, np.minimum(body, -0.01), body)
    fx0, fx1, fy0, fy1 = seat["foot"]
    body = np.minimum(body, box_sdf(G, fx0, fx1, fy0, fy1, P.XIAO_TOP + 0.05, z0 + 0.1))
    for fx0, fx1, fy0, fy1 in (wing["feet"] if wing else []):
        body = np.minimum(body, box_sdf(G, fx0, fx1, fy0, fy1, P.BFF_TOP + 0.05, z0 + 0.1))
    rc = seat["recess"]
    body = np.maximum(body, -box_sdf(G, bx - 2.05, bx + 2.05, by - 2.05, by + 2.05, z1 - rc, z1 + 1))
    return mesh_out(np.maximum(body, -channels_sdf(G, wires + seat.get("speaker", []))), org, name)


def block_seat(seat, name):
    """The triangle's button seat (paths.tri_seat): a block between the connector's and the shield's faces,
    its underside stepped to the two boards' tops, a channel over the joint's bridges, the button's recess,
    and two holes from the recess's ends down into the channel for the button's leads."""
    x0, x1 = seat["x"]
    y0, y1 = seat["y"]
    T = seat["top"]
    boxes = [(x0, x1, y0, y1)] + [p[:4] for p in seat["plates"]] + [l[:4] for l in seat["lips"]]
    zlo = min(seat["rest"].values()) - 0.3
    G, org = grid((min(b[0] for b in boxes) - 0.3, min(b[2] for b in boxes) - 0.3, zlo),
                  (max(b[1] for b in boxes) + 0.3, max(b[3] for b in boxes) + 0.3, T + 0.3))
    bx, by = seat["button"]
    bottom = np.where(G[0] < seat["xj"], seat["rest"]["lo"], seat["rest"]["hi"])
    body = np.maximum(box_sdf(G, x0, x1, y0, y1, -99, T), bottom - G[2])
    for px0, px1, py0, py1, pz in seat["plates"]:          # over the shield and the connector
        body = np.minimum(body, box_sdf(G, px0, px1, py0, py1, pz, T))
    for lx0, lx1, ly0, ly1, lz in seat["lips"]:             # down the shield's front and back faces
        body = np.minimum(body, box_sdf(G, lx0, lx1, ly0, ly1, lz, T))
    c0, c1, ct = seat["channel"]
    cut = box_sdf(G, c0, c1, y0 - 1, y1 + 1, -99, ct)
    h = seat["half"] + 0.05
    cut = np.minimum(cut, box_sdf(G, bx - h, bx + h, by - h, by + h, seat["floor"], 99))
    cut = np.minimum(cut, pockets_sdf(G, seat["holes"], r=R_CH + 0.05))
    cut = np.minimum(cut, channels_sdf(G, seat["wires"]))     # the leads' grooves from the legs to the holes
    return mesh_out(np.maximum(body, -cut), org, name)


def check(design, wires, parts=None, variant="A", lid=None):
    """Clearances (wire to part, wire to wire), slope and the lid."""
    r = P.WIRE_D / 2
    for w in wires:
        dn = w["dense"]
        if True:
            dd = dn
            if w.get("drop"):                       # goes straight down into its hole at the end (woven by hand)
                dd = dn[np.hypot(dn[:, 0] - dn[-1, 0], dn[:, 1] - dn[-1, 1]) > 1.6]
            s = P.max_slope(dd.tolist())
            if s > 46:
                FAIL.append(f"{design}: {w['name']} bends {s:.0f} deg")
        if parts:
            ends = np.concatenate([dn[:1], dn[-1:]])
            for name, (x0, x1, y0, y1, top) in parts.items():
                if name == "speaker connector" and variant == "B":
                    continue
                inx = (dn[:, 0] > x0 - r) & (dn[:, 0] < x1 + r) & (dn[:, 1] > y0 - r) & (dn[:, 1] < y1 + r)
                low = dn[:, 2] - r < top + 0.02
                far = np.min(np.linalg.norm(dn[:, None, :2] - ends[None, :, :2], axis=2), axis=1) > 1.2
                bad = inx & low & far
                if bad.any():
                    p = dn[bad][0]
                    FAIL.append(f"{design}: {w['name']} hits the {name} at ({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f})")
        if lid is not None:
            zmax = dn[:, 2].max() + r
            if zmax > lid:
                FAIL.append(f"{design}: {w['name']} reaches z {zmax:.2f}, over the lid's {lid}")
    for i in range(len(wires)):
        for j in range(i + 1, len(wires)):
            a, b = wires[i]["dense"], wires[j]["dense"]
            d, _ = cKDTree(b).query(a)
            if d.min() < P.WIRE_D - 0.02:
                k = int(np.argmin(d))
                FAIL.append(f"{design}: {wires[i]['name']} and {wires[j]['name']} {d.min():.2f} mm apart at "
                            f"({a[k][0]:.2f}, {a[k][1]:.2f}, {a[k][2]:.2f})")


def base_points(design, lo, hi, density=40.0):
    """Points on the case base's surface (its export/base.stl) inside the box lo..hi, about `density`
    per mm2, in the frame of the wire paths."""
    from stl import mesh as M
    v = M.Mesh.from_file(os.path.join(ROOT, design, "export", "base.stl")).vectors.astype(float)
    if design == "circle_smooth_pod":                                # model frame -> placed
        v = np.stack([v[..., 1], -v[..., 0] - 0.206, v[..., 2]], axis=-1)
    tmin, tmax = v.min(axis=1), v.max(axis=1)
    v = v[np.all(tmax >= lo, axis=1) & np.all(tmin <= hi, axis=1)]
    area = 0.5 * np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1)
    n = np.maximum(1, np.ceil(area * density)).astype(int)
    rng = np.random.default_rng(1)
    idx = np.repeat(np.arange(len(v)), n)
    a, b = rng.random((2, len(idx), 1))
    m = (a + b) > 1
    a[m], b[m] = 1 - a[m], 1 - b[m]
    t = v[idx]
    pts = t[:, 0] + a * (t[:, 1] - t[:, 0]) + b * (t[:, 2] - t[:, 0])
    pts = np.concatenate([pts, v.reshape(-1, 3)])
    return pts[np.all(pts >= lo, axis=1) & np.all(pts <= hi, axis=1)]


def check_case(design, wires, battery, gap=0.1):
    """Every wire clears the case base by `gap` and the battery's pouch and protection board (apart from
    where a battery lead leaves it)."""
    r = P.WIRE_D / 2
    allp = np.concatenate([w["dense"] for w in wires])
    base = base_points(design, allp.min(axis=0) - 2, allp.max(axis=0) + 2)
    tree = cKDTree(base)
    for w in wires:
        dn = w["dense"][::2]
        d, i = tree.query(dn)
        if d.min() < r + gap:
            k = int(np.argmin(d))
            FAIL.append(f"{design}: {w['name']} is {d.min() - r:.2f} mm from the case at ({dn[k][0]:.2f}, {dn[k][1]:.2f}, {dn[k][2]:.2f})")
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(dn, axis=0), axis=1))])
        for name, (x0, x1, y0, y1, z0, z1) in battery.items():
            q = np.stack([np.maximum(np.maximum(x0 - dn[:, 0], dn[:, 0] - x1), 0),
                          np.maximum(np.maximum(y0 - dn[:, 1], dn[:, 1] - y1), 0),
                          np.maximum(np.maximum(z0 - dn[:, 2], dn[:, 2] - z1), 0)], axis=1)
            dist = np.linalg.norm(q, axis=1)
            skip = run < (0.6 if w["group"] == "battery" else 0)
            bad = (dist < r + 0.03) & ~skip
            if bad.any():
                k = int(np.argmax(bad))
                FAIL.append(f"{design}: {w['name']} touches the battery's {name} at ({dn[k][0]:.2f}, {dn[k][1]:.2f}, {dn[k][2]:.2f})")


def render_path(w, layer, zb):
    """The path as drawn: the bare ends turn up (wires under the boards) or down (on top) through their
    pad holes on a 0.5 mm bend, and a solder joint sits on each pad."""
    pts = [list(p) for p in w["dense"][::4]]
    pts[-1] = list(w["dense"][-1])
    joints = []
    ends = []
    if w["group"] == "battery":                     # ends under the pad on the XIAO's back
        joints.append([*w["pts"][-1][:2], zb - 0.12])
    elif w["group"] == "speaker":                   # from the speaker, ends on top of its connector pin
        joints.append([*w["pts"][-1][:2], w["pts"][-1][2] + 0.1])
    elif w["group"] == "button":                    # starts at the button's leg, ends in a hole
        joints.append(list(w["pts"][0]))
        ends = ["end"]
    else:
        ends = ["start", "end"]
    for which in ends:
        seq = pts if which == "end" else pts[::-1]
        e = np.array(seq[-1])
        prev = np.array(seq[-2])
        d = e - prev
        d[2] = 0
        d = d / (np.linalg.norm(d) or 1)
        up = np.array([0, 0, 1.0]) if layer == "bottom" else np.array([0, 0, -1.0])
        while len(seq) > 2 and np.linalg.norm(np.array(seq[-1]) - e) < 0.5:
            seq.pop()
        c = e - d * 0.5 + up * 0.5
        arc = [list(c - up * 0.5 * np.cos(t) + d * 0.5 * np.sin(t)) for t in np.linspace(0, np.pi / 2, 7)]
        stub = 1.75 if layer == "bottom" else 1.55
        seq += arc + [list(e + up * stub)]
        if which == "end":
            pts = seq
        else:
            pts = seq[::-1]
        joints.append(list(e + up * (1.5 if layer == "bottom" else 0.0)))
    return [[round(float(c), 3) for c in p] for p in pts], [[round(float(c), 3) for c in j] for j in joints]


def r05(x):
    return round(x * 2) / 2


def cut_spec(w):
    """How to cut and strip a wire, as the original triangle guide does it (Step 4): cut it long, strip
    both ends so the insulation is exactly `insulated` mm, push the bare ends through the pad holes,
    solder, trim flush. The insulation runs into the bend up to each hole, 0.375 mm past its centre
    (the triangle's 33.2 mm hole to hole gives the original's 34 mm). Battery leads are cut to `cut` mm
    measured from where they leave the battery, then stripped `strip` mm (Step 6). Button leads: one
    hole end, and `strip` mm bare at the button's leg (0.5 mm short of it)."""
    L = w["length"]
    if w["group"] == "speaker":                     # the speaker's own lead, shortened: from the speaker, 5 mm spare
        cut = r05(L + 5)
        return {"kind": "speaker", "cut": cut, "insulated": cut - 1.5, "strip": 1.5}
    if w["group"] == "battery":
        return {"kind": "battery", "cut": r05(L - 0.3), "insulated": r05(L - 0.3) - 1.0, "strip": 1.0}
    if w["group"] == "button":
        ins = r05(L - 0.1)
        return {"kind": "button", "cut": math.ceil((ins + 12) / 5) * 5, "insulated": ins, "strip": 1.5}
    ins = r05(L + 0.75)
    return {"kind": "holes", "cut": math.ceil((ins + 20) / 5) * 5, "insulated": ins, "strip": None}


def save(design, parts, zb, exits=None):
    os.makedirs(OUT, exist_ok=True)
    data = {}
    n = 0
    for part, wires in parts.items():
        layer = "top" if part.startswith("top") or part in ("seat", "speaker") else "bottom"
        data[part] = []
        for w in wires:
            path, joints = render_path(w, layer, zb)
            if w["group"] == "battery":                 # the cut list's numbers: W1, W2 ... in build order, B+ and B-
                no = "B+" if "BAT+" in w["name"] else "B-"
            elif w["group"] == "speaker":
                no = w["no"]
            else:
                n += 1
                no = f"W{n}"
            data[part].append({"no": no, "name": w["name"], "group": w["group"], "from": w.get("from"), "to": w.get("to"),
                               "length": round(w["length"], 2), **cut_spec(w),
                               "pts": [list(map(float, p)) for p in w["pts"]], "path": path, "joints": joints})
    json.dump(data, open(os.path.join(OUT, design + ".json"), "w"), indent=0)


def shift_y(lay, dy):
    for w in lay["wires"]:
        w["pts"] = [(x, y + dy, z) for (x, y, z) in w["pts"]]
    lay["pockets"] = [(x, y + dy) for (x, y) in lay["pockets"]]
    lay["bat_pads"] = [(x, y + dy) for (x, y) in lay["bat_pads"]]
    a0, a1, b0, b1 = lay["bat_pocket"]
    lay["bat_pocket"] = (a0, a1, b0 + dy, b1 + dy)
    pl = lay["plate"]
    x0, y0, x1, y1 = pl["outline"]
    pl["outline"] = (x0, y0 + dy, x1, y1 + dy)
    pl["extra"] = [(a0, b0 + dy, a1, b1 + dy) for (a0, b0, a1, b1) in pl.get("extra", [])]
    gx, gy0, gy1 = lay["groove"]
    lay["groove"] = (gx, gy0 + dy, gy1 + dy)
    lay["battery"] = {n: (a, b, c + dy, d + dy, e, f) for n, (a, b, c, d, e, f) in lay["battery"].items()}
    for fe in lay.get("fences", []):
        fe["wall"] = [(x, y + dy) for x, y in fe["wall"]]
        fe["foot"] = [(x, y + dy) for x, y in fe["foot"]]


def shift_seat(seat, dy):
    """The seat moved along y with the boards (rectangle_502040)."""
    s = dict(seat)
    s["button"] = (seat["button"][0], seat["button"][1] + dy)
    s["y"] = (seat["y"][0] + dy, seat["y"][1] + dy)
    s["holes"] = [(x, y + dy) for x, y in seat["holes"]]
    s["plates"] = [(a, b, c + dy, d + dy, e) for a, b, c, d, e in seat["plates"]]
    s["lips"] = [(a, b, c + dy, d + dy, e) for a, b, c, d, e in seat["lips"]]
    s["wires"] = [{**w, "pts": [(x, y + dy, z) for x, y, z in w["pts"]]} for w in seat["wires"]]
    return s


def build(design):
    print(design)
    exp = os.path.join(ROOT, design, "export")
    if design in ("triangle", "triangle_tron", "rectangle", "rectangle_502040"):
        lay = P.side_by_side("triangle" if design.startswith("triangle") else "rectangle",
                             exit_x=2.2 if design == "rectangle_502040" else 1.48)
        if design == "rectangle_502040":
            shift_y(lay, -5.0)                               # its base is 10 mm longer, centred: boards 5 mm lower
        dense_wires(lay["wires"])
        check(design, lay["wires"])
        check_case(design, lay["wires"], lay["battery"])
        check_fences(design, lay.get("fences", []), lay["wires"], lay["pockets"], lay["plate"]["z1"])
        if MESH[0]:
            flat_guide(lay, os.path.join(exp, "wire_guide.stl"))
        parts = {"guide": lay["wires"]}
        seat = P.bridge_seat("triangle" if design.startswith("triangle") else "rectangle")
        if design == "rectangle_502040":
            seat = shift_seat(seat, -5.0)
        if True:
            dense_wires(seat["wires"])
            if MESH[0]:
                block_seat(seat, os.path.join(exp, "button_seat.stl"))
            parts["seat"] = seat["wires"]
        save(design, parts, lay["plate"]["z1"])
    elif design == "circle_smooth_pod":
        MODEL_FRAME[0] = True
        lay = P.smooth_guides()
        dense_wires(lay["wires"])
        check(design, lay["wires"])
        check_case(design, lay["wires"], lay["battery"])
        check_fences(design, lay["fences"], [w for w in lay["wires"] if w["guide"] == 1], lay["holes"], lay["plates"][1][1])
        seat = P.smooth_seat()
        for w in seat["wires"] + seat["speaker"]:
            w["drop"] = True
        dense_wires(seat["wires"] + seat["speaker"])
        cut = {**P.S_PARTS, "speaker connector": (-3.07, 4.58, -0.05, 5.15, 10.4)}    # its top cut off at the pins
        check(design + " seat", seat["wires"] + seat["speaker"], cut, lid=11.7)
        if MESH[0]:
            for n in (1, 2):
                stencil_guide(lay, n, os.path.join(exp, f"wire_guide_{n}.stl"))
            seat_part(seat, os.path.join(exp, "button_seat.stl"))
        save(design, {"guide_1": [w for w in lay["wires"] if w["guide"] == 1],
                      "guide_2": [w for w in lay["wires"] if w["guide"] == 2], "seat": seat["wires"],
                      "speaker": seat["speaker"]}, lay["zb"])
        MODEL_FRAME[0] = False


if __name__ == "__main__":
    if "--check" in sys.argv:                                    # paths, checks and lengths only, no meshes
        MESH[0] = False
        sys.argv.remove("--check")
    names = sys.argv[1:] or ["triangle", "triangle_tron", "rectangle", "rectangle_502040", "circle_smooth_pod"]
    for d in names:
        build(d)
    if FAIL:
        print("\nCHECKS FAILED:")
        for f in FAIL:
            print("  " + f)
        sys.exit(1)
    print("all checks passed")
