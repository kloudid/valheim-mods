"""
Three design concepts for Yagluth's spoil, a crown worn as a helmet.

  A  Ember Crown        a band of blackened iron with jagged spikes, ember cracks
                        glowing through it and an amber fire gem at the front
  B  Fuling King        a gold circlet with bone teeth along its rim, red gems, a
                        tall front prong and two great curved horns like Yagluth's
  C  Torn Spirit        charred knucklebones fused into a ring, with antler tines
                        rising from it and ghostly blue-violet flames above them

Each crown is fitted around the player head from the mod's head dump
(player_head_in_helmet_space*.obj, see moder_items.py) and shown worn on that head.
Renders go to art/concepts/yagluth.

Run: blender -b --factory-startup --python art/blender/yagluth_crown_concepts.py -- [--quick]
"""

import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bslib as B  # noqa: E402
import elder_mace_concepts as E  # noqa: E402  (presentation, iron)
import bonemass_sword_concepts as S  # noqa: E402  (old bone material)
import moder_items as M  # noqa: E402  (head dump loading)

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "art", "concepts", "yagluth")
QUICK = "--quick" in sys.argv

EMBER = (1.0, 0.42, 0.08)
GOLD = (0.83, 0.6, 0.22)
SPIRIT = (0.22, 0.16, 0.85)
RING_CENTER = Vector((0.0, 0.008))


# --------------------------------------------------------------------------- materials

def ember_iron_material(name):
    """Blackened iron with glowing ember cracks running through it."""
    m = B.MaterialBuilder(name)
    n = m.noise(30.0, 8.0, 0.6, (-900, 0))
    m.set("Base Color", B.ramp(m.nt, n.outputs["Fac"], [(0.3, (0.018, 0.016, 0.016)), (0.7, (0.07, 0.065, 0.062))], (-600, 0)))
    m.set("Metallic", 0.85)
    m.set("Roughness", 0.5)
    cracks = m.voronoi(32.0, "DISTANCE_TO_EDGE", (-900, -300))
    crack = B.ramp(m.nt, cracks.outputs["Distance"], [(0.0, (1, 1, 1)), (0.05, (0, 0, 0))], (-600, -300))
    gate = B.ramp(m.nt, m.noise(5.0, 2.0, 0.5, (-900, -600)).outputs["Fac"], [(0.45, (0, 0, 0)), (0.6, (1, 1, 1))], (-600, -600))
    mask = B.mix_color(m.nt, 1.0, crack, gate, (-400, -400), blend="MULTIPLY")
    m.set("Emission Color", B.mix_color(m.nt, mask, (0, 0, 0), EMBER, (-150, -400)))
    m.set("Normal", m.bump(n.outputs["Fac"], 0.25, 0.001))
    return m.mat


def gold_material(name):
    m = B.MaterialBuilder(name)
    n = m.noise(25.0, 6.0, 0.6)
    m.set("Base Color", B.ramp(m.nt, n.outputs["Fac"], [(0.3, tuple(c * 0.55 for c in GOLD)), (0.7, GOLD)], (-600, 0)))
    m.set("Metallic", 1.0)
    m.set("Roughness", 0.32)
    m.set("Normal", m.bump(n.outputs["Fac"], 0.15, 0.001))
    m.set("Emission Color", (0, 0, 0))
    return m.mat


def gem_material(name, color, glow):
    m = B.MaterialBuilder(name)
    m.set("Base Color", color)
    m.set("Roughness", 0.1)
    m.set("Emission Color", glow)
    return m.mat


def flame_material(name, color):
    m = B.MaterialBuilder(name)
    m.set("Base Color", tuple(0.15 + 0.6 * c for c in color))
    m.set("Roughness", 0.5)
    m.set("Emission Color", color)
    return m.mat


MATS = {}


