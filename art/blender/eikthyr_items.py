"""
Builds the Eikthyr spoils for Boss Spoils: Mystical Leather, the Mystical
Leather Tunic and the Mystical Leather Pants (their ground models), bakes their
textures, exports them for the mod and renders the inventory icons.

Run from the repository root (see art/build_art.ps1):
  blender -b --factory-startup --python art/blender/eikthyr_items.py -- [--quick]

Outputs
  BossSpoils/Assets/meshes/eikthyr/*.vmesh
  BossSpoils/Assets/textures/eikthyr/*_{albedo,normal,emission}.png
  BossSpoils/Assets/icons/eikthyr/*.png
  BossSpoils/Package/icon.png
  art/blender/eikthyr/eikthyr_items.blend   (editable source)
"""

import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bslib as B  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS = os.path.join(ROOT, "BossSpoils", "Assets")
MESH_DIR = os.path.join(ASSETS, "meshes", "eikthyr")
TEX_DIR = os.path.join(ASSETS, "textures", "eikthyr")
ICON_DIR = os.path.join(ASSETS, "icons", "eikthyr")
BLEND_DIR = os.path.join(ROOT, "art", "blender", "eikthyr")

QUICK = "--quick" in sys.argv
BAKE_SIZE = 512 if QUICK else 1024
TEX_SIZE = 512
ICON_SAMPLES = 16 if QUICK else 96


def log(msg):
    print(f"[eikthyr] {msg}", flush=True)


# --------------------------------------------------------------------------- materials

def build_materials():
    return {
        "hide": B.storm_leather("MysticalHide", grain_scale=60.0, veins=True, vein_scale=6.0, vein_amount=0.6),
        "leather": B.storm_leather("MysticalLeather", grain_scale=45.0, veins=True, vein_scale=9.0, vein_amount=0.35),
        "strap": B.storm_leather("MysticalStrap", grain_scale=80.0, veins=False),
        "glow": B.glow_material("StormGlow"),
        "bone": B.bone_material("AntlerBone"),
        "fur": B.fur_material("StagFur"),
        "cord": B.cord_material("Sinew", glow=0.0),
        "glowcord": B.cord_material("StormSinew", color=(0.6, 0.85, 0.95), glow=0.9),
    }


def dashes(name, path2d, surface, mat, dash=0.012, gap=0.01, radius=0.0022, lift=0.0012):
    """Glowing running stitch along a 2D path, laid on a surface."""
    pts = [Vector((p[0], p[1])) for p in path2d]
    lengths = [0.0]
    for a, b in zip(pts[:-1], pts[1:]):
        lengths.append(lengths[-1] + (b - a).length)
    total = lengths[-1]

    def at(s):
        for i in range(len(pts) - 1):
            if lengths[i + 1] >= s:
                t = (s - lengths[i]) / max(lengths[i + 1] - lengths[i], 1e-9)
                return pts[i].lerp(pts[i + 1], t)
        return pts[-1]

    parts = []
    s = gap / 2
    i = 0
    while s + dash <= total:
        a, b = at(s), at(s + dash)
        p3 = []
        for k in range(4):
            q = a.lerp(b, k / 3)
            p3.append((q.x, q.y, B.surface_height(surface, q.x, q.y) + lift))
        parts.append(B.assign(B.tube(f"{name}_{i}", p3, radius, 2), mat))
        s += dash + gap
        i += 1
    return parts


def lay_tube(name, path2d, surface, radius, mat, lift=None, samples=6):
    pts = []
    for a, b in zip(path2d[:-1], path2d[1:]):
        for k in range(samples):
            t = k / samples
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    pts.append(path2d[-1])
    lift = radius * 0.7 if lift is None else lift
    p3 = [(x, y, B.surface_height(surface, x, y) + lift) for x, y in pts]
    return B.assign(B.tube(name, p3, radius, 3), mat)


def bone_bead(name, x, y, surface, size, mat, flatten=0.55):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=size, location=(x, y, 0))
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    obj.scale = (1.0, 1.0, flatten)
    obj.location.z = B.surface_height(surface, x, y) + size * flatten * 0.6
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    B.shade_smooth(obj)
    return B.assign(obj, mat)


# --------------------------------------------------------------------------- Mystical Leather

def hide_outline(width, depth, seed, wobble=0.018, points=28):
    """An irregular, rounded-rectangle hide edge."""
    rng = np.random.default_rng(seed)
    phases = rng.uniform(0, 2 * math.pi, 4)
    out = []
    for i in range(points):
        a = 2 * math.pi * i / points
        c, s = math.cos(a), math.sin(a)
        # Superellipse gives a squarish folded-hide footprint.
        r = 1.0 / (abs(c) ** 4 + abs(s) ** 4) ** 0.25
        x, y = c * r * width / 2, s * r * depth / 2
        n = sum(math.sin(a * k + p) for k, p in zip((3, 5, 7, 11), phases)) / 4
        out.append((x + c * n * wobble, y + s * n * wobble))
    return B.catmull_rom(out, 4)


