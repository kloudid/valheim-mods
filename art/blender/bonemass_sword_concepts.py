"""
Three design concepts for Bonemass's spoil, a sword made with Legendary Bone
Fragments.

  A  Ossuary Blade   one long ancient bone ground down into a blade, a ridge of bone
                     along its spine, horn guard, sinew grip and a knucklebone pommel
  B  Ribcleaver      a broad iron blade set with bone teeth along both edges and a
                     spine of little vertebrae
  C  Marrowfang      a blade of fused bone plates with Bonemass's green ooze glowing
                     between them, ribs curling up from the guard

Renders a line-up and a close-up of each to art/concepts/bonemass (presentation
only, the game model is built by bonemass_items.py from the chosen concept).

Run: blender -b --factory-startup --python art/blender/bonemass_sword_concepts.py -- [--quick]
"""

import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bslib as B  # noqa: E402
import elder_mace_concepts as E  # noqa: E402  (shared presentation rig and iron/leather materials)

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "art", "concepts", "bonemass")
QUICK = "--quick" in sys.argv

BONE_LIGHT = (0.5, 0.44, 0.32)
BONE_MID = (0.28, 0.23, 0.15)
BONE_DARK = (0.06, 0.05, 0.035)
OOZE = (0.45, 1.0, 0.2)
SINEW = (0.32, 0.22, 0.16)

# Authored layout (metres, handle along +Z, pommel at the bottom).
GRIP_BOTTOM = 0.04
GRIP_TOP = 0.2
GUARD_Z = 0.215
BLADE_BASE = 0.225
BLADE_LENGTH = 0.76


# --------------------------------------------------------------------------- materials

def old_bone_material(name, grime=0.5, glow=0.0, glow_scale=8.0):
    """Ancient bone: pale with yellowed patches, fine cracks and dark grime in the pits."""
    m = B.MaterialBuilder(name)
    big = m.noise(5.0, 8.0, 0.6, (-900, 300))
    col = B.ramp(m.nt, big.outputs["Fac"], [(0.25, BONE_MID), (0.7, BONE_LIGHT)], (-600, 300))
    pits = m.noise(40.0, 6.0, 0.7, (-900, 0))
    pit_mask = B.ramp(m.nt, pits.outputs["Fac"], [(0.58 - grime * 0.12, (0, 0, 0)), (0.7, (1, 1, 1))], (-600, 0))
    col = B.mix_color(m.nt, pit_mask, col, BONE_DARK, (-300, 200))
    cracks = m.voronoi(14.0, "DISTANCE_TO_EDGE", (-900, -300))
    crack = m.math("LESS_THAN", cracks.outputs["Distance"], 0.02, (-600, -300))
    col = B.mix_color(m.nt, m.math("MULTIPLY", crack, 0.7, (-450, -300)), col, BONE_DARK, (-150, 100))
    m.set("Base Color", col)
    m.set("Roughness", 0.55)
    height = m.math("SUBTRACT", big.outputs["Fac"], m.math("MULTIPLY", crack, 0.6, (-450, -500)), (-300, -500))
    m.set("Normal", m.bump(height, 0.4, 0.002))
    if glow > 0:
        m.set("Emission Color", B.mix_color(m.nt, m.math("MULTIPLY", crack, glow, (-450, -700)), (0, 0, 0), OOZE, (-150, -700)))
    else:
        m.set("Emission Color", (0, 0, 0))
    return m.mat


def ooze_material(name):
    m = B.MaterialBuilder(name)
    n = m.noise(12.0, 4.0, 0.6)
    col = B.ramp(m.nt, n.outputs["Fac"], [(0.3, (0.08, 0.22, 0.03)), (0.7, (0.3, 0.6, 0.12))], (-600, 0))
    m.set("Base Color", col)
    m.set("Roughness", 0.2)
    m.set("Emission Color", B.ramp(m.nt, n.outputs["Fac"], [(0.35, (0.05, 0.2, 0.02)), (0.75, OOZE)], (-600, -300)))
    return m.mat


def sinew_material(name):
    m = B.MaterialBuilder(name)
    w = m.wave(140.0, 3.0, direction="Z")
    col = B.ramp(m.nt, w.outputs["Fac"], [(0.2, tuple(c * 0.5 for c in SINEW)), (0.8, SINEW)], (-600, 0))
    m.set("Base Color", col)
    m.set("Roughness", 0.6)
    m.set("Normal", m.bump(w.outputs["Fac"], 0.5, 0.001))
    m.set("Emission Color", (0, 0, 0))
    return m.mat


