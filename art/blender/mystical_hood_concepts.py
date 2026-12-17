"""
Three design concepts for the Mystical Leather Hood, the third piece of the Mystical
Leather set (Eikthyr's spoil). All three are storm-dyed Mystical Leather like the tunic
and pants, with the same glowing storm-sinew and antler bone.

  A  Storm Cowl         a deep hood drawn to a point at the back, with a fur-trimmed face,
                        the Thunderstag rune on the brow, a glowing seam over the crown
                        and a short mantle falling to a point at the back
  B  Thunderstag Hood   a rounded hood with two antler tines breaking through it, bound
                        with glowing sinew, and a thick fur ruff around the shoulders
  C  Veiled Wanderer    a close hood with a leather veil over the lower face, leaving an
                        eye slit, strap wraps, throat lacing and a big rune on the back

Each hood is fitted around both player heads from the mod's head dump (see
moder_items.load_head_points) and shown worn on that head. Renders go to
art/concepts/eikthyr.

Run: blender -b --factory-startup --python art/blender/mystical_hood_concepts.py -- [--quick]
"""

import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bslib as B  # noqa: E402
import elder_mace_concepts as E  # noqa: E402  (presentation)
import moder_items as M  # noqa: E402  (head dump loading)

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "art", "concepts", "eikthyr")
QUICK = "--quick" in sys.argv

CENTER = Vector((0.0, 0.005, 0.0))
THICKNESS = 0.008


# --------------------------------------------------------------------------- materials

MATS = {}


def mats():
    if not MATS:
        MATS["leather"] = B.storm_leather("HoodLeather", grain_scale=45.0, veins=True, vein_scale=9.0, vein_amount=0.35)
        MATS["strap"] = B.storm_leather("HoodStrap", grain_scale=80.0, veins=False)
        MATS["glow"] = B.glow_material("HoodGlow")
        MATS["bone"] = B.bone_material("HoodAntler")
        MATS["fur"] = B.fur_material("HoodFur")
        MATS["cord"] = B.cord_material("HoodSinew", glow=0.0)
        MATS["glowcord"] = B.cord_material("HoodStormSinew", color=(0.6, 0.85, 0.95), glow=0.9)
        clay = B.MaterialBuilder("Clay")
        clay.set("Base Color", (0.3, 0.28, 0.27))
        clay.set("Roughness", 0.7)
        clay.set("Emission Color", (0, 0, 0))
        MATS["clay"] = clay.mat
    return MATS


# --------------------------------------------------------------------------- the hood shell

class HoodSpec:
    def __init__(self, radii=(0.112, 0.138, 0.148), drop_front=0.16, drop_back=0.19, back_point=0.0,
                 flare=0.3, peak=0.0, opening=(0.083, -0.022, 0.098), clearance=0.012):
        self.radii = Vector(radii)
        self.drop_front = drop_front
        self.drop_back = drop_back
        self.back_point = back_point  # extra length of the mantle at the back
        self.flare = flare
        self.peak = peak              # how far the crown is drawn back into a point
        self.opening = opening        # (half width, centre z, half height) of the face opening
        self.clearance = clearance


def in_opening(p, spec):
    ox, oz, oh = spec.opening
    return (p[..., 1] < CENTER.y - 0.02) & ((p[..., 0] / ox) ** 2 + ((p[..., 2] - oz) / oh) ** 2 < 1.0)


def angle_back(u):
    """0 at the back of the head, pi at the front."""
    return abs(((u - math.pi) + math.pi) % (2 * math.pi) - math.pi)


