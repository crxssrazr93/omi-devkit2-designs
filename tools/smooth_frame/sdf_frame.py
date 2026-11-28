"""Smooth pod frame as a signed distance field, meshed with marching cubes.

    sdfenv/bin/python sdf_frame.py <watch|pendant> [voxel_mm]  -> blender/frame_<kind>.stl

Placed frame of circle_smooth_pod.sc (mm): puck centred at (0, Y0), back at z = 0. USB-C faces
270 deg, microSD 90 deg, the speaker grille 180 deg; the free side is 0 deg.
Ring: full height of the puck's side, its outside one convex curve from the back lip to the front
lip, so the flat sided puck reads round. Watch: two strap loops (U arms closed by the ring) on the
135/315 diagonal, joined to the ring with a smooth union (flared necks). Pendant: the same loop
sized for a cord at 0 deg. Openings at USB-C, the grille and the microSD slot. Twist lock: entry
slots from the front lip, lock pockets and click bumps for the puck's three lugs (see frame_fit.py).
"""
import math, os, sys
import numpy as np
from scipy.ndimage import map_coordinates
from skimage.measure import marching_cubes
from stl import mesh as stlmesh

KIND = sys.argv[1]
VOX = float(sys.argv[2]) if len(sys.argv) > 2 else 0.12
HERE = os.path.dirname(os.path.abspath(__file__))
Y0 = -0.20598
R_OUT, BOT_A, BOT_B = 25.95, 3.0, 5.5          # puck side radius, its rounded back edge
FIT = 0.2                                        # frame to puck clearance
Z_B, Z_T = float(os.environ.get("Z_B", 0.3)), 12.2                             # frame back and front lips (the front hugs the top plate's shoulder)
WALL_TOP, DOME_H, DOME_N = 10.2, 3.5, 8.0        # puck: side to WALL_TOP, then the lid's top plate
Z_USB = 10.05                                    # USB-C centre (board at 7.1)
R_MAX, P_EXP = 28.8, 3.0                         # widest outside radius, profile squareness
Z_PEAK = float(os.environ.get("Z_PEAK", (Z_B + Z_T) / 2))           # height of the widest point
P_LOW = float(os.environ.get("P_LOW", P_EXP))                     # squareness of the lower half
LOOP_DROP = float(os.environ.get("LOOP_DROP", 0))                 # strap loops dip this much toward the wrist
OUT_TAG = os.environ.get("OUT_TAG", "")
EDGE = 0.45                                      # rounding of the frame's lips


def shoulder_pts(sh_v=1.9, sh_arc=1.5, sh_fil=1.2, sh_h=3.5, n=12):
    """The lid's shoulder as in circle_build.shoulder(): (dr inward from R_OUT, dz above WALL_TOP),
    from where the side turns (dz = sh_v) up to the flat top (dz = sh_h), dz rising."""
    pts = [(sh_arc - sh_arc * math.sin(math.radians(90 - 45 * k / n)), sh_v + sh_arc * math.cos(math.radians(90 - 45 * k / n)))
           for k in range(n + 1)]                                        # arc: vertical -> 45 deg
    fil_end_dz = sh_h - sh_fil + sh_fil * math.cos(math.radians(45))
    line = fil_end_dz - pts[-1][1]
    fil_end_dr = pts[-1][0] + line
    s45 = math.sqrt(0.5)
    for k in range(n, -1, -1):                                           # fillet: 45 deg -> flat
        a = math.radians(45 * k / n)
        pts.append((fil_end_dr + sh_fil * (s45 - math.sin(a)), sh_h - sh_fil + sh_fil * math.cos(a)))
    return np.array(pts)


SHOULDER = shoulder_pts(1.9, 1.5, 1.2, DOME_H)        # same numbers as circle_build.py (SH_V, SH_ARC, SH_FIL)


def puck_r(z):
    """Puck outside radius at height z (base: flat back, 45 deg line, quarter ellipse, straight side)."""
    z = np.asarray(z, float)
    t0 = math.atan2(BOT_A, BOT_B)
    z0 = BOT_B - BOT_B * math.cos(t0)
    r0 = R_OUT - BOT_A + BOT_A * math.sin(t0)
    ct = np.clip((BOT_B - z) / BOT_B, 0, 1)
    ell = R_OUT - BOT_A + BOT_A * np.sqrt(1 - ct ** 2)
    lid = R_OUT - np.interp(z - WALL_TOP, SHOULDER[:, 1], SHOULDER[:, 0], right=R_OUT)   # top plate's shoulder
    return np.where(z < z0, r0 - (z0 - np.maximum(z, 0)), np.where(z < BOT_B, ell, np.where(z < WALL_TOP, R_OUT, lid)))


