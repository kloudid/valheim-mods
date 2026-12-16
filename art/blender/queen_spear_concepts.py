"""
Three design concepts for the Queen's spoil, the Poison Fang spear.

  A  Seeker Stinger   a chitin shaft in plated segments, a leaf blade of carapace
                      with a glowing venom groove, barbs and a venom bulb at the socket
  B  Queen's Mandible a dark wood shaft banded with chitin, a long central fang
                      flanked by two hooked mandibles and a glowing gland sac
  C  Venom Glass      a twisted dark wood shaft threaded with glowing sap, and a
                      faceted fang of green venom crystal ringed by shards

Renders go to art/concepts/queen.

Run: blender -b --factory-startup --python art/blender/queen_spear_concepts.py -- [--quick]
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
import elder_mace_concepts as E  # noqa: E402  (presentation, helix)

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "art", "concepts", "queen")
QUICK = "--quick" in sys.argv

VENOM = (0.16, 0.85, 0.04)
LENGTH = 2.43         # butt at z 0, tip at z LENGTH (SpearCarapace is 2.43 m)
SOCKET = 1.98         # where the head meets the shaft
SHAFT_R = 0.016
GRIP = (0.88, 1.18)   # the leather grip wrap; queen_items.py moves it under the hand


# --------------------------------------------------------------------------- materials

def chitin_material(name, base=(0.008, 0.012, 0.03), sheen=(0.05, 0.025, 0.09)):
    m = B.MaterialBuilder(name)
    plates = m.voronoi(18.0, "DISTANCE_TO_EDGE", (-900, 0))
    edge = B.ramp(m.nt, plates.outputs["Distance"], [(0.0, (0, 0, 0)), (0.06, (1, 1, 1))], (-600, 0))
    n = m.noise(40.0, 6.0, 0.5, (-900, -300))
    body = B.ramp(m.nt, n.outputs["Fac"], [(0.35, base), (0.75, sheen)], (-600, -300))
    m.set("Base Color", B.mix_color(m.nt, edge, (0.005, 0.006, 0.01), body, (-300, -100)))
    m.set("Metallic", 0.25)
    m.set("Roughness", 0.22)
    m.set("Normal", m.bump(edge, 0.4, 0.002))
    m.set("Emission Color", (0, 0, 0))
    return m.mat


def wood_material(name):
    m = B.MaterialBuilder(name)
    n = m.noise(60.0, 10.0, 0.7)
    m.set("Base Color", B.ramp(m.nt, n.outputs["Fac"], [(0.3, (0.025, 0.02, 0.022)), (0.7, (0.075, 0.058, 0.06))], (-600, 0)))
    m.set("Roughness", 0.7)
    m.set("Normal", m.bump(n.outputs["Fac"], 0.3, 0.001))
    m.set("Emission Color", (0, 0, 0))
    return m.mat


def venom_material(name, strength=1.0):
    m = B.MaterialBuilder(name)
    m.set("Base Color", tuple(0.03 + 0.3 * c for c in VENOM))
    m.set("Roughness", 0.15)
    m.set("Emission Color", tuple(c * strength for c in VENOM))
    return m.mat


def glass_material(name):
    m = B.MaterialBuilder(name)
    n = m.noise(8.0, 3.0, 0.5)
    glow = B.ramp(m.nt, n.outputs["Fac"], [(0.3, (0.02, 0.12, 0.01)), (0.75, (0.12, 0.6, 0.03))], (-600, -300))
    m.set("Base Color", (0.04, 0.2, 0.03))
    m.set("Roughness", 0.06)
    m.set("Emission Color", glow)
    return m.mat


def wrap_material(name):
    m = B.MaterialBuilder(name)
    n = m.noise(90.0, 4.0, 0.6)
    m.set("Base Color", B.ramp(m.nt, n.outputs["Fac"], [(0.3, (0.07, 0.035, 0.08)), (0.7, (0.16, 0.08, 0.17))], (-600, 0)))
    m.set("Roughness", 0.8)
    m.set("Emission Color", (0, 0, 0))
    return m.mat


MATS = {}


def mats():
    if not MATS:
        MATS["chitin"] = chitin_material("Chitin")
        MATS["chitin_purple"] = chitin_material("ChitinPurple", base=(0.025, 0.008, 0.04), sheen=(0.1, 0.03, 0.13))
        MATS["wood"] = wood_material("MistWood")
        MATS["venom"] = venom_material("Venom")
        MATS["venom_dim"] = venom_material("VenomDim", 0.45)
        MATS["glass"] = glass_material("VenomGlass")
        MATS["wrap"] = wrap_material("Wrap")
    return MATS


# --------------------------------------------------------------------------- parts

def rotate_up(obj):
    """Turns a part modelled flat on XY (length along +Y) upright, length along +Z."""
    obj.rotation_euler = (math.pi / 2, 0, 0)
    B.set_active(obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def leaf_blade(name, mat, z0, length, width, thickness=0.006, puff=0.006, barb=0.0, voxel=0.003):
    half = [(0.0, length), (width * 0.3, length * 0.82), (width * 0.5, length * 0.42),
            (width * 0.42, length * 0.16)]
    if barb:
        half += [(width * 0.5 + barb, -0.02), (width * 0.22, length * 0.06)]
    half += [(width * 0.16, 0.0)]
    outline = B.mirror_outline_x(half)
    obj = B.pillow(name, outline, thickness, puff, puff, voxel=voxel, softness=width * 0.3)
    obj = rotate_up(obj)
    obj.location.z += z0
    B.set_active(obj)
    bpy.ops.object.transform_apply(location=True)
    B.shade_smooth(obj)
    return B.assign(obj, mat)


def shaft(mat, z0=0.0, z1=SOCKET + 0.02, r=SHAFT_R):
    return B.assign(B.tube("Shaft", [(0, 0, z0), (0, 0, z1)], r, resolution=4), mat)


def ring(name, mat, z, r, h):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=(0, 0, z), vertices=16)
    d = bpy.context.active_object
    d.name = name
    bev = d.modifiers.new("Bevel", "BEVEL")
    bev.width = h * 0.3
    bev.segments = 2
    d = B.apply_modifiers(d)
    B.shade_smooth(d)
    return B.assign(d, mat)


def bulb(name, mat, z, r, stretch=1.4):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=20, ring_count=12, location=(0, 0, z))
    b = bpy.context.active_object
    b.name = name
    b.scale = (1.0, 1.0, stretch)
    B.shade_smooth(b)
    return B.assign(b, mat)


def wrap(name, mat, z0, z1, r=SHAFT_R, turns=14):
    return B.assign(B.tube(name, E.helix(r + 0.002, z0, z1, turns, steps=400), 0.0032, resolution=2), mat)


def butt_spike(mat, length=0.07):
    return B.assign(B.tube("Butt", [(0, 0, 0.0), (0, 0, -length)], 1.0, resolution=3, taper=[SHAFT_R * 1.15, 0.001]), mat)


def crystal(name, mat, base, direction, length, r, sides=5):
    bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=r, radius2=0.0, depth=length, location=(0, 0, length / 2))
    c = bpy.context.active_object
    c.name = name
    B.set_active(c)
    bpy.ops.object.transform_apply(location=True)
    d = Vector(direction).normalized()
    c.rotation_mode = "QUATERNION"
    c.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    c.location = base
    return B.assign(c, mat)


# --------------------------------------------------------------------------- the three spears

def concept_a(rng):
    """Seeker Stinger."""
    m = mats()
    parts = [shaft(m["chitin"]), butt_spike(m["chitin"])]
    # Plated segments: collars every so often, thicker towards the head.
    for k in range(11):
        z = 0.12 + k * 0.17
        if GRIP[0] - 0.04 < z < GRIP[1] + 0.04:
            continue
        parts.append(ring(f"A_collar{k}", m["chitin_purple"], z, SHAFT_R * 1.45, 0.03))
    parts.append(wrap("A_grip", m["wrap"], GRIP[0] - 0.02, GRIP[1] + 0.02))
    # Socket, venom bulb and blade.
    parts.append(ring("A_socket", m["chitin_purple"], SOCKET - 0.03, SHAFT_R * 1.6, 0.07))
    parts.append(bulb("A_bulb", m["venom"], SOCKET + 0.035, 0.026))
    parts.append(leaf_blade("A_blade", m["chitin"], SOCKET + 0.05, 0.37, 0.085, barb=0.022))
    # Venom groove running up both faces of the blade.
    for side in (-1, 1):
        pts = [(0, side * 0.0058, SOCKET + 0.08 + t * 0.27) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        taper = [0.0045, 0.004, 0.0035, 0.0025, 0.001]
        parts.append(B.assign(B.tube(f"A_groove{side}", pts, 1.0, resolution=2, taper=taper), m["venom"]))
    # A venom drip at the tip.
    parts.append(bulb("A_drip", m["venom"], LENGTH + 0.02 - 0.06, 0.006, stretch=1.8))
    return parts


def concept_b(rng):
    """Queen's Mandible."""
    m = mats()
    parts = [shaft(m["wood"]), butt_spike(m["chitin"], 0.05)]
    for k, z in enumerate((0.05, 0.5, 0.84, 1.22, 1.55, 1.85)):
        parts.append(ring(f"B_band{k}", m["chitin"], z, SHAFT_R * 1.35, 0.045))
    parts.append(wrap("B_grip", m["wrap"], GRIP[0], GRIP[1], turns=12))
    parts.append(bulb("B_gland", m["venom_dim"], SOCKET - 0.01, 0.032, stretch=1.25))
    parts.append(ring("B_socket", m["chitin_purple"], SOCKET + 0.03, SHAFT_R * 1.9, 0.05))
    # The central fang: long and narrow.
    parts.append(leaf_blade("B_fang", m["chitin"], SOCKET + 0.05, 0.4, 0.05, thickness=0.008, puff=0.008))
    parts.append(B.assign(B.tube("B_vein", [(0, -0.0075, SOCKET + 0.08), (0, -0.0075, SOCKET + 0.38)], 1.0,
                                 resolution=2, taper=[0.004, 0.0012]), m["venom"]))
    # Two hooked mandibles curving out and back in towards the fang.
    for side in (-1, 1):
        pts = []
        for k in range(12):
            t = k / 11
            x = side * (0.02 + 0.075 * math.sin(t * math.pi * 0.85))
            z = SOCKET + 0.04 + 0.24 * t
            pts.append((x, 0, z))
        taper = [0.014 * (1 - 0.88 * k / 11) for k in range(12)]
        parts.append(B.assign(B.tube(f"B_mandible{side}", pts, 1.0, resolution=3, taper=taper), m["chitin_purple"]))
        # Little teeth along the inner edge.
        for j in range(3):
            t = 0.35 + 0.18 * j
            x = side * (0.02 + 0.075 * math.sin(t * math.pi * 0.85))
            z = SOCKET + 0.04 + 0.24 * t
            parts.append(crystal(f"B_tooth{side}{j}", m["chitin"], Vector((x, 0, z)), (-side, 0, 0.6), 0.025, 0.005, sides=4))
    return parts