def shell_grid(head, spec, nu=72, ntop=26, ndrop=14):
    """Vertex grid of the hood's inner surface: rows from the crown down to the hem."""
    head = head[~in_opening(head, spec)] if len(head) else head
    rel = head - np.array(CENTER) if len(head) else np.zeros((0, 3))
    rows = []
    kinds = []
    for j in range(1, ntop + 1):
        phi = (math.pi / 2) * j / ntop
        rows.append([("top", phi, 2 * math.pi * i / nu) for i in range(nu)])
    for j in range(1, ndrop + 1):
        t = j / ndrop
        rows.append([("drop", t, 2 * math.pi * i / nu) for i in range(nu)])

    def base_point(kind, a, u):
        rx, ry, rz = spec.radii
        hx, hy = math.sin(u) * rx, -math.cos(u) * ry
        if kind == "top":
            return Vector((CENTER.x + hx * math.sin(a), CENTER.y + hy * math.sin(a), CENTER.z + rz * math.cos(a)))
        back = (1 + math.cos(angle_back(u))) / 2  # 1 at the back, 0 at the front
        drop = spec.drop_front + (spec.drop_back - spec.drop_front) * back + spec.back_point * back ** 6
        # The cowl tucks in under the chin and spreads over the shoulders and back,
        # with soft vertical folds.
        spread = 1 + spec.flare * (0.12 + 0.88 * max(abs(math.sin(u)), back)) * a ** 1.5
        spread *= 1 + 0.03 * math.sin(10 * u + 0.7) * a
        return Vector((CENTER.x + hx * spread, CENTER.y + hy * spread, CENTER.z - drop * a))

    grid = np.array([[base_point(k, a, u) for (k, a, u) in row] for row in rows])

    # Push every point out until it clears the head, then smooth without shrinking.
    k = np.ones(grid.shape[:2])
    tan = math.tan(math.radians(11))
    for r in range(grid.shape[0]):
        for i in range(grid.shape[1]):
            p = grid[r, i]
            kind = rows[r][i][0]
            if kind == "top":
                d = p - np.array(CENTER)
                dist = np.linalg.norm(d)
                d = d / dist
                if len(rel):
                    proj = rel @ d
                    side = np.linalg.norm(rel - np.outer(proj, d), axis=1)
                    sel = (proj > 0) & (side < proj * tan)
                    if sel.any():
                        k[r, i] = max(1.0, (proj[sel].max() + spec.clearance + THICKNESS * 0.5) / dist)
            else:
                h = np.array((p[0] - CENTER.x, p[1] - CENTER.y))
                dist = np.linalg.norm(h)
                hd = h / dist
                if len(rel):
                    proj = rel[:, :2] @ hd
                    side = np.abs(rel[:, :2] @ np.array((-hd[1], hd[0])))
                    zrel = p[2] - CENTER.z
                    sel = (proj > 0) & (side < proj * tan) & (np.abs(rel[:, 2] - zrel) < 0.014)
                    if sel.any():
                        k[r, i] = max(1.0, (proj[sel].max() + spec.clearance + THICKNESS * 0.5) / dist)
    need = k.copy()
    for _ in range(6):
        avg = (np.roll(k, 1, 1) + np.roll(k, -1, 1) + k * 2) / 4
        avg[1:-1] = (avg[1:-1] * 2 + avg[:-2] + avg[2:]) / 4
        k = np.maximum(need, avg)

    out = np.zeros_like(grid)
    for r in range(grid.shape[0]):
        for i in range(grid.shape[1]):
            p = grid[r, i]
            kind = rows[r][i][0]
            if kind == "top":
                q = np.array(CENTER) + (p - np.array(CENTER)) * k[r, i]
            else:
                q = p.copy()
                q[0] = CENTER.x + (p[0] - CENTER.x) * k[r, i]
                q[1] = CENTER.y + (p[1] - CENTER.y) * k[r, i]
            out[r, i] = q

    # Draw the crown back into a point (concept A).
    if spec.peak > 0:
        for r in range(grid.shape[0]):
            if rows[r][0][0] != "top":
                continue
            phi = rows[r][0][1]
            for i in range(grid.shape[1]):
                u = rows[r][i][2]
                w = math.exp(-((phi - 0.95) / 0.38) ** 2) * math.exp(-(angle_back(u) / 0.42) ** 2)
                out[r, i] += np.array((0.0, 1.0, 0.75)) * spec.peak * w ** 1.6
    return out