MATS = {}


def mats():
    if not MATS:
        e = E.mats()
        MATS["bone"] = old_bone_material("OldBone")
        MATS["bone_clean"] = old_bone_material("OldBoneClean", grime=0.1)
        MATS["bone_glow"] = old_bone_material("OldBoneGlow", glow=1.0)
        MATS["ooze"] = ooze_material("Ooze")
        MATS["sinew"] = sinew_material("Sinew")
        MATS["iron"] = e["iron"]
        MATS["leather"] = e["leather"]
    return MATS


# --------------------------------------------------------------------------- parts

def stand_up(obj, z):
    """Turns a part modelled flat on XY (length along +Y) upright, length along +Z, width along X."""
    obj.rotation_euler = (math.pi / 2, 0, 0)
    obj.location = (obj.location.x, obj.location.y, z)
    B.refresh()
    return B.apply_modifiers(apply_transform(obj))


def apply_transform(obj):
    B.set_active(obj)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return obj


def blade(name, mat, length, width, tip, thickness=0.004, puff=0.005, chopper=0.0, voxel=0.0035):
    """A lens-section blade, base at y = 0, tip at y = length."""
    half = [
        (0.0, length),
        (width * (0.42 + chopper * 0.3), length - tip),
        (width * (0.5 + chopper * 0.25), length * 0.55),
        (width * 0.5, length * 0.12),
        (width * 0.47, 0.0),
    ]
    outline = B.mirror_outline_x(half)
    obj = B.pillow(name, outline, thickness, puff, puff, voxel=voxel, softness=width * 0.32)
    obj = stand_up(obj, BLADE_BASE)
    return B.assign(obj, mat)


def grip(mat_core, mat_wrap, radius=0.016, turns=22):
    parts = [B.assign(B.tube("GripCore", [(0, 0, GRIP_BOTTOM - 0.01), (0, 0, GRIP_TOP + 0.01)], radius, resolution=4), mat_core)]
    parts.append(B.assign(B.tube("GripWrap", E.helix(radius + 0.0015, GRIP_BOTTOM, GRIP_TOP, turns, steps=520), 0.0035, resolution=2), mat_wrap))
    return parts


def knucklebone(name, mat, z, r=0.028, rng=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(0, 0, z), segments=24, ring_count=12)
    k = bpy.context.active_object
    k.scale = (1.15, 0.85, 0.9)
    k = B.displace_noise(k, r * 0.25, r * 0.6, seed_offset=(rng.random() if rng else 0.1, 0.2, 0.3), direction="NORMAL")
    B.shade_smooth(k)
    return B.assign(k, mat)


def disc(name, mat, z, r, h, scale_x=1.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=(0, 0, z), vertices=20)
    d = bpy.context.active_object
    d.scale = (scale_x, 1.0, 1.0)
    bev = d.modifiers.new("Bevel", "BEVEL")
    bev.width = h * 0.35
    bev.segments = 2
    d = B.apply_modifiers(d)
    B.shade_smooth(d)
    return B.assign(d, mat)


def horn(name, mat, side, z, length=0.11, lift=0.05, r0=0.014, rng=None):
    pts = [(side * 0.01, 0, z)]
    for k in range(1, 6):
        t = k / 5
        pts.append((side * (0.01 + length * t), 0, z + lift * t * t))
    return E.root(name, pts, r0, r0 * 0.25, mat, rng or random.Random(1), jitter=0.0, knots=False)


# --------------------------------------------------------------------------- concepts