def mats():
    if not MATS:
        MATS["ember_iron"] = ember_iron_material("EmberIron")
        MATS["gold"] = gold_material("Gold")
        MATS["bone"] = S.old_bone_material("CrownBone", grime=0.45)
        MATS["char_bone"] = S.old_bone_material("CharredBone", grime=0.95)
        MATS["amber"] = gem_material("FireGem", (1.0, 0.55, 0.15), EMBER)
        MATS["ruby"] = gem_material("Ruby", (0.6, 0.04, 0.03), (0.5, 0.03, 0.02))
        MATS["ember"] = flame_material("Ember", EMBER)
        MATS["spirit"] = flame_material("SpiritFlame", SPIRIT)
        clay = B.MaterialBuilder("Clay")
        clay.set("Base Color", (0.3, 0.28, 0.27))
        clay.set("Roughness", 0.7)
        clay.set("Emission Color", (0, 0, 0))
        MATS["clay"] = clay.mat
    return MATS


# --------------------------------------------------------------------------- fitting

def band_bottom_z(y):
    """The crown rides above the brows at the front and a little higher at the back."""
    return 0.06 + 0.05 * y


def fitted_ring(head, count=72, height=0.04, clearance=0.008):
    """Points of the crown's lower inner edge, pushed out to clear the head."""
    if len(head) == 0:
        head = np.zeros((0, 3))
    radii = []
    dirs = []
    for i in range(count):
        a = -math.pi / 2 + 2 * math.pi * i / count  # starts at the front (-Y)
        d = Vector((math.cos(a), math.sin(a)))
        dirs.append(d)
        base = Vector((0.105 * d.x, 0.13 * d.y)).length  # default ellipse if the dump is missing
        r = base
        if len(head):
            rel = head[:, :2] - np.array(RING_CENTER)
            proj = rel @ np.array(d)
            side = np.abs(rel @ np.array((-d.y, d.x)))
            y = RING_CENTER.y + d.y * base
            z0 = band_bottom_z(y)
            sel = (proj > 0) & (side < proj * math.tan(math.radians(10))) & \
                  (head[:, 2] > z0 - 0.01) & (head[:, 2] < z0 + height + 0.005)
            if sel.any():
                r = max(proj[sel].max() + clearance, 0.08)
        radii.append(r)
    radii = np.array(radii)
    for _ in range(3):  # smooth, never shrinking below what clears the head
        radii = np.maximum(radii, (np.roll(radii, 1) + radii + np.roll(radii, -1)) / 3)
    pts = []
    for d, r in zip(dirs, radii):
        p = RING_CENTER + d * float(r)
        pts.append(Vector((p.x, p.y, band_bottom_z(p.y))))
    return pts, dirs


