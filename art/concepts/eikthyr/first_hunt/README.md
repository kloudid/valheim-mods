# The First Hunt

[Compare the models](comparison.png) · [Check inventory icons at 128 px](inventory.png) · [Open the packed Blender scene](First%20Hunt.blend)

Boss Spoils uses **B · Stormcrest** for all four items. The other designs remain available for comparison.

| Piece | A · Hartwood | B · Stormcrest | C · Duskveil |
|---|---|---|---|
| Mystical Leather | Splayed, spotted pelt | Strapped roll | Folded bundle with bone toggles |
| Hood | Short forked antlers | Wide antlers and an open neckline | Swept crest and face wrap |
| Tunic | Laced chest and tawny fur | Layered shoulders and stag rune | Single shoulder guard and split sash |
| Pants | Cord bindings | Plated knees and fur cuffs | Wrapped shins and thigh pouch |

## How to read the previews

Each collection contains editable low-poly meshes. The Stormcrest hood has a softly raised brow, pale antlers and a plain back that curves into the collar. Switch to Material Preview or Rendered mode for the normal and emission maps. Cycles renders use nearest sampling, AgX and a light bloom. Valheim uses its own shaders and filtering.

The hood uses the same geometry on the ground and on the head. At equip time, `StormcrestHood` weights the lower edge to Spine2 and the upper part to the helmet mount. Keep the cheek edges open and check the turn previews from `-bossspoils-eikthyr-test` after any changes to the neckline.

The other three ground exports lie face up. For Stormcrest, the fit previews also load the two skinned meshes from the production assets. The painted overlays serve as a lining beneath those meshes. Hartwood and Duskveil still use overlay previews alone for the tunic and pants. The local previews use the bind pose and omit hair, beards and the game's final dye blend.

## Implementation

Each option directory keeps the mod filenames. For a chosen piece, keep its mesh, icon and three texture maps together. Tunic and pants also need their respective `*_body_overlay.png`. The corresponding destinations are `BossSpoils/Assets/{meshes,icons,textures}/eikthyr`. The existing status effect icon is separate. Use `./art/build_art.ps1 -EikthyrOnly -Worn` to regenerate the production files directly without rewriting the comparison scene.

## Rebuild on Windows

Run from the repository root with Blender 5.3. Set `BOSSSPOILS_DUMPS` to the local Boss Spoils reference folder if it differs from the default in `eikthyr_worn.py`. Use the mod's `bossspoils_dump` command to refresh the two head references, body layouts and leather masks. Rebuilding replaces this folder's generated artwork, including the Blender file. Save hand edits separately.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
& $blender -b --factory-startup --python-exit-code 1 -P art/blender/first_hunt.py
./art/first_hunt_sheets.ps1
& $blender -b --factory-startup 'art/concepts/eikthyr/first_hunt/First Hunt.blend' --python-exit-code 1 -P art/blender/first_hunt_fit.py
```

The last command checks the packed scene, exported triangles, icon borders and static hood fits. It writes local reference previews under `dist/first_hunt/` and never saves the reference bodies into the Blender file.
