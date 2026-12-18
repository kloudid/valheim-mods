"""Build the chosen Bonefather crown in helmet space for the ground and player."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from ashen_throne import ART, E, build_crown

BLEND=HERE/"yagluth"
ASSETS=HERE.parents[1]/"BossSpoils"/"Assets"


def main():
    scene=E.studio()
    BLEND.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp)
        crown,stats=build_crown("B",stage,production=True)
        for kind in ("meshes","textures","icons"):
            dest=ASSETS/kind/"yagluth"
            dest.mkdir(parents=True,exist_ok=True)
            for src in (stage/kind).iterdir():
                shutil.copyfile(src,dest/src.name)
        for node in crown.active_material.node_tree.nodes:
            if node.type=="TEX_IMAGE":
                assert node.image.packed_file
                node.image.filepath=str(ASSETS/"textures"/"yagluth"/Path(node.image.filepath).name)
    scene.render.filepath="//bonefather.png"
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type="NONE"
    for obj in scene.objects:
        if obj.type in ("LIGHT","CAMERA"):
            obj.hide_set(True)
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.shading.color_type="TEXTURE"
            space.overlay.show_overlays=False
            space.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
            space.region_3d.view_location=(0,0,.15)
            space.region_3d.view_distance=.5
            space.region_3d.view_perspective="ORTHO"
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND/"yagluth_items.blend"),compress=True)
    (BLEND/"build_report.json").write_text(json.dumps({ART:stats,"concept":"B","design":"Bonefather"},indent=2)+"\n")


if __name__=="__main__":
    main()