def build_leather(mats):
    """A bundle of folded storm-hide, tied with sinew, with the Thunderstag rune burned into the top fold."""
    layers = []
    z = 0.0
    specs = [(0.34, 0.24, 1, 0.0, (0.0, 0.0)), (0.33, 0.235, 2, 0.06, (0.008, -0.006)), (0.31, 0.22, 3, -0.05, (-0.006, 0.008))]
    for i, (w, d, seed, rot, off) in enumerate(specs):
        outline = hide_outline(w, d, seed)
        c, s = math.cos(rot), math.sin(rot)
        outline = [(x * c - y * s + off[0], x * s + y * c + off[1]) for x, y in outline]
        layer = B.pillow(f"MysticalLeather_fold{i}", outline, thickness=0.01, puff_top=0.012, puff_bottom=0.002,
                         voxel=0.004 if not QUICK else 0.007, softness=0.045)
        B.deform_z(layer, lambda x, y, zz, z=z: z + 0.004 * np.sin(x * 20 + i) * np.cos(y * 17))
        layer = B.displace_noise(layer, 0.003, 0.04, (i * 0.7, 0.2, 0))
        B.assign(layer, mats["hide"])
        layers.append(layer)
        z += 0.016
    top = layers[-1]
    B.refresh()

    rune = B.rune_tubes("MysticalLeather_rune", B.THUNDERSTAG_RUNE, (-0.045, 0.0), 0.075, 0, 0.0032,
                        mats["glow"], rotation=math.radians(-90), surface=top, lift=0.0012)

    # Sinew tie around the bundle: over the top and down both sides, with a bone toggle.
    x0 = 0.075
    top_pts = [(x0 + 0.004 * math.sin(k), y) for k, y in enumerate(np.linspace(-0.12, 0.12, 13))]
    path = [(top_pts[0][0], -0.135, 0.0)]
    path += [(x, y, B.surface_height(top, x, y) + 0.004) for x, y in top_pts]
    path += [(top_pts[-1][0], 0.135, 0.0)]
    tie = B.assign(B.tube("MysticalLeather_tie", path, 0.0048, 3), mats["glowcord"])
    toggle = bone_bead("MysticalLeather_toggle", x0 + 0.004, 0.035, top, 0.016, mats["bone"], flatten=0.5)
    knot = bone_bead("MysticalLeather_knot", x0, -0.02, top, 0.009, mats["cord"], flatten=0.7)

    return layers + [tie, toggle, knot] + rune

# --------------------------------------------------------------------------- Tunic

