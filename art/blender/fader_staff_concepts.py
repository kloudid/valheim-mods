"""
Three design concepts for Fader's spoil, the Emerald Flame Staff.

  A  Emerald Pyre    a charred Ashlands wood shaft cracked with green embers, an iron
                     brazier cage at the top holding a great emerald wreathed in flame
  B  Dragon's Talon  a dark flametal shaft with ringed collars, ending in three
                     dragon talons that clutch an emerald orb, green fire licking up
  C  Crystal Spire   black metal strands twisting up the shaft and opening into a
                     crown that cradles a cluster of emerald crystals, flame above

Renders go to art/concepts/fader.

Run: blender -b --factory-startup --python art/blender/fader_staff_concepts.py -- [--quick]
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
import queen_spear_concepts as Q  # noqa: E402  (ring, bulb, crystal, wrap parts)
import yagluth_crown_concepts as Y  # noqa: E402  (flame part)

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "art", "concepts", "fader")
QUICK = "--quick" in sys.argv

EMERALD = (0.008, 0.42, 0.09)
LENGTH = 1.75          # butt at z 0
HEAD = 1.45            # where the shaft meets the head
SHAFT_R = 0.019
GRIP = (0.75, 1.05)


# --------------------------------------------------------------------------- materials

def char_material(name, metal=False):
    """Charred wood or dark flametal, with green embers glowing through cracks."""
    m = B.MaterialBuilder(name)
    n = m.noise(40.0, 8.0, 0.6, (-900, 0))
    dark = (0.012, 0.01, 0.01) if not metal else (0.03, 0.028, 0.026)
    light = (0.05, 0.04, 0.035) if not metal else (0.1, 0.085, 0.07)
    m.set("Base Color", B.ramp(m.nt, n.outputs["Fac"], [(0.3, dark), (0.7, light)], (-600, 0)))
    m.set("Metallic", 0.85 if metal else 0.0)
    m.set("Roughness", 0.4 if metal else 0.8)
    cracks = m.voronoi(26.0 if not metal else 14.0, "DISTANCE_TO_EDGE", (-900, -300))
    crack = B.ramp(m.nt, cracks.outputs["Distance"], [(0.0, (1, 1, 1)), (0.04, (0, 0, 0))], (-600, -300))
    gate = B.ramp(m.nt, m.noise(4.0, 2.0, 0.5, (-900, -600)).outputs["Fac"], [(0.5, (0, 0, 0)), (0.62, (1, 1, 1))], (-600, -600))
    mask = B.mix_color(m.nt, 1.0, crack, gate, (-400, -400), blend="MULTIPLY")
    m.set("Emission Color", B.mix_color(m.nt, mask, (0, 0, 0), tuple(c * 0.8 for c in EMERALD), (-150, -400)))
    m.set("Normal", m.bump(n.outputs["Fac"], 0.3, 0.001))
    return m.mat


def iron_material(name):
    m = B.MaterialBuilder(name)
    n = m.noise(30.0, 6.0, 0.6)
    m.set("Base Color", B.ramp(m.nt, n.outputs["Fac"], [(0.3, (0.03, 0.03, 0.032)), (0.7, (0.1, 0.1, 0.105))], (-600, 0)))
    m.set("Metallic", 1.0)
    m.set("Roughness", 0.45)
    m.set("Normal", m.bump(n.outputs["Fac"], 0.2, 0.001))
    m.set("Emission Color", (0, 0, 0))
    return m.mat


def emerald_material(name):
    m = B.MaterialBuilder(name)
    n = m.noise(10.0, 3.0, 0.5)
    m.set("Base Color", (0.005, 0.12, 0.035))
    m.set("Roughness", 0.05)
    m.set("Emission Color", B.ramp(m.nt, n.outputs["Fac"], [(0.3, (0.002, 0.06, 0.015)), (0.75, (0.012, 0.3, 0.06))], (-600, -300)))
    return m.mat


def bone_material(name):
    m = B.MaterialBuilder(name)
    n = m.noise(25.0, 6.0, 0.6)
    m.set("Base Color", B.ramp(m.nt, n.outputs["Fac"], [(0.3, (0.05, 0.04, 0.035)), (0.7, (0.16, 0.13, 0.1))], (-600, 0)))
    m.set("Roughness", 0.55)
    m.set("Normal", m.bump(n.outputs["Fac"], 0.2, 0.001))
    m.set("Emission Color", (0, 0, 0))
    return m.mat


MATS = {}


def mats():
    if not MATS:
        MATS["char"] = char_material("CharredWood")
        MATS["flametal"] = char_material("DarkFlametal", metal=True)
        MATS["iron"] = iron_material("BlackIron")
        MATS["emerald"] = emerald_material("Emerald")
        flame = B.MaterialBuilder("EmeraldFlame")
        flame.set("Base Color", (0.01, 0.2, 0.05))
        flame.set("Roughness", 0.5)
        flame.set("Emission Color", EMERALD)
        MATS["flame"] = flame.mat
        MATS["talon"] = bone_material("Talon")
        wrap = B.MaterialBuilder("StaffWrap")
        n = wrap.noise(90.0, 4.0, 0.6)
        wrap.set("Base Color", B.ramp(wrap.nt, n.outputs["Fac"], [(0.3, (0.05, 0.02, 0.012)), (0.7, (0.12, 0.05, 0.03))], (-600, 0)))
        wrap.set("Roughness", 0.8)
        wrap.set("Emission Color", (0, 0, 0))
        MATS["wrap"] = wrap.mat
    return MATS


# --------------------------------------------------------------------------- parts

def gem(name, mat, center, r, stretch=1.35, facets=8):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=facets, ring_count=max(4, facets // 2), location=center)
    g = bpy.context.active_object
    g.name = name
    g.scale = (1.0, 1.0, stretch)
    return B.assign(g, mat)


def flames(prefix, mat, base, rng, count=3, height=0.14, r=0.03):
    parts = [Y.flame(f"{prefix}0", base, height, r, mat, rng)]
    for k in range(1, count):
        a = k * 2 * math.pi / (count - 1) + rng.uniform(-0.3, 0.3)
        off = Vector((math.cos(a), math.sin(a), 0)) * r * 0.8
        parts.append(Y.flame(f"{prefix}{k}", base + off + Vector((0, 0, -0.01)), height * rng.uniform(0.55, 0.75), r * 0.6, mat, rng))
    return parts


def curved(name, mat, pts, r0, r1, res=3):
    n = len(pts)
    taper = [r0 + (r1 - r0) * k / (n - 1) for k in range(n)]
    return B.assign(B.tube(name, pts, 1.0, resolution=res, taper=taper), mat)


def knobbly_shaft(name, mat, z0, z1, r, rng, wobble=0.006):
    pts = []
    steps = 24
    for k in range(steps + 1):
        t = k / steps
        pts.append((rng.uniform(-1, 1) * wobble * math.sin(t * math.pi), rng.uniform(-1, 1) * wobble * math.sin(t * math.pi), z0 + (z1 - z0) * t))
    taper = [r * (1.1 - 0.2 * k / steps) for k in range(steps + 1)]
    return B.assign(B.tube(name, pts, 1.0, resolution=4, taper=taper), mat)


# --------------------------------------------------------------------------- the three staffs

def concept_a(rng):
    """Emerald Pyre."""
    m = mats()
    parts = [knobbly_shaft("A_shaft", m["char"], 0.0, HEAD + 0.02, SHAFT_R, rng)]
    parts.append(Q.wrap("A_grip", m["wrap"], GRIP[0], GRIP[1], r=SHAFT_R * 1.05, turns=12))
    parts.append(Q.ring("A_foot", m["iron"], 0.03, SHAFT_R * 1.3, 0.05))
    parts.append(Q.ring("A_collar", m["iron"], HEAD - 0.02, SHAFT_R * 1.6, 0.05))
    # The brazier cage: six iron bars bowing out and closing at the top, two hoops.
    center = Vector((0, 0, HEAD + 0.12))
    for k in range(6):
        a = k * math.pi / 3
        pts = []
        for j in range(9):
            t = j / 8
            rad = 0.018 + 0.05 * math.sin(t * math.pi) ** 0.8
            pts.append((math.cos(a) * rad, math.sin(a) * rad, HEAD + 0.01 + 0.24 * t))
        parts.append(curved(f"A_bar{k}", m["iron"], pts, 0.006, 0.0035))
        # A small spike flaring outward at the top of each bar.
        parts.append(Q.crystal(f"A_spike{k}", m["iron"], Vector((math.cos(a) * 0.03, math.sin(a) * 0.03, HEAD + 0.22)),
                               (math.cos(a) * 0.5, math.sin(a) * 0.5, 1.0), 0.05, 0.005, sides=4))
    for z, r in ((HEAD + 0.06, 0.05), (HEAD + 0.18, 0.05)):
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.004, location=(0, 0, z))
        parts.append(B.assign(bpy.context.active_object, m["iron"]))
    parts.append(gem("A_emerald", m["emerald"], center, 0.04))
    parts += flames("A_flame", m["flame"], center + Vector((0, 0, 0.04)), rng, count=4, height=0.17, r=0.034)
    return parts


def concept_b(rng):
    """Dragon's Talon."""
    m = mats()
    parts = [B.assign(B.tube("B_shaft", [(0, 0, -0.04), (0, 0, HEAD + 0.03)], 1.0, resolution=4,
                             taper=[SHAFT_R * 0.6, SHAFT_R * 1.0]), m["flametal"])]
    parts.append(Q.wrap("B_grip", m["wrap"], GRIP[0], GRIP[1], r=SHAFT_R * 1.0, turns=12))
    for k, z in enumerate((0.1, 0.45, GRIP[0] - 0.03, GRIP[1] + 0.03, 1.25, HEAD - 0.01)):
        parts.append(Q.ring(f"B_ring{k}", m["iron"], z, SHAFT_R * (1.35 if k < 5 else 1.8), 0.035 if k < 5 else 0.06))
    center = Vector((0, 0, HEAD + 0.13))
    orb = gem("B_orb", m["emerald"], center, 0.052, stretch=1.0, facets=24)
    B.shade_smooth(orb)
    parts.append(orb)
    # Three talons rising from the collar, curling around the orb.
    for k in range(3):
        a = k * 2 * math.pi / 3
        out = Vector((math.cos(a), math.sin(a), 0))
        pts = []
        for j in range(12):
            t = j / 11
            ang = -0.7 + t * 2.75         # sweeps from below the orb around its side to hook over the top
            rad = 0.064 + 0.008 * math.sin(t * math.pi)
            p = center + out * (math.cos(ang) * rad) + Vector((0, 0, math.sin(ang) * rad))
            pts.append(tuple(p))
        pts.insert(0, (out.x * 0.02, out.y * 0.02, HEAD + 0.01))
        parts.append(curved(f"B_talon{k}", m["talon"], pts, 0.014, 0.002))
        # Scales on the knuckle.
        knuckle = center + out * 0.068 + Vector((0, 0, -0.035))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.014, segments=12, ring_count=8, location=knuckle)
        kb = bpy.context.active_object
        B.shade_smooth(kb)
        parts.append(B.assign(kb, m["flametal"]))
    parts += flames("B_flame", m["flame"], center + Vector((0, 0, 0.035)), rng, count=4, height=0.18, r=0.036)
    return parts