def concept_a(rng):
    """Ossuary Blade: one long bone ground into a blade."""
    m = mats()
    parts = []
    b = blade("BladeA", m["bone"], BLADE_LENGTH, 0.072, 0.09, thickness=0.006, puff=0.007, voxel=0.0028)
    b = B.displace_noise(b, 0.003, 0.05, seed_offset=(0.4, 0.1, 0.7), direction="NORMAL")
    B.shade_smooth(b)
    parts.append(b)
    # A raised ridge of bone along the spine on both faces.
    for side in (-1, 1):
        pts = [(0, side * 0.008, BLADE_BASE + 0.02 + t * (BLADE_LENGTH - 0.2)) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        parts.append(E.root(f"RidgeA{side}", pts, 0.0065, 0.002, m["bone_clean"], rng, jitter=0.0, knots=True))
    # Horn guard, a vertebra collar, sinew grip and a knucklebone pommel.
    for side in (-1, 1):
        parts.append(horn(f"HornA{side}", m["bone_clean"], side, GUARD_Z, rng=rng))
    parts.append(disc("CollarA", m["bone"], GUARD_Z, 0.03, 0.022, 1.4))
    parts += grip(m["bone"], m["sinew"])
    parts.append(knucklebone("PommelA", m["bone"], GRIP_BOTTOM - 0.02, rng=rng))
    return parts


def concept_b(rng):
    """Ribcleaver: iron blade set with bone teeth, vertebrae down the spine."""
    m = mats()
    parts = []
    width = 0.095
    parts.append(blade("BladeB", m["iron"], BLADE_LENGTH * 0.95, width, 0.11, thickness=0.005, puff=0.004, chopper=0.25))
    # Bone teeth along both edges, angled towards the tip.
    count = 9
    for side in (-1, 1):
        for i in range(count):
            t = (i + 0.5) / count
            z = BLADE_BASE + 0.05 + t * (BLADE_LENGTH * 0.95 - 0.2)
            w = width * (0.5 + 0.25 * 0.25 * min(1.0, t * 1.6)) - 0.004
            size = 0.024 - 0.008 * t
            bpy.ops.mesh.primitive_cone_add(radius1=size * 0.45, radius2=0.0, depth=size * 1.6, vertices=10,
                                            location=(side * (w + size * 0.45), 0, z))
            tooth = bpy.context.active_object
            tooth.rotation_euler = (0, side * math.radians(62), 0)
            B.shade_smooth(tooth)
            parts.append(B.assign(tooth, m["bone_clean"]))
    # Vertebrae down the middle of both faces.
    count = int((BLADE_LENGTH * 0.95 - 0.2) / 0.036)
    for i in range(count):
        z = BLADE_BASE + 0.035 + i * 0.036
        r = 0.014 - 0.005 * i / max(count - 1, 1)
        for side in (-1, 1):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(0, side * 0.007, z), segments=14, ring_count=8)
            v = bpy.context.active_object
            v.scale = (1.6, 0.55, 1.1)
            B.shade_smooth(v)
            parts.append(B.assign(v, m["bone"]))
    # Jawbone guard: a curved bar of bone with two fangs.
    guard_pts = [(x, 0, GUARD_Z + 0.02 * (x / 0.08) ** 2) for x in (-0.08, -0.04, 0.0, 0.04, 0.08)]
    parts.append(E.root("GuardB", guard_pts, 0.014, 0.012, m["bone"], rng, jitter=0.0, knots=False))
    for side in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(radius1=0.008, radius2=0.0, depth=0.03, vertices=10,
                                        location=(side * 0.075, 0, GUARD_Z - 0.0))
        fang = bpy.context.active_object
        fang.rotation_euler = (0, math.pi, 0)
        parts.append(B.assign(fang, m["bone_clean"]))
    parts += grip(m["iron"], m["leather"])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.024, location=(0, 0, GRIP_BOTTOM - 0.016), segments=20, ring_count=10)
    pom = bpy.context.active_object
    pom.scale = (1, 1, 0.8)
    B.shade_smooth(pom)
    parts.append(B.assign(pom, m["iron"]))
    return parts