def sdf_polygon(px, py, poly):
    """Signed distance (negative inside) from points to a closed polygon [(x, y), ...]."""
    v = np.asarray(poly, float)
    d = np.full(px.shape, np.inf)
    inside = np.zeros(px.shape, bool)
    for (ax, ay), (bx, by) in zip(v, np.roll(v, -1, axis=0)):
        ex, ey = bx - ax, by - ay
        wx, wy = px - ax, py - ay
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey + 1e-12), 0, 1)
        d = np.minimum(d, np.hypot(wx - ex * t, wy - ey * t))
        c = ((ay > py) != (by > py)) & (px < (bx - ax) * (py - ay) / (by - ay + 1e-12) + ax)
        inside ^= c
    return np.where(inside, -d, d)


def revolve_field(poly, R, Z, r_rng=(15, 40), z_rng=(-4, 18), step=0.02):
    """SDF of the solid of revolution of a 2D (r, z) polygon, sampled at radius R and height Z."""
    rs = np.arange(*r_rng, step)
    zs = np.arange(*z_rng, step)
    gr, gz = np.meshgrid(rs, zs, indexing="ij")
    key = id(poly)
    if key not in _F2:                                   # the 2D field is made once per profile
        _F2[key] = sdf_polygon(gr, gz, poly).astype(np.float32)
    ir = (R - r_rng[0]) / step
    iz = (Z - z_rng[0]) / step
    return map_coordinates(_F2[key], [ir, iz], order=1, mode="nearest").astype(np.float32)


_F2 = {}


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def ring_profile():
    """Outer convex curve from the back lip to the front lip, then down the puck's side (r, z)."""
    # widest at Z_PEAK; the lower half (to the back lip) has its own squareness P_LOW, so a rounder
    # back sweeps in like a pebble and sits on the wrist
    rb, rt = float(puck_r(Z_B)) + FIT, float(puck_r(Z_T)) + FIT
    pts = []
    for i in range(121):
        z = Z_B + (Z_T - Z_B) * i / 120
        if z < Z_PEAK:
            s, p = (z - Z_PEAK) / (Z_PEAK - Z_B), P_LOW
        else:
            s, p = (z - Z_PEAK) / (Z_T - Z_PEAK), P_EXP
        base = rb + (rt - rb) * (i / 120)
        r = base + (R_MAX - base) * (1 - min(abs(s), 1.0) ** p) ** (1 / p)
        pts.append((r, z))
    zz = np.linspace(Z_T, Z_B, 60)
    pts += [(float(puck_r(z)) + FIT - 0.6, z) for z in zz]          # inside: the cavity cuts it back
    return pts


def cavity_profile():
    zz = np.linspace(-4, 18, 400)
    return [(0.0, -4.0)] + [(float(puck_r(max(z, 0))) + FIT, z) for z in zz] + [(0.0, 18.0)]


def stadium(V, Zr, half_l, half_h):
    """2D stadium SDF in (V, Zr) about the origin, long axis V."""
    r = half_h
    q = np.maximum(np.abs(V) - (half_l - r), 0)
    return np.hypot(q, Zr) - r


def local(X, Y, ang):
    a = math.radians(ang)
    u = X * math.cos(a) + (Y - Y0) * math.sin(a)
    v = -X * math.sin(a) + (Y - Y0) * math.cos(a)
    return u, v


def opening(X, Y, Z, ang, half_l, half_h, zc):
    u, v = local(X, Y, ang)
    d = stadium(v, Z - zc, half_l, half_h)
    return np.maximum(d, 20 - u)                                   # only through the frame side


def rrect_line(u, v, u0, u1, hv, rc):
    """Distance to the outline of a rounded rectangle u in [u0, u1], |v| <= hv, corner radius rc."""
    cu, hu = (u0 + u1) / 2, (u1 - u0) / 2
    qx, qy = np.abs(u - cu) - (hu - rc), np.abs(v) - (hv - rc)
    out = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rc
    return np.abs(out)


