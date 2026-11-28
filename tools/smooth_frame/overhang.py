"""Find surfaces that face down more steeply than 45 degrees in the print orientation, by angle round the
pod (placed degrees), so problems inside the latch show up separately from the loops and openings.

usage: overhang.py <stl> <frame|base> [a0 a1]   (frame prints front edge down, base back face down)
"""
import sys
import numpy as np
from stl import mesh

path, kind = sys.argv[1], sys.argv[2]
a0, a1 = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) > 4 else (10.0, 75.0)
m = mesh.Mesh.from_file(path)
v = m.vectors.astype(float)
n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
area = np.linalg.norm(n, axis=1) / 2
nz = n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-12)
c = v.mean(1)
Y0 = -0.20598
if kind == "frame":                      # printed front edge down: model up is print down
    down, z_print = nz, v[:, :, 2].max() - c[:, 2]
else:
    down, z_print = -nz, c[:, 2] - v[:, :, 2].min()
bad = (down > np.cos(np.radians(45)) + 0.02) & (z_print > 0.25) & (area > 0)
ang = np.degrees(np.arctan2(c[:, 1] - Y0, c[:, 0])) % 360
r = np.hypot(c[:, 0], c[:, 1] - Y0)
sel = bad & (ang >= a0) & (ang <= a1)
print(f"{path.split('/')[-1]}: overhang steeper than 45 deg, {area[bad].sum():.1f} mm2 in all, "
      f"{area[sel].sum():.2f} mm2 at {a0:.0f} to {a1:.0f} deg")
if sel.any():
    for lo in np.arange(a0, a1, 5.0):
        k = sel & (ang >= lo) & (ang < lo + 5)
        if area[k].sum() > 0.05:
            print(f"  {lo:4.0f}-{lo + 5:<4.0f} deg  {area[k].sum():6.2f} mm2   r {r[k].min():.2f} to {r[k].max():.2f}"
                  f"   print z {z_print[k].min():.2f} to {z_print[k].max():.2f}")