def build_tunic(mats):
    half = [(0.0, 0.245), (0.075, 0.3), (0.14, 0.32), (0.25, 0.295), (0.37, 0.225), (0.415, 0.15),
            (0.36, 0.1), (0.255, 0.12), (0.232, 0.0), (0.222, -0.12), (0.258, -0.3), (0.24, -0.36),
            (0.12, -0.372), (0.0, -0.362)]
    outline = B.catmull_rom(B.mirror_outline_x(half), 6)

    body = B.pillow("Tunic_body", outline, thickness=0.012, puff_top=0.03, puff_bottom=0.004,
                    voxel=0.006 if not QUICK else 0.01, softness=0.1)
    # Soft folds: a fold line across the middle, sleeves sagging and cloth wrinkles.
    B.deform_z(body, lambda x, y, z: -0.008 * np.exp(-((y + 0.02) / 0.03) ** 2) * (z > 0)
               - 0.01 * np.clip((np.abs(x) - 0.26) / 0.15, 0, 1))
    body = B.displace_noise(body, 0.006, 0.07, (1.3, 0.2, 0))
    B.assign(body, mats["leather"])
    B.refresh()

    parts = [body]

    # Fur collar from shoulder to shoulder, dipping into a V at the front.
    collar_path = [(-0.15, 0.315), (-0.09, 0.29), (-0.04, 0.255), (0.0, 0.235), (0.04, 0.255), (0.09, 0.29), (0.15, 0.315)]
    collar = lay_tube("Tunic_collar", collar_path, body, 0.022, mats["fur"], lift=0.008, samples=8)
    collar = B.displace_noise(collar, 0.012, 0.012, (0.5, 0.5, 0.5), direction="NORMAL")
    parts.append(B.assign(collar, mats["fur"]))

    # Storm-sinew lacing down the chest opening.
    lacing = []
    ys = np.linspace(0.215, 0.07, 6)
    for i, y in enumerate(ys):
        x = 0.028 if i % 2 == 0 else -0.028
        lacing.append((x, y))
    parts.append(lay_tube("Tunic_lacing", lacing, body, 0.0032, mats["glowcord"]))
    for side in (-1, 1):
        parts.append(lay_tube(f"Tunic_lace_edge_{side}", [(side * 0.035, 0.225), (side * 0.035, 0.06)], body, 0.0035, mats["strap"]))

    # Belt with an antler-bone buckle carrying the Thunderstag rune.
    belt = B.ribbon("Tunic_belt", [(x, -0.085) for x in np.linspace(-0.245, 0.245, 24)], 0.055, 0.2, 0.004)
    belt = B.wrap_onto(belt, body, 0.002)
    parts.append(B.assign(belt, mats["strap"]))
    buckle = B.pillow("Tunic_buckle", B.catmull_rom([(-0.035, -0.04), (0.035, -0.04), (0.04, 0.0), (0.035, 0.04), (-0.035, 0.04), (-0.04, 0.0)], 4),
                      thickness=0.008, puff_top=0.003, voxel=0.003, softness=0.01)
    buckle.location = (0, -0.085, B.surface_height(belt, 0, -0.085) + 0.002)
    B.refresh()
    parts.append(B.assign(buckle, mats["bone"]))
    parts += B.rune_tubes("Tunic_buckle_rune", B.THUNDERSTAG_RUNE, (0.0, -0.085), 0.028, 0, 0.0018, mats["glow"], surface=buckle, lift=0.001)

    # Big rune on the skirt below the belt.
    parts += B.rune_tubes("Tunic_rune", B.THUNDERSTAG_RUNE, (0.0, -0.235), 0.075, 0, 0.003, mats["glow"], surface=body)

    # Glowing running stitch along the hem and both cuffs.
    hem = [(x, -0.338 - 0.012 * (abs(x) / 0.23) ** 2) for x in np.linspace(-0.22, 0.22, 20)]
    parts += dashes("Tunic_hem", hem, body, mats["glowcord"])
    for side in (-1, 1):
        cuff = [(side * 0.352, 0.21), (side * 0.392, 0.13)]
        parts += dashes(f"Tunic_cuff_{side}", cuff, body, mats["glowcord"], dash=0.01, gap=0.008)
        parts.append(bone_bead(f"Tunic_toggle_{side}", side * 0.12, 0.29, body, 0.013, mats["bone"]))

    return parts


# --------------------------------------------------------------------------- Pants

def build_pants(mats):
    half = [(0.0, 0.405), (0.19, 0.405), (0.205, 0.33), (0.222, 0.12), (0.212, -0.15), (0.2, -0.4),
            (0.19, -0.452), (0.055, -0.452), (0.042, -0.4), (0.03, -0.1), (0.0, 0.0)]
    outline = B.catmull_rom(B.mirror_outline_x(half), 6)

    body = B.pillow("Pants_body", outline, thickness=0.012, puff_top=0.022, puff_bottom=0.004,
                    voxel=0.006 if not QUICK else 0.01, softness=0.06)
    B.deform_z(body, lambda x, y, z: 0.006 * np.sin(y * 18.0 + np.sign(x) * 1.3) * (z > 0))
    body = B.displace_noise(body, 0.005, 0.06, (2.1, 0.7, 0))
    B.assign(body, mats["leather"])
    B.refresh()
    parts = [body]

    # Waistband and drawstring with bone toggles.
    band = B.ribbon("Pants_waistband", [(x, 0.378) for x in np.linspace(-0.19, 0.19, 20)], 0.05, 0.2, 0.004)
    band = B.wrap_onto(band, body, 0.002)
    parts.append(B.assign(band, mats["strap"]))
    for side in (-1, 1):
        cord = [(0.0, 0.372), (side * 0.03, 0.34), (side * 0.045, 0.28), (side * 0.04, 0.23)]
        parts.append(lay_tube(f"Pants_drawstring_{side}", cord, body, 0.0035, mats["glowcord"], lift=0.007))
        parts.append(bone_bead(f"Pants_toggle_{side}", side * 0.04, 0.225, body, 0.012, mats["bone"]))

    # Shin wraps (winingas): crossed leather bands with glowing sinew between them.
    for side in (-1, 1):
        cx = side * 0.122
        for i, y in enumerate(np.linspace(-0.2, -0.41, 6)):
            tilt = 0.03 if i % 2 == 0 else -0.03
            pts = [(cx - 0.095, y - tilt), (cx + 0.095, y + tilt)]
            wrap = B.ribbon(f"Pants_wrap_{side}_{i}", pts, 0.026, 0.2, 0.004)
            wrap = B.wrap_onto(wrap, body, 0.0025)
            parts.append(B.assign(wrap, mats["strap"]))
        zig = [(cx + (0.08 if k % 2 == 0 else -0.08), y) for k, y in enumerate(np.linspace(-0.19, -0.42, 8))]
        parts.append(lay_tube(f"Pants_wrapcord_{side}", zig, body, 0.0028, mats["glowcord"], lift=0.007))

        # Knee rune and an outer seam stitch.
        parts += B.rune_tubes(f"Pants_knee_rune_{side}", B.THUNDERSTAG_RUNE, (cx, -0.07), 0.04, 0, 0.0022, mats["glow"], surface=body)
        seam = [(side * (0.2 + 0.012 * (y - 0.3)), y) for y in np.linspace(0.3, -0.16, 16)]
        parts += dashes(f"Pants_seam_{side}", seam, body, mats["glowcord"])

    return parts


