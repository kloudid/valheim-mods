"""
Builds Moder's spoils for Boss Spoils in the "Moder's Crown" design (concept C in
moder_armor_concepts.py, Michael's pick): Dragon Leather (the drop), the Dragon
Tunic and Dragon Trousers (ground models), and the Dragon Helmet, which is both
the ground model and the worn helmet. It bakes their textures, exports them for
the mod and renders the inventory icons and the Dragon's Tide set effect icon.

The helmet is authored in the helmet attach space of vanilla HelmetDrake (dumped
by BossSpoils/src/Diagnostics/DumpCommand.cs as player_head_in_helmet_space*.obj),
so it sits on the head as worn. The cap is fitted around both body types' heads.

Run from the repository root (see art/build_art.ps1):
  blender -b --factory-startup --python art/blender/moder_items.py -- [--quick]

Outputs
  BossSpoils/Assets/meshes/moder/{dragon_leather,dragon_tunic,dragon_pants,dragon_helmet}.vmesh
  BossSpoils/Assets/textures/moder/*_{albedo,normal,emission}.png
  BossSpoils/Assets/icons/moder/{dragon_leather,dragon_tunic,dragon_pants,dragon_helmet,dragons_tide}.png
  art/blender/moder/moder_items.blend   (editable source)
"""

import json
import math
import os
import random
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bslib as B  # noqa: E402
import eikthyr_items as K  # noqa: E402  (hide_outline, lay_tube)
import elder_items as EI  # noqa: E402  (NoMetal, icon rig helpers)
import moder_armor_concepts as C  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ASSETS = os.path.join(ROOT, "BossSpoils", "Assets")
MESH_DIR = os.path.join(ASSETS, "meshes", "moder")
TEX_DIR = os.path.join(ASSETS, "textures", "moder")
ICON_DIR = os.path.join(ASSETS, "icons", "moder")
BLEND_DIR = os.path.join(ROOT, "art", "blender", "moder")
DUMPS = os.environ.get("BOSSSPOILS_DUMPS", r"E:\SteamLibrary\steamapps\common\Valheim\BepInEx\plugins\BossSpoils\dumps")

QUICK = "--quick" in sys.argv
BAKE_SIZE = 512 if QUICK else 1024
TEX_SIZE = 512
ICON_SAMPLES = 16 if QUICK else 96

# Helmet cap: an ellipsoid shell around the skull (Blender axes: face is -Y, up +Z),
# cut by a plane that runs above the brows at the front and down to the nape.
CAP_CENTER = Vector((0.0, 0.005, 0.01))
CAP_RADII = Vector((0.118, 0.156, 0.146))
CAP_THICKNESS = 0.011
CAP_CLEARANCE = 0.004
CUT_FRONT = (-0.13, 0.062)   # (y, z): the brim crosses the forehead here
CUT_SLOPE = 0.4              # and drops this much per metre towards the back


def log(msg):
    print(f"[moder] {msg}", flush=True)


# --------------------------------------------------------------------------- Dragon Leather