def strap_loop(X, Y, Z, ang, strap=20.0, gap=3.0, drop=None):
    """U loop: two arms out of the ring and an outer bar, closed by the ring (tube of elliptic section).
    The watch's strap loops and the pendant's cord loop are the same design at two sizes."""
    u, v = local(X, Y, ang)
    tw, th = 1.45, 1.55                                 # tube half width (in plane), half height
    drop = LOOP_DROP if drop is None else drop
    zc = 3.4 - drop * np.clip((u - R_MAX + 1.0) / (gap + 2 * tw), 0, 1)   # dips toward the wrist
    hv = strap / 2 + 0.5 + tw                          # arm centre lines
    u1 = R_MAX + gap + tw                              # outer bar centre line
    line = rrect_line(u, v, 22.0, u1, hv, 3.2)
    line = np.where(u < R_MAX - 1.0, np.maximum(line, np.abs(np.abs(v) - hv)), line)   # no bar inside the ring
    return np.hypot(line / tw, (Z - zc) / th) * min(tw, th) - min(tw, th) * 0.0 - min(tw, th)


def eyelet(X, Y, Z, ang):
    """Flat round eyelet (hole along z) beyond the ring at angle ang."""
    u, v = local(X, Y, ang)
    zc, hz, ro, ri = 3.6, 1.6, 3.7, 1.9
    uc = R_MAX + ro - 0.6
    rad = np.hypot(u - uc, v)
    band = np.maximum(np.abs(rad - (ro + ri) / 2) - (ro - ri) / 2, np.abs(Z - zc) - hz)
    neck = np.maximum(np.maximum(np.abs(v) - 2.6, np.abs(Z - zc) - hz), np.maximum(R_MAX - 1.5 - u, u - uc))
    return smin(band, neck, 0.8) - 0.0


# Twist lock: the puck's lugs (0.8 mm proud, 3 mm wide, 3 mm tall, z 6 to 9) at LUGS when locked; they go in
# through entry slots at LUG + TURN from the frame's front lip, then turn -TURN into pockets (placed frame;
# angles clear of the USB-C, microSD and grille openings by 16 deg or more, see lug_angles.py)
LUGS, TURN = (145.0, 250.0, 350.0), -20.0
LUG_R1, LUG_Z0, LUG_Z1 = R_OUT + 0.8 + 0.2, 6.0 - 0.15, 9.0 + 0.15        # lugs 3 wide, 0.8 proud (0.6 overlap), z 6 to 9
CLICK = float(os.environ.get("CLICK", 0.0 if os.environ.get("LATCH", "1") == "1" else 0.12))   # click ramp height (mm)
LUG_HALF = math.degrees((1.5 + 0.3) / R_OUT)                                  # half width + 0.3 clearance (deg)


def ang_dist(X, Y, a_deg):
    """Arc distance (mm, at the point's radius) from the ray at angle a_deg."""
    th = np.degrees(np.arctan2(Y - Y0, X))
    d = np.abs((th - a_deg + 180) % 360 - 180)
    return np.radians(d) * np.hypot(X, Y - Y0)


def bayonet_cut(X, Y, Z, R):
    """Pockets (lock to entry) and entries (entry up to the front lip) as one tool."""
    out = np.full(X.shape, np.inf, np.float32)
    radial = R - LUG_R1
    for a in LUGS:
        mid, span = a + TURN / 2, abs(TURN) / 2 + LUG_HALF
        rr = (LUG_HALF / 180 * math.pi) * R_OUT                         # half width in mm of the entry
        pocket = np.maximum.reduce([radial, ang_dist(X, Y, mid) - np.radians(span) * R_OUT,
                                    np.abs(Z - (LUG_Z0 + LUG_Z1) / 2) - (LUG_Z1 - LUG_Z0) / 2])
        entry = np.maximum.reduce([radial, ang_dist(X, Y, a + TURN) - rr, LUG_Z0 - Z])
        out = np.minimum(out, np.minimum(pocket, entry))
    return out


