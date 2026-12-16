"""
Three design concepts for Moder's spoil, a dragon armor set (tunic, trousers,
helmet) made from Dragon Leather.

  A  Frostwyrm     pale ice-blue scale leather, white fur collar, silver bands and
                   frost stitching; a smooth scaled helm with swept-back horns
  B  Drake Rider   dark slate leather armoured with rows of overlapping dragon scale
                   plates, grey wolf fur; a dragon-head helm with a snout visor and
                   a crest of spikes
  C  Moder's Crown blue scale leather studded with glowing Dragon Tear crystals at
                   the shoulders, knees and hem; a leather cap ringed by a crown of
                   crystal spikes

Each concept is laid out flat, the way the pieces look dropped on the ground, and
rendered from above to art/concepts/moder (presentation only, the game models are
built by moder_items.py from the chosen concept).

Run: blender -b --factory-startup --python art/blender/moder_armor_concepts.py -- [--quick]
"""

import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bslib as B  # noqa: E402
import eikthyr_items as K  # noqa: E402  (lay_tube, dashes, bone_bead)
import elder_mace_concepts as E  # noqa: E402  (presentation helpers, iron)

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "art", "concepts", "moder")
QUICK = "--quick" in sys.argv

ICE = (0.35, 0.8, 1.0)
SILVER = (0.62, 0.66, 0.72)


# --------------------------------------------------------------------------- materials

def scale_material(name, light, dark, scale=24.0, sheen=(0.7, 0.85, 1.0), glow=0.0):
    """Dragon hide: little overlapping scales, each a shade apart, with dark seams."""
    m = B.MaterialBuilder(name)
    cells = m.voronoi(scale, "F1", (-900, 300))
    shade = B.ramp(m.nt, cells.outputs["Distance"], [(0.0, light), (0.9, dark)], (-600, 300))
    edges = m.voronoi(scale, "DISTANCE_TO_EDGE", (-900, 0))
    seam = B.ramp(m.nt, edges.outputs["Distance"], [(0.0, (0.25, 0.25, 0.25)), (0.06, (1, 1, 1))], (-600, 0))
    col = B.mix_color(m.nt, 1.0, shade, seam, (-300, 200), blend="MULTIPLY")
    big = m.noise(4.0, 6.0, 0.6, (-900, -300))
    col = B.mix_color(m.nt, m.math("MULTIPLY", big.outputs["Fac"], 0.35, (-600, -300)), col, dark, (-150, 200))
    m.set("Base Color", col)
    m.set("Roughness", 0.42)
    m.set("Specular Tint", sheen)
    height = m.math("ADD", m.math("MULTIPLY", cells.outputs["Distance"], -1.0, (-600, -500)), edges.outputs["Distance"], (-400, -500))
    m.set("Normal", m.bump(height, 0.5, 0.003))
    if glow > 0:
        rim = m.math("LESS_THAN", edges.outputs["Distance"], 0.03, (-600, -700))
        gate = m.math("GREATER_THAN", m.noise(3.0, 2.0, 0.5, (-900, -900)).outputs["Fac"], 1.0 - glow * 0.6, (-600, -900))
        m.set("Emission Color", B.mix_color(m.nt, m.math("MULTIPLY", rim, gate, (-400, -800)), (0, 0, 0), ICE, (-150, -800)))
    else:
        m.set("Emission Color", (0, 0, 0))
    return m.mat


def leather_material(name, base):
    m = B.MaterialBuilder(name)
    n = m.noise(30.0, 8.0, 0.6)
    big = m.noise(4.0, 6.0, 0.6, (-900, 300))
    col = B.ramp(m.nt, big.outputs["Fac"], [(0.3, tuple(c * 0.55 for c in base)), (0.75, base)], (-600, 300))
    m.set("Base Color", col)
    m.set("Roughness", 0.55)
    m.set("Normal", m.bump(n.outputs["Fac"], 0.3, 0.002))
    m.set("Emission Color", (0, 0, 0))
    return m.mat


def fur_material(name, tip, root):
    m = B.MaterialBuilder(name)
    w = m.wave(90.0, 12.0, (-900, 0), direction="Y")
    n = m.noise(40.0, 8.0, 0.7, (-900, 300))
    strands = m.math("MULTIPLY", w.outputs["Fac"], n.outputs["Fac"], (-600, 0))
    m.set("Base Color", B.ramp(m.nt, strands, [(0.15, root), (0.9, tip)], (-400, 0)))
    m.set("Roughness", 0.9)
    m.set("Normal", m.bump(strands, 0.8, 0.004))
    m.set("Emission Color", (0, 0, 0))
    return m.mat


