# Ashen Throne

[Compare the crowns](compare.html) or open the [three designs in Blender](Ashen%20Throne.blend). The fit renders use local player meshes. Those references stay out of the editable scenes and mod package.

Option B, Bonefather, is the production crown. Its [Blender file](../../../blender/yagluth/yagluth_items.blend) contains a single model in helmet space with packed textures. The ground and equipped crown use the same mesh. The ground light stays on the dropped item.

Run `./art/build_art.ps1 -YagluthOnly` to regenerate the selected model, three texture maps and inventory icon. With both player head dumps present, the builder checks the fit against both. To regenerate all three concepts, run these commands from the project root with Blender 5.3 and the player dumps available.

```powershell
blender -b --factory-startup --python-exit-code 1 -P art/blender/ashen_throne.py
./art/ashen_throne_sheet.ps1
```

The `-bossspoils-yagluth-test` launch option runs the crown checks in a separate local Valheim world.
