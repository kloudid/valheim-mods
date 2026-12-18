# Emerald Flame Staff

[Compare the designs](comparison.png) or open [Cinder Court in Blender](Cinder%20Court.blend).

- **A · Cindermaw** has a dragon skull with a green fire between its horns.
- **B · Pyrewheel** holds a faceted emerald in a gold solar wheel.
- **C · Wyrmspire** wraps jade and silver wings around a tapered flame.

Each directory contains a mesh, three pixel texture maps, a transparent 128 px icon and renders. The models keep the grip at the origin, the pommel at −0.90 m, and the flame around +0.91 m on the exported Z axis to line up with the existing staff effects. The comparison shows the emissive materials in Blender. Valheim adds moving flame and embers in game.

The released staff uses option A, **Cindermaw**. Run `./art/build_art.ps1 -FaderOnly` to regenerate the game assets and [editable staff](../../../blender/fader/fader_items.blend). Launch Valheim with `-bossspoils-fader-test` to check the drop, model, spell and upgrade in a separate local world.

Regenerate the three concepts with Blender 5.3 and PowerShell from the repository root.

```powershell
blender -b --factory-startup --python-exit-code 1 -P art/blender/cinder_court.py
./art/cinder_court_sheet.ps1
```