def concept_c(rng):
    """Crystal Spire."""
    m = mats()
    parts = [B.assign(B.tube("C_core", [(0, 0, 0.0), (0, 0, HEAD)], SHAFT_R * 0.6, resolution=3), m["flametal"])]
    strands = 3
    for s in range(strands):
        phase = s * 2 * math.pi / strands
        pts = []
        for k in range(121):
            t = k / 120
            z = 0.02 + t * (HEAD + 0.08)
            flare = 0.0 if z < HEAD - 0.06 else (z - (HEAD - 0.06)) / 0.14
            rad = SHAFT_R * 0.75 + 0.05 * flare ** 1.5
            a = phase + t * 2 * math.pi * 5
            pts.append((math.cos(a) * rad, math.sin(a) * rad, z))
        taper = [SHAFT_R * 0.5 * (1 - 0.55 * max(0, (k - 100) / 20)) for k in range(121)]
        parts.append(B.assign(B.tube(f"C_strand{s}", pts, 1.0, resolution=3, taper=taper), m["iron"]))
    parts.append(Q.wrap("C_grip", m["wrap"], GRIP[0], GRIP[1], r=SHAFT_R * 1.15, turns=12))
    parts.append(Q.ring("C_foot", m["flametal"], 0.02, SHAFT_R * 1.2, 0.04))
    # The crystal cluster in the crown.
    base = Vector((0, 0, HEAD + 0.02))
    parts.append(Q.crystal("C_main", m["emerald"], base, (0, 0, 1), 0.26, 0.032, sides=6))
    for k in range(7):
        a = k * 2 * math.pi / 7 + rng.uniform(-0.2, 0.2)
        d = (math.cos(a) * 0.45, math.sin(a) * 0.45, 1.0)
        parts.append(Q.crystal(f"C_shard{k}", m["emerald"], base + Vector((math.cos(a) * 0.02, math.sin(a) * 0.02, 0.0)),
                               d, rng.uniform(0.09, 0.15), rng.uniform(0.012, 0.018), sides=5))
    parts += flames("C_flame", m["flame"], Vector((0, 0, HEAD + 0.17)), rng, count=4, height=0.2, r=0.036)
    return parts