def concept_c(rng):
    """Venom Glass."""
    m = mats()
    parts = [shaft(m["wood"], r=SHAFT_R * 0.8), butt_spike(m["glass"], 0.06)]
    # Two strands twisted around the core, with glowing sap in the grooves.
    for s, phase in enumerate((0.0, math.pi)):
        pts = []
        for k in range(160):
            t = k / 159
            z = 0.02 + t * (SOCKET - 0.02)
            a = phase + t * 2 * math.pi * 9
            pts.append((math.cos(a) * SHAFT_R * 0.7, math.sin(a) * SHAFT_R * 0.7, z))
        parts.append(B.assign(B.tube(f"C_strand{s}", pts, SHAFT_R * 0.55, resolution=3), m["wood"]))
        sap = []
        for k in range(160):
            t = k / 159
            z = 0.02 + t * (SOCKET - 0.02)
            a = phase + math.pi / 2 + t * 2 * math.pi * 9
            sap.append((math.cos(a) * SHAFT_R * 0.95, math.sin(a) * SHAFT_R * 0.95, z))
        parts.append(B.assign(B.tube(f"C_sap{s}", sap, 0.0025, resolution=2), m["venom_dim"]))
    parts.append(wrap("C_grip", m["wrap"], GRIP[0], GRIP[1], r=SHAFT_R * 1.05, turns=12))
    # A claw of dark wood cupping the crystal.
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        pts = [(math.cos(a) * 0.014, math.sin(a) * 0.014, SOCKET - 0.03),
               (math.cos(a) * 0.032, math.sin(a) * 0.032, SOCKET + 0.03),
               (math.cos(a) * 0.022, math.sin(a) * 0.022, SOCKET + 0.09)]
        parts.append(B.assign(B.tube(f"C_claw{k}", pts, 1.0, resolution=3, taper=[0.008, 0.007, 0.002]), m["wood"]))
    # The fang: a long faceted crystal, with shards around its base.
    parts.append(crystal("C_fang", m["glass"], Vector((0, 0, SOCKET - 0.01)), (0, 0, 1), LENGTH - SOCKET + 0.01, 0.034, sides=6))
    parts[-1].scale = (1.0, 0.55, 1.0)
    for k in range(7):
        a = k * 2 * math.pi / 7 + rng.uniform(-0.2, 0.2)
        d = (math.cos(a) * 0.6, math.sin(a) * 0.6, 1.0)
        parts.append(crystal(f"C_shard{k}", m["glass"], Vector((math.cos(a) * 0.018, math.sin(a) * 0.018, SOCKET + 0.02)),
                             d, rng.uniform(0.05, 0.09), rng.uniform(0.008, 0.012)))
    return parts