def silver_material(name):
    m = B.MaterialBuilder(name)
    n = m.noise(25.0, 6.0, 0.6)
    m.set("Base Color", B.ramp(m.nt, n.outputs["Fac"], [(0.3, tuple(c * 0.7 for c in SILVER)), (0.7, SILVER)], (-600, 0)))
    m.set("Metallic", 1.0)
    m.set("Roughness", 0.3)
    m.set("Emission Color", (0, 0, 0))
    return m.mat


def crystal_material(name):
    m = B.MaterialBuilder(name)
    m.set("Base Color", (0.55, 0.85, 1.0))
    m.set("Roughness", 0.08)
    m.set("Emission Color", ICE)
    return m.mat


MATS = {}


def mats():
    if not MATS:
        MATS["scale_pale"] = scale_material("ScalePale", (0.55, 0.7, 0.8), (0.22, 0.32, 0.42), sheen=(0.8, 0.9, 1.0))
        MATS["scale_dark"] = scale_material("ScaleDark", (0.12, 0.15, 0.2), (0.025, 0.03, 0.045), scale=14.0)
        MATS["scale_blue"] = scale_material("ScaleBlue", (0.15, 0.35, 0.55), (0.03, 0.08, 0.16), glow=0.5)
        MATS["leather_dark"] = leather_material("LeatherSlate", (0.06, 0.07, 0.085))
        MATS["leather_brown"] = leather_material("LeatherBrown", (0.12, 0.075, 0.045))
        MATS["fur_white"] = fur_material("FurWhite", (0.85, 0.88, 0.9), (0.35, 0.38, 0.42))
        MATS["fur_grey"] = fur_material("FurGrey", (0.35, 0.36, 0.38), (0.05, 0.05, 0.055))
        MATS["silver"] = silver_material("Silver")
        MATS["crystal"] = crystal_material("DragonTear")
        MATS["glowcord"] = B.cord_material("FrostCord", color=(0.7, 0.9, 1.0), glow=0.9)
        MATS["horn"] = E.root_material("Horn", glow_amount=0.0)
    return MATS


# --------------------------------------------------------------------------- garment bodies

TUNIC_HALF = [(0.0, 0.245), (0.075, 0.3), (0.14, 0.32), (0.25, 0.295), (0.37, 0.225), (0.415, 0.15),
              (0.36, 0.1), (0.255, 0.12), (0.232, 0.0), (0.222, -0.12), (0.258, -0.3), (0.24, -0.36),
              (0.12, -0.372), (0.0, -0.362)]
PANTS_HALF = [(0.0, 0.405), (0.19, 0.405), (0.205, 0.33), (0.222, 0.12), (0.212, -0.15), (0.2, -0.4),
              (0.19, -0.452), (0.055, -0.452), (0.042, -0.4), (0.03, -0.1), (0.0, 0.0)]


def tunic_body(mat, voxel):
    outline = B.catmull_rom(B.mirror_outline_x(TUNIC_HALF), 6)
    body = B.pillow("Tunic_body", outline, thickness=0.012, puff_top=0.03, puff_bottom=0.004, voxel=voxel, softness=0.1)
    B.deform_z(body, lambda x, y, z: -0.008 * np.exp(-((y + 0.02) / 0.03) ** 2) * (z > 0)
               - 0.01 * np.clip((np.abs(x) - 0.26) / 0.15, 0, 1))
    body = B.displace_noise(body, 0.005, 0.07, (1.3, 0.2, 0))
    B.refresh()
    return B.assign(body, mat)


def pants_body(mat, voxel):
    outline = B.catmull_rom(B.mirror_outline_x(PANTS_HALF), 6)
    body = B.pillow("Pants_body", outline, thickness=0.012, puff_top=0.022, puff_bottom=0.004, voxel=voxel, softness=0.06)
    B.deform_z(body, lambda x, y, z: 0.006 * np.sin(y * 18.0 + np.sign(x) * 1.3) * (z > 0))
    body = B.displace_noise(body, 0.004, 0.06, (2.1, 0.7, 0))
    B.refresh()
    return B.assign(body, mat)