def build_leather(m, rng):
    """A folded stack of blue dragon-scale hide tied with a leather strap, a Dragon Tear crystal tucked in."""
    layers = []
    z = 0.0
    specs = [(0.34, 0.24, 11, 0.0, (0.0, 0.0)), (0.33, 0.235, 12, 0.07, (0.01, -0.006)), (0.3, 0.215, 13, -0.06, (-0.008, 0.008))]
    for i, (w, d, seed, rot, off) in enumerate(specs):
        outline = K.hide_outline(w, d, seed)
        c, s = math.cos(rot), math.sin(rot)
        outline = [(x * c - y * s + off[0], x * s + y * c + off[1]) for x, y in outline]
        layer = B.pillow(f"DragonLeather_fold{i}", outline, thickness=0.01, puff_top=0.012, puff_bottom=0.002,
                         voxel=0.004 if not QUICK else 0.007, softness=0.045)
        B.deform_z(layer, lambda x, y, zz, z=z, i=i: z + 0.004 * np.sin(x * 20 + i) * np.cos(y * 17))
        layer = B.displace_noise(layer, 0.003, 0.04, (i * 0.7, 0.4, 0))
        B.assign(layer, m["scale_blue"])
        layers.append(layer)
        z += 0.016
    top = layers[-1]
    B.refresh()

    x0 = 0.07
    top_pts = [(x0 + 0.004 * math.sin(k), y) for k, y in enumerate(np.linspace(-0.12, 0.12, 13))]
    path = [(top_pts[0][0], -0.135, 0.0)]
    path += [(x, y, B.surface_height(top, x, y) + 0.004) for x, y in top_pts]
    path += [(top_pts[-1][0], 0.135, 0.0)]
    strap = B.ribbon("DragonLeather_strap", [(x, y) for x, y, _ in path], 0.03, 0.2, 0.004)
    strap = B.wrap_onto(strap, top, 0.003)
    parts = layers + [B.assign(strap, m["leather_brown"])]
    parts += C.crystal_cluster("DragonLeather_tear", -0.06, 0.02, top, 0.075, m["crystal"], rng, 3)
    return parts


# --------------------------------------------------------------------------- helmet

def load_head_points():
    """Points on both player heads (vertices and triangle samples), in Blender helmet space."""
    pts = []
    for f in ("player_head_in_helmet_space.obj", "player_head_in_helmet_space_1.obj"):
        path = os.path.join(DUMPS, f)
        if not os.path.exists(path):
            log(f"  {f} not found, fitting to the default skull")
            continue
        v, faces = [], []
        with open(path) as fh:
            for line in fh:
                if line.startswith("v "):
                    v.append([float(x) for x in line.split()[1:4]])
                elif line.startswith("f "):
                    ids = [int(c.split("/")[0]) - 1 for c in line.split()[1:]]
                    faces += [(ids[0], ids[k], ids[k + 1]) for k in range(1, len(ids) - 1)]
        v = np.array(v)
        # OBJ (mirrored Unity x, Unity y up, Unity z forward) to Blender (x, -z, y).
        v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], axis=1)
        pts.append(v)
        rng = np.random.default_rng(1)
        for a, b, c in faces:
            w = rng.dirichlet((1, 1, 1), 6)
            pts.append(w[:, :1] * v[a] + w[:, 1:2] * v[b] + w[:, 2:] * v[c])
    if not pts:
        return np.zeros((0, 3))
    return np.concatenate(pts)


def above_cut(p):
    return p[..., 2] - CUT_FRONT[1] + CUT_SLOPE * (p[..., 1] - CUT_FRONT[0]) >= -0.01


def fit_cap(head):
    """Grows the cap until its inner surface clears every head point above the brim."""
    if len(head) == 0:
        return CAP_RADII.copy()
    sel = head[above_cut(head)]
    d = sel - np.array(CAP_CENTER)
    inner = np.array(CAP_RADII) - (CAP_THICKNESS + CAP_CLEARANCE)
    reach = np.sqrt(((d / inner) ** 2).sum(1)).max()
    scale = max(1.0, reach)
    radii = Vector(np.array(CAP_RADII) * scale)
    log(f"  head points above brim {len(sel)}, cap scale {scale:.3f}, radii {tuple(round(r, 3) for r in radii)}")
    return radii


def cap_shell(name, radii, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=64, ring_count=32, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    for v in obj.data.vertices:
        v.co = Vector((v.co.x * radii.x, v.co.y * radii.y, v.co.z * radii.z)) + CAP_CENTER
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    normal = Vector((0, CUT_SLOPE, 1)).normalized()
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, CUT_FRONT[0], CUT_FRONT[1]),
                           plane_no=normal, clear_inner=True)
    rim = [v.co.copy() for v in bm.verts if v.is_boundary]
    bm.to_mesh(obj.data)
    bm.free()
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = CAP_THICKNESS
    sol.offset = -1
    obj = B.apply_modifiers(obj)
    obj = B.displace_noise(obj, 0.0015, 0.03, (0.3, 0.1, 0.7), direction="NORMAL")
    B.shade_smooth(obj)
    rim.sort(key=lambda p: math.atan2(p.y - CAP_CENTER.y, p.x))
    return B.assign(obj, mat), rim


