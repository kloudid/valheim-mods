"""
Three design concepts for The Elder's spoil, a mace engulfed in roots.

  A  Rootbound    a flanged iron mace head swallowed by roots that pour over the
                  flanges and coil down the haft
  B  Heartwood    a knotted burl of fused roots with iron spikes forced through it
                  and a green glow from the heartwood
  C  Elder's Grasp roots grow out of the haft like fingers and clutch an iron
                  weight, the way the Elder's roots grab the ground

Renders a line-up and a close-up of each to art/concepts/elder (presentation
only, the game model is built by elder_items.py from the chosen concept).

Run: blender -b --factory-startup --python art/blender/elder_mace_concepts.py -- [--quick]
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

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "art", "concepts", "elder")
QUICK = "--quick" in sys.argv

# Elder palette: old dark bark, paler living root, cold iron, and the Elder's green.
BARK_DARK = (0.03, 0.022, 0.016)
BARK = (0.07, 0.045, 0.028)
ROOT_LIGHT = (0.15, 0.1, 0.06)
IRON_DARK = (0.06, 0.06, 0.065)
IRON = (0.22, 0.22, 0.23)
FINEWOOD = (0.24, 0.14, 0.07)
LEATHER = (0.07, 0.045, 0.03)
ELDER_GLOW = (0.35, 1.0, 0.25)
MOSS = (0.1, 0.18, 0.04)


# --------------------------------------------------------------------------- materials

def root_material(name, glow_amount=0.35, glow_scale=9.0):
    """Gnarled root wood: long grain, dark fissures, faint green sap in the cracks."""
    m = B.MaterialBuilder(name)
    grain = m.voronoi(80.0, "DISTANCE_TO_EDGE", (-900, 300), randomness=1.0)
    big = m.noise(7.0, 8.0, 0.65, (-900, 0))
    tone = B.ramp(m.nt, big.outputs["Fac"], [(0.3, BARK_DARK), (0.5, BARK), (0.75, ROOT_LIGHT)], (-650, 0))
    fissure = B.ramp(m.nt, grain.outputs["Distance"], [(0.0, (0.5, 0.5, 0.5)), (0.08, (1, 1, 1))], (-650, 300))
    col = B.mix_color(m.nt, 1.0, tone, fissure, (-450, 150), blend="MULTIPLY")
    moss_n = m.noise(14.0, 4.0, 0.6, (-900, -300))
    moss_mask = B.ramp(m.nt, moss_n.outputs["Fac"], [(0.66, (0, 0, 0)), (0.74, (1, 1, 1))], (-650, -300))
    col = B.mix_color(m.nt, moss_mask, col, MOSS, (-200, 100))
    m.set("Base Color", col)
    m.set("Roughness", 0.78)
    height = m.math("ADD", grain.outputs["Distance"], m.math("MULTIPLY", big.outputs["Fac"], 0.5, (-500, -500)), (-300, -500))
    m.set("Normal", m.bump(height, 0.7, 0.003))
    if glow_amount > 0:
        cracks = m.voronoi(glow_scale, "DISTANCE_TO_EDGE", (-900, -700))
        thin = m.math("LESS_THAN", cracks.outputs["Distance"], 0.016, (-650, -700))
        gate_n = m.noise(2.5, 2.0, 0.5, (-900, -950))
        gate = m.math("GREATER_THAN", gate_n.outputs["Fac"], 1.0 - glow_amount * 0.7, (-650, -950))
        sap = m.math("MULTIPLY", thin, gate, (-450, -800))
        m.set("Emission Color", B.mix_color(m.nt, sap, (0, 0, 0), ELDER_GLOW, (-200, -800)))
    else:
        m.set("Emission Color", (0, 0, 0))
    return m.mat


def iron_material(name, rust=0.25):
    m = B.MaterialBuilder(name)
    n = m.noise(22.0, 8.0, 0.6, (-900, 0))
    col = B.ramp(m.nt, n.outputs["Fac"], [(0.3, IRON_DARK), (0.7, IRON)], (-600, 0))
    rust_n = m.noise(9.0, 6.0, 0.7, (-900, -300))
    rust_mask = B.ramp(m.nt, rust_n.outputs["Fac"], [(1.0 - rust, (0, 0, 0)), (1.08 - rust, (1, 1, 1))], (-600, -300))
    col = B.mix_color(m.nt, rust_mask, col, (0.2, 0.08, 0.03), (-300, 0))
    m.set("Base Color", col)
    m.set("Metallic", B.mix_color(m.nt, rust_mask, (1, 1, 1), (0, 0, 0), (-300, -300)))
    m.set("Roughness", 0.42)
    m.set("Normal", m.bump(n.outputs["Fac"], 0.2, 0.001))
    m.set("Emission Color", (0, 0, 0))
    return m.mat


def finewood_material(name):
    m = B.MaterialBuilder(name)
    grain = m.wave(40.0, 3.0, (-900, 0), direction="Z")
    col = B.ramp(m.nt, grain.outputs["Fac"], [(0.2, tuple(c * 0.6 for c in FINEWOOD)), (0.8, FINEWOOD)], (-600, 0))
    m.set("Base Color", col)
    m.set("Roughness", 0.55)
    m.set("Normal", m.bump(grain.outputs["Fac"], 0.25, 0.001))
    m.set("Emission Color", (0, 0, 0))
    return m.mat


def leather_material(name):
    m = B.MaterialBuilder(name)
    n = m.noise(60.0, 6.0, 0.6)
    col = B.ramp(m.nt, n.outputs["Fac"], [(0.3, tuple(c * 0.6 for c in LEATHER)), (0.7, LEATHER)], (-600, 0))
    m.set("Base Color", col)
    m.set("Roughness", 0.65)
    m.set("Emission Color", (0, 0, 0))
    return m.mat


MATS = {}


def mats():
    if not MATS:
        MATS["root"] = root_material("Root")
        MATS["root_bright"] = root_material("RootBright", glow_amount=0.8, glow_scale=16.0)
        MATS["root_plain"] = root_material("RootPlain", glow_amount=0.0)
        MATS["iron"] = iron_material("Iron")
        MATS["wood"] = finewood_material("FineWood")
        MATS["leather"] = leather_material("GripLeather")
        MATS["glow"] = B.glow_material("ElderGlow", color=ELDER_GLOW, base=(0.6, 1.0, 0.5))
    return MATS


# --------------------------------------------------------------------------- shared parts

def wander(points, rng, amount):
    """Jitter a path so roots never run straight."""
    out = []
    for i, p in enumerate(points):
        f = amount * math.sin(math.pi * i / max(len(points) - 1, 1))
        out.append((p[0] + rng.uniform(-f, f), p[1] + rng.uniform(-f, f), p[2] + rng.uniform(-f, f) * 0.5))
    return out


def smooth_path(points, samples=4):
    """Catmull-Rom through 3D points (open)."""
    pts = [Vector(p) for p in points]
    pts = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for s in range(samples):
            t = s / samples
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-2])
    return [tuple(p) for p in out]


def root(name, points, r0, r1, mat, rng, jitter=0.006, knots=True):
    """A tapering, slightly knotted root along points (thick end first)."""
    path = smooth_path(wander(points, rng, jitter), 5)
    n = len(path)
    taper = []
    for i in range(n):
        t = i / max(n - 1, 1)
        r = r0 + (r1 - r0) * t
        if knots:
            r *= 1.0 + 0.18 * max(0.0, math.sin(t * 23.0 + rng.uniform(0, 6))) ** 6
        taper.append(r / r0)
    obj = B.tube(name, path, r0, resolution=3, taper=taper)
    return B.assign(obj, mat)


def helix(r, z0, z1, turns, a0=0.0, steps=40):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        a = a0 + turns * 2 * math.pi * t
        pts.append((r * math.cos(a), r * math.sin(a), z0 + (z1 - z0) * t))
    return pts


HAFT_RADIUS = 0.017


def haft(length=0.62, radius=None):
    radius = radius or HAFT_RADIUS
    m = mats()
    parts = [B.assign(B.tube("Haft", [(0, 0, 0.0), (0, 0, length)], radius, resolution=4), m["wood"])]
    # Leather grip wrapped round the lower haft.
    parts.append(B.assign(B.tube("Grip", helix(radius + 0.0015, 0.03, 0.22, 22.0, steps=400), 0.0042, resolution=2), m["leather"]))
    # Iron pommel and collar.
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.027, location=(0, 0, -0.008), segments=24, ring_count=12)
    pommel = bpy.context.active_object
    pommel.scale = (1, 1, 0.75)
    B.shade_smooth(pommel)
    parts.append(B.assign(pommel, m["iron"]))
    parts.append(B.assign(B.tube("Collar", [(0, 0, 0.225), (0, 0, 0.24)], radius + 0.005, resolution=4), m["iron"]))
    return parts


def flange(angle, z, height, inner, outer, thickness, mat):
    """One iron flange: a pointed blade standing out from the head core."""
    half = [(inner, 0.0), (outer * 0.92, height * 0.12), (outer, height * 0.5), (outer * 0.92, height * 0.86), (inner, height)]
    outline = B.catmull_rom(half + [(inner * 0.8, height * 0.5)], 6)
    obj = B.slab_from_outline("Flange", outline, thickness)
    obj.rotation_euler = (math.pi / 2, 0, angle)
    obj.location = (0, 0, z)
    B.refresh()
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.0025
    bev.segments = 2
    obj = B.apply_modifiers(obj)
    return B.assign(obj, mat)


# --------------------------------------------------------------------------- concepts

def concept_a(rng):
    """Rootbound: classic flanged iron head swallowed by roots."""
    m = mats()
    parts = haft()
    # Iron core and flanges.
    parts.append(B.assign(B.tube("Core", [(0, 0, 0.56), (0, 0, 0.75)], 0.032, resolution=4), m["iron"]))
    for i in range(6):
        parts.append(flange(i * math.pi / 3, 0.57, 0.17, 0.025, 0.082, 0.012, m["iron"]))
    bpy.ops.mesh.primitive_cone_add(radius1=0.032, radius2=0.0, depth=0.05, location=(0, 0, 0.775), vertices=24)
    parts.append(B.assign(bpy.context.active_object, m["iron"]))
    # Roots pour out of the crown, run down between the flanges and coil the haft.
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 6
        pts = [(0.02 * math.cos(a), 0.02 * math.sin(a), 0.79)]
        for k, (r, z) in enumerate([(0.05, 0.77), (0.07, 0.72), (0.072, 0.65), (0.06, 0.58), (0.03, 0.53)]):
            aa = a + 0.12 * k
            pts.append((r * math.cos(aa), r * math.sin(aa), z))
        for k in range(1, 7):
            aa = a + 0.6 + k * 0.75
            pts.append((0.022 * math.cos(aa), 0.022 * math.sin(aa), 0.53 - k * 0.04))
        parts.append(root(f"RootA{i}", pts, 0.0085, 0.003, m["root"], rng))
    # A few short roots clutching single flanges.
    for i in (0, 2, 4):
        a = i * math.pi / 3
        pts = [(0.03 * math.cos(a + 0.4), 0.03 * math.sin(a + 0.4), 0.74),
               (0.08 * math.cos(a + 0.15), 0.08 * math.sin(a + 0.15), 0.66),
               (0.07 * math.cos(a - 0.2), 0.07 * math.sin(a - 0.2), 0.6),
               (0.035 * math.cos(a - 0.35), 0.035 * math.sin(a - 0.35), 0.57)]
        parts.append(root(f"ClaspA{i}", pts, 0.006, 0.002, m["root_plain"], rng, jitter=0.003))
    return parts


def concept_b(rng):
    """Heartwood burl: a knot of fused roots with iron spikes driven through."""
    m = mats()
    parts = haft(length=0.6)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.075, subdivisions=5, location=(0, 0, 0.67))
    burl = bpy.context.active_object
    burl.scale = (1.0, 1.0, 1.15)
    burl = B.displace_noise(burl, 0.03, 0.035, seed_offset=(0.3, 0.1, 0.2), direction="NORMAL")
    B.shade_smooth(burl)
    parts.append(B.assign(burl, m["root_bright"]))
    # Roots knotted round the burl.
    for i in range(9):
        a0 = rng.uniform(0, 2 * math.pi)
        tilt = rng.uniform(-0.6, 0.6)
        pts = []
        for k in range(10):
            a = a0 + k * 0.55
            z = 0.67 + 0.07 * math.sin(tilt + k * 0.4)
            r = 0.083 + rng.uniform(-0.004, 0.004)
            pts.append((r * math.cos(a), r * math.sin(a), z))
        parts.append(root(f"KnotB{i}", pts, 0.009, 0.004, m["root"], rng, jitter=0.004))
    # Iron spikes forced through.
    for i in range(10):
        theta = math.acos(rng.uniform(-0.7, 0.85))
        phi = i * 2.39996
        d = Vector((math.sin(theta) * math.cos(phi), math.sin(theta) * math.sin(phi), math.cos(theta)))
        base = Vector((0, 0, 0.67)) + d * 0.07
        bpy.ops.mesh.primitive_cone_add(radius1=0.017, radius2=0.0, depth=0.075, vertices=12, location=base + d * 0.03)
        spike = bpy.context.active_object
        spike.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        parts.append(B.assign(spike, m["iron"]))
    # Roots spill down and swallow the top of the haft.
    for i in range(5):
        a = i * 2 * math.pi / 5
        pts = [(0.06 * math.cos(a), 0.06 * math.sin(a), 0.62), (0.035 * math.cos(a + 0.4), 0.035 * math.sin(a + 0.4), 0.57)]
        for k in range(1, 8):
            aa = a + 0.4 + k * 0.7
            pts.append((0.021 * math.cos(aa), 0.021 * math.sin(aa), 0.57 - k * 0.04))
        parts.append(root(f"SpillB{i}", pts, 0.012, 0.003, m["root"], rng))
    return parts


def concept_c(rng):
    """Elder's Grasp: root fingers grow out of the haft and clutch an iron weight."""
    m = mats()
    parts = haft(length=0.58)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(0, 0, 0.69), segments=32, ring_count=16)
    ball = bpy.context.active_object
    B.shade_smooth(ball)
    parts.append(B.assign(ball, m["iron"]))
    # Iron band with a glowing groove, like the Elder's green.
    parts.append(B.assign(B.tube("Band", helix(0.061, 0.69, 0.69, 1.0, steps=48), 0.007, resolution=3), m["iron"]))
    parts.append(B.assign(B.tube("Groove", helix(0.067, 0.69, 0.69, 1.0, steps=48), 0.0022, resolution=2), m["glow"]))
    # Five root fingers.
    for i in range(4):
        a = i * 2 * math.pi / 4
        pts = []
        for k, (r, z, da) in enumerate([(0.02, 0.575, 0.0), (0.05, 0.615, 0.08), (0.071, 0.665, 0.16), (0.072, 0.71, 0.24),
                                         (0.058, 0.745, 0.32), (0.034, 0.765, 0.42), (0.016, 0.752, 0.55)]):
            pts.append((r * math.cos(a + da), r * math.sin(a + da), z))
        parts.append(root(f"FingerC{i}", pts, 0.016, 0.006, m["root"], rng, jitter=0.002))
        # A knuckle-like burl where each finger leaves the haft.
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.016, location=(0.024 * math.cos(a), 0.024 * math.sin(a), 0.565), segments=12, ring_count=8)
        k = bpy.context.active_object
        B.shade_smooth(k)
        parts.append(B.assign(k, m["root_plain"]))
    # Thin roots running down the haft, holding on.
    for i in range(3):
        a = i * 2 * math.pi / 3 + 0.5
        pts = [(0.021 * math.cos(a + k * 0.5), 0.021 * math.sin(a + k * 0.5), 0.56 - k * 0.045) for k in range(8)]
        parts.append(root(f"VeinC{i}", pts, 0.006, 0.002, m["root"], rng, jitter=0.002))
    return parts


