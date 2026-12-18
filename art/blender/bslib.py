"""
Shared helpers for the Boss Spoils Blender pipeline (Blender 5.x, run headless).

The pipeline for every item is:
  1. build a detailed HIGH model out of several parts with procedural materials,
  2. derive a LOW game model from it (voxel remesh + decimate + smart UVs),
  3. bake HIGH onto LOW (albedo, emission, tangent-space normal),
  4. export LOW as .vmesh (see BossSpoils/src/Core/VMeshReader.cs) plus PNGs,
  5. render an inventory icon from HIGH.

Units are metres. Models are authored Z-up lying on the XY plane.
"""

import math
import os
import struct

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector


# --------------------------------------------------------------------------- scene

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.unit_settings.system = "METRIC"
    world = bpy.data.worlds.new("World")
    scene.world = world
    return scene


def link(obj, collection=None):
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def collection(name):
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    return coll


def apply_modifiers(obj):
    """Bakes the modifier stack (or a curve) into a plain mesh object."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True, depsgraph=depsgraph)
    materials = [s.material for s in obj.material_slots]
    if obj.type == "MESH":
        obj.modifiers.clear()
        old = obj.data
        obj.data = mesh
        if old.users == 0:
            bpy.data.meshes.remove(old)
        return obj

    new_obj = bpy.data.objects.new(obj.name + "_mesh", mesh)
    new_obj.matrix_world = obj.matrix_world.copy()
    for coll in obj.users_collection:
        coll.objects.link(new_obj)
    bpy.data.objects.remove(obj)
    mesh.materials.clear()
    for m in materials:
        mesh.materials.append(m)
    return new_obj


def set_active(obj, selected=()):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in selected:
        o.select_set(True)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def shade_smooth(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True


def join(objects, name):
    """Joins copies of objects into one new mesh object; the originals are kept."""
    copies = []
    for o in objects:
        c = o.copy()
        c.data = o.data.copy()
        bpy.context.scene.collection.objects.link(c)
        copies.append(c)
    set_active(copies[0], copies)
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    joined.data.name = name
    for coll in list(joined.users_collection):
        coll.objects.unlink(joined)
    bpy.context.scene.collection.objects.link(joined)
    return joined


# --------------------------------------------------------------------------- 2D shapes

def catmull_rom(points, samples_per_segment=8, closed=True):
    """Smooth closed outline through the given 2D points."""
    pts = [Vector((p[0], p[1])) for p in points]
    n = len(pts)
    out = []
    count = n if closed else n - 1
    for i in range(count):
        p0, p1 = pts[(i - 1) % n], pts[i]
        p2, p3 = pts[(i + 1) % n], pts[(i + 2) % n]
        for s in range(samples_per_segment):
            t = s / samples_per_segment
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    return [(p.x, p.y) for p in out]


def mirror_outline(half):
    """half runs from the +X axis around the +Y side; returns the full symmetric outline (mirrored across X)."""
    full = list(half)
    for x, y in reversed(half):
        if abs(y) > 1e-6:
            full.append((x, -y))
    return full


def mirror_outline_x(half):
    """half is the x >= 0 side from top to bottom; returns the outline mirrored across Y."""
    full = list(half)
    for x, y in reversed(half):
        if abs(x) > 1e-6:
            full.append((-x, y))
    return full


def polygon_distance(points2d, outline):
    """Distance from each 2D point to the outline polygon edge (numpy, vectorised)."""
    p = np.asarray(points2d, dtype=np.float64)
    a = np.asarray(outline, dtype=np.float64)
    b = np.roll(a, -1, axis=0)
    ab = b - a
    ap = p[:, None, :] - a[None, :, :]
    t = np.clip((ap * ab[None]).sum(-1) / np.maximum((ab * ab).sum(-1)[None], 1e-12), 0, 1)
    closest = a[None] + t[..., None] * ab[None]
    return np.sqrt(((p[:, None, :] - closest) ** 2).sum(-1)).min(axis=1)


def slab_from_outline(name, outline, thickness):
    """Flat extruded slab from a closed 2D outline, centred on z = 0."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    verts = [bm.verts.new((x, y, -thickness / 2)) for x, y in outline]
    face = bm.faces.new(verts)
    bmesh.ops.recalc_face_normals(bm, faces=[face])
    if face.normal.z > 0:
        face.normal_flip()
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    top = [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, thickness), verts=top)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return link(bpy.data.objects.new(name, mesh))


