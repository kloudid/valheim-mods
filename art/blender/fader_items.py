"""
Builds Fader's spoil for Boss Spoils: the Emerald Flame Staff.

The staff is one of the concepts in fader_staff_concepts.py, authored at the size
of vanilla StaffFireball's held model (dumped by DumpCommand.cs): about 2.03 m long,
the hand (attach origin) 0.90 m up from the butt, the head along attach +Z.

Run from the repository root (see art/build_art.ps1):
  blender -b --factory-startup --python art/blender/fader_items.py -- [--quick]

Outputs
  BossSpoils/Assets/meshes/fader/emerald_flame_staff.vmesh
  BossSpoils/Assets/textures/fader/emerald_flame_staff_{albedo,normal,emission}.png
  BossSpoils/Assets/icons/fader/emerald_flame_staff.png
  art/blender/fader/fader_items.blend   (editable source)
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
import fader_staff_concepts as F  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ASSETS = os.path.join(ROOT, "BossSpoils", "Assets")
MESH_DIR = os.path.join(ASSETS, "meshes", "fader")
TEX_DIR = os.path.join(ASSETS, "textures", "fader")
ICON_DIR = os.path.join(ASSETS, "icons", "fader")
BLEND_DIR = os.path.join(ROOT, "art", "blender", "fader")

QUICK = "--quick" in sys.argv
BAKE_SIZE = 512 if QUICK else 2048
TEX_SIZE = 1024
ICON_SAMPLES = 16 if QUICK else 96

# Which concept becomes the game staff (see fader_staff_concepts.py).
STAFF_CONCEPT = "B"  # Michael picked B, the Dragon's Talon

# StaffFireball: 2.03 m long, the hand 0.90 m up from the butt, head along attach +Z.
HAND_Z = 0.90
HEAD_Z = 1.68     # where the head starts, so the top lands near 2.03 m
# Authored +Z (Unity +Y) is turned to Blender -Y (Unity +Z), as for the Bone Sword.
HELD = Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Translation((0, 0, -HAND_Z))


def log(msg):
    print(f"[fader] {msg}", flush=True)


def main():
    B.reset_scene()
    F.MATS.clear()
    F.Q.MATS.clear()
    F.Y.MATS.clear()
    F.HEAD = HEAD_Z
    F.GRIP = (HAND_Z - 0.15, HAND_Z + 0.15)
    for d in (MESH_DIR, TEX_DIR, ICON_DIR, BLEND_DIR):
        os.makedirs(d, exist_ok=True)
    build = {key: fn for key, _title, fn in F.CONCEPTS}[STAFF_CONCEPT]
    log(f"building the Emerald Flame Staff (concept {STAFF_CONCEPT})")
    staff = build(random.Random(51 + "ABC".index(STAFF_CONCEPT)))

    t0 = time.time()
    low = B.make_low(staff, "emerald_flame_staff", voxel=0.003, target_tris=4500, relax=3)
    B.smart_uv(low)
    with EI.NoMetal():
        B.bake_item(staff, low, TEX_DIR, "emerald_flame_staff", bake_size=BAKE_SIZE, out_size=TEX_SIZE)
    low.matrix_world = HELD @ low.matrix_world
    B.refresh()
    info = B.export_vmesh(low, os.path.join(MESH_DIR, "emerald_flame_staff.vmesh"))
    low.matrix_world = HELD.inverted() @ low.matrix_world
    log(f"Staff: {info['triangles']} tris, {info['vertices']} verts, bounds {info['bounds']} ({time.time() - t0:.0f}s)")

    # Icon: the staff laid diagonally, head to the top right.
    pivot = EI.with_parent(staff, Matrix.Translation((4.0, 0, 0)) @ Matrix.Rotation(math.radians(-45), 4, "Z")
                           @ Matrix.Rotation(math.radians(-90), 4, "X") @ Matrix.Translation((0, 0, -1.0)))
    B.hide_all_but(staff)
    B.icon_scene(staff, 89.0, 0.0, 1.03)
    B.render_icon(os.path.join(ICON_DIR, "emerald_flame_staff.png"), samples=ICON_SAMPLES, emission=1.8)
    EI.clear_rig()
    EI.drop_parent(pivot, staff)

    for o in bpy.context.scene.objects:
        o.hide_render = False
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "fader_items.blend"), compress=True)
    with open(os.path.join(BLEND_DIR, "build_report.json"), "w") as f:
        json.dump({"emerald_flame_staff": info, "concept": STAFF_CONCEPT}, f, indent=2)
    log("done")


if __name__ == "__main__":
    main()