def click_bumps(X, Y, Z):
    """A long low ramp on each pocket roof, 8 deg short of locked: half an ellipsoid 3 mm long along the
    turn, CLICK mm into the lug's path, so the lug meets about a 15 degree slope (a round bump meets a
    steep one: on a stiff ring that could take more torque than a fingertip grip can give)."""
    out = np.full(X.shape, np.inf, np.float32)
    ra, rr, rz = 1.5, 0.35, 0.3                                 # semi-axes: along the turn, radial, height
    for a in LUGS:
        cz = (LUG_Z1 - 0.15) - CLICK + rz                       # its bottom CLICK below the lug's top
        u, v = local(X, Y, a + TURN * 0.4)
        du, dv, dz = u - (R_OUT + 0.05 + rr), v, Z - cz
        k0 = np.sqrt((du / rr) ** 2 + (dv / ra) ** 2 + (dz / rz) ** 2)
        k1 = np.sqrt((du / rr ** 2) ** 2 + (dv / ra ** 2) ** 2 + (dz / rz ** 2) ** 2)
        out = np.minimum(out, k0 * (k0 - 1) / np.maximum(k1, 1e-9))     # ellipsoid distance (approx.)
    return out


# Grip notches: two smooth U dips in the front lip, opposite each other, where nothing else is (clear
# of the openings, the strap and cord loops and the lock slots and pockets): pinch the pod there to turn it
GRIPS = tuple(float(a) for a in os.environ.get("GRIPS", "").split(",") if a)
GRIP_HALF, GRIP_BOTTOM = 5.5, 9.9


def grip_notch(X, Y, Z, ang):
    """A half ellipse in the lip at angle ang: GRIP_HALF wide each side at the top, down to GRIP_BOTTOM,
    through the front wall only (distance field, negative inside the cut)."""
    u, v = local(X, Y, ang)
    zc = Z_T + 1.0
    a, b = GRIP_HALF / math.sqrt(1 - (1.0 / (zc - GRIP_BOTTOM)) ** 2), zc - GRIP_BOTTOM
    ell = (np.sqrt((v / a) ** 2 + ((Z - zc) / b) ** 2) - 1) * min(a, b)
    return np.maximum(ell, 10.0 - u)


# Press to release latch, frame half (placed degrees, PT is the pod arm's free end when locked). The
# pod's spring arm runs PT - 22.4 to PT, its tooth (0.6 mm proud, z 6.5 to 8.9) sits at PT - 4.5 to
# PT - 0.1 when locked and 20 deg back at the entry. The frame has an entry slot for the tooth, and a
# button: a pill 12 x 3.8 mm flush with the frame's surface, the same shape as the microSD and USB-C
# openings. A 0.5 mm slit along its outline (open at the free end and both sides, a 1.6 mm deep groove
# round the root end) frees a spring arm, thinned to 1.2 mm from inside, with a nub that rests 0.1 mm
# off the tooth. Press it and the nub pushes the tooth back into the pod.
LATCH = os.environ.get("LATCH", "1") == "1"
PT = 40.4
BTN_L, BTN_HH, BTN_ZC, BTN_SLIT = 12.0, 1.9, 7.7, 0.5
BTN_FREE = -4.9                     # the pill's free end (deg from PT), just past the tooth's locking face
BTN_RIN = 28.0                      # the arm's inside radius (frame outside is about 29.2 here)
BTN_END = os.environ.get("BTN_END", "curve")     # root end: curve (root ends in a curve), wrap, half, ring
BTN_CURVE_D = 2.0                                    # curve: how far back along the pill the root curve sits
BTN_ROUT = 29.2                                      # frame outside radius at the button
BTN_TAPER = 0.3                                      # arm 1.2 mm thick at the root, 0.9 mm at the free end
BTN_STOP = float(os.environ.get("BTN_STOP", 0.85))   # free end travel at the stop (mm)
BTN_LIP_S0, BTN_LIP_S1 = 0.3, 2.0                    # the stop ledge's extent (mm from PT), clear of the tooth
BTN_POCKET_Z0, BTN_POCKET_Z1 = 6.3, 11.3             # the hollow behind the arm (its floor slopes inward)
BTN_NUB_Z0 = 7.3                                     # nub bottom; its top slopes 45 deg (printable)
BTN_RING = BTN_END == "ring"
BTN_TIP_DEG, BTN_ROOT_RIN = 40.0, 26.9               # wrap: the slit stops 40 deg either side of the tip;
                                                     # the arm's inside radius at its root (2.3 mm thick)