CONCEPTS = [
    ("A", "Emerald Pyre", concept_a),
    ("B", "Dragon's Talon", concept_b),
    ("C", "Crystal Spire", concept_c),
]


# --------------------------------------------------------------------------- presentation

def main():
    os.makedirs(OUT, exist_ok=True)
    B.reset_scene()
    MATS.clear()
    Q.MATS.clear()
    Y.MATS.clear()
    samples = 24 if QUICK else 128
    spacing = 0.5
    groups = {}
    for i, (key, title, build) in enumerate(CONCEPTS):
        parts = build(random.Random(51 + i))
        offset = Vector(((i - 1) * spacing, 0, 0.06))
        for p in parts:
            p.location += offset
        groups[key] = (parts, offset)
        E.label(f"{key}  {title}", offset + Vector((0, -0.25, -0.05)), 0.05)

    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0.0))
    floor = bpy.context.active_object
    fm = B.MaterialBuilder("Floor")
    fm.set("Base Color", (0.008, 0.008, 0.008))
    fm.set("Roughness", 0.9)
    fm.set("Emission Color", (0, 0, 0))
    B.assign(floor, fm.mat)

    E.presentation_lights(Vector((0, 0, 1.0)), scale=0.9)
    bpy.data.objects["Rim"].data.color = (1.0, 0.6, 0.35)
    bpy.context.scene.view_settings.exposure = -0.4
    E.camera((0.2, -3.0, 1.1), (0, 0, 0.98), lens=35)
    E.render(os.path.join(OUT, "emerald_flame_staff_concepts.png"), 1500, 1500, samples)

    for key, (parts, offset) in groups.items():
        head = offset + Vector((0, 0, HEAD + 0.12))
        cam = E.camera(head + Vector((0.3, -0.62, 0.1)), head, lens=50)
        E.render(os.path.join(OUT, f"emerald_flame_staff_concept_{key}.png"), 1100, 1100, samples)
        bpy.data.objects.remove(cam)
    print("[fader] concepts done")


if __name__ == "__main__":
    main()