def concept_c(rng):
    """Marrowfang: fused bone plates over a core of glowing ooze."""
    m = mats()
    parts = []
    # The ooze core, slightly narrower than the plates so it shows in the seams.
    parts.append(blade("CoreC", m["ooze"], BLADE_LENGTH * 0.96, 0.062, 0.09, thickness=0.004, puff=0.004, voxel=0.0028))
    # Overlapping bone plates.
    plates = 7
    for i in range(plates):
        t0 = i / plates
        z0 = BLADE_BASE + t0 * (BLADE_LENGTH - 0.12)
        seg = (BLADE_LENGTH - 0.12) / plates * 1.25
        w = 0.074 * (1.0 - 0.35 * t0)
        half = [(0.0, seg), (w * 0.5, seg * 0.75), (w * 0.5, seg * 0.15), (w * 0.35, 0.0)]
        outline = B.mirror_outline_x(half)
        p = B.pillow(f"PlateC{i}", outline, 0.004, 0.006, 0.006, voxel=0.003, softness=w * 0.3)
        p.rotation_euler = (math.pi / 2, 0, rng.uniform(-0.06, 0.06))
        p.location = (rng.uniform(-0.002, 0.002), 0, z0)
        B.refresh()
        p = apply_transform(p)
        parts.append(B.assign(p, m["bone_glow"]))
    # Tip: a fang of clean bone.
    tip = blade("TipC", m["bone_clean"], 0.16, 0.052, 0.08, thickness=0.004, puff=0.006, voxel=0.0028)
    tip.location.z += BLADE_LENGTH - 0.17
    B.refresh()
    parts.append(tip)
    # Ribs curling up from the guard around the blade base.
    for side in (-1, 1):
        for k, (reach, lift) in enumerate(((0.07, 0.07), (0.055, 0.12))):
            pts = [(side * 0.012, 0, GUARD_Z - 0.005)]
            for j in range(1, 7):
                t = j / 6
                pts.append((side * (0.012 + reach * math.sin(t * math.pi * 0.75)), 0.004 * k, GUARD_Z + lift * t))
            parts.append(E.root(f"RibC{side}{k}", pts, 0.008, 0.003, m["bone_clean"], rng, jitter=0.0, knots=True))
    parts.append(disc("CollarC", m["bone"], GUARD_Z, 0.026, 0.02, 1.3))
    parts += grip(m["bone"], m["sinew"], turns=11)
    # Pommel: a glowing ooze orb held by three little bone claws.
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.02, location=(0, 0, GRIP_BOTTOM - 0.02), segments=20, ring_count=10)
    orb = bpy.context.active_object
    B.shade_smooth(orb)
    parts.append(B.assign(orb, m["ooze"]))
    for i in range(3):
        a = i * 2 * math.pi / 3
        pts = [(0.014 * math.cos(a), 0.014 * math.sin(a), GRIP_BOTTOM), (0.024 * math.cos(a), 0.024 * math.sin(a), GRIP_BOTTOM - 0.02),
               (0.012 * math.cos(a), 0.012 * math.sin(a), GRIP_BOTTOM - 0.042)]
        parts.append(E.root(f"ClawC{i}", pts, 0.005, 0.002, m["bone_clean"], rng, jitter=0.0, knots=False))
    return parts


CONCEPTS = [
    ("A", "Ossuary Blade", concept_a),
    ("B", "Ribcleaver", concept_b),
    ("C", "Marrowfang", concept_c),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    B.reset_scene()
    E.MATS.clear()
    MATS.clear()
    samples = 24 if QUICK else 96
    groups = {}
    for i, (key, title, build) in enumerate(CONCEPTS):
        rng = random.Random(21 + i)
        parts = build(rng)
        offset = Vector(((i - 1) * 0.36, 0, 0))
        for p in parts:
            p.location += offset
        groups[key] = parts
        E.label(f"{key}  {title}", offset + Vector((0, -0.12, -0.035)), 0.032)

    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, -0.04))
    floor = bpy.context.active_object
    fm = B.MaterialBuilder("Floor")
    fm.set("Base Color", (0.02, 0.022, 0.02))
    fm.set("Roughness", 0.9)
    fm.set("Emission Color", (0, 0, 0))
    B.assign(floor, fm.mat)

    E.presentation_lights(Vector((0, 0, 0.5)))
    E.camera((0.0, -2.35, 0.7), (0, 0, 0.46), lens=42)
    E.render(os.path.join(OUT, "bone_sword_concepts.png"), 1800, 1200, samples)

    for key, parts in groups.items():
        B.hide_all_but(parts + [floor])
        for o in bpy.context.scene.objects:
            if o.type == "FONT":
                o.hide_render = True
        x = parts[0].matrix_world.translation.x if parts[0].matrix_world.translation.x else 0.0
        center = Vector((sum(p.matrix_world.translation.x for p in parts) / len(parts), 0, 0.33))
        cam = E.camera(center + Vector((0.32, -0.62, 0.22)), center + Vector((0, 0, -0.02)), lens=50)
        E.render(os.path.join(OUT, f"bone_sword_concept_{key}.png"), 1000, 1000, samples)
        bpy.data.objects.remove(cam)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "bone_sword_concepts.blend"))
    print("[bonemass] concepts done")


if __name__ == "__main__":
    main()
