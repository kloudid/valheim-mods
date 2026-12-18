"""Check the six Old Growth options in the packed scene and game exports."""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bslib as B
from old_growth import NAMES, OUT
import verify_vmesh


def check_contact(mesh):
    """Every separate piece of trim must touch the rest of its model."""
    vertices = [tuple(v.co*1000) for v in mesh.vertices]
    parent = {}

    def find(i):
        while i in parent:
            i = parent[i]
        return i

    def join(i,j):
        a,b = find(i),find(j)
        if a != b:
            parent[b] = a

    for edge in mesh.edges:
        join(*edge.vertices)
    parts = {}
    for poly in mesh.polygons:
        parts.setdefault(find(poly.vertices[0]), []).append(list(poly.vertices))
    trees = {i: BVHTree.FromPolygons(vertices,part) for i,part in parts.items()}
    for i, a in trees.items():
        for j, b in trees.items():
            if j > i and find(i) != find(j) and a.overlap(b):
                join(i,j)
    assert len({find(i) for i in parts}) == 1, f"Detached detail on {mesh.name}"


def check(key,item,meshes=None,icons=None):
    mesh = bpy.data.objects[key+" • "+item]
    check_contact(mesh.data)
    assert len(mesh.data.uv_layers) == 1
    maps = [n.image for n in mesh.active_material.node_tree.nodes if n.type=="TEX_IMAGE"]
    assert len(maps) == 3
    for image in maps:
        assert image.packed_file and tuple(image.size) == (256,256)
        pixels = np.array(image.pixels[:])
        assert np.isfinite(pixels).all() and np.ptp(pixels) > .2
    icons = icons or OUT/key/"icons"
    meshes = meshes or OUT/key/"meshes"
    icon = bpy.data.images.load(str(icons/(item+".png")))
    assert tuple(icon.size) == (128,128)
    alpha = np.array(icon.pixels[:]).reshape(128,128,4)[:,:,3]
    assert alpha.max() == 1 and alpha[[0,-1]].max() == alpha[:,[0,-1]].max() == 0
    bpy.data.images.remove(icon)
    path = meshes/(item+".vmesh")
    assert verify_vmesh.check(path)
    pos, normals, uv, tangents, subs = B.read_vmesh(path)
    assert all(np.isfinite(v).all() for v in (pos,normals,uv,tangents))
    if item == "rootbound_mace":
        # Measure the grip through 150 mm of the handle around the palm.
        tree = BVHTree.FromPolygons(pos,subs[0],all_triangles=True)
        radii = [tree.ray_cast((0,0,z),(np.cos(a),np.sin(a),0))[3]
                 for z in np.linspace(-.05,.10,18) for a in np.arange(0,6.28,.2)]
        assert min(radii) > .018 and max(radii) < .027
        assert 1.02 < np.ptp(pos[:,2]) < 1.05
    else:
        assert abs(pos[:,1].min()) < .0001


if __name__ == "__main__":
    for key in NAMES:
        for item in ("elder_roots","rootbound_mace"):
            check(key,item)
    print("Verified 6 connected models, 18 packed maps, 6 icons and 3 mace grips.")