def band(name, ring, dirs, height, thickness, mat, height_fn=None, flare=0.0):
    """A closed band rising from the ring: height_fn(i) can vary its height around."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    n = len(ring)
    rows = []
    for i, (p, d) in enumerate(zip(ring, dirs)):
        h = height_fn(i) if height_fn else height
        out = Vector((d.x, d.y, 0))
        verts = [
            bm.verts.new(p),
            bm.verts.new(p + out * thickness),
            bm.verts.new(p + out * (thickness + flare) + Vector((0, 0, h))),
            bm.verts.new(p + out * flare + Vector((0, 0, h))),
        ]
        rows.append(verts)
    for i in range(n):
        a, b = rows[i], rows[(i + 1) % n]
        for k in range(4):
            bm.faces.new((a[k], b[k], b[(k + 1) % 4], a[(k + 1) % 4]))
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    obj = B.link(bpy.data.objects.new(name, me))
    sub = obj.modifiers.new("Bevel", "BEVEL")
    sub.width = thickness * 0.3
    sub.segments = 2
    obj = B.apply_modifiers(obj)
    B.shade_smooth(obj)
    return B.assign(obj, mat)


def orient(obj, base, up, outward):
    """Places an object authored along +Z (base at the origin) at base, pointing up."""
    z = up.normalized()
    x = Vector((0, 0, 1)).cross(outward).normalized()
    if x.length < 1e-6:
        x = Vector((1, 0, 0))
    y = z.cross(x).normalized()
    x = y.cross(z).normalized()
    rot = Matrix((x, y, z)).transposed().to_4x4()
    obj.matrix_world = Matrix.Translation(base) @ rot
    return obj


def spike(name, base, outward, height, width, mat, lean=0.15, sides=4, flat=0.45):
    bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=width / 2, radius2=0.0, depth=height, location=(0, 0, height / 2))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (1.0, flat, 1.0)
    B.set_active(obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    out = Vector((outward.x, outward.y, 0)).normalized()
    up = Vector((0, 0, 1)) * math.cos(lean) + out * math.sin(lean)
    return B.assign(orient(obj, base, up, out), mat)


def gem(name, location, outward, r, mat, depth=0.5):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=16, ring_count=10, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (1.0, depth, 1.25)
    B.set_active(obj)
    bpy.ops.object.transform_apply(scale=True)
    out = Vector((outward.x, outward.y, 0)).normalized()
    # local +Y faces outward
    x = Vector((0, 0, 1)).cross(out).normalized()
    rot = Matrix((x, out, Vector((0, 0, 1)))).transposed().to_4x4()
    obj.matrix_world = Matrix.Translation(location) @ rot
    B.shade_smooth(obj)
    return B.assign(obj, mat)


def flame(name, base, height, r, mat, rng):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=16, ring_count=12, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    sway = rng.uniform(-0.3, 0.3)
    for v in obj.data.vertices:
        t = (v.co.z + 1) / 2  # 0 bottom .. 1 top
        shrink = (1 - t) ** 0.7 if t > 0.35 else 1.0
        v.co.x = v.co.x * r * shrink + sway * r * t * t
        v.co.y = v.co.y * r * shrink
        v.co.z = t * height
    obj.location = base
    B.shade_smooth(obj)
    return B.assign(obj, mat)


def tine(name, base, outward, length, r0, mat, rng, curl=0.5):
    out = Vector((outward.x, outward.y, 0)).normalized()
    pts = []
    for k in range(8):
        t = k / 7
        p = base + Vector((0, 0, length * t)) + out * (length * 0.35 * t * t * curl) - out * (length * 0.1 * t)
        pts.append(p + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * 0.002 * t)
    taper = [r0 * (1 - 0.85 * k / 7) for k in range(8)]
    obj = B.tube(name, pts, 1.0, resolution=3, taper=taper)
    obj = B.apply_modifiers(obj) if obj.type == "MESH" else obj
    return B.assign(obj, mat)


# --------------------------------------------------------------------------- the three crowns

def front_weight(d):
    return (1 - d.y) / 2  # 1 at the front (-Y), 0 at the back


def crown_a(head, rng):
    """Ember Crown."""
    m = mats()
    ring, dirs = fitted_ring(head)
    parts = [band("A_band", ring, dirs, 0.036, 0.009, m["ember_iron"])]
    n = len(ring)
    count = 10
    for k in range(count):
        i = int(round(k * n / count)) % n
        d, p = dirs[i], ring[i]
        f = front_weight(d)
        h = 0.045 + 0.065 * f ** 1.5
        top = p + Vector((d.x, d.y, 0)) * 0.0045 + Vector((0, 0, 0.034))
        parts.append(spike(f"A_spike{k}", top, d, h, 0.03, m["ember_iron"], lean=0.12 + 0.1 * (1 - f)))
        j = (i + n // (count * 2)) % n
        d2, p2 = dirs[j], ring[j]
        parts.append(spike(f"A_spur{k}", p2 + Vector((d2.x, d2.y, 0)) * 0.0045 + Vector((0, 0, 0.034)), d2,
                           h * 0.45, 0.018, m["ember_iron"], lean=0.25))
        # rivets
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.004, segments=10, ring_count=6,
                                             location=p + Vector((d.x, d.y, 0)) * 0.0095 + Vector((0, 0, 0.018)))
        parts.append(B.assign(bpy.context.active_object, m["ember_iron"]))
    front = ring[0] + Vector((dirs[0].x, dirs[0].y, 0)) * 0.011 + Vector((0, 0, 0.02))
    parts.append(gem("A_firegem", front, dirs[0], 0.014, m["amber"]))
    return parts


def crown_b(head, rng):
    """Fuling King."""
    m = mats()
    ring, dirs = fitted_ring(head)
    n = len(ring)

    def height(i):
        f = front_weight(dirs[i])
        return 0.03 + 0.012 * math.cos(i * 2 * math.pi * 8 / n) ** 2 + 0.01 * f

    parts = [band("B_band", ring, dirs, 0.03, 0.007, m["gold"], height_fn=height, flare=0.004)]
    # Bone teeth hanging from the lower rim.
    for k in range(24):
        i = int(k * n / 24)
        d, p = dirs[i], ring[i]
        t = spike(f"B_tooth{k}", p + Vector((d.x, d.y, 0)) * 0.006 + Vector((0, 0, 0.004)), d, 0.016, 0.008, m["bone"], lean=0.0, sides=6, flat=1.0)
        t.matrix_world = t.matrix_world @ Matrix.Rotation(math.pi, 4, "X")
        parts.append(t)
    # Red gems around the band.
    for k in range(6):
        i = int((k + 0.5) * n / 6) % n
        d, p = dirs[i], ring[i]
        parts.append(gem(f"B_ruby{k}", p + Vector((d.x, d.y, 0)) * 0.011 + Vector((0, 0, 0.016)), d, 0.008, m["ruby"]))
    # Tall front prong with a big ruby, small prongs between.
    d, p = dirs[0], ring[0]
    parts.append(spike("B_prong", p + Vector((d.x, d.y, 0)) * 0.006 + Vector((0, 0, 0.03)), d, 0.085, 0.032, m["gold"], lean=0.08, sides=6, flat=0.35))
    parts.append(gem("B_heart", p + Vector((d.x, d.y, 0)) * 0.012 + Vector((0, 0, 0.05)), d, 0.011, m["ruby"]))
    for k in (-2, -1, 1, 2):
        i = (k * n // 10) % n
        d, p = dirs[i], ring[i]
        parts.append(spike(f"B_point{k}", p + Vector((d.x, d.y, 0)) * 0.005 + Vector((0, 0, 0.03)), d, 0.045, 0.02, m["gold"], lean=0.12, sides=6, flat=0.4))
    # Two great horns sweeping up and back from the sides.
    for side in (-1, 1):
        i = (n // 4) if side > 0 else (3 * n // 4)
        d, p = dirs[i], ring[i]
        base = p + Vector((d.x, d.y, 0)) * 0.006 + Vector((0, 0, 0.022))
        pts = []
        for k in range(10):
            t = k / 9
            pts.append(base + Vector((d.x * 0.05 * t, 0.07 * t * t, 0.13 * t - 0.02 * t ** 3)))
        taper = [0.016 * (1 - 0.9 * k / 9) for k in range(10)]
        horn = B.tube(f"B_horn{side}", pts, 1.0, resolution=4, taper=taper)
        parts.append(B.assign(B.apply_modifiers(horn), m["bone"]))
        bpy.ops.mesh.primitive_torus_add(major_radius=0.017, minor_radius=0.004, location=base + Vector((0, 0, 0.004)))
        parts.append(B.assign(bpy.context.active_object, m["gold"]))
    return parts


def crown_c(head, rng):
    """Torn Spirit."""
    m = mats()
    ring, dirs = fitted_ring(head, clearance=0.012)
    n = len(ring)
    parts = []
    beads = 32
    for k in range(beads):
        i = int(k * n / beads)
        d, p = dirs[i], ring[i]
        c = p + Vector((d.x, d.y, 0)) * 0.008 + Vector((0, 0, 0.016))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0125, segments=14, ring_count=10, location=c)
        b = bpy.context.active_object
        b.scale = (1.0 + rng.uniform(-0.1, 0.15), 0.7, 1.05 + rng.uniform(-0.1, 0.2))
        b.rotation_euler = (0, 0, math.atan2(d.y, d.x) + math.pi / 2)
        B.shade_smooth(b)
        parts.append(B.assign(b, m["char_bone"]))
    for k in range(7):
        i = (int(round((k - 3) * n / 14))) % n
        d, p = dirs[i], ring[i]
        f = front_weight(d)
        base = p + Vector((d.x, d.y, 0)) * 0.008 + Vector((0, 0, 0.026))
        length = 0.06 + 0.05 * (1 - abs(k - 3) / 3)
        parts.append(tine(f"C_tine{k}", base, d, length, 0.011, m["bone"], rng, curl=0.6))
        tip = base + Vector((0, 0, length)) + Vector((d.x, d.y, 0)) * (length * 0.25)
        if k % 2 == 1 or k == 3:
            parts.append(flame(f"C_flame{k}", tip + Vector((0, 0, -0.008)), 0.045 + 0.02 * (k == 3), 0.012, m["spirit"], rng))
    # Back tines, shorter.
    for k in range(5):
        i = (n // 2 + int(round((k - 2) * n / 12))) % n
        d, p = dirs[i], ring[i]
        base = p + Vector((d.x, d.y, 0)) * 0.008 + Vector((0, 0, 0.026))
        parts.append(tine(f"C_back{k}", base, d, 0.035, 0.006, m["bone"], rng, curl=0.8))
    return parts


CONCEPTS = [
    ("A", "Ember Crown", crown_a),
    ("B", "Fuling King", crown_b),
    ("C", "Torn Spirit", crown_c),
]


# --------------------------------------------------------------------------- presentation

def head_bust(offset):
    path = os.path.join(M.DUMPS, "player_head_in_helmet_space.obj")
    if not os.path.exists(path):
        return None
    bpy.ops.wm.obj_import(filepath=path, forward_axis="NEGATIVE_Z", up_axis="Y")
    h = bpy.context.selected_objects[0]
    h.data.materials.clear()
    h.data.materials.append(mats()["clay"])
    h.location = offset
    B.shade_smooth(h)
    return h


def move(parts, offset):
    for p in parts:
        p.matrix_world = Matrix.Translation(offset) @ p.matrix_world


def main():
    os.makedirs(OUT, exist_ok=True)
    B.reset_scene()
    MATS.clear()
    S.MATS.clear()
    S.E.MATS.clear()
    head = M.load_head_points()
    samples = 24 if QUICK else 128
    spacing = 0.46
    for i, (key, title, build) in enumerate(CONCEPTS):
        rng = random.Random(71 + i)
        parts = build(head, rng)
        offset = Vector(((i - 1) * spacing, 0, 0))
        move(parts, offset)
        head_bust(offset)
        E.label(f"{key}  {title}", offset + Vector((0, -0.05, -0.19)), 0.032)

    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0.6, 0), rotation=(math.radians(90), 0, 0))
    back = bpy.context.active_object
    bm = B.MaterialBuilder("Backdrop")
    bm.set("Base Color", (0.02, 0.018, 0.017))
    bm.set("Roughness", 0.9)
    bm.set("Emission Color", (0, 0, 0))
    B.assign(back, bm.mat)

    E.presentation_lights(Vector((0, 0, 0.05)), scale=0.45)
    bpy.data.objects["Rim"].data.color = (1.0, 0.65, 0.4)
    E.camera((0.25, -1.45, 0.32), (0, 0, 0.02), lens=40)
    E.render(os.path.join(OUT, "yagluth_crown_concepts.png"), 1920, 1080, samples)
    for i, (key, _title, _b) in enumerate(CONCEPTS):
        cx = (i - 1) * spacing
        cam = E.camera((cx + 0.3, -0.48, 0.26), (cx, 0, 0.07), lens=50)
        E.render(os.path.join(OUT, f"yagluth_crown_concept_{key}.png"), 1200, 1200, samples)
        bpy.data.objects.remove(cam)
    print("[yagluth] concepts done")


if __name__ == "__main__":
    main()
