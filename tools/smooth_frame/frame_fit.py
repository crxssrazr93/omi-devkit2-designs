"""Puck in frame: does it drop in through the entry slots, turn to lock, and how far can it lift
once locked? Evaluates the frame's signed distance (sdf_frame.frame_field) at the puck's surface
points (Base and Lid STL vertices and face centres) along the fitting path.

    sdfenv/bin/python frame_fit.py <watch|pendant>
"""
import math, os, sys
import numpy as np
from stl import mesh as stlmesh

kind = sys.argv[1]
sys.argv = [sys.argv[0], kind]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sdf_frame as F                                    # noqa: E402

TOL = 0.05          # mm: overlaps smaller than this are meshing noise
ring_p, cav_p = F.ring_profile(), F.cavity_profile()


def points(name):
    m = stlmesh.Mesh.from_file(os.path.join(HERE, "blender", f"puck_{name}.stl"))
    v = m.vectors.reshape(-1, 3)
    p = np.unique(np.round(np.vstack([v, m.vectors.mean(axis=1)]), 4), axis=0)
    return p[np.hypot(p[:, 0], p[:, 1] - F.Y0) > 22.0]          # only what can reach the frame


P = np.vstack([points("Base"), points("Lid")]).astype(np.float64)
print(kind, len(P), "puck surface points near the frame")


def worst(rot_deg, dz):
    """Deepest overlap (mm, positive = puck inside frame material) with the puck turned rot_deg about
    its axis from locked and lifted dz, and where it is (angle deg, z)."""
    t = math.radians(rot_deg)
    x, y = P[:, 0], P[:, 1] - F.Y0
    X = x * math.cos(t) - y * math.sin(t)
    Y = x * math.sin(t) + y * math.cos(t) + F.Y0
    Z = P[:, 2] + dz
    g = F.frame_field(X, Y, Z, ring_p, cav_p)
    i = int(np.argmin(g))
    return -g[i], math.degrees(math.atan2(Y[i] - F.Y0, X[i])) % 360, Z[i]


# 1 drop in: lugs lined up with the entries (turned TURN from locked), from 15 mm above down to seated
bad = [(dz, *worst(F.TURN, dz)) for dz in np.arange(15.0, -0.01, -0.25)]
bad = [b for b in bad if b[1] > TOL]
print("drop in  :", "clear" if not bad else
      f"{len(bad)} positions collide, worst {max(b[1] for b in bad):.2f} mm at lift {bad[0][0]:.2f} "
      f"(angle {bad[0][2]:.0f}, z {bad[0][3]:.2f})")

# 2 turn to lock, seated: only the click bumps should touch (0.2 mm, near the end of the turn)
steps = np.linspace(F.TURN, 0, 41)
hits = [(r, *worst(r, 0.0)) for r in steps]
coll = [h for h in hits if h[1] > TOL]
print("turn     :", "clear" if not coll else
      "; ".join(f"at {h[0]:+.1f} deg overlap {h[1]:.2f} mm (angle {h[2]:.0f}, z {h[3]:.2f})" for h in coll[:6]))

# 3 locked: seated clear, and how far it lifts before the lugs bear on the pocket roofs
o, a, z = worst(0.0, 0.0)
print(f"locked   : overlap {max(o, 0):.2f} mm" + (f" at angle {a:.0f}, z {z:.2f}" if o > TOL else " (clear)"))
lift = next((dz for dz in np.arange(0.0, 2.01, 0.02) if worst(0.0, dz)[0] > TOL), None)
print("lift play:", f"{lift:.2f} mm before the lugs bear" if lift is not None else "lifts 2 mm freely (NOT held)")
push = next((-dz for dz in np.arange(0.0, -2.01, -0.02) if worst(0.0, dz)[0] > TOL), None)
print("push back:", f"{push:.2f} mm before it bears (held from behind)" if push is not None
      else "moves 2 mm back freely (NOT held from behind)")
# turned back out while locked-lifted: does it still need the full turn to come out?
print("unlocked :", "lifts out freely" if all(worst(F.TURN, dz)[0] <= TOL for dz in np.arange(0, 15.0, 0.5))
      else "catches on the way out")
