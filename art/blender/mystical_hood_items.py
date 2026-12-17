"""
Builds the Mystical Leather Hood, the third piece of Eikthyr's Mystical Leather set.
The hood is one of the concepts in mystical_hood_concepts.py, fitted around both player
heads from the mod's head dump. It is authored in the helmet attach space of vanilla
HelmetDrake (see moder_items.py), so one mesh is both the worn and the ground model.

Run from the repository root (see art/build_art.ps1):
  blender -b --factory-startup --python art/blender/mystical_hood_items.py -- [--quick]

Outputs
  BossSpoils/Assets/meshes/eikthyr/mystical_leather_hood.vmesh
  BossSpoils/Assets/textures/eikthyr/mystical_leather_hood_{albedo,normal,emission}.png
  BossSpoils/Assets/icons/eikthyr/mystical_leather_hood.png
  art/blender/eikthyr/mystical_hood.blend   (editable source)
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
import mystical_hood_concepts as H  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ASSETS = os.path.join(ROOT, "BossSpoils", "Assets")
MESH_DIR = os.path.join(ASSETS, "meshes", "eikthyr")
TEX_DIR = os.path.join(ASSETS, "textures", "eikthyr")
ICON_DIR = os.path.join(ASSETS, "icons", "eikthyr")
BLEND_DIR = os.path.join(ROOT, "art", "blender", "eikthyr")

QUICK = "--quick" in sys.argv
BAKE_SIZE = 512 if QUICK else 1024
TEX_SIZE = 512
ICON_SAMPLES = 16 if QUICK else 96

# Which concept becomes the game hood (see mystical_hood_concepts.py).
HOOD_CONCEPT = "B"  # Michael picked option 2, B, the Thunderstag Hood

NAME = "mystical_leather_hood"


def log(msg):
    print(f"[hood] {msg}", flush=True)


def main():
    B.reset_scene()
    H.MATS.clear()
    H.E.MATS.clear()
    for d in (MESH_DIR, TEX_DIR, ICON_DIR, BLEND_DIR):
        os.makedirs(d, exist_ok=True)
    head = M.load_head_points()
    build = {key: fn for key, _title, fn in H.CONCEPTS}[HOOD_CONCEPT]
    log(f"building the Mystical Leather Hood (concept {HOOD_CONCEPT})")
    hood = build(head, random.Random(31 + "ABC".index(HOOD_CONCEPT)))

    t0 = time.time()
    low = B.make_low(hood, NAME, voxel=0.0025, target_tris=5000, relax=2)
    B.smart_uv(low)
    with EI.NoMetal():
        B.bake_item(hood, low, TEX_DIR, NAME, bake_size=BAKE_SIZE, out_size=TEX_SIZE)
    info = B.export_vmesh(low, os.path.join(MESH_DIR, NAME + ".vmesh"))
    log(f"Hood: {info['triangles']} tris, {info['vertices']} verts, bounds {info['bounds']} ({time.time() - t0:.0f}s)")

    B.hide_all_but(hood)
    B.icon_scene(hood, 18, -32, 1.04)
    B.render_icon(os.path.join(ICON_DIR, NAME + ".png"), samples=ICON_SAMPLES, emission=1.8)
    EI.clear_rig()

    for o in bpy.context.scene.objects:
        o.hide_render = False
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "mystical_hood.blend"), compress=True)
    with open(os.path.join(BLEND_DIR, "hood_build_report.json"), "w") as f:
        json.dump({NAME: info, "concept": HOOD_CONCEPT}, f, indent=2)
    log("done")


if __name__ == "__main__":
    main()