CONCEPTS = [
    ("A", "Rootbound", concept_a),
    ("B", "Heartwood Burl", concept_b),
    ("C", "Elder's Grasp", concept_c),
]


# --------------------------------------------------------------------------- presentation

def presentation_lights(center, scale=1.0):
    def area(name, loc, energy, color, size):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy * scale
        data.color = color
        data.size = size
        light = B.link(bpy.data.objects.new(name, data))
        light.location = center + Vector(loc)
        light.rotation_euler = (center - light.location).to_track_quat("-Z", "Y").to_euler()

    area("Key", (-1.4, -2.0, 1.6), 260.0, (1.0, 0.93, 0.82), 1.5)
    area("Fill", (2.2, -1.2, 0.6), 60.0, (0.75, 0.85, 1.0), 2.5)
    area("Rim", (0.4, 2.2, 1.6), 200.0, (0.7, 1.0, 0.6), 1.2)
    world = bpy.context.scene.world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.03, 0.035, 0.03, 1)
    bg.inputs["Strength"].default_value = 0.5


def label(text, location, size=0.05):
    curve = bpy.data.curves.new("Label", "FONT")
    curve.body = text
    curve.size = size
    curve.align_x = "CENTER"
    obj = B.link(bpy.data.objects.new("Label", curve))
    obj.location = location
    obj.rotation_euler = (math.radians(90), 0, 0)
    m = B.MaterialBuilder("LabelMat")
    m.set("Base Color", (0.85, 0.85, 0.8))
    m.set("Emission Color", (0.6, 0.6, 0.55))
    curve.materials.append(m.mat)
    return obj