def band(name, y, x0, x1, width, surface, mat, curve=0.0):
    pts = [(x, y - curve * (x / max(abs(x0), abs(x1))) ** 2) for x in np.linspace(x0, x1, 22)]
    r = B.ribbon(name, pts, width, 0.2, 0.004)
    return B.assign(B.wrap_onto(r, surface, 0.002), mat)


def plate(name, x, y, w, h, surface, mat, tilt=0.0):
    """One dragon scale plate: a rounded shield shape laid on the garment, point down."""
    half = [(0.0, h * 0.5), (w * 0.5, h * 0.35), (w * 0.45, -h * 0.1), (0.0, -h * 0.5)]
    outline = B.catmull_rom(B.mirror_outline_x(half), 4)
    p = B.pillow(name, outline, 0.003, 0.006, 0.0, voxel=0.0035, softness=w * 0.3)
    p.rotation_euler = (math.radians(8), 0, tilt)
    p.location = (x, y, B.surface_height(surface, x, y + h * 0.1) + 0.002)
    B.refresh()
    return B.assign(p, mat)


def crystal(name, x, y, z, size, mat, tilt=(0.0, 0.0), sides=6):
    bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=size * 0.32, radius2=0.0, depth=size, location=(x, y, z + size * 0.4))
    c = bpy.context.active_object
    c.rotation_euler = (tilt[0], tilt[1], 0)
    return B.assign(c, mat)


def crystal_cluster(name, x, y, surface, size, mat, rng, count=3):
    z = B.surface_height(surface, x, y)
    parts = []
    for i in range(count):
        s = size * rng.uniform(0.6, 1.0)
        parts.append(crystal(f"{name}{i}", x + rng.uniform(-0.01, 0.01), y + rng.uniform(-0.01, 0.01), z, s, mat,
                             (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5))))
    return parts


# --------------------------------------------------------------------------- helmets

