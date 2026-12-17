# Rebuilds every Blender-made asset of the mods and checks the exported meshes.
# (The design concept renders are separate: art/blender/*_concepts.py.)
#
#   ./art/build_art.ps1            full quality (about 2 minutes)
#   ./art/build_art.ps1 -Quick     fast, lower quality bakes for iterating
#   ./art/build_art.ps1 -Worn      also repaint the worn-armor overlays (needs a game dump,
#                                  see BossSpoils/README.md, "For developers")
param(
    [switch]$Quick,
    [switch]$Worn,
    [string]$Blender = $env:BLENDER_EXE,
    [string]$Dumps = $env:BOSSSPOILS_DUMPS
)

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$blenderDir = Join-Path $here 'blender'

if (-not $Blender) {
    $Blender = Get-ChildItem 'C:\Program Files\Blender Foundation' -Filter blender.exe -Recurse -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $Blender -or -not (Test-Path $Blender)) {
    throw 'Blender not found. Install Blender 4.2 or newer, or set BLENDER_EXE.'
}

function Invoke-Blender([string]$script, [string[]]$scriptArgs) {
    $all = @('-b', '--factory-startup', '--python', (Join-Path $blenderDir $script))
    if ($scriptArgs) { $all += '--'; $all += $scriptArgs }
    & $Blender @all
    if ($LASTEXITCODE -ne 0) { throw "$script failed with exit code $LASTEXITCODE" }
}

$itemArgs = @()
if ($Quick) { $itemArgs += '--quick' }
Invoke-Blender 'eikthyr_items.py' $itemArgs
Invoke-Blender 'elder_items.py' $itemArgs
Invoke-Blender 'bonemass_items.py' $itemArgs
Invoke-Blender 'moder_items.py' $itemArgs
Invoke-Blender 'mystical_hood_items.py' $itemArgs
Invoke-Blender 'yagluth_items.py' $itemArgs
Invoke-Blender 'queen_items.py' $itemArgs
Invoke-Blender 'fader_items.py' $itemArgs

if ($Worn) {
    $wornArgs = @()
    if ($Dumps) { $wornArgs += $Dumps }
    Invoke-Blender 'eikthyr_worn.py' $wornArgs
    Invoke-Blender 'moder_worn.py' $wornArgs
}

Invoke-Blender 'verify_vmesh.py' @()
Write-Host 'Art rebuilt and verified.'