def camera(location, target, lens=50):
    data = bpy.data.cameras.new("Cam")
    data.lens = lens
    cam = B.link(bpy.data.objects.new("Cam", data))
    cam.location = location
    cam.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam


def render(path, w, h, samples):
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = False
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.render.filepath = path
    B.set_emission_strength(3.0)
    bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    B.reset_scene()
    samples = 24 if QUICK else 96
    groups = {}
    for i, (key, title, build) in enumerate(CONCEPTS):
        rng = random.Random(7 + i)
        parts = build(rng)
        offset = Vector(((i - 1) * 0.32, 0, 0))
        for p in parts:
            p.location += offset
        groups[key] = parts
        label(f"{key}  {title}", offset + Vector((0, -0.12, -0.035)), 0.032)

    # Dark floor so the glow reads.
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, -0.04))
    floor = bpy.context.active_object
    fm = B.MaterialBuilder("Floor")
    fm.set("Base Color", (0.02, 0.022, 0.02))
    fm.set("Roughness", 0.9)
    fm.set("Emission Color", (0, 0, 0))
    B.assign(floor, fm.mat)

    center = Vector((0, 0, 0.4))
    presentation_lights(center)
    camera((0.0, -2.0, 0.6), (0, 0, 0.36), lens=42)
    render(os.path.join(OUT, "elder_mace_concepts.png"), 1800, 1200, samples)

    # Close-ups of each head.
    for key, parts in groups.items():
        B.hide_all_but(parts + [floor])
        for o in bpy.context.scene.objects:
            if o.type == "FONT":
                o.hide_render = True
        head = sum((p.matrix_world.translation for p in parts), Vector()) / len(parts)
        head = Vector((parts[0].matrix_world.translation.x, 0, 0.66))
        cam = camera(head + Vector((0.22, -0.42, 0.12)), head + Vector((0, 0, -0.02)), lens=60)
        render(os.path.join(OUT, f"elder_mace_concept_{key}.png"), 1000, 1000, samples)
        bpy.data.objects.remove(cam)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "elder_mace_concepts.blend"))
    print("[elder] concepts done")


if __name__ == "__main__":
    main()
