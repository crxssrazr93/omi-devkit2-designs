"""Probe the frame's latch along radial lines (material '#', air '.') and work out the arm's strain.

Checks: the stop ledge sits the planned gap inside the arm, the arm is free of the frame along its slit,
the nub and tie are where planned, and the bending strain at the stop for the tapered arm.
"""
import math
import numpy as np
import sys
sys.argv = [sys.argv[0], "watch"]
import sdf_frame as F  # noqa: E402

ring_p, cav_p = F.ring_profile(), F.cavity_profile()
k = math.radians(1) * 28.0


def line(s_mm, z, r0=25.6, r1=29.6, step=0.05):
    a = math.radians(F.PT + s_mm / k)
    R = np.arange(r0, r1 + 1e-9, step)
    X, Y, Z = R * math.cos(a), R * math.sin(a) + F.Y0, np.full_like(R, z)
    g = F.frame_field(X, Y, Z, ring_p, cav_p)
    return R, g < 0


def show(label, s_mm, z):
    R, solid = line(s_mm, z)
    txt = "".join("#" if v else "." for v in solid)
    print(f"{label:34s} s {s_mm:5.2f} z {z:5.2f}  r {R[0]:.1f} {txt} {R[-1]:.1f}")


s0 = F.BTN_FREE * k
s_root = s0 + F.BTN_L - F.BTN_HH
s_tip, s_r = s0 + F.BTN_SLIT, s_root - 0.5
for s_mm in (1.0, 1.8):
    xr = (s_r - s_mm) / (s_r - s_tip)
    r1 = F.BTN_RIN + F.BTN_TAPER * xr
    ztop = F.BTN_ZC + (F.BTN_HH - F.BTN_SLIT) + (F.BTN_ROUT - r1)
    gap = F.BTN_STOP * xr * xr * (3 - xr) / 2
    print(f"planned at s {s_mm}: arm inside face r {r1:.2f}, ledge gap {gap:.2f} mm")
    show("stop ledge under arm's top edge", s_mm, ztop - 0.2)
show("arm middle (free of the hollow)", 3.0, F.BTN_ZC + (F.BTN_ROUT - 28.6))
show("nub over the tooth", -1.1, 7.6)
show("tie at the free end", s0 + F.BTN_HH - 0.6, F.BTN_ZC + 1.2 + (F.BTN_ROUT - 28.5))

# strain: cantilever, tip load, thickness tapering linearly from root to tip, travel BTN_STOP at the tip
L = s_r - s_tip
for t0, t1, label in ((1.2, 1.2, "untapered 1.2 mm"), (1.2, 1.2 - F.BTN_TAPER, "tapered (this design)")):
    x = np.linspace(0, L, 2001)
    t = t0 + (t1 - t0) * x / L
    curv = 12 * (L - x) / t ** 3              # y'' per unit P/(E h)
    slope = np.concatenate([[0], np.cumsum((curv[1:] + curv[:-1]) / 2 * np.diff(x))])
    y = np.concatenate([[0], np.cumsum((slope[1:] + slope[:-1]) / 2 * np.diff(x))])
    p = F.BTN_STOP / y[-1]                    # P/(E h) giving the stop travel at the tip
    eps = 6 * p * (L - x) / t ** 2
    print(f"strain at {F.BTN_STOP} mm travel, {label}: max {eps.max() * 100:.2f} % at {x[eps.argmax()]:.1f} mm "
          f"from the root (arm {L:.1f} mm)")
