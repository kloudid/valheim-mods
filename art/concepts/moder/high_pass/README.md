# High Pass

[Compare the three sets](compare.html) or view [worn armor](comparison.png) and [individual pieces](equipment.png). A is Rimefang, B is Dreadwing and C is Aurora.

[High Pass.blend](High%20Pass.blend) contains the twelve original models and their packed materials. The neutral figures in the previews are local fit references and are excluded from the scene. The worn previews use the exported tunic and trouser meshes in the bind pose.

Rimefang was selected. The [production scene](../../../blender/moder/rimefang/Rimefang.blend) has a slimmer tunic. Use `./art/build_art.ps1 -ModerOnly -Worn` to rebuild it and verify both player fits. The tunic and trousers share Stormcrest's skinning code. The helmet uses the same mesh on the ground and at the head socket.

To regenerate from the repository root with Blender 5.3, use the local player dumps described in the Boss Spoils documentation. Set BOSSSPOILS_DUMPS if needed.

```powershell
blender -b --factory-startup --python-exit-code 1 -P art/blender/high_pass.py
./art/high_pass_sheets.ps1
```

For small proof renders, append `-- --quick` to the Blender command. Proofs go to `dist/HighPass`. Neither mode writes to the installed mod.
