"""
Builds the Queen's spoil for Boss Spoils: the Poison Fang spear.

The spear is one of the concepts in queen_spear_concepts.py, authored at the size
of vanilla SpearCarapace's held model (dumped by DumpCommand.cs): 2.43 m long,
the hand (attach origin) 1.405 m up from the butt, the point along attach -Z.

Run from the repository root (see art/build_art.ps1):
  blender -b --factory-startup --python art/blender/queen_items.py -- [--quick]

Outputs
  BossSpoils/Assets/meshes/queen/poison_fang.vmesh
  BossSpoils/Assets/textures/queen/poison_fang_{albedo,normal,emission}.png
  BossSpoils/Assets/icons/queen/poison_fang.png
  art/blender/queen/queen_items.blend   (editable source)
"""

import json
import math
import os
import random
import sys
import time

import bpy
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bslib as B  # noqa: E402
import elder_items as EI  # noqa: E402  (NoMetal, icon rig helpers)
import queen_spear_concepts as Q  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ASSETS = os.path.join(ROOT, "BossSpoils", "Assets")
MESH_DIR = os.path.join(ASSETS, "meshes", "queen")
TEX_DIR = os.path.join(ASSETS, "textures", "queen")
ICON_DIR = os.path.join(ASSETS, "icons", "queen")
BLEND_DIR = os.path.join(ROOT, "art", "blender", "queen")

QUICK = "--quick" in sys.argv
BAKE_SIZE = 512 if QUICK else 2048
TEX_SIZE = 1024  # a 2.4 m spear needs more texels than the other items
ICON_SAMPLES = 16 if QUICK else 96

# Which concept becomes the game spear (see queen_spear_concepts.py).
SPEAR_CONCEPT = "B"  # Michael picked B, the Queen's Mandible

# SpearCarapace: the hand sits 1.405 m up from the butt, 1.027 m from the point.
HAND_Z = 1.405
# Authored +Z (Unity +Y) is turned to Blender +Y (Unity -Z), so the point runs
# along attach -Z as on SpearCarapace; the blade's flats face Unity +-Y.
HELD = Matrix.Rotation(math.radians(-90), 4, "X") @ Matrix.Translation((0, 0, -HAND_Z))


def log(msg):
    print(f"[queen] {msg}", flush=True)


def main():
    B.reset_scene()
    Q.MATS.clear()
    Q.GRIP = (HAND_Z - 0.15, HAND_Z + 0.15)
    for d in (MESH_DIR, TEX_DIR, ICON_DIR, BLEND_DIR):
        os.makedirs(d, exist_ok=True)
    build = {key: fn for key, _title, fn in Q.CONCEPTS}[SPEAR_CONCEPT]
    log(f"building the Poison Fang (concept {SPEAR_CONCEPT})")
    spear = build(random.Random(31 + "ABC".index(SPEAR_CONCEPT)))

    t0 = time.time()
    low = B.make_low(spear, "poison_fang", voxel=0.003, target_tris=4000, relax=3)
    B.smart_uv(low)
    with EI.NoMetal():
        B.bake_item(spear, low, TEX_DIR, "poison_fang", bake_size=BAKE_SIZE, out_size=TEX_SIZE)
    low.matrix_world = HELD @ low.matrix_world
    B.refresh()
    info = B.export_vmesh(low, os.path.join(MESH_DIR, "poison_fang.vmesh"))
    low.matrix_world = HELD.inverted() @ low.matrix_world
    log(f"Spear: {info['triangles']} tris, {info['vertices']} verts, bounds {info['bounds']} ({time.time() - t0:.0f}s)")

    # Icon: the spear laid diagonally, head to the top right.
    pivot = EI.with_parent(spear, Matrix.Translation((4.0, 0, 0)) @ Matrix.Rotation(math.radians(-45), 4, "Z")
                           @ Matrix.Rotation(math.radians(-90), 4, "X") @ Matrix.Translation((0, 0, -1.6)))
    B.hide_all_but(spear)
    B.icon_scene(spear, 89.0, 0.0, 1.03)
    B.render_icon(os.path.join(ICON_DIR, "poison_fang.png"), samples=ICON_SAMPLES, emission=1.8)
    EI.clear_rig()
    EI.drop_parent(pivot, spear)

    for o in bpy.context.scene.objects:
        o.hide_render = False
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "queen_items.blend"), compress=True)
    with open(os.path.join(BLEND_DIR, "build_report.json"), "w") as f:
        json.dump({"poison_fang": info, "concept": SPEAR_CONCEPT}, f, indent=2)
    log("done")


if __name__ == "__main__":
    main()