BTN_RING_RO, BTN_RING_RI = 1.9, 1.4                  # ring groove radii: as tall as the pill, slit wide
BTN_RING_FLOOR = 27.3                                # its floor: deeper than the half round, so it reads dark
BTN_GROOVE = 27.6                  # the root end groove's floor: as dark as the slit, 1.45 mm left under it


def latch_local(X, Y):
    """Arc length (mm at r 28) from PT, and the radius."""
    th = (np.degrees(np.arctan2(Y - Y0, X)) - PT + 180) % 360 - 180
    return np.radians(th) * 28.0, np.hypot(X, Y - Y0)


def sector_sdf(X, Y, Z, r0, r1, a0, a1, z0, z1):
    """Box distance in cylindrical terms (radius, arc length at the point's radius, height)."""
    R = np.hypot(X, Y - Y0)
    mid, half = (a0 + a1) / 2, math.radians((a1 - a0) / 2)
    th = np.radians((np.degrees(np.arctan2(Y - Y0, X)) - mid + 180) % 360 - 180)
    return np.maximum.reduce([r0 - R, R - r1, (np.abs(th) - half) * R, z0 - Z, Z - z1])


def latch(g, X, Y, Z):
    k = math.radians(1) * 28.0                                       # mm per degree at r 28
    s, R = latch_local(X, Y)
    s0 = BTN_FREE * k
    s_root = s0 + BTN_L - BTN_HH                                     # where the arm's root begins
    sc = s_root + BTN_RING_RO + 0.3                                  # ring end: centre, past the root
    L = sc - s0 + BTN_HH if BTN_RING else BTN_L
    q = np.abs(s - (s0 + L / 2)) - (L / 2 - BTN_HH)
    d = np.hypot(np.maximum(q, 0), Z - BTN_ZC) - BTN_HH              # the pill outline (stadium)
    band = np.abs(d + BTN_SLIT / 2) - BTN_SLIT / 2                   # 0.5 mm inside the outline
    g = smax(g, -sector_sdf(X, Y, Z, 26.0, 26.85, PT - 25.0, PT - 19.6, 6.3, 14.0), 0.4)   # tooth entry
    if BTN_END == "curve":
        # the arm's root is the whole round end plus a little: the hollow behind the arm, and so
        # where the slit turns from a through cut to a groove, ends in a curve parallel to the
        # round end (the round's own radius, moved BTN_CURVE_D back along the pill) instead of a
        # straight line, so the end reads ") )"
        #
        # Printing (front edge down, so model up is print down). The outline is sheared through the
        # wall at 45 degrees (it rises 1 mm for every 1 mm inward; it sits where drawn on the outside),
        # so the slit's faces are 45 degree slopes, not flat ceilings that sag shut. The arm's lowest
        # printed line runs along its inside edge, held at the root and by a thin tie across the free
        # end's slit (the first press snaps it). The hollow's floor slopes at 45 degrees too, and the
        # nub's printed underside.
        # Strength: the arm tapers from 1.2 mm at the root to 0.9 mm at the free end, and a ledge
        # inside stops it at BTN_STOP of travel at the free end (with or without the pod in), enough
        # to release the tooth with a margin, so a hard press cannot over-bend it.
        Zs = Z - (BTN_ROUT - R)                                          # sheared height
        q = np.abs(s - (s0 + BTN_L / 2)) - (BTN_L / 2 - BTN_HH)
        d = np.hypot(np.maximum(q, 0), Zs - BTN_ZC) - BTN_HH
        band = np.abs(d + BTN_SLIT / 2) - BTN_SLIT / 2
        cb = s_root - BTN_CURVE_D
        inside = np.minimum(s - cb, np.hypot(s - cb, Zs - BTN_ZC) - BTN_HH)   # left of that curve
        s_tip, s_r = s0 + BTN_SLIT, s_root - 0.5                         # the arm's free end and root
        frac = np.clip((s_r - s) / (s_r - s_tip), 0, 1)
        r1 = BTN_RIN + BTN_TAPER * frac                                  # the arm's inside face
        x = np.clip((s_r - s) / (s_r - s_tip), 0, 1)                     # along the arm from the root
        gap = BTN_STOP * x * x * (3 - x) / 2                             # its bent shape at the stop
        z_top_arm = BTN_ZC + (BTN_HH - BTN_SLIT) + (BTN_ROUT - r1)       # arm's top edge on its inside
        lip = np.maximum.reduce([26.2 - R, R - (r1 - gap), BTN_LIP_S0 - s, s - BTN_LIP_S1,
                                 (z_top_arm - 0.4) - Z])
        z_lo = BTN_POCKET_Z0 - np.clip(28.0 - R, 0, None)                # floor slopes 45 deg inward
        pocket = np.maximum.reduce([25.9 - R, R - r1, -5.2 * k - s, inside, z_lo - Z,
                                    Z - BTN_POCKET_Z1])
        g = smax(g, -pocket, 0.25)
        g = np.minimum(g, np.maximum(lip, Z - BTN_POCKET_Z1 - 0.3))     # the ledge, added unsmoothed
        g = smax(g, -np.maximum.reduce([band, inside, (r1 - 0.3) - R]), 0.08)              # slit
        g = smax(g, -np.maximum.reduce([band, -inside, BTN_GROOVE - R]), 0.08)             # groove
        nub = np.maximum.reduce([26.65 - R, R - (r1 + 0.05), -3.3 * k - s, s + 1.3 * k,
                                 BTN_NUB_Z0 - Z, Z - (BTN_NUB_Z0 + 2.2 - (28.3 - R))])
        g = np.minimum(g, nub)
        tie = np.maximum.reduce([np.abs(Zs - (BTN_ZC + BTN_HH - BTN_SLIT - 0.2)) - 0.2,
                                 s - (s0 + BTN_HH + 0.2), (s0 + BTN_HH - 1.5) - s,
                                 (r1 - 0.05) - R, R - (r1 + 0.45)])
        g = np.minimum(g, tie)
        return g
    if BTN_END == "wrap":
        # the slit runs on round the end and stops short of its tip, so the outline reads as one
        # curve; the arm's root moves to the tip and thickens towards it (1.2 mm to 2.3 mm), so the
        # narrower neck there is no weaker in bending than the arm. The root is a wedge at the tip
        # (within BTN_TIP_DEG of it, seen from the round's centre), so where the slit stops, and the
        # end of the hollow behind the arm, both point at that centre and read as part of the curve
        c, ct, st = s_root, math.cos(math.radians(BTN_TIP_DEG)), math.sin(math.radians(BTN_TIP_DEG))
        wedge = np.maximum(-st * (s - c) + ct * (Z - BTN_ZC), -st * (s - c) - ct * (Z - BTN_ZC))
        s_t, s_e = c - 1.0, c + BTN_HH
        r1 = BTN_RIN - (BTN_RIN - BTN_ROOT_RIN) * np.clip((s - s_t) / (s_e - s_t), 0, 1)
        pocket = np.maximum.reduce([25.9 - R, R - r1, -5.2 * k - s, s - s_e, -wedge,
                                    (BTN_ZC - BTN_HH - 0.1) - Z, Z - (BTN_ZC + BTN_HH + 0.1)])
        g = smax(g, -pocket, 0.25)
        g = smax(g, -np.maximum.reduce([band, -wedge, np.minimum(27.0, r1 - 0.3) - R]), 0.08)     # slit
        g = smax(g, -np.maximum.reduce([band, wedge, BTN_GROOVE - R]), 0.08)            # tip groove
        g = np.minimum(g, sector_sdf(X, Y, Z, 26.65, BTN_RIN + 0.05, PT - 3.3, PT - 1.3, 7.0, 8.4))  # nub
        return g
    # behind the arm: the notch the tooth drops into, and the arm thinned to 1.2 mm
    g = smax(g, -sector_sdf(X, Y, Z, 25.9, BTN_RIN, PT - 5.2, PT + s_root / k, BTN_ZC - BTN_HH - 0.1,
                            BTN_ZC + BTN_HH + 0.1), 0.25)
    if BTN_RING:      # straight slits run into a ring groove round a round boss (a hinge pin look)
        rho = np.hypot(s - sc, Z - BTN_ZC)
        ring = np.abs(rho - (BTN_RING_RO + BTN_RING_RI) / 2) - (BTN_RING_RO - BTN_RING_RI) / 2
        g = smax(g, -np.maximum.reduce([band, s - sc, BTN_RING_RO - rho, 27.0 - R]), 0.08)  # the slit
        g = smax(g, -np.maximum(ring, BTN_RING_FLOOR - R), 0.08)                                # ring groove
    else:
        g = smax(g, -np.maximum.reduce([band, s - s_root, 27.0 - R]), 0.08)                  # the slit
        g = smax(g, -np.maximum.reduce([band, s_root - s, BTN_GROOVE - R]), 0.08)            # root groove
    g = np.minimum(g, sector_sdf(X, Y, Z, 26.65, BTN_RIN + 0.05, PT - 3.3, PT - 1.3, 7.0, 8.4))  # nub
    return g


