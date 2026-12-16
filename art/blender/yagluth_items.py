"""
Builds Yagluth's spoil for Boss Spoils: the Crown of Yagluth, worn as a helmet.
The crown is one of the concepts in yagluth_crown_concepts.py, fitted around the
player head from the mod's head dump. It is authored in the helmet attach space of
vanilla HelmetDrake (see moder_items.py), so one mesh is both the worn and the
ground model.

Run from the repository root (see art/build_art.ps1):
  blender -b --factory-startup --python art/blender/yagluth_items.py -- [--quick]

Outputs
  BossSpoils/Assets/meshes/yagluth/yagluth_crown.vmesh
  BossSpoils/Assets/textures/yagluth/yagluth_crown_{albedo,normal,emission}.png
  BossSpoils/Assets/icons/yagluth/yagluth_crown.png
  art/blender/yagluth/yagluth_items.blend   (editable source)
"""

import json
import os
import random
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bslib as B  # noqa: E402
import elder_items as EI  # noqa: E402  (NoMetal, icon rig helpers)
import moder_items as M  # noqa: E402  (head dump loading)
import yagluth_crown_concepts as Y  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ASSETS = os.path.join(ROOT, "BossSpoils", "Assets")
MESH_DIR = os.path.join(ASSETS, "meshes", "yagluth")
TEX_DIR = os.path.join(ASSETS, "textures", "yagluth")
ICON_DIR = os.path.join(ASSETS, "icons", "yagluth")
BLEND_DIR = os.path.join(ROOT, "art", "blender", "yagluth")

QUICK = "--quick" in sys.argv
BAKE_SIZE = 512 if QUICK else 1024
TEX_SIZE = 512
ICON_SAMPLES = 16 if QUICK else 96

# Which concept becomes the game crown (see yagluth_crown_concepts.py).
CROWN_CONCEPT = "A"  # Michael picked A, the Ember Crown


def log(msg):
    print(f"[yagluth] {msg}", flush=True)


def main():
    B.reset_scene()
    Y.MATS.clear()
    Y.S.MATS.clear()
    Y.S.E.MATS.clear()
    for d in (MESH_DIR, TEX_DIR, ICON_DIR, BLEND_DIR):
        os.makedirs(d, exist_ok=True)
    head = M.load_head_points()
    build = {key: fn for key, _title, fn in Y.CONCEPTS}[CROWN_CONCEPT]
    log(f"building the Crown of Yagluth (concept {CROWN_CONCEPT})")
    crown = build(head, random.Random(71 + "ABC".index(CROWN_CONCEPT)))

    t0 = time.time()
    low = B.make_low(crown, "yagluth_crown", voxel=0.0025, target_tris=4000, relax=2)
    B.smart_uv(low)
    with EI.NoMetal():
        B.bake_item(crown, low, TEX_DIR, "yagluth_crown", bake_size=BAKE_SIZE, out_size=TEX_SIZE)
    info = B.export_vmesh(low, os.path.join(MESH_DIR, "yagluth_crown.vmesh"))
    log(f"Crown: {info['triangles']} tris, {info['vertices']} verts, bounds {info['bounds']} ({time.time() - t0:.0f}s)")

    B.hide_all_but(crown)
    B.icon_scene(crown, 22, -30, 1.04)
    B.render_icon(os.path.join(ICON_DIR, "yagluth_crown.png"), samples=ICON_SAMPLES, emission=1.8)
    EI.clear_rig()

    for o in bpy.context.scene.objects:
        o.hide_render = False
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "yagluth_items.blend"), compress=True)
    with open(os.path.join(BLEND_DIR, "build_report.json"), "w") as f:
        json.dump({"yagluth_crown": info, "concept": CROWN_CONCEPT}, f, indent=2)
    log("done")


if __name__ == "__main__":
    main()