# --------------------------------------------------------------------------- pipeline

def finish_item(name, high_parts, low_name, voxel, target_tris):
    t0 = time.time()
    low = B.make_low(high_parts, low_name, voxel=voxel, target_tris=target_tris)
    B.smart_uv(low)
    B.bake_item(high_parts, low, TEX_DIR, low_name, bake_size=BAKE_SIZE, out_size=TEX_SIZE)
    info = B.export_vmesh(low, os.path.join(MESH_DIR, low_name + ".vmesh"))
    log(f"{name}: {info['triangles']} tris, {info['vertices']} verts, bounds {info['bounds']} ({time.time() - t0:.0f}s)")
    return low, info


def icon(name, high_parts, elevation=55.0, azimuth=-35.0, margin=1.08):
    B.hide_all_but(high_parts)
    cam = B.icon_scene(high_parts, elevation, azimuth, margin)
    B.render_icon(os.path.join(ICON_DIR, name + ".png"), samples=ICON_SAMPLES)
    for o in bpy.context.scene.objects:
        if o.type in {"CAMERA", "LIGHT"}:
            bpy.data.objects.remove(o)


def move(parts, offset, rot_z=0.0):
    for p in parts:
        p.location = Vector(p.location) + Vector(offset)
        p.rotation_euler.z += rot_z


def main():
    B.reset_scene()
    mats = build_materials()
    report = {}

    log("building Mystical Leather")
    leather = build_leather(mats)
    leather_low, report["mystical_leather"] = finish_item("Mystical Leather", leather, "mystical_leather", 0.006, 1400)
    icon("mystical_leather", leather, 58, -30, 1.05)

    log("building Mystical Leather Tunic")
    tunic = build_tunic(mats)
    tunic_low, report["mystical_leather_tunic"] = finish_item("Tunic", tunic, "mystical_leather_tunic", 0.008, 2600)
    icon("mystical_leather_tunic", tunic, 62, -20, 1.04)

    log("building Mystical Leather Pants")
    pants = build_pants(mats)
    pants_low, report["mystical_leather_pants"] = finish_item("Pants", pants, "mystical_leather_pants", 0.008, 2600)
    icon("mystical_leather_pants", pants, 62, -20, 1.04)

    log("rendering set effect icon")
    glyph = B.rune_tubes("Glyph", B.THUNDERSTAG_RUNE, (5.0, 0.0), 0.5, 0.0, 0.045, mats["glow"])
    B.hide_all_but(glyph)
    B.icon_scene(glyph, 89.9, 0.0, 1.12)
    B.render_icon(os.path.join(ICON_DIR, "thunderstag_stride.png"), samples=ICON_SAMPLES, emission=2.2)
    for o in [o for o in bpy.context.scene.objects if o.type in {"CAMERA", "LIGHT"}]:
        bpy.data.objects.remove(o)

    log("rendering package icon")
    move(tunic, (-0.36, 0.12, 0.0), math.radians(8))
    move(pants, (0.36, 0.1, 0.0), math.radians(-8))
    move(leather, (0.0, -0.42, 0.06), math.radians(12))
    bpy.context.view_layer.update()
    group = tunic + pants + leather
    B.hide_all_but(group)
    B.icon_scene(group, 60, -10, 1.02)
    B.render_icon(os.path.join(ROOT, "BossSpoils", "Package", "icon.png"), size=768, out_size=256, samples=ICON_SAMPLES)
    move(tunic, (0.36, -0.12, 0.0), -math.radians(8))
    move(pants, (-0.36, -0.1, 0.0), math.radians(8))
    move(leather, (0.0, 0.42, -0.06), -math.radians(12))

    for o in bpy.context.scene.objects:
        o.hide_render = False

    os.makedirs(BLEND_DIR, exist_ok=True)
    blend_path = os.path.join(BLEND_DIR, "eikthyr_items.blend")
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=blend_path, compress=True, relative_remap=True)

    with open(os.path.join(BLEND_DIR, "build_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    log("done")


if __name__ == "__main__":
    main()