def pillow(name, outline, thickness, puff_top, puff_bottom=0.0, voxel=0.006, softness=0.06):
    """
    A soft cushion shape: a slab remeshed into even quads, then inflated so the
    middle bulges like folded cloth or a thick hide. softness is how far in from
    the edge the bulge reaches full height.
    """
    obj = slab_from_outline(name, outline, thickness)
    rem = obj.modifiers.new("Remesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = voxel
    rem.adaptivity = 0.0
    obj = apply_modifiers(obj)

    mesh = obj.data
    co = np.zeros(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    d = polygon_distance(co[:, :2], outline)
    profile = np.sqrt(np.clip(1 - (1 - np.clip(d / softness, 0, 1)) ** 2, 0, 1))
    top = co[:, 2] > 0
    co[top, 2] += puff_top * profile[top]
    co[~top, 2] -= puff_bottom * profile[~top]
    mesh.vertices.foreach_set("co", co.ravel())
    mesh.update()
    shade_smooth(obj)
    return obj


def displace_noise(obj, strength, size, seed_offset=(0, 0, 0), direction="Z"):
    tex = bpy.data.textures.new(obj.name + "_noise", "CLOUDS")
    tex.noise_scale = size
    tex.noise_depth = 2
    mod = obj.modifiers.new("Displace", "DISPLACE")
    mod.texture = tex
    mod.strength = strength
    mod.mid_level = 0.5
    mod.direction = direction
    mod.texture_coords = "GLOBAL"
    empty = bpy.data.objects.new(obj.name + "_noise_origin", None)
    empty.location = seed_offset
    link(empty)
    mod.texture_coords = "OBJECT"
    mod.texture_coords_object = empty
    return apply_modifiers(obj)


def deform_z(obj, fn):
    """Moves every vertex vertically: z += fn(x, y, z) (numpy arrays)."""
    mesh = obj.data
    co = np.zeros(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    co[:, 2] += fn(co[:, 0], co[:, 1], co[:, 2])
    mesh.vertices.foreach_set("co", co.ravel())
    mesh.update()


def tube(name, points3d, radius, resolution=4, closed=False, taper=None):
    """A round tube along a 3D polyline (cords, fur trim, stitching)."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = resolution
    curve.use_fill_caps = True
    spline = curve.splines.new("POLY")
    spline.points.add(len(points3d) - 1)
    for p, co in zip(spline.points, points3d):
        p.co = (co[0], co[1], co[2], 1.0)
    if taper:
        for p, r in zip(spline.points, taper):
            p.radius = r
    spline.use_cyclic_u = closed
    obj = link(bpy.data.objects.new(name, curve))
    return apply_modifiers(obj)


def ribbon(name, points2d, width, height, thickness=0.003):
    """A flat band following a 2D path at a given height; shrinkwrap it onto a surface afterwards."""
    pts = [Vector((p[0], p[1], height)) for p in points2d]
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    left, right = [], []
    for i, p in enumerate(pts):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, len(pts) - 1)]
        t = (b - a).normalized()
        n = Vector((-t.y, t.x, 0)) * (width / 2)
        left.append(bm.verts.new(p + n))
        right.append(bm.verts.new(p - n))
    for i in range(len(pts) - 1):
        bm.faces.new((left[i], right[i], right[i + 1], left[i + 1]))
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges], cuts=3, use_grid_fill=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = link(bpy.data.objects.new(name, mesh))
    obj["ribbon_thickness"] = thickness
    return obj


def refresh():
    bpy.context.view_layer.update()


def wrap_onto(obj, target, offset):
    """Lays a flat ribbon onto target's top surface (keeping a small gap), then gives it thickness."""
    refresh()
    mesh = obj.data
    for v in mesh.vertices:
        world = obj.matrix_world @ v.co
        v.co.z = surface_height(target, world.x, world.y) + offset - obj.matrix_world.translation.z
    mesh.update()
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = obj.get("ribbon_thickness", 0.003)
    sol.offset = 1.0
    sol.use_even_offset = True
    obj = apply_modifiers(obj)
    for poly in obj.data.polygons:
        poly.use_smooth = False
    return obj


def surface_height(target, x, y):
    """Top surface height of target at (x, y), by ray cast from above."""
    origin = target.matrix_world.inverted() @ Vector((x, y, 10.0))
    hit, loc, _normal, _index = target.ray_cast(origin, Vector((0, 0, -1)))
    return (target.matrix_world @ loc).z if hit else 0.0


# --------------------------------------------------------------------------- materials

def _node(nodes, kind, location=(0, 0), **props):
    n = nodes.new(kind)
    n.location = location
    for k, v in props.items():
        setattr(n, k, v)
    return n


def _socket(sockets, name, kind=None):
    for s in sockets:
        if s.name == name and (kind is None or s.type == kind):
            return s
    raise KeyError(f"No socket {name} ({kind}) in {[s.name + ':' + s.type for s in sockets]}")


def mix_color(nt, fac, a, b, location=(0, 0), blend="MIX"):
    m = _node(nt.nodes, "ShaderNodeMix", location)
    m.data_type = "RGBA"
    m.blend_type = blend
    links = nt.links
    if isinstance(fac, (int, float)):
        _socket(m.inputs, "Factor", "VALUE").default_value = fac
    else:
        links.new(fac, _socket(m.inputs, "Factor", "VALUE"))
    for sock_name, value in (("A", a), ("B", b)):
        s = _socket(m.inputs, sock_name, "RGBA")
        if isinstance(value, tuple):
            s.default_value = value if len(value) == 4 else (*value, 1.0)
        else:
            links.new(value, s)
    return _socket(m.outputs, "Result", "RGBA")


def ramp(nt, fac, stops, location=(0, 0)):
    r = _node(nt.nodes, "ShaderNodeValToRGB", location)
    els = r.color_ramp.elements
    while len(els) > len(stops):
        els.remove(els[-1])
    while len(els) < len(stops):
        els.new(0.5)
    for el, (pos, col) in zip(els, stops):
        el.position = pos
        el.color = col if len(col) == 4 else (*col, 1.0)
    nt.links.new(fac, r.inputs["Fac"])
    return r.outputs["Color"]


class MaterialBuilder:
    """Small helper around a node tree that always ends in a Principled BSDF."""

    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.nt = self.mat.node_tree
        self.nodes = self.nt.nodes
        self.links = self.nt.links
        self.nodes.clear()
        self.bsdf = _node(self.nodes, "ShaderNodeBsdfPrincipled", (600, 0))
        out = _node(self.nodes, "ShaderNodeOutputMaterial", (900, 0))
        self.links.new(self.bsdf.outputs["BSDF"], out.inputs["Surface"])
        self.coord = _node(self.nodes, "ShaderNodeTexCoord", (-1200, 0))
        self.emission_strength = _node(self.nodes, "ShaderNodeValue", (300, -500))
        self.emission_strength.name = "EmissionStrength"
        self.emission_strength.outputs[0].default_value = 1.0
        self.links.new(self.emission_strength.outputs[0], self.bsdf.inputs["Emission Strength"])

    def noise(self, scale, detail=6.0, roughness=0.55, location=(-900, 0), coords="Object", w=None):
        n = _node(self.nodes, "ShaderNodeTexNoise", location)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = roughness
        self.links.new(self.coord.outputs[coords], n.inputs["Vector"])
        return n

    def voronoi(self, scale, feature="F1", location=(-900, -300), coords="Object", randomness=1.0):
        v = _node(self.nodes, "ShaderNodeTexVoronoi", location)
        v.feature = feature
        v.inputs["Scale"].default_value = scale
        v.inputs["Randomness"].default_value = randomness
        self.links.new(self.coord.outputs[coords], v.inputs["Vector"])
        return v

    def wave(self, scale, distortion=4.0, location=(-900, -600), coords="Object", direction="X"):
        w = _node(self.nodes, "ShaderNodeTexWave", location)
        w.wave_type = "BANDS"
        w.bands_direction = direction
        w.inputs["Scale"].default_value = scale
        w.inputs["Distortion"].default_value = distortion
        self.links.new(self.coord.outputs[coords], w.inputs["Vector"])
        return w

    def math(self, op, a, b=None, location=(0, 0), clamp=False):
        m = _node(self.nodes, "ShaderNodeMath", location)
        m.operation = op
        m.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                self.links.new(v, m.inputs[i])
        return m.outputs[0]

    def bump(self, height, strength=0.4, distance=0.002, normal=None, location=(300, -300)):
        b = _node(self.nodes, "ShaderNodeBump", location)
        b.inputs["Strength"].default_value = strength
        b.inputs["Distance"].default_value = distance
        self.links.new(height, b.inputs["Height"])
        if normal is not None:
            self.links.new(normal, b.inputs["Normal"])
        return b.outputs["Normal"]

    def set(self, socket_name, value):
        s = self.bsdf.inputs[socket_name]
        if isinstance(value, (int, float)):
            s.default_value = value
        elif isinstance(value, tuple):
            s.default_value = value if len(value) == 4 else (*value, 1.0)
        else:
            self.links.new(value, s)


def set_emission_strength(strength):
    for mat in bpy.data.materials:
        if mat.node_tree and "EmissionStrength" in mat.node_tree.nodes:
            mat.node_tree.nodes["EmissionStrength"].outputs[0].default_value = strength


# Palette shared by every Eikthyr piece. Deep storm leather with Eikthyr's
# electric blue. Kept in sync with EikthyrModule.MysticalDye in C#.
STORM_DARK = (0.014, 0.012, 0.014)
STORM_BASE = (0.05, 0.043, 0.048)
STORM_LIGHT = (0.15, 0.145, 0.17)
GLOW = (0.25, 0.75, 1.0)
BONE = (0.72, 0.66, 0.54)
FUR_DARK = (0.035, 0.03, 0.03)
FUR_TIP = (0.16, 0.17, 0.2)
SINEW = (0.55, 0.62, 0.68)


def storm_leather(name, grain_scale=55.0, veins=True, vein_scale=7.0, vein_amount=0.55):
    """Dark, slightly blue tanned leather with faint lightning veins crawling through it."""
    m = MaterialBuilder(name)
    big = m.noise(4.0, 8.0, 0.6, (-900, 300))
    patches = ramp(m.nt, big.outputs["Fac"], [(0.3, STORM_DARK), (0.55, STORM_BASE), (0.8, STORM_LIGHT)], (-600, 300))
    grain = m.voronoi(grain_scale, "F1", (-900, 0))
    grain_fac = ramp(m.nt, grain.outputs["Distance"], [(0.0, (0.55, 0.55, 0.55)), (0.6, (1, 1, 1))], (-600, 0))
    color = mix_color(m.nt, 0.6, patches, grain_fac, (-300, 200), blend="MULTIPLY")

    scuff = m.noise(18.0, 4.0, 0.7, (-900, -250))
    scuff_mask = ramp(m.nt, scuff.outputs["Fac"], [(0.62, (0, 0, 0)), (0.75, (1, 1, 1))], (-600, -250))
    color = mix_color(m.nt, scuff_mask, color, STORM_LIGHT, (-100, 200))
    m.set("Base Color", color)
    m.set("Roughness", 0.5)
    # A cold, storm-blue sheen on the highlights is what makes it read as mystical leather.
    m.set("Specular Tint", (0.55, 0.78, 1.0))

    height = m.math("ADD", grain.outputs["Distance"], m.math("MULTIPLY", big.outputs["Fac"], 0.6, (-400, -500)), (-200, -500))
    m.set("Normal", m.bump(height, 0.35, 0.002))

    if veins:
        edges = m.voronoi(vein_scale, "DISTANCE_TO_EDGE", (-900, -800))
        thin = m.math("LESS_THAN", edges.outputs["Distance"], 0.018, (-600, -800))
        breakup = m.noise(3.0, 2.0, 0.5, (-900, -1100))
        gate = m.math("GREATER_THAN", breakup.outputs["Fac"], 1.0 - vein_amount * 0.75, (-600, -1100))
        vein = m.math("MULTIPLY", thin, gate, (-400, -900))
        m.set("Emission Color", mix_color(m.nt, vein, (0, 0, 0), tuple(c * 0.6 for c in GLOW), (0, -900)))
    else:
        m.set("Emission Color", (0, 0, 0))
    return m.mat


def glow_material(name, color=GLOW, base=(0.75, 0.93, 1.0)):
    m = MaterialBuilder(name)
    m.set("Base Color", base)
    m.set("Emission Color", color)
    m.set("Roughness", 0.3)
    return m.mat


def bone_material(name):
    m = MaterialBuilder(name)
    n = m.noise(30.0, 6.0, 0.6)
    col = ramp(m.nt, n.outputs["Fac"], [(0.3, (0.48, 0.42, 0.33)), (0.7, BONE)], (-600, 0))
    m.set("Base Color", col)
    m.set("Roughness", 0.45)
    m.set("Normal", m.bump(n.outputs["Fac"], 0.25, 0.001))
    m.set("Emission Color", (0, 0, 0))
    return m.mat


def fur_material(name):
    m = MaterialBuilder(name)
    w = m.wave(90.0, 12.0, (-900, 0), direction="Y")
    n = m.noise(40.0, 8.0, 0.7, (-900, 300))
    strands = m.math("MULTIPLY", w.outputs["Fac"], n.outputs["Fac"], (-600, 0))
    col = ramp(m.nt, strands, [(0.15, FUR_DARK), (0.55, (0.08, 0.075, 0.075)), (0.9, FUR_TIP)], (-400, 0))
    m.set("Base Color", col)
    m.set("Roughness", 0.9)
    m.set("Normal", m.bump(strands, 0.8, 0.004))
    m.set("Emission Color", (0, 0, 0))
    return m.mat


def cord_material(name, color=SINEW, glow=0.0):
    m = MaterialBuilder(name)
    w = m.wave(160.0, 2.0, direction="Z")
    col = ramp(m.nt, w.outputs["Fac"], [(0.2, tuple(c * 0.55 for c in color)), (0.8, color)], (-600, 0))
    m.set("Base Color", col)
    m.set("Roughness", 0.7)
    m.set("Normal", m.bump(w.outputs["Fac"], 0.5, 0.001))
    m.set("Emission Color", tuple(c * glow for c in GLOW))
    return m.mat


def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


# --------------------------------------------------------------------------- runes

THUNDERSTAG_RUNE = [
    # Central stave as a lightning bolt.
    [(0.0, -1.0), (0.14, -0.55), (-0.1, -0.18), (0.09, 0.18), (0.0, 0.5)],
    # Antlers.
    [(0.0, 0.18), (-0.32, 0.42), (-0.5, 0.95)],
    [(-0.32, 0.42), (-0.62, 0.5)],
    [(-0.42, 0.68), (-0.22, 0.88)],
    [(0.0, 0.18), (0.32, 0.42), (0.5, 0.95)],
    [(0.32, 0.42), (0.62, 0.5)],
    [(0.42, 0.68), (0.22, 0.88)],
    # Hooves of the stave.
    [(-0.22, -0.82), (0.0, -1.0), (0.22, -0.82)],
]


def rune_tubes(name, strokes, center, size, height, radius, mat, rotation=0.0, surface=None, lift=0.0015):
    """Builds a rune out of thin glowing tubes laid on a surface."""
    parts = []
    c, s = math.cos(rotation), math.sin(rotation)
    for i, stroke in enumerate(strokes):
        pts = []
        for a, b in zip(stroke[:-1], stroke[1:]):
            for k in range(6):
                t = k / 6
                x = a[0] + (b[0] - a[0]) * t
                y = a[1] + (b[1] - a[1]) * t
                pts.append((x, y))
        pts.append(stroke[-1])
        pts3 = []
        for x, y in pts:
            wx = center[0] + (x * c - y * s) * size
            wy = center[1] + (x * s + y * c) * size
            z = surface_height(surface, wx, wy) + lift if surface is not None else height
            pts3.append((wx, wy, z))
        parts.append(assign(tube(f"{name}_{i}", pts3, radius, 3), mat))
    return parts


# --------------------------------------------------------------------------- low poly, uv, bake

def make_low(high_parts, name, voxel, target_tris, relax=12):
    joined = join(high_parts, name + "_tmp")
    rem = joined.modifiers.new("Remesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = voxel
    # Relax the remeshed surface before decimating. Small bumps belong in the
    # normal map: left in the geometry they make the game's shadow map draw
    # jagged self-shadow shards across the model.
    smooth = joined.modifiers.new("Relax", "LAPLACIANSMOOTH")
    smooth.iterations = relax
    smooth.lambda_factor = 0.8
    smooth.lambda_border = 0.0
    smooth.use_volume_preserve = True
    joined = apply_modifiers(joined)
    tris = sum(len(p.vertices) - 2 for p in joined.data.polygons)
    dec = joined.modifiers.new("Decimate", "DECIMATE")
    dec.decimate_type = "COLLAPSE"
    dec.ratio = min(1.0, target_tris / max(tris, 1))
    dec.use_collapse_triangulate = True
    joined = apply_modifiers(joined)
    joined.name = name
    joined.data.name = name
    joined.data.materials.clear()
    shade_smooth(joined)
    # Area-weighted normals, the way Unity computes them. Blender's default angle
    # weighting lets the tiny slivers a decimate leaves behind tilt the normals,
    # which shows up in game as jagged dark shards. The bake and the export both
    # use these custom normals, so the normal map and the mesh stay in step.
    wn = joined.modifiers.new("Weighted", "WEIGHTED_NORMAL")
    wn.mode = "FACE_AREA"
    wn.weight = 100
    wn.keep_sharp = False
    joined = apply_modifiers(joined)
    joined.name = name
    joined.data.name = name
    return joined


def smart_uv(obj, margin=0.012):
    set_active(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=margin, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")


def new_image(name, size, non_color=False, color=(0, 0, 0, 1)):
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.new(name, size, size, alpha=False, float_buffer=False)
    img.generated_color = color
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    return img


def _set_bake_target(high_parts, image):
    """Every material on the high parts gets an active, selected image node pointing at the bake target."""
    for obj in high_parts:
        for slot in obj.material_slots:
            nt = slot.material.node_tree
            node = nt.nodes.get("BakeTarget") or nt.nodes.new("ShaderNodeTexImage")
            node.name = "BakeTarget"
            node.location = (900, 400)
            node.image = image
            nt.nodes.active = node
            node.select = True


def bake(high_parts, low, kind, image, margin=16, extrusion=0.012, distance=0.04, samples=4):
    scene = bpy.context.scene
    scene.cycles.samples = samples
    # The low object also needs a material with the target image node active.
    if not low.data.materials:
        low.data.materials.append(bpy.data.materials.new(low.name + "_bake"))
    low_mat = low.data.materials[0]
    low_mat.use_nodes = True
    node = low_mat.node_tree.nodes.get("BakeTarget") or low_mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.name = "BakeTarget"
    node.image = image
    low_mat.node_tree.nodes.active = node
    _set_bake_target(high_parts, image)

    set_active(low, high_parts)
    kwargs = dict(
        type=kind,
        use_selected_to_active=True,
        cage_extrusion=extrusion,
        max_ray_distance=distance,
        margin=margin,
        use_clear=True,
    )
    if kind == "DIFFUSE":
        kwargs["pass_filter"] = {"COLOR"}
    if kind == "NORMAL":
        kwargs["normal_space"] = "TANGENT"
    bpy.ops.object.bake(**kwargs)


def save_png(image, path, size=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if size and image.size[0] != size:
        image.scale(size, size)
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()


def textured_material(name, albedo, normal, emission):
    """Material for the low model using the baked maps, used for previews and the .blend."""
    m = MaterialBuilder(name)
    uv = m.coord.outputs["UV"]
    a = _node(m.nodes, "ShaderNodeTexImage", (-400, 200))
    a.image = albedo
    m.links.new(uv, a.inputs["Vector"])
    m.set("Base Color", a.outputs["Color"])
    n = _node(m.nodes, "ShaderNodeTexImage", (-400, -100))
    n.image = normal
    m.links.new(uv, n.inputs["Vector"])
    nm = _node(m.nodes, "ShaderNodeNormalMap", (0, -100))
    m.links.new(n.outputs["Color"], nm.inputs["Color"])
    m.set("Normal", nm.outputs["Normal"])
    e = _node(m.nodes, "ShaderNodeTexImage", (-400, -400))
    e.image = emission
    m.links.new(uv, e.inputs["Vector"])
    m.set("Emission Color", e.outputs["Color"])
    m.set("Roughness", 0.6)
    return m.mat


def bake_item(high_parts, low, out_dir, base_name, bake_size=1024, out_size=512):
    """Bakes albedo, emission and normal maps and writes them as PNGs."""
    set_emission_strength(1.0)
    albedo = new_image(base_name + "_albedo", bake_size)
    bake(high_parts, low, "DIFFUSE", albedo)
    emission = new_image(base_name + "_emission", bake_size)
    bake(high_parts, low, "EMIT", emission)
    normal = new_image(base_name + "_normal", bake_size, non_color=True, color=(0.5, 0.5, 1.0, 1.0))
    bake(high_parts, low, "NORMAL", normal)

    for img, suffix in ((albedo, "albedo"), (emission, "emission"), (normal, "normal")):
        save_png(img, os.path.join(out_dir, f"{base_name}_{suffix}.png"), out_size)

    mat = textured_material(base_name + "_baked", albedo, normal, emission)
    low.data.materials.clear()
    low.data.materials.append(mat)
    return albedo, normal, emission


# --------------------------------------------------------------------------- export

def blender_to_unity(v):
    """Blender (right handed, Z up, front -Y) to Unity (left handed, Y up, front +Z)."""
    return (-v[0], v[2], -v[1])


def export_vmesh(obj, path, skin=None):
    """
    Writes obj (all modifiers applied, one UV map) in the vmesh format read by
    BossSpoils/src/Core/VMeshReader.cs. The axis change is a reflection, so
    triangle winding is reversed and the tangent handedness flipped.
    """
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph), depsgraph=depsgraph)
    mesh.transform(obj.matrix_world)

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    uv_layer = mesh.uv_layers.active
    if uv_layer is None:
        raise RuntimeError(f"{obj.name} has no UVs")
    mesh.calc_tangents(uvmap=uv_layer.name)
    corner_normals = mesh.corner_normals

    # Optional two-bone skin. Keep names instead of baking a particular
    # player's bone order or shipping any of the game's bind matrices.
    names = sorted({name for a, b, _ in skin for name in (a,b)}) if skin else []
    weights = []
    vertices = []
    lookup = {}
    indices = []
    for poly in mesh.polygons:
        tri = []
        for li in poly.loop_indices:
            loop = mesh.loops[li]
            co = mesh.vertices[loop.vertex_index].co
            n = corner_normals[li].vector
            uv = uv_layer.data[li].uv
            t = loop.tangent
            sign = loop.bitangent_sign
            p = blender_to_unity(co)
            nn = blender_to_unity(n)
            tt = blender_to_unity(t)
            key = (round(p[0], 6), round(p[1], 6), round(p[2], 6),
                   round(nn[0], 4), round(nn[1], 4), round(nn[2], 4),
                   round(uv[0], 6), round(uv[1], 6), round(tt[0], 4), round(tt[1], 4), round(tt[2], 4), -sign)
            if skin:
                a, b, t = skin[loop.vertex_index]
                pair = (names.index(a), names.index(b), round(t*255))
                key += pair
            idx = lookup.get(key)
            if idx is None:
                idx = len(vertices)
                lookup[key] = idx
                if skin:
                    weights.append(pair)
                vertices.append((p, nn, (uv[0], uv[1]), (tt[0], tt[1], tt[2], -sign)))
            tri.append(idx)
        indices.extend((tri[0], tri[2], tri[1]))

    mesh.free_tangents()
    bpy.data.meshes.remove(mesh)

    pos = np.array([v[0] for v in vertices], dtype=np.float32)
    bmin, bmax = pos.min(axis=0), pos.max(axis=0)

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"VMSH")
        f.write(struct.pack("<IIII", 1, 1 | 2 | 8 | (16 if skin else 0), len(vertices), 1))
        f.write(struct.pack("<6f", *bmin, *bmax))
        for v in vertices:
            f.write(struct.pack("<3f", *v[0]))
        for v in vertices:
            f.write(struct.pack("<3f", *v[1]))
        for v in vertices:
            f.write(struct.pack("<2f", *v[2]))
        for v in vertices:
            f.write(struct.pack("<4f", *v[3]))
        if skin:
            f.write(bytes([len(names)]))
            for name in names:
                encoded = name.encode("ascii")
                assert 0 < len(encoded) < 128
                f.write(bytes([len(encoded)]) + encoded)
            f.write(np.array(weights, dtype=np.uint8).tobytes())
        f.write(struct.pack("<I", len(indices)))
        f.write(struct.pack(f"<{len(indices)}I", *indices))

    return {"vertices": len(vertices), "triangles": len(indices) // 3, "bounds": (bmin.tolist(), bmax.tolist())}


def read_vmesh(path):
    """Reads a vmesh back (used by the checks in verify_vmesh.py)."""
    with open(path, "rb") as f:
        data = f.read()
    assert data[:4] == b"VMSH"
    version, flags, vc, sc = struct.unpack_from("<IIII", data, 4)
    off = 4 + 16 + 24
    pos = np.frombuffer(data, np.float32, vc * 3, off).reshape(-1, 3); off += vc * 12
    nrm = np.frombuffer(data, np.float32, vc * 3, off).reshape(-1, 3) if flags & 1 else None; off += vc * 12 if flags & 1 else 0
    uv = np.frombuffer(data, np.float32, vc * 2, off).reshape(-1, 2) if flags & 2 else None; off += vc * 8 if flags & 2 else 0
    off += vc * 4 if flags & 4 else 0
    tan = np.frombuffer(data, np.float32, vc * 4, off).reshape(-1, 4) if flags & 8 else None; off += vc * 16 if flags & 8 else 0
    if flags & 16:
        count = data[off]
        off += 1
        names = []
        for _ in range(count):
            n = data[off]
            names.append(data[off+1:off+1+n].decode("ascii"))
            off += n+1
        weights = np.frombuffer(data, np.uint8, vc*3, off).reshape(-1,3)
        assert count == len(set(names)) and weights[:,:2].max() < count
        off += vc*3
    subs = []
    for _ in range(sc):
        (n,) = struct.unpack_from("<I", data, off); off += 4
        subs.append(np.frombuffer(data, np.uint32, n, off).reshape(-1, 3)); off += n * 4
    assert off == len(data), f"{len(data) - off} trailing bytes"
    return pos, nrm, uv, tan, subs


# --------------------------------------------------------------------------- icons

def icon_scene(objects, elevation_deg=55.0, azimuth_deg=-35.0, margin=1.08):
    """Orthographic 3/4 camera that frames the objects, plus a three point light rig."""
    scene = bpy.context.scene
    pts = []
    for o in objects:
        for corner in o.bound_box:
            pts.append(o.matrix_world @ Vector(corner))
    center = sum(pts, Vector()) / len(pts)

    cam_data = bpy.data.cameras.new("IconCam")
    cam_data.type = "ORTHO"
    cam = link(bpy.data.objects.new("IconCam", cam_data))
    el, az = math.radians(elevation_deg), math.radians(azimuth_deg)
    direction = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cam.location = center + direction * 5.0
    cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    refresh()

    inv = cam.matrix_world.inverted()
    local = [inv @ p for p in pts]
    w = max(p.x for p in local) - min(p.x for p in local)
    h = max(p.y for p in local) - min(p.y for p in local)
    cx = (max(p.x for p in local) + min(p.x for p in local)) / 2
    cy = (max(p.y for p in local) + min(p.y for p in local)) / 2
    cam.location = cam.matrix_world @ Vector((cx, cy, 0))
    cam_data.ortho_scale = max(w, h) * margin
    refresh()
    cam_data.clip_end = 20.0

    def area(name, loc, energy, color, size):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.color = color
        data.size = size
        light = link(bpy.data.objects.new(name, data))
        light.location = center + Vector(loc)
        light.rotation_euler = (center - light.location).to_track_quat("-Z", "Y").to_euler()
        return light

    area("Key", (-1.2, -1.6, 2.4), 90.0, (1.0, 0.95, 0.88), 1.6)
    area("Fill", (1.8, -0.6, 1.2), 22.0, (0.75, 0.85, 1.0), 2.0)
    area("Rim", (0.6, 2.0, 1.4), 70.0, (0.55, 0.8, 1.0), 1.0)
    refresh()

    world = scene.world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.05, 0.055, 0.07, 1.0)
    bg.inputs["Strength"].default_value = 0.35
    return cam


def render_icon(path, size=512, out_size=128, samples=64, emission=1.8):
    scene = bpy.context.scene
    set_emission_strength(emission)
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    tmp = path + ".full.png"
    scene.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(tmp)
    img.scale(out_size, out_size)
    save_png(img, path)
    bpy.data.images.remove(img)
    os.remove(tmp)
    set_emission_strength(1.0)


def hide_all_but(objects):
    keep = set(o.name for o in objects)
    for o in bpy.context.scene.objects:
        if o.type in {"MESH", "CURVE"}:
            o.hide_render = o.name not in keep
