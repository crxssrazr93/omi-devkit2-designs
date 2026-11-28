"""Count the separate pieces in an STL (a button cut free of its frame would show as a second piece)."""
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from stl import mesh

m = mesh.Mesh.from_file(sys.argv[1])
v = np.round(m.vectors.reshape(-1, 3), 4)
_, idx = np.unique(v, axis=0, return_inverse=True)
idx = idx.reshape(-1, 3)
a = np.concatenate([idx[:, 0], idx[:, 1]])
b = np.concatenate([idx[:, 1], idx[:, 2]])
n = idx.max() + 1
c, lab = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)), directed=False)
sizes = np.bincount(lab)
print(f"{sys.argv[1].split('/')[-1]}: {c} piece(s), sizes {sorted(sizes.tolist(), reverse=True)[:4]}")
