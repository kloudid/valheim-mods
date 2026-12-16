"""
Builds The Elder's spoils for Boss Spoils: Roots (the drop) and the Rootbound
Mace (concept B, the Heartwood Burl, from elder_mace_concepts.py), bakes their textures, exports
them for the mod and renders the inventory icons.

Run from the repository root (see art/build_art.ps1):
  blender -b --factory-startup --python art/blender/elder_items.py -- [--quick]

Outputs
  BossSpoils/Assets/meshes/elder/{elder_roots,rootbound_mace}.vmesh
  BossSpoils/Assets/textures/elder/*_{albedo,normal,emission}.png
  BossSpoils/Assets/icons/elder/{elder_roots,rootbound_mace,rooted}.png
  art/blender/elder/elder_items.blend   (editable source)
"""

import json
import math
import os
import random
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bslib as B  # noqa: E402
import elder_mace_concepts as C  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ASSETS = os.path.join(ROOT, "BossSpoils", "Assets")
MESH_DIR = os.path.join(ASSETS, "meshes", "elder")
TEX_DIR = os.path.join(ASSETS, "textures", "elder")
ICON_DIR = os.path.join(ASSETS, "icons", "elder")
BLEND_DIR = os.path.join(ROOT, "art", "blender", "elder")

QUICK = "--quick" in sys.argv
BAKE_SIZE = 512 if QUICK else 1024
TEX_SIZE = 512
ICON_SAMPLES = 16 if QUICK else 96

# Where the hand holds the mace, in the authored model (handle along +Z, pommel
# at z = 0). The exported model is moved so this point is the origin, which is
# where the game puts the player's hand.
GRIP_Z = 0.075
# Turns the authored model (handle along Blender +Z, which is Unity +Y) into the
# orientation of vanilla MaceIron's held model. Matched against the MaceIron
# dump (see BossSpoils/src/Diagnostics/DumpCommand.cs).
# MaceIron's handle runs along attach +Z (Blender -Y), so +Z is turned to -Y.
HELD_ROTATION = Matrix.Rotation(math.radians(90), 4, "X")
# Overall size compared with the authored model, to match MaceIron's length.
# MaceIron is 1.03 m long with the head centred 0.78 m from the grip.
HELD_SCALE = 1.25
# The dropped Roots are scaled up so they read on the ground (vanilla Root is about 1 m).
ROOTS_SCALE = 1.5


def log(msg):
    print(f"[elder] {msg}", flush=True)


# --------------------------------------------------------------------------- Roots

