# Old Growth

[Compare all three pairs](comparison.png) · [Open the packed Blender scene](Old%20Growth.blend)

Each collection contains one Roots drop and one Rootbound Mace. Use Material Preview or Rendered mode to inspect the carved surfaces and glowing sap. Option A was selected. The [production version](../../../blender/elder/thornheart/Thornheart.blend) has darker bark, weathered bronze, crossed bindings and subtler sap. Rebuild it with `./art/build_art.ps1 -ElderOnly`.

| Option | Roots | Rootbound Mace |
|---|---|---|
| A · Thornheart | [Torn wood, fresh leaves and sap](A/renders/elder_roots.png) | [Twisted burl with two rows of thorns](A/renders/rootbound_mace.png) |
| B · The Warden | [A face in a five-rooted stump](B/renders/elder_roots.png) | [A bronze mask between broad striking flanges](B/renders/rootbound_mace.png) |
| C · Moonseed | [A luminous seed held in pale roots](C/renders/elder_roots.png) | [A seed caged in silver-blue tines and curved wood](C/renders/rootbound_mace.png) |

The renders use Blender lighting and show each item at a readable size. The exported weapons are 1.028–1.046 m long. Their grips are centered on the hand socket, along Unity +Z. The Roots lie face up in the game exports.

Each item has a mesh, 256 px albedo, normal and emission maps and a transparent 128 px icon. The option folders mirror the filenames under `BossSpoils/Assets/{meshes,textures,icons}/elder`. The separate Rooted effect icon and gameplay settings are unchanged.

## Rebuild in Blender 5.3

Run from the project root. The first command regenerates this folder's artwork, so save hand edits separately. Add `-- --quick` for low-resolution proofs in `dist/ElderProofs`.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
& $blender -b --factory-startup --python-exit-code 1 -P art/blender/old_growth.py
./art/old_growth_sheet.ps1
& $blender -b --factory-startup 'art/concepts/elder/old_growth/Old Growth.blend' --python-exit-code 1 -P art/blender/old_growth_check.py
```
