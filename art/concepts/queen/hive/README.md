# Poison Fang

[Compare the three spears](comparison.png) or [open the concepts in Blender](Hive.blend).

Option A, **Widowbite**, is the production design. The [editable spear](../../../blender/queen/queen_items.blend) has packed textures. The exported mesh is 2.432 m long with the grip at the origin and the tip along Unity −Z. The dropped, equipped and thrown spear all share that mesh.

Run `./art/build_art.ps1 -QueenOnly` from the project root with Blender 5.3 to rebuild the selected mesh, three texture maps and inventory icon. The builder checks geometry, connections, grip size, point and butt positions, and the icon's transparent border.

To regenerate the comparison, run

```powershell
blender -b --factory-startup --python-exit-code 1 -P art/blender/hive.py
./art/hive_sheet.ps1
```

The `-bossspoils-queen-test` launch option runs the drop, combat and upgrade checks in a separate local Valheim world. The screenshots and results are saved to `BossSpoils/dumps/Widowbite*`.