def build_helmet(m, rng):
    head = load_head_points()
    radii = fit_cap(head)
    cap, rim = cap_shell("Helmet_cap", radii, m["scale_blue"])
    parts = [cap]

    # Silver circlet around the brim, a little outside the cap.
    out = []
    for p in rim:
        d = Vector((p.x - CAP_CENTER.x, p.y - CAP_CENTER.y, 0)).normalized()
        out.append(p + d * 0.004 + Vector((0, 0, 0.004)))
    out = out[::max(1, len(out) // 48)]
    parts.append(B.assign(B.tube("Helmet_circlet", out, 0.0085, resolution=3, closed=True), m["silver"]))

    # A band of blue scale leather above the circlet.
    band = []
    for p in out:
        d = Vector((p.x - CAP_CENTER.x, p.y - CAP_CENTER.y, 0)).normalized()
        band.append(p + Vector((0, 0, 0.022)) - d * 0.0015)


    # Crown of Dragon Tear crystals standing on the circlet, tallest at the front.
    count = 11
    for i in range(count):
        a = -math.pi / 2 + 2 * math.pi * i / count
        target = math.atan2(math.sin(a), math.cos(a))
        p = min(out, key=lambda q: abs(math.atan2(q.y - CAP_CENTER.y, q.x) - target))
        front = (1 - math.sin(a)) / 2  # 1 at the front (-Y), 0 at the back
        size = 0.04 + 0.065 * front ** 2
        d = Vector((p.x - CAP_CENTER.x, p.y - CAP_CENTER.y, 0)).normalized()
        lean = 0.18 + 0.12 * (1 - front)
        parts.append(C.crystal(f"Helmet_crystal{i}", p.x - d.x * 0.004, p.y - d.y * 0.004, p.z - 0.004, size,
                               m["crystal"], tilt=(-d.y * lean, d.x * lean), sides=6))
        if front > 0.6:
            for side in (-1, 1):
                s = size * 0.55
                parts.append(C.crystal(f"Helmet_crystal{i}_{side}", p.x - d.x * 0.006 + side * 0.014, p.y, p.z - 0.004, s,
                                       m["crystal"], tilt=(-d.y * lean, d.x * lean + side * 0.35), sides=6))

    # Blue scale cheek guards hanging from the brim at the temples.
    for side in (-1, 1):
        half = [(0.0, 0.032), (0.028, 0.024), (0.026, -0.03), (0.0, -0.046)]
        g = B.pillow(f"Helmet_cheek{side}", B.catmull_rom(B.mirror_outline_x(half), 4), 0.005, 0.004, 0.002,
                     voxel=0.0028, softness=0.01)
        g.rotation_euler = (0, side * math.radians(90), 0)
        g.location = (side * (radii.x - 0.004), -0.02, -0.005)
        B.refresh()
        parts.append(B.assign(g, m["scale_blue"]))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.008, location=(side * (radii.x + 0.003), -0.02, 0.022), segments=12, ring_count=8)
        parts.append(B.assign(bpy.context.active_object, m["silver"]))
    B.refresh()
    return parts


# --------------------------------------------------------------------------- set effect glyph

TIDE_STROKES = [
    # A breaking wave
    [(-0.9, -0.55), (-0.5, -0.35), (-0.1, -0.05), (0.15, 0.35), (0.1, 0.7), (-0.15, 0.75), (-0.25, 0.5), (-0.05, 0.4)],
    [(-0.9, -0.85), (-0.3, -0.7), (0.3, -0.55), (0.9, -0.7)],
    # under a crown of three crystals
    [(0.35, 0.05), (0.5, 0.75), (0.65, 0.05)],
    [(0.62, 0.05), (0.8, 0.95), (0.98, 0.05)],
    [(0.95, 0.05), (1.08, 0.6), (1.2, 0.05)],
]


def tide_glyph(m):
    """Dragon's Tide: a crown of three Dragon Tear crystals rising out of a curling wave (seen from the front)."""
    parts = []
    for i, (x, h, lean) in enumerate(((-0.17, 0.42, -0.3), (0.0, 0.62, 0.0), (0.17, 0.42, 0.3))):
        c = C.crystal(f"Glyph_crystal{i}", 5.0 + x, 0.0, -0.2, h, m["crystal"], tilt=(0.0, lean), sides=6)
        parts.append(c)
    wave = [(-0.48, -0.3), (-0.25, -0.33), (0.0, -0.3), (0.22, -0.26), (0.4, -0.16), (0.46, -0.02), (0.38, 0.06),
            (0.28, 0.03), (0.3, -0.06)]
    pts = B.catmull_rom(wave, 6, closed=False)
    parts.append(B.assign(B.tube("Glyph_wave", [(5.0 + p[0], -0.06, p[1]) for p in pts], 0.035, resolution=4), m["glowcord"]))
    B.refresh()
    return parts


# --------------------------------------------------------------------------- pipeline

def bake_and_export(name, high_parts, low_name, voxel, target_tris, relax, transform=None):
    t0 = time.time()
    for o in bpy.context.scene.objects:
        o.hide_render = False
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


def drop(objs):
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)


