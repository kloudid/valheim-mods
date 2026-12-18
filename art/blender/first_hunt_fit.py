"""Local fit previews. Run on First Hunt.blend after generating the options.

The body joint and its UV layout come from a local Boss Spoils dump.
Only write QA renders to ignored dist/. Never save this scene with body data.
"""
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from first_hunt import B, W, HERE, OUT, SETS, check_head

DUMPS = Path(os.environ.get("BOSSSPOILS_DUMPS", W.DEFAULT_DUMPS))
DEST = HERE.parent.parent / "dist" / "first_hunt"


def check_sources(scene):
    models = [o for o in scene.objects if o.type == "MESH"]
    assert len(models) == 12
    for ob in models:
        assert len(ob.data.uv_layers) == 1
        nodes = ob.active_material.node_tree.nodes
        maps = [n.image for n in nodes if n.type == "TEX_IMAGE"]
        assert len(maps) == 3 and all(i.packed_file and tuple(i.size) == (256,256) for i in maps)
        if "hood" in ob.name:
            check_head(ob, DUMPS)
        ob.hide_render = True
    files = list(OUT.glob("*/meshes/*.vmesh"))
    assert len(files) == 12
    for path in files:
        v, n, uv, t, faces = B.read_vmesh(str(path))
        assert all(np.isfinite(a).all() for a in (v, n, uv, t))
        assert np.all(np.linalg.norm(t[:,:3], axis=1) > .99)
        a, b, c = v[faces[0]].transpose(1,0,2)
        assert np.all(np.linalg.norm(np.cross(b-a, c-a), axis=1) > 1e-10)
        icon = bpy.data.images.load(str(path.parent.parent / "icons" / (path.stem+".png")))
        assert tuple(icon.size) == (128,128)
        alpha = np.array(icon.pixels[:]).reshape(128,128,4)[:,:,3]
        assert alpha.max() == 1 and np.max(alpha[[0,-1]]) == np.max(alpha[:,[0,-1]]) == 0
        bpy.data.images.remove(icon)
    print("Checked 12 meshes, 12 icons, 36 packed maps and 6 hood fits.")


def reference_mesh(index):
    pos, uv, tris = W.load_obj(DUMPS / f"player_body_{index}.obj")
    mesh = bpy.data.meshes.new("Fit reference")
    mesh.from_pydata(pos * 100, [], [[a[0] for a in tri] for tri in tris])
    layer = mesh.uv_layers.new()
    for poly, tri in zip(mesh.polygons, tris):
        for li, corner in zip(poly.loop_indices, tri):
            layer.data[li].uv = uv[corner[1]]
    return mesh


def overlay_material(style):
    # Draw the paint directly against neutral grey to check placement.
    # The game also blends in dyed leather and lights the extra attachments.
    mat = B.MaterialBuilder(style + " fit")
    arr = np.ones((256,256,4))
    arr[:,:,:3] = [.045,.05,.06]
    for item in ["pants","tunic"]:
        img = bpy.data.images.load(str(OUT / style / "textures" / (item+"_body_overlay.png")))
        px = np.array(img.pixels[:]).reshape(256,256,4)
        arr[px[:,:,3]>.5,:3] = px[px[:,:,3]>.5,:3]
    temp = bpy.data.images.new("Fit paint",256,256,alpha=True)
    temp.pixels[:] = arr.astype("f").ravel()
    tex = mat.nodes.new("ShaderNodeTexImage")
    tex.image = temp
    tex.interpolation = "Closest"
    mat.set("Emission Color",(0,0,0))
    mat.set("Base Color",tex.outputs[0])
    return mat.mat


def fitted_armor(item):
    # Read the actual production export, undo the player's transform and
    # mirror X back to Blender space. Use the same atlas as the ground model.
    folder = HERE.parents[1] / "BossSpoils" / "Assets" / "meshes" / "eikthyr"
    pos, normals, uv, tan, faces = B.read_vmesh(folder / f"mystical_leather_{item}_worn.vmesh")
    assert np.isfinite(pos).all() and np.isfinite(tan).all()
    mesh = bpy.data.meshes.new("Fitted "+item)
    mesh.from_pydata(pos*[-100,100,100], [], faces[0][:,::-1].tolist())
    mesh.update()
    layer = mesh.uv_layers.new()
    for loop in mesh.loops:
        layer.data[loop.index].uv = uv[loop.vertex_index]
    mesh.materials.append(bpy.data.objects["B • "+item].active_material)
    return mesh


def main():
    scene = bpy.context.scene
    check_sources(scene)
    DEST.mkdir(parents=True, exist_ok=True)
    scene.camera.data.ortho_scale = 4.68
    scene.render.resolution_x = 1536
    scene.render.resolution_y = 810
    scene.camera.location = (0,-4,0)
    scene.cycles.samples = 12
    scene.render.film_transparent = False
    scene.world.node_tree.nodes.get("Background").inputs["Color"].default_value = (.016,.024,.037,1.)
    for light in scene.objects:
        if light.type == "LIGHT":
            light.location *= 2
            light.data.energy *= 5
            light.data.size *= 1.8
    fitted = [fitted_armor(item) for item in ("tunic","pants")]
    for k in range(2):
        body = reference_mesh(k)
        for j, style in enumerate(SETS):
            obj = B.link(bpy.data.objects.new("Reference",body.copy()))
            obj.location = Vector(((j-1)*1.52,0,-1.12))
            obj.data.materials.append(overlay_material(style))
            if style == "B":
                for mesh in fitted:
                    armor = B.link(bpy.data.objects.new(mesh.name,mesh))
                    armor.location = obj.location
            hood = bpy.data.objects[style+" • hood"]
            # Helmet socket in bind pose, measured by matching head vertices
            # between the body and helmet-space dumps for both body types.
            hood.location = obj.location + Vector((.00031,-.056485,1.86912))
            hood.rotation_euler = (-.00444,0,0)
            hood.hide_render = False
        scene.render.filepath = str(DEST / f"fit{k}.png")
        bpy.ops.render.render(write_still=True)
        B.hide_all_but([])


if __name__ == "__main__":
    main()