def frame_field(X, Y, Z, ring_p, cav_p):
    """The frame's signed distance (mm, negative inside the material) at the points X, Y, Z."""
    R = np.hypot(X, Y - Y0)
    ring = revolve_field(ring_p, R, Z) - EDGE
    if KIND == "watch":
        extra = np.minimum(strap_loop(X, Y, Z, 315), strap_loop(X, Y, Z, 135))
    else:                                   # pendant: the same loop, sized for a cord
        extra = strap_loop(X, Y, Z, 0, strap=5.0, gap=3.2, drop=0.0)
    g = smin(ring, extra, 2.6)
    g = smax(g, -revolve_field(cav_p, R, Z), 0.35)
    g = smax(g, -bayonet_cut(X, Y, Z, R), 0.5)                      # rounded slot edges
    if CLICK > 0:                                                    # click ramps (not with the latch)
        g = smin(g, click_bumps(X, Y, Z), 0.05)
    for ang, hl, hh, zc in ((270, 4.8 + 0.5, 1.5, Z_USB),            # USB-C: 10.6 x 3.0, clears the 8.3 x 2.4 plug shell
                            (180, 6.0, 2.2, 8.28),                     # speaker grille
                            (90, 7.3, 1.95, 9.57)):                    # microSD
        g = smax(g, -opening(X, Y, Z, ang, hl, hh, zc), 0.5)
    for ang in GRIPS:
        g = smax(g, -grip_notch(X, Y, Z, ang), 0.8)                  # soft edges for the fingers
    if LATCH:
        g = latch(g, X, Y, Z)
    return g