def main():
    B.reset_scene()
    C.E.MATS.clear()
    C.MATS.clear()
    m = C.mats()
    # Softer crystal glow than the concept renders: the game blooms emission hard.
    crystal = C.crystal_material("DragonTearGame")
    crystal.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.12, 0.38, 0.6, 1.0)
    m["crystal"] = crystal
    rng = random.Random(61)
    report = {}
    voxel = 0.01 if QUICK else 0.006

    log("building Dragon Leather")
    leather = build_leather(m, rng)
    _, report["dragon_leather"] = bake_and_export("Leather", leather, "dragon_leather", 0.005, 1800, relax=4)
    icon("dragon_leather", leather, 58, -30, 1.05)
    drop(leather + [bpy.data.objects["dragon_leather"]])

    log("building Dragon Tunic and Trousers (concept C)")
    tunic, pants, helm = C.set_c(random.Random(53), voxel)
    drop(helm)
    _, report["dragon_tunic"] = bake_and_export("Tunic", tunic, "dragon_tunic", 0.008, 2800, relax=6)
    icon("dragon_tunic", tunic, 62, -20, 1.04)
    drop(tunic + [bpy.data.objects["dragon_tunic"]])
    _, report["dragon_pants"] = bake_and_export("Trousers", pants, "dragon_pants", 0.008, 2800, relax=6)
    icon("dragon_pants", pants, 62, -20, 1.04)
    drop(pants + [bpy.data.objects["dragon_pants"]])

    log("building Dragon Helmet")
    helmet = build_helmet(m, rng)
    _, report["dragon_helmet"] = bake_and_export("Helmet", helmet, "dragon_helmet", 0.0028, 3600, relax=3)
    icon("dragon_helmet", helmet, 18, -32, 1.04)

    log("rendering Dragon's Tide icon")
    glyph = tide_glyph(m)
    B.hide_all_but(glyph)
    B.icon_scene(glyph, 4.0, 0.0, 1.08)
    B.render_icon(os.path.join(ICON_DIR, "dragons_tide.png"), samples=ICON_SAMPLES, emission=2.2)
    EI.clear_rig()

    for o in bpy.context.scene.objects:
        o.hide_render = False
    os.makedirs(BLEND_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "moder_items.blend"), compress=True)
    with open(os.path.join(BLEND_DIR, "build_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    log("done")


if __name__ == "__main__":
    main()
