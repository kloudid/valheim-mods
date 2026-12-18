"""Build Widowbite, the Queen's Poison Fang, in SpearCarapace grip space."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hive import E, build_spear, save_scene

BLEND = HERE / "queen"
ASSETS = HERE.parents[1] / "BossSpoils" / "Assets"


def main():
    scene = E.studio()
    BLEND.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        spear, stats = build_spear("A", stage, quick="--quick" in sys.argv, previews=False)
        for kind in ("meshes", "textures", "icons"):
            dest = ASSETS / kind / "queen"
            dest.mkdir(parents=True, exist_ok=True)
            for src in (stage / kind).iterdir():
                shutil.copyfile(src, dest / src.name)
        for node in spear.active_material.node_tree.nodes:
            if node.type == "TEX_IMAGE":
                assert node.image.packed_file
                node.image.filepath = str(ASSETS / "textures" / "queen" / Path(node.image.filepath).name)
    save_scene(scene, BLEND / "queen_items.blend")
    report = {"poison_fang": stats, "concept": "A", "design": "Widowbite"}
    (BLEND / "build_report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