def main():
    lim = 37.0 if KIND == "watch" else 38.0
    xs = np.arange(-lim, lim + VOX, VOX, dtype=np.float32)
    ys = np.arange(-lim + Y0, lim + Y0 + VOX, VOX, dtype=np.float32)
    zs = np.arange(-1.0, 13.0 + VOX, VOX, dtype=np.float32)
    ring_p, cav_p = ring_profile(), cavity_profile()
    f = np.empty((len(xs), len(ys), len(zs)), np.float32)      # the only full size array
    print("grid", f.shape, flush=True)
    SLAB = 24                                                   # x columns per slab: keeps memory small
    for i0 in range(0, len(xs), SLAB):
        X, Y, Z = np.meshgrid(xs[i0:i0 + SLAB], ys, zs, indexing="ij")
        f[i0:i0 + SLAB] = frame_field(X, Y, Z, ring_p, cav_p)
    verts, faces, _, _ = marching_cubes(f, 0.0, spacing=(VOX, VOX, VOX))
    verts += np.array([xs[0], ys[0], zs[0]])
    keep = float(os.environ.get("KEEP", "0.12"))                     # share of the triangles to keep
    if keep < 1:
        import fast_simplification
        n0 = len(faces)
        verts, faces = fast_simplification.simplify(verts.astype(np.float32), faces.astype(np.int32), 1 - keep)
        c = verts[faces].mean(axis=1)                                   # how far the faces moved off the surface
        dev = np.abs(frame_field(c[:, 0], c[:, 1], c[:, 2], ring_p, cav_p))
        print(f"simplified {n0} -> {len(faces)} triangles, face centres off the surface: "
              f"max {dev.max():.3f} mm, 99.9 % under {np.quantile(dev, 0.999):.3f} mm", flush=True)
    m = stlmesh.Mesh(np.zeros(len(faces), dtype=stlmesh.Mesh.dtype))
    m.vectors = verts[faces]                                        # marching cubes winds them outward here
    out = os.path.join(HERE, "blender", f"frame_{KIND}{OUT_TAG}.stl")
    m.save(out)
    print(out, len(verts), "vertices", "bbox", verts.min(0).round(2), verts.max(0).round(2))


if __name__ == "__main__":
    main()
