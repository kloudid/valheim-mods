"""
Sanity checks for exported .vmesh files, run with Blender's Python:
  blender -b --factory-startup --python art/blender/verify_vmesh.py -- BossSpoils/Assets/meshes

For each mesh it checks that the winding matches Unity (the cross product of a
triangle's edges points the same way as its vertex normals), that tangents are
perpendicular to normals, that UVs stay inside 0..1 and that the file has no
trailing bytes. Exits with code 1 if any mesh fails.
"""

import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bslib as B  # noqa: E402


def check(path):
    pos, nrm, uv, tan, subs = B.read_vmesh(path)
    tris = np.concatenate(subs)
    problems = []
    if tris.max() >= len(pos):
        problems.append("index out of range")

    a, b, c = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
    face = np.cross(b - a, c - a)
    area = np.linalg.norm(face, axis=1)
    ok = area > 1e-10
    vertex_n = nrm[tris].mean(axis=1)
    agree = (np.einsum("ij,ij->i", face[ok], vertex_n[ok]) > 0).mean()
    if agree < 0.97:
        problems.append(f"winding agrees with normals on only {agree:.1%} of triangles")

    if tan is not None:
        dots = np.abs(np.einsum("ij,ij->i", tan[:, :3], nrm))
        if np.percentile(dots, 99) > 0.05:
            problems.append(f"tangents not perpendicular to normals (p99 {np.percentile(dots, 99):.3f})")
        if not np.all(np.isin(tan[:, 3], (-1.0, 1.0))):
            problems.append("tangent w is not +-1")

    if uv is not None and (uv.min() < -0.001 or uv.max() > 1.001):
        problems.append(f"UVs outside 0..1 ({uv.min():.3f}..{uv.max():.3f})")

    size = pos.max(axis=0) - pos.min(axis=0)
    print(f"{os.path.basename(path)}: {len(pos)} verts, {len(tris)} tris, size {np.round(size, 3).tolist()} m, "
          f"winding ok {agree:.1%} -> {'OK' if not problems else 'FAIL: ' + '; '.join(problems)}", flush=True)
    return not problems


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["BossSpoils/Assets/meshes"]
    files = sorted(glob.glob(os.path.join(args[0], "**", "*.vmesh"), recursive=True))
    if not files:
        print("no .vmesh files found", flush=True)
        sys.exit(1)
    results = [check(f) for f in files]
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