CONCEPTS = [
    ("A", "Seeker Stinger", concept_a),
    ("B", "Queen's Mandible", concept_b),
    ("C", "Venom Glass", concept_c),
]


# --------------------------------------------------------------------------- presentation

def main():
    os.makedirs(OUT, exist_ok=True)
    B.reset_scene()
    MATS.clear()
    samples = 24 if QUICK else 128
    spacing = 0.5
    groups = {}
    for i, (key, title, build) in enumerate(CONCEPTS):
        parts = build(random.Random(31 + i))
        offset = Vector(((i - 1) * spacing, 0, 0.1))
        for p in parts:
            p.location += offset
        groups[key] = (parts, offset)
        E.label(f"{key}  {title}", offset + Vector((0, -0.25, -0.08)), 0.055)

    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0.0))
    floor = bpy.context.active_object
    fm = B.MaterialBuilder("Floor")
    fm.set("Base Color", (0.008, 0.009, 0.01))
    fm.set("Roughness", 0.9)
    fm.set("Emission Color", (0, 0, 0))
    B.assign(floor, fm.mat)

    E.presentation_lights(Vector((0, 0, 1.3)), scale=1.0)
    bpy.context.scene.view_settings.exposure = -0.4
    E.camera((0.2, -3.9, 1.45), (0, 0, 1.3), lens=35)
    E.render(os.path.join(OUT, "poison_fang_concepts.png"), 1500, 1500, samples)

    for key, (parts, offset) in groups.items():
        head = offset + Vector((0, 0, SOCKET + 0.2))
        cam = E.camera(head + Vector((0.42, -0.78, 0.12)), head, lens=50)
        E.render(os.path.join(OUT, f"poison_fang_concept_{key}.png"), 1100, 1100, samples)
        bpy.data.objects.remove(cam)
    print("[queen] concepts done")


if __name__ == "__main__":
    main()