def build_roots(rng):
    """A twisted bundle of torn-out roots: thick broken ends on one side, tendrils splaying out on the other."""
    m = C.mats()
    parts = []
    count = 5
    for i in range(count):
        a0 = i * 2 * math.pi / count
        pts = []
        for k in range(12):
            t = k / 11
            x = -0.15 + 0.3 * t
            # Twisted together in the middle, splaying apart towards the tendril end.
            spread = 0.016 + 0.06 * max(0.0, t - 0.6) ** 1.3 * 2.5
            ang = a0 + 3.2 * t
            pts.append((x, spread * math.cos(ang), 0.03 + spread * math.sin(ang) * 0.6))
        parts.append(C.root(f"Root{i}", pts, rng.uniform(0.014, 0.017), 0.003, m["root"], rng, jitter=0.004))
        # A broken, splintered thick end.
        bpy.ops.mesh.primitive_cone_add(radius1=0.014, radius2=0.006, depth=0.022, vertices=10,
                                        location=(pts[0][0] - 0.008, pts[0][1], pts[0][2]))
        stub = bpy.context.active_object
        stub.rotation_euler = (0, math.radians(-90), 0)
        stub = B.displace_noise(stub, 0.004, 0.005, seed_offset=(i * 0.3, 0, 0), direction="NORMAL")
        parts.append(B.assign(stub, m["root_plain"]))
    # Side tendrils off the splayed end.
    for i in range(4):
        x = rng.uniform(0.02, 0.1)
        side = 1 if i % 2 == 0 else -1
        base = Vector((x, side * 0.02, 0.03))
        shoot = [tuple(base), tuple(base + Vector((0.03, side * 0.035, -0.008))), tuple(base + Vector((0.06, side * 0.05, -0.012)))]
        parts.append(C.root(f"Shoot{i}", shoot, 0.006, 0.0015, m["root_plain"], rng, jitter=0.004))
    # A twist of root binding the bundle.
    parts.append(B.assign(B.tube("Binding", C.helix(0.03, -0.06, -0.02, 2.0, steps=60), 0.006, resolution=3), m["root_bright"]))
    for o in parts[-1:]:
        o.rotation_euler = (0, math.radians(90), 0)
        o.location = (-0.04 + 0.04, 0, 0.03)
    # Everything rests on the ground plane.
    B.refresh()
    zmin = min((o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box)
    for o in parts:
        o.location.z -= zmin
    B.refresh()
    return parts

# --------------------------------------------------------------------------- pipeline

class NoMetal:
    """
    Cycles bakes a metal's diffuse colour as black, so the iron would come out
    black in the albedo map. Metals are baked as plain colour, then restored.
    """

    def __enter__(self):
        self.saved = []
        for mat in bpy.data.materials:
            if not mat.node_tree:
                continue
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    sock = node.inputs["Metallic"]
                    src = sock.links[0].from_socket if sock.links else None
                    self.saved.append((mat, sock, src, sock.default_value))
                    for link in list(sock.links):
                        mat.node_tree.links.remove(link)
                    sock.default_value = 0.0
        return self

    def __exit__(self, *exc):
        for mat, sock, src, value in self.saved:
            sock.default_value = value
            if src is not None:
                mat.node_tree.links.new(src, sock)


def bake_and_export(name, high_parts, low_name, voxel, target_tris, relax, transform=None):
    t0 = time.time()
    low = B.make_low(high_parts, low_name, voxel=voxel, target_tris=target_tris, relax=relax)
    B.smart_uv(low)
    with NoMetal():
        B.bake_item(high_parts, low, TEX_DIR, low_name, bake_size=BAKE_SIZE, out_size=TEX_SIZE)
    if transform is not None:
        low.matrix_world = transform @ low.matrix_world
        B.refresh()
    info = B.export_vmesh(low, os.path.join(MESH_DIR, low_name + ".vmesh"))
    if transform is not None:
        low.matrix_world = transform.inverted() @ low.matrix_world
    log(f"{name}: {info['triangles']} tris, {info['vertices']} verts, bounds {info['bounds']} ({time.time() - t0:.0f}s)")
    return low, info


def clear_rig():
    for o in [o for o in bpy.context.scene.objects if o.type in {"CAMERA", "LIGHT"}]:
        bpy.data.objects.remove(o)


def icon(name, parts, elevation, azimuth, margin, emission=1.8):
    B.hide_all_but(parts)
    B.icon_scene(parts, elevation, azimuth, margin)
    B.render_icon(os.path.join(ICON_DIR, name + ".png"), samples=ICON_SAMPLES, emission=emission)
    clear_rig()


def with_parent(parts, matrix):
    """Temporarily moves parts as one (for laying the mace diagonally in its icon)."""
    pivot = bpy.data.objects.new("Pivot", None)
    B.link(pivot)
    for p in parts:
        p.parent = pivot
    pivot.matrix_world = matrix
    B.refresh()
    return pivot


def drop_parent(pivot, parts):
    for p in parts:
        p.parent = None
    bpy.data.objects.remove(pivot)
    B.refresh()


def rooted_glyph(rng):
    """Status effect icon: roots closing round a foot-print shaped hole, top down."""
    m = C.mats()
    parts = []
    bpy.ops.mesh.primitive_torus_add(major_radius=0.13, minor_radius=0.025, location=(10, 0, 0))
    ring = bpy.context.active_object
    B.shade_smooth(ring)
    parts.append(B.assign(ring, m["glow"]))
    for i in range(6):
        a = i * 2 * math.pi / 6
        pts = []
        for k in range(8):
            t = k / 7
            r = 0.5 - 0.32 * t
            ang = a + 0.9 * t
            pts.append((10 + r * math.cos(ang), r * math.sin(ang), 0.02 * math.sin(t * 3)))
        parts.append(C.root(f"Glyph{i}", pts, 0.075, 0.02, m["root"], rng, jitter=0.0, knots=False))
    return parts


def main():
    B.reset_scene()
    # The game textures are a little lighter than the concept renders: the game's
    # lighting is darker than the presentation rig and the icons are small.
    C.BARK_DARK = (0.04, 0.028, 0.02)
    C.BARK = (0.09, 0.06, 0.038)
    C.ROOT_LIGHT = (0.18, 0.12, 0.07)
    C.IRON_DARK = (0.05, 0.05, 0.055)
    C.IRON = (0.15, 0.15, 0.16)
    C.FINEWOOD = (0.21, 0.12, 0.055)
    C.HAFT_RADIUS = 0.02
    C.MATS.clear()
    rng = random.Random(11)
    report = {}

    log("building Roots")
    roots = build_roots(rng)
    _, report["elder_roots"] = bake_and_export("Roots", roots, "elder_roots", 0.004, 2200, relax=6,
                                              transform=Matrix.Scale(ROOTS_SCALE, 4))
    icon("elder_roots", roots, 58, -30, 1.06)

    log("building Rootbound Mace")
    # Michael picked concept B, the Heartwood Burl.
    mace = C.concept_b(random.Random(8))
    held = HELD_ROTATION @ Matrix.Scale(HELD_SCALE, 4) @ Matrix.Translation((0, 0, -GRIP_Z))
    _, report["rootbound_mace"] = bake_and_export("Mace", mace, "rootbound_mace", 0.0035, 3200, relax=4, transform=held)
    pivot = with_parent(mace, Matrix.Translation((3.0, 0, 0)) @ Matrix.Rotation(math.radians(-45), 4, "Z") @ Matrix.Rotation(math.radians(-90), 4, "X") @ Matrix.Translation((0, 0, -0.4)))
    icon("rootbound_mace", mace, 89.0, 0.0, 1.04)
    drop_parent(pivot, mace)

    log("rendering Rooted icon")
    glyph = rooted_glyph(rng)
    icon("rooted", glyph, 89.9, 0.0, 1.1, emission=0.5)

    for o in bpy.context.scene.objects:
        o.hide_render = False
    os.makedirs(BLEND_DIR, exist_ok=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "elder_items.blend"), compress=True, relative_remap=True)
    with open(os.path.join(BLEND_DIR, "build_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    log("done")


if __name__ == "__main__":
    main()
