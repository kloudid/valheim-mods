"""
Builds Bonemass's spoils for Boss Spoils: Legendary Bone Fragments (the drop) and
the Graveward Bone Sword (from restless_dead.py), bakes their textures,
exports them for the mod and renders the inventory icons.

Run from the repository root (see art/build_art.ps1):
  blender -b --factory-startup --python art/blender/bonemass_items.py -- [--quick]

Outputs
  BossSpoils/Assets/meshes/bonemass/{legendary_bone_fragments,bone_sword}.vmesh
  BossSpoils/Assets/textures/bonemass/*_{albedo,normal,emission}.png
  BossSpoils/Assets/icons/bonemass/{legendary_bone_fragments,bone_sword}.png
  art/blender/bonemass/bonemass_items.blend   (editable source)
"""

import json
import math
import os
import random
import shutil
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bslib as B  # noqa: E402
import bonemass_sword_concepts as S  # noqa: E402
import elder_items as EI  # noqa: E402  (NoMetal and the icon helpers)
import restless_dead as R

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ASSETS = os.path.join(ROOT, "BossSpoils", "Assets")
MESH_DIR = os.path.join(ASSETS, "meshes", "bonemass")
TEX_DIR = os.path.join(ASSETS, "textures", "bonemass")
ICON_DIR = os.path.join(ASSETS, "icons", "bonemass")
BLEND_DIR = os.path.join(ROOT, "art", "blender", "bonemass")

QUICK = "--quick" in sys.argv
BAKE_SIZE = 512 if QUICK else 1024
TEX_SIZE = 512
ICON_SAMPLES = 16 if QUICK else 96

FRAGMENTS_SCALE = 1.3


def log(msg):
    print(f"[bonemass] {msg}", flush=True)


# --------------------------------------------------------------------------- fragments

def shard(name, length, width, rng, mat):
    """One flat, broken splinter of bone lying on the ground."""
    # A splinter: pointed at both ends, with jagged broken edges.
    n = 8
    top, bottom = [], []
    for i in range(1, n):
        t = i / n
        w = width * 0.5 * math.sin(math.pi * t) ** 0.6
        x = (t - 0.5) * length
        top.append((x, w * rng.uniform(0.7, 1.1)))
        bottom.append((x, -w * rng.uniform(0.7, 1.1)))
    outline = [(-length * 0.5, 0.0)] + top + [(length * 0.5, 0.0)] + list(reversed(bottom))
    obj = B.pillow(name, outline, 0.004, 0.008, 0.003, voxel=0.0025, softness=width * 0.4)
    obj = B.displace_noise(obj, 0.003, 0.02, seed_offset=(rng.random(), rng.random(), 0), direction="NORMAL")
    B.shade_smooth(obj)
    return B.assign(obj, mat)


def build_fragments(rng):
    m = S.mats()
    parts = []
    layout = [  # x, y, rotation, length, width, material
        (-0.03, 0.0, 20, 0.24, 0.045, "bone_glow"),
        (0.04, 0.03, -30, 0.18, 0.04, "bone"),
        (0.02, -0.04, 65, 0.14, 0.035, "bone_glow"),
        (-0.07, -0.045, -12, 0.1, 0.03, "bone"),
        (0.075, -0.01, 100, 0.09, 0.025, "bone_glow"),
    ]
    for i, (x, y, rot, length, width, mat) in enumerate(layout):
        s = shard(f"Shard{i}", length, width, rng, m[mat])
        s.location = (x, y, 0.004 + 0.006 * i)
        s.rotation_euler = (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), math.radians(rot))
        parts.append(s)
    # A knucklebone and a blob of ooze holding the pile together.
    k = S.knucklebone("Knuckle", m["bone"], 0.0, r=0.022, rng=rng)
    k.location = (0.0, 0.015, 0.02)
    parts.append(k)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.018, subdivisions=3, location=(-0.01, -0.01, 0.006))
    blob = bpy.context.active_object
    blob.scale = (1.5, 1.0, 0.3)
    B.shade_smooth(blob)
    parts.append(B.assign(blob, m["ooze"]))
    B.refresh()
    zmin = min((o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box)
    for o in parts:
        o.location.z -= zmin
    B.refresh()
    return parts


# --------------------------------------------------------------------------- pipeline

def bake_and_export(name, high_parts, low_name, voxel, target_tris, relax, transform=None):
    t0 = time.time()
    low = B.make_low(high_parts, low_name, voxel=voxel, target_tris=target_tris, relax=relax)
    B.smart_uv(low)
    with EI.NoMetal():
        B.bake_item(high_parts, low, TEX_DIR, low_name, bake_size=BAKE_SIZE, out_size=TEX_SIZE)
    if transform is not None:
        low.matrix_world = transform @ low.matrix_world
        B.refresh()
    info = B.export_vmesh(low, os.path.join(MESH_DIR, low_name + ".vmesh"))
    if transform is not None:
        low.matrix_world = transform.inverted() @ low.matrix_world
    log(f"{name}: {info['triangles']} tris, {info['vertices']} verts, bounds {info['bounds']} ({time.time() - t0:.0f}s)")
    return low, info


def icon(name, parts, elevation, azimuth, margin, emission=1.8):
    B.hide_all_but(parts)
    B.icon_scene(parts, elevation, azimuth, margin)
    B.render_icon(os.path.join(ICON_DIR, name + ".png"), samples=ICON_SAMPLES, emission=emission)
    EI.clear_rig()


def install_graveward():
    # Render the chosen option in its own studio. The fragment bake resets
    # Blender, so append the validated sword from the packed scene afterwards.
    stage, stats = R.build(selected=True)
    exports = [("meshes", MESH_DIR, "bone_sword.vmesh"), ("icons", ICON_DIR, "bone_sword.png")]
    exports.extend(("textures", TEX_DIR, f"bone_sword_{k}.png") for k in ("albedo", "emission", "normal"))
    for sub, dest, name in exports:
        os.makedirs(dest, exist_ok=True)
        shutil.copyfile(stage / "A" / sub / name, os.path.join(dest, name))
    return stage, stats["A • bone_sword"]


def append_graveward(stage):
    with bpy.data.libraries.load(str(stage / "Restless Dead.blend")) as (_, target):
        target.objects = ["A • bone_sword"]
    sword = B.link(target.objects[0])
    sword.name = "bone_sword"
    sword.location = (0.35, 0, 0.12)


def main():
    stage, sword_stats = install_graveward()
    if "--sword-only" in sys.argv:
        return
    B.reset_scene()
    # Same darker iron as the Rootbound Mace: the game lights metal harder than the concept rig.
    S.E.IRON_DARK = (0.05, 0.05, 0.055)
    S.E.IRON = (0.15, 0.15, 0.16)
    S.E.MATS.clear()
    S.MATS.clear()
    rng = random.Random(31)
    report = {}

    log("building Legendary Bone Fragments")
    frags = build_fragments(rng)
    _, report["legendary_bone_fragments"] = bake_and_export(
        "Fragments", frags, "legendary_bone_fragments", 0.003, 2200, relax=4, transform=Matrix.Scale(FRAGMENTS_SCALE, 4))
    icon("legendary_bone_fragments", frags, 60, -25, 1.06)

    append_graveward(stage)
    report["bone_sword"] = sword_stats

    for o in bpy.context.scene.objects:
        o.hide_render = False
    os.makedirs(BLEND_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "bonemass_items.blend"), compress=True)
    with open(os.path.join(BLEND_DIR, "build_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    log("done")


if __name__ == "__main__":
    main()