def cap(name, mat, r=0.12, depth=0.55, stretch=(0.92, 1.12, 1.0), thickness=0.008):
    """A helmet bowl: the top of a sphere, cut at depth * r below the centre, open at the bottom."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=40, ring_count=20, location=(0, 0, 0))
    obj = bpy.context.active_object
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, -depth * r),
                           plane_no=(0, 0, 1), clear_inner=True)
    bm.to_mesh(obj.data)
    bm.free()
    obj.scale = stretch
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = thickness
    sol.offset = -1
    obj = B.apply_modifiers(K_apply_scale(obj))
    B.shade_smooth(obj)
    return B.assign(obj, mat)


def K_apply_scale(obj):
    B.set_active(obj)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return obj


def horn_tube(name, side, mat, rng, base=(0.07, 0.02, 0.06), length=0.16, r0=0.018):
    pts = [base]
    for k in range(1, 7):
        t = k / 6
        pts.append((side * (abs(base[0]) + 0.05 * t), base[1] + length * t, base[2] + 0.07 * t - 0.06 * t * t))
    pts[0] = (side * abs(base[0]), base[1], base[2])
    return E.root(name, pts, r0, r0 * 0.15, mat, rng, jitter=0.0, knots=False)


def helmet_a(m, rng):
    parts = [cap("HelmA_cap", m["scale_pale"])]
    rim = B.tube("HelmA_rim", E.helix(1.0, 0, 0, 1.0, steps=64), 0.008, resolution=3)
    rim.scale = (0.112, 0.135, 1.0)
    rim.location.z = -0.064
    parts.append(B.assign(B.apply_modifiers(K_apply_scale(rim)), m["silver"]))
    # Silver ridge front to back and a nose guard.
    ridge = [(0, -0.13 + 0.26 * t, -0.06 + 0.185 * math.sin(math.pi * min(1.0, 0.1 + 0.8 * t))) for t in np.linspace(0, 1, 12)]
    parts.append(B.assign(B.tube("HelmA_ridge", ridge, 0.007, resolution=3), m["silver"]))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.138, -0.09))
    nose = bpy.context.active_object
    nose.scale = (0.018, 0.008, 0.07)
    parts.append(B.assign(nose, m["silver"]))
    for side in (-1, 1):
        parts.append(horn_tube(f"HelmA_horn{side}", side, m["horn"], rng, base=(0.085, 0.0, 0.04)))
    return parts


def helmet_b(m, rng):
    parts = [cap("HelmB_cap", m["leather_dark"], stretch=(0.95, 1.1, 1.02))]
    # Overlapping scale plates over the crown, in rings.
    for ring, (z, rr, count) in enumerate(((0.08, 0.075, 9), (0.035, 0.105, 12), (-0.015, 0.118, 14))):
        for i in range(count):
            a = 2 * math.pi * (i + 0.5 * (ring % 2)) / count
            x, y = rr * 0.95 * math.cos(a), rr * 1.1 * math.sin(a)
            half = [(0.0, 0.022), (0.022, 0.012), (0.018, -0.008), (0.0, -0.024)]
            p = B.pillow(f"HelmB_scale{ring}_{i}", B.catmull_rom(B.mirror_outline_x(half), 4), 0.003, 0.004, 0.0,
                         voxel=0.003, softness=0.008)
            normal = Vector((x, y, z * 1.4)).normalized()
            p.rotation_euler = normal.to_track_quat("Z", "Y").to_euler()
            p.location = Vector((x, y, z)) + normal * 0.004
            parts.append(B.assign(p, m["scale_dark"]))
    # Snout visor: an upper jaw jutting over the face, with fangs.
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(0, -0.13, -0.035), segments=24, ring_count=12)
    snout = bpy.context.active_object
    snout.scale = (0.9, 1.25, 0.45)
    snout = B.apply_modifiers(K_apply_scale(snout))
    B.shade_smooth(snout)
    parts.append(B.assign(snout, m["scale_dark"]))
    for side in (-1, 1):
        parts.append(crystal(f"HelmB_fang{side}", side * 0.035, -0.17, -0.07, 0.035, m["horn"], tilt=(math.pi, 0), sides=8))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.01, location=(side * 0.045, -0.125, 0.005), segments=12, ring_count=8)
        parts.append(B.assign(bpy.context.active_object, m["crystal"]))
    # Crest of spikes from brow to nape.
    for i in range(7):
        t = i / 6
        y = -0.09 + 0.22 * t
        z = 0.115 * math.cos((t - 0.35) * 2.2) + 0.01
        parts.append(crystal(f"HelmB_crest{i}", 0, y, z - 0.01, 0.05 - 0.02 * abs(t - 0.4), m["horn"], tilt=(0.5, 0), sides=6))
    return parts


def helmet_c(m, rng):
    parts = [cap("HelmC_cap", m["leather_brown"], stretch=(0.92, 1.1, 0.95))]
    # Scale band and a silver circlet.
    circ = B.tube("HelmC_circlet", E.helix(1.0, 0, 0, 1.0, steps=64), 0.012, resolution=3)
    circ.scale = (0.118, 0.14, 1.0)
    circ.location.z = -0.02
    parts.append(B.assign(B.apply_modifiers(K_apply_scale(circ)), m["silver"]))
    # Crown of Dragon Tear crystals, tallest at the front.
    count = 9
    for i in range(count):
        a = -math.pi / 2 + 2 * math.pi * i / count
        x, y = 0.12 * math.cos(a), 0.142 * math.sin(a)
        front = (1 - math.sin(a)) / 2  # 1 at the front (-Y)
        size = 0.045 + 0.05 * front ** 2
        out = Vector((x, y, 0)).normalized()
        parts.append(crystal(f"HelmC_crystal{i}", x, y, -0.005, size, m["crystal"], tilt=(-out.y * 0.35, out.x * 0.35), sides=6))
    # Scale-leather cheek guards.
    for side in (-1, 1):
        half = [(0.0, 0.03), (0.025, 0.02), (0.02, -0.03), (0.0, -0.04)]
        p = B.pillow(f"HelmC_cheek{side}", B.catmull_rom(B.mirror_outline_x(half), 4), 0.004, 0.004, 0.002, voxel=0.003, softness=0.01)
        p.rotation_euler = (0, side * math.radians(90), side * math.radians(-15))
        p.location = (side * 0.108, -0.04, -0.07)
        parts.append(B.assign(p, m["scale_blue"]))
    return parts


# --------------------------------------------------------------------------- full sets

def set_a(rng, voxel):
    m = mats()
    t = tunic_body(m["scale_pale"], voxel)
    tunic = [t]
    collar = K.lay_tube("A_collar", [(-0.15, 0.315), (-0.09, 0.29), (-0.04, 0.255), (0.0, 0.235), (0.04, 0.255), (0.09, 0.29), (0.15, 0.315)],
                        t, 0.024, m["fur_white"], lift=0.008, samples=8)
    tunic.append(B.assign(B.displace_noise(collar, 0.012, 0.012, (0.5, 0.5, 0.5), direction="NORMAL"), m["fur_white"]))
    tunic.append(band("A_belt", -0.085, -0.245, 0.245, 0.045, t, m["silver"]))
    for side in (-1, 1):
        tunic.append(band(f"A_cuff{side}", 0.17, side * 0.33, side * 0.4, 0.03, t, m["silver"]))
    tunic += K.dashes("A_hem", [(x, -0.338 - 0.012 * (abs(x) / 0.23) ** 2) for x in np.linspace(-0.22, 0.22, 20)], t, m["glowcord"])
    tunic += K.dashes("A_front", [(0.0, y) for y in np.linspace(0.22, -0.06, 12)], t, m["glowcord"])

    p = pants_body(m["scale_pale"], voxel)
    pants = [p, band("A_waist", 0.378, -0.19, 0.19, 0.05, p, m["leather_dark"])]
    for side in (-1, 1):
        cx = side * 0.122
        pants.append(plate(f"A_knee{side}", cx, -0.06, 0.12, 0.11, p, m["scale_pale"]))
        for i, y in enumerate(np.linspace(-0.25, -0.41, 3)):
            pants.append(band(f"A_shin{side}{i}", y, cx - 0.085, cx + 0.085, 0.022, p, m["silver"]))
    helm = helmet_a(m, rng)
    return tunic, pants, helm


def set_b(rng, voxel):
    m = mats()
    t = tunic_body(m["leather_dark"], voxel)
    tunic = [t]
    # Rows of overlapping scale plates over the chest and shoulders, top rows last so they overlap downwards.
    rows = [(-0.02, 0.2, 6), (0.05, 0.19, 6), (0.12, 0.17, 5), (0.19, 0.13, 4)]
    for r, (y, half_w, count) in enumerate(reversed(rows)):
        for i in range(count):
            x = -half_w + 2 * half_w * (i + 0.5 * (r % 2)) / max(count - 1, 1)
            if abs(x) > half_w:
                continue
            tunic.append(plate(f"B_plate{r}_{i}", x, y, 0.07, 0.075, t, m["scale_dark"], tilt=rng.uniform(-0.08, 0.08)))
    for side in (-1, 1):
        for i in range(3):
            tunic.append(plate(f"B_pauldron{side}{i}", side * (0.29 + 0.035 * i), 0.24 - 0.02 * i, 0.075, 0.08, t, m["scale_dark"],
                               tilt=side * 0.5))
    collar = K.lay_tube("B_collar", [(-0.16, 0.315), (-0.09, 0.3), (0.0, 0.29), (0.09, 0.3), (0.16, 0.315)], t, 0.028, m["fur_grey"],
                        lift=0.012, samples=8)
    tunic.append(B.assign(B.displace_noise(collar, 0.014, 0.012, (0.2, 0.5, 0.5), direction="NORMAL"), m["fur_grey"]))
    tunic.append(band("B_belt", -0.105, -0.245, 0.245, 0.05, t, m["leather_brown"]))
    tunic.append(K.bone_bead("B_buckle", 0, -0.105, t, 0.022, m["silver"], flatten=0.4))

    p = pants_body(m["leather_dark"], voxel)
    pants = [p, band("B_waist", 0.378, -0.19, 0.19, 0.05, p, m["leather_brown"])]
    for side in (-1, 1):
        cx = side * 0.122
        for i, y in enumerate((0.22, 0.13, 0.04)):
            pants.append(plate(f"B_thigh{side}{i}", cx, y, 0.1, 0.1, p, m["scale_dark"]))
        pants.append(plate(f"B_knee{side}", cx, -0.07, 0.12, 0.12, p, m["scale_dark"]))
        boot = K.lay_tube(f"B_boot{side}", [(cx - 0.09, -0.33), (cx, -0.325), (cx + 0.09, -0.33)], p, 0.024, m["fur_grey"], lift=0.01)
        pants.append(B.assign(B.displace_noise(boot, 0.012, 0.012, (side, 0.5, 0.5), direction="NORMAL"), m["fur_grey"]))
    helm = helmet_b(m, rng)
    return tunic, pants, helm


def set_c(rng, voxel):
    m = mats()
    t = tunic_body(m["scale_blue"], voxel)
    tunic = [t, band("C_belt", -0.085, -0.245, 0.245, 0.05, t, m["leather_brown"])]
    for side in (-1, 1):
        tunic += crystal_cluster(f"C_shoulder{side}", side * 0.24, 0.26, t, 0.12, m["crystal"], rng, 4)
        tunic.append(band(f"C_cuff{side}", 0.17, side * 0.33, side * 0.4, 0.03, t, m["leather_brown"]))
    for i, x in enumerate(np.linspace(-0.2, 0.2, 7)):
        tunic.append(crystal(f"C_hem{i}", x, -0.33 - 0.01 * (abs(x) / 0.2) ** 2, B.surface_height(t, x, -0.33), 0.045, m["crystal"],
                             tilt=(math.pi / 2 - 0.2, 0)))
    tunic.append(crystal("C_heart", 0, 0.1, B.surface_height(t, 0, 0.1), 0.1, m["crystal"], tilt=(math.pi / 2 - 0.3, 0)))
    tunic += K.dashes("C_v", [(-0.12, 0.29), (0.0, 0.17), (0.12, 0.29)], t, m["glowcord"])

    p = pants_body(m["scale_blue"], voxel)
    pants = [p, band("C_waist", 0.378, -0.19, 0.19, 0.05, p, m["leather_brown"])]
    for side in (-1, 1):
        cx = side * 0.122
        pants += crystal_cluster(f"C_knee{side}", cx, -0.07, p, 0.1, m["crystal"], rng, 3)
        for i, y in enumerate(np.linspace(-0.24, -0.4, 4)):
            pants.append(band(f"C_wrap{side}{i}", y, cx - 0.09, cx + 0.09, 0.024, p, m["leather_brown"]))
    helm = helmet_c(m, rng)
    return tunic, pants, helm


CONCEPTS = [
    ("A", "Frostwyrm", set_a),
    ("B", "Drake Rider", set_b),
    ("C", "Moder's Crown", set_c),
]


# --------------------------------------------------------------------------- presentation

def place(parts, offset, rot_z=0.0):
    for p in parts:
        p.location = Vector(p.location)
        p.matrix_world = __import__("mathutils").Matrix.Translation(offset) @ __import__("mathutils").Matrix.Rotation(rot_z, 4, "Z") @ p.matrix_world
    B.refresh()


def main():
    os.makedirs(OUT, exist_ok=True)
    B.reset_scene()
    E.MATS.clear()
    MATS.clear()
    voxel = 0.01 if QUICK else 0.006
    samples = 24 if QUICK else 96
    groups = {}
    for i, (key, title, build) in enumerate(CONCEPTS):
        rng = random.Random(51 + i)
        tunic, pants, helm = build(rng, voxel)
        cx = (i - 1) * 1.15
        place(tunic, Vector((cx - 0.2, 0.25, 0)))
        place(pants, Vector((cx + 0.28, -0.25, 0)), math.radians(-8))
        # The helmet sits on the ground on its rim.
        B.refresh()
        zmin = min((o.matrix_world @ Vector(c)).z for o in helm for c in o.bound_box)
        place(helm, Vector((cx - 0.25, -0.35, -zmin)), math.radians(-30))
        groups[key] = tunic + pants + helm
        lab = E.label(f"{key}  {title}", Vector((cx, -0.75, 0.002)), 0.07)
        lab.rotation_euler = (0, 0, 0)

    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.002))
    floor = bpy.context.active_object
    fm = B.MaterialBuilder("Floor")
    fm.set("Base Color", (0.012, 0.012, 0.014))
    fm.set("Roughness", 0.85)
    fm.set("Emission Color", (0, 0, 0))
    B.assign(floor, fm.mat)

    E.presentation_lights(Vector((0, 0, 0.0)), scale=0.75)
    E.camera((0.0, -2.4, 3.3), (0, -0.08, 0), lens=36)
    E.render(os.path.join(OUT, "dragon_armor_concepts.png"), 1920, 1080, samples)

    for i, (key, parts) in enumerate(groups.items()):
        cx = (i - 1) * 1.15
        cam = E.camera((cx + 0.12, -1.1, 1.5), (cx + 0.03, -0.05, 0.0), lens=52)
        E.render(os.path.join(OUT, f"dragon_armor_concept_{key}.png"), 1200, 1200, samples)
        bpy.data.objects.remove(cam)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "dragon_armor_concepts.blend"))
    print("[moder] concepts done")


if __name__ == "__main__":
    main()