def shell_mesh(name, grid, mat):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    top = bm.verts.new(CENTER + Vector((0, 0, grid[0, :, 2].mean() - CENTER.z + 0.002)))
    rows = [[bm.verts.new(Vector(p)) for p in row] for row in grid]
    n = grid.shape[1]
    for i in range(n):
        bm.faces.new((top, rows[0][(i + 1) % n], rows[0][i]))
    for r in range(len(rows) - 1):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((rows[r][i], rows[r][j], rows[r + 1][j], rows[r + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    obj = B.link(bpy.data.objects.new(name, me))
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = THICKNESS
    sol.offset = 0.0
    obj = B.apply_modifiers(obj)
    obj = B.displace_noise(obj, 0.0012, 0.025, (0.4, 0.2, 0.9), direction="NORMAL")
    B.shade_smooth(obj)
    return B.assign(obj, mat)


def cut_opening(obj, spec):
    ox, oz, oh = spec.opening
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=1.0, depth=0.3, location=(0, -0.15 + CENTER.y - 0.02, oz),
                                        rotation=(math.radians(90), 0, 0))
    cutter = bpy.context.active_object
    cutter.scale = (ox, oh, 1.0)
    B.refresh()
    mod = obj.modifiers.new("Opening", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    mat = obj.data.materials[0]
    obj = B.apply_modifiers(obj)
    bpy.data.objects.remove(cutter, do_unlink=True)
    # The boolean adds the (empty) material slot of the cutter: keep only the leather.
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.material_index = 0
    return obj


class Surface:
    """Ray casts onto the hood's outer surface."""

    def __init__(self, obj):
        B.refresh()
        self.tree = BVHTree.FromObject(obj, bpy.context.evaluated_depsgraph_get())

    def hit(self, origin, direction, lift=0.0):
        origin, direction = Vector(origin), Vector(direction).normalized()
        start = origin + direction * 0.6
        loc, normal, _i, _d = self.tree.ray_cast(start, -direction, 1.2)
        if loc is None:
            return None
        if normal.dot(direction) < 0:
            normal = -normal
        return loc + normal * lift

    def along(self, origin, direction, lift=0.0):
        return self.hit(origin, direction, lift) or (Vector(origin) + Vector(direction).normalized() * 0.15)


def tube_on(name, pts, radius, mat, closed=False, taper=None):
    return B.assign(B.tube(name, [tuple(p) for p in pts], radius, 3, closed=closed, taper=taper), mat)


def dashes_on(name, pts, mat, dash=3, gap=2, radius=0.0022):
    parts = []
    i, k = 0, 0
    while i + dash < len(pts):
        parts.append(tube_on(f"{name}_{k}", pts[i:i + dash + 1], radius, mat))
        i += dash + gap
        k += 1
    return parts


def rune_on(name, surface, center_dir, size, mat, radius=0.0026, flip=False):
    """The Thunderstag rune laid on the hood, centred where center_dir from CENTER meets it."""
    dc = Vector(center_dir).normalized()
    ex = Vector((1, 0, 0)) if abs(dc.x) < 0.9 else Vector((0, 1, 0))
    ex = (ex - dc * ex.dot(dc)).normalized()
    ey = dc.cross(ex).normalized()
    if flip:
        ex = -ex
    if ey.z < 0:
        ey = -ey
    parts = []
    for s, stroke in enumerate(B.THUNDERSTAG_RUNE):
        pts = []
        for a, b in zip(stroke[:-1], stroke[1:]):
            for k in range(6):
                t = k / 6
                x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                pts.append((x, y))
        pts.append(stroke[-1])
        p3 = [surface.along(CENTER, dc + (ex * x + ey * y) * (size / 0.16), lift=0.0016) for x, y in pts]
        parts.append(tube_on(f"{name}_{s}", p3, radius, mat))
    return parts


def ring_at(surface, z, u0, u1, lift, steps=40):
    """Points around the hood at height z, from angle u0 to u1 (0 = front, -Y)."""
    pts = []
    for i in range(steps + 1):
        u = u0 + (u1 - u0) * i / steps
        pts.append(surface.along((CENTER.x, CENTER.y, z), (math.sin(u), -math.cos(u), 0.0), lift))
    return pts


def opening_rim(surface, spec, lift, steps=80, scale=1.0):
    ox, oz, oh = spec.opening
    pts = []
    for i in range(steps):
        s = 2 * math.pi * i / steps
        x, z = ox * scale * math.cos(s), oz + oh * scale * math.sin(s)
        p = surface.hit((x, CENTER.y - 0.05, z), (0, -1, 0), lift)
        if p is not None:
            pts.append(p)
    return pts


def hem_points(grid, lift_up=0.0, inset=0):
    row = grid[-1 - inset]
    pts = [Vector(p) + Vector((0, 0, lift_up)) for p in row]
    return pts


def outward(p, amount):
    h = Vector((p.x - CENTER.x, p.y - CENTER.y, 0))
    return p + h.normalized() * amount


def fur_tube(name, pts, radius, closed=True):
    obj = tube_on(name, pts, radius, mats()["fur"], closed=closed)
    obj = B.displace_noise(obj, radius * 0.55, 0.012, (0.5, 0.5, 0.5), direction="NORMAL")
    return B.assign(obj, mats()["fur"])


def bead(name, p, size, mat, flatten=0.6):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=size, location=tuple(p))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (1.0, flatten, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    B.shade_smooth(obj)
    return B.assign(obj, mat)


def antler(name, base, out, rng, length=0.11, r0=0.011):
    """An antler tine growing up and back out of the hood, with one forward branch."""
    out = Vector(out).normalized()
    up = Vector((0, 0, 1))
    back = Vector((0, 1, 0))
    pts = []
    for k in range(9):
        t = k / 8
        pts.append(base - out * 0.012 + out * (0.045 * t) + up * (length * t) + back * (0.05 * t * t)
                   + out * (0.02 * t * t))
    taper = [r0 * (1 - 0.8 * k / 8) for k in range(9)]
    parts = [tube_on(name, pts, 1.0, mats()["bone"], taper=taper)]
    mid = pts[4]
    bpts = [mid + (out * 0.3 + up * 0.5 - back * 0.9).normalized() * (0.045 * k / 5) + up * (0.012 * (k / 5) ** 2)
            for k in range(6)]
    parts.append(tube_on(name + "_branch", bpts, 1.0, mats()["bone"], taper=[r0 * 0.55 * (1 - 0.8 * k / 5) for k in range(6)]))
    return parts


# --------------------------------------------------------------------------- concepts

def hood_a(head, rng):
    """Storm Cowl."""
    m = mats()
    spec = HoodSpec(drop_front=0.15, drop_back=0.2, back_point=0.08, flare=0.62, peak=0.12)
    grid = shell_grid(head, spec)
    shell = shell_mesh("A_hood", grid, m["leather"])
    surf = Surface(shell)
    rim = opening_rim(surf, spec, 0.004)
    shell = cut_opening(shell, spec)
    parts = [shell, fur_tube("A_fur", rim, 0.0135)]
    parts += rune_on("A_rune", surf, (0, -0.8, 0.62), 0.03, m["glow"])
    seam = [surf.along(CENTER, (0, math.sin(a), math.cos(a)), 0.0012) for a in np.linspace(math.radians(-24), math.radians(118), 60)]
    parts += dashes_on("A_seam", seam, m["glowcord"])
    hem = hem_points(grid, lift_up=0.014)
    hem = [surf.along((CENTER.x, CENTER.y, p.z), (p.x - CENTER.x, p.y - CENTER.y, 0), 0.0012) for p in hem]
    parts += dashes_on("A_hem", hem + hem[:1], m["glowcord"], dash=2, gap=1)
    throat = surf.along((0, CENTER.y, -0.145), (0, -1, 0), 0.004)
    parts.append(bead("A_toggle", throat, 0.012, m["bone"]))
    parts.append(tube_on("A_tie", [throat + Vector((-0.03, 0.006, 0.012)), throat, throat + Vector((0.03, 0.006, 0.012))], 0.0028, m["glowcord"]))
    B.refresh()
    return parts


def hood_b(head, rng):
    """Thunderstag Hood."""
    m = mats()
    spec = HoodSpec(radii=(0.114, 0.138, 0.152), drop_front=0.13, drop_back=0.16, flare=0.5)
    grid = shell_grid(head, spec)
    shell = shell_mesh("B_hood", grid, m["leather"])
    surf = Surface(shell)
    rim = opening_rim(surf, spec, 0.003)
    shell = cut_opening(shell, spec)
    parts = [shell, tube_on("B_rim", rim, 0.0055, m["strap"], closed=True)]
    parts += dashes_on("B_rim_stitch", opening_rim(surf, spec, 0.0015, steps=90, scale=1.13), m["glowcord"], dash=2, gap=2)
    parts += rune_on("B_rune", surf, (0, -0.6, 0.8), 0.022, m["glow"], radius=0.002)
    for side in (-1, 1):
        d = Vector((side * 0.62, 0.05, 0.78)).normalized()
        base = surf.along(CENTER, d, 0.0)
        parts += antler(f"B_antler{side}", base, Vector((side, 0, 0)), rng)
        ring = [base + (Vector((math.cos(a), math.sin(a), 0)) * 0.016) + Vector((0, 0, -0.002)) for a in np.linspace(0, 2 * math.pi, 18)]
        ring = [surf.along(CENTER, p - CENTER, 0.0018) for p in ring]
        parts.append(tube_on(f"B_bind{side}", ring, 0.0032, m["glowcord"], closed=True))
    hem = hem_points(grid, lift_up=0.006)
    hem = [outward(p, 0.006) for p in hem]
    parts.append(fur_tube("B_ruff", hem, 0.021))
    throat = surf.along((0, CENTER.y, -0.11), (0, -1, 0), 0.004)
    for side in (-1, 1):
        parts.append(bead(f"B_toggle{side}", throat + Vector((side * 0.018, 0, 0)), 0.009, m["bone"]))
    parts.append(tube_on("B_tie", [throat + Vector((-0.018, 0, 0)), throat + Vector((0, -0.003, -0.006)), throat + Vector((0.018, 0, 0))],
                         0.0025, m["glowcord"]))
    B.refresh()
    return parts


def hood_c(head, rng):
    """Veiled Wanderer."""
    m = mats()
    spec = HoodSpec(radii=(0.108, 0.134, 0.146), drop_front=0.17, drop_back=0.18, flare=0.5,
                    opening=(0.078, 0.022, 0.04), clearance=0.009)
    grid = shell_grid(head, spec)
    shell = shell_mesh("C_hood", grid, m["leather"])
    surf = Surface(shell)
    slit = opening_rim(surf, spec, 0.002)
    shell = cut_opening(shell, spec)
    parts = [shell, tube_on("C_slit", slit, 0.0045, m["strap"], closed=True)]
    parts += dashes_on("C_slit_stitch", opening_rim(surf, spec, 0.0014, steps=90, scale=1.3), m["glowcord"], dash=2, gap=2)
    # Veil wraps over the lower face and a brow strap with a bone stud.
    for i, z in enumerate((-0.03, -0.062, -0.094)):
        span = math.radians(62 - i * 6)
        parts.append(tube_on(f"C_wrap{i}", ring_at(surf, z, -span, span, 0.003, 36), 0.0042, m["strap"]))
    brow = ring_at(surf, 0.078, -math.radians(80), math.radians(80), 0.003, 40)
    parts.append(tube_on("C_brow", brow, 0.005, m["strap"]))
    parts.append(bead("C_stud", surf.along((0, CENTER.y, 0.078), (0, -1, 0), 0.008), 0.011, m["bone"]))
    # Zigzag storm-sinew lacing down the throat.
    lace = []
    for k, z in enumerate(np.linspace(-0.112, -0.152, 5)):
        x = 0.014 if k % 2 == 0 else -0.014
        lace.append(surf.along((x, CENTER.y, z), (0, -1, 0), 0.002))
    parts.append(tube_on("C_lace", lace, 0.0028, m["glowcord"]))
    for side in (-1, 1):
        edge = [surf.along((side * 0.02, CENTER.y, z), (0, -1, 0), 0.0025) for z in np.linspace(-0.108, -0.158, 8)]
        parts.append(tube_on(f"C_lace_edge{side}", edge, 0.0034, m["strap"]))
    parts += rune_on("C_rune", surf, (0, 1, 0.25), 0.05, m["glow"], radius=0.003, flip=True)
    hem = hem_points(grid, lift_up=0.012)
    hem = [surf.along((CENTER.x, CENTER.y, p.z), (p.x - CENTER.x, p.y - CENTER.y, 0), 0.0012) for p in hem]
    parts += dashes_on("C_hem", hem + hem[:1], m["glowcord"], dash=2, gap=1)
    B.refresh()
    return parts


CONCEPTS = [
    ("A", "Storm Cowl", hood_a),
    ("B", "Thunderstag Hood", hood_b),
    ("C", "Veiled Wanderer", hood_c),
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
    E.MATS.clear()
    head = M.load_head_points()
    samples = 24 if QUICK else 128
    spacing = 0.5
    for i, (key, title, build) in enumerate(CONCEPTS):
        rng = random.Random(31 + i)
        parts = build(head, rng)
        offset = Vector(((i - 1) * spacing, 0, 0))
        move(parts, offset)
        head_bust(offset)
        E.label(f"{key}  {title}", offset + Vector((0, -0.08, -0.29)), 0.032)

    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0.6, 0), rotation=(math.radians(90), 0, 0))
    back = bpy.context.active_object
    bm = B.MaterialBuilder("Backdrop")
    bm.set("Base Color", (0.02, 0.02, 0.024))
    bm.set("Roughness", 0.9)
    bm.set("Emission Color", (0, 0, 0))
    B.assign(back, bm.mat)

    E.presentation_lights(Vector((0, 0, 0.0)), scale=0.65)
    bpy.data.objects["Rim"].data.color = (0.55, 0.8, 1.0)
    E.camera((0.3, -1.6, 0.25), (0, 0, -0.02), lens=40)
    E.render(os.path.join(OUT, "mystical_hood_concepts.png"), 1920, 1080, samples)
    for i, (key, _title, _b) in enumerate(CONCEPTS):
        cx = (i - 1) * spacing
        cam = E.camera((cx + 0.34, -0.55, 0.16), (cx, 0.01, -0.01), lens=50)
        E.render(os.path.join(OUT, f"mystical_hood_concept_{key}.png"), 1200, 1200, samples)
        bpy.data.objects.remove(cam)
        back.hide_render = True
        cam = E.camera((cx - 0.5, 0.62, 0.2), (cx, 0.03, -0.03), lens=50)
        E.render(os.path.join(OUT, f"mystical_hood_concept_{key}_back.png"), 1200, 1200, samples)
        bpy.data.objects.remove(cam)
        back.hide_render = False
    print("[hood] concepts done")


if __name__ == "__main__":
    main()
