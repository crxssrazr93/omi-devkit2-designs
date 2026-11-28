"""Signed volume of an STL: positive when its faces point outward (needed to tell up facing from down)."""
import sys
import numpy as np
from stl import mesh

for path in sys.argv[1:]:
    v = mesh.Mesh.from_file(path).vectors.astype(float)
    vol = np.einsum("ij,ij->i", v[:, 0], np.cross(v[:, 1], v[:, 2])).sum() / 6
    print(f"{path.split('/')[-1]}: signed volume {vol:.1f} mm3 ({'outward' if vol > 0 else 'INWARD'} faces)")
