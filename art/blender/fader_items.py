"""Build Cindermaw, Fader's Emerald Flame Staff, in StaffFireball grip space."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cinder_court import E, build_staff, save_scene

BLEND = HERE / "fader"
ASSETS = HERE.parents[1] / "BossSpoils" / "Assets"


def main():
    scene = E.studio()
    BLEND.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        staff, stats = build_staff("A", stage, quick="--quick" in sys.argv, previews=False)
        for kind in ("meshes", "textures", "icons"):
            dest = ASSETS / kind / "fader"
            dest.mkdir(parents=True, exist_ok=True)
            for src in (stage / kind).iterdir():
                shutil.copyfile(src, dest / src.name)
        for node in staff.active_material.node_tree.nodes:
            if node.type == "TEX_IMAGE":
                assert node.image.packed_file
                node.image.filepath = str(ASSETS / "textures" / "fader" / Path(node.image.filepath).name)
    save_scene(scene, BLEND / "fader_items.blend")
    report = {"emerald_flame_staff": stats, "concept": "A", "design": "Cindermaw"}
    (BLEND / "build_report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
