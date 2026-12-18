# Rebuilds every Blender-made asset of the mods and checks the exported meshes.
# (The design concept renders are separate: art/blender/*_concepts.py.)
#
#   ./art/build_art.ps1            full quality (about 2 minutes)
#   ./art/build_art.ps1 -Quick     fast, lower quality bakes for iterating
#   ./art/build_art.ps1 -EikthyrOnly     build and verify just Stormcrest
#   ./art/build_art.ps1 -ElderOnly      build and verify just Thornheart
#   ./art/build_art.ps1 -BoneSwordOnly  build and verify just Graveward
#   ./art/build_art.ps1 -ModerOnly -Worn  build Rimefang and verify both player fits
#   ./art/build_art.ps1 -YagluthOnly     build and verify just Bonefather
#   ./art/build_art.ps1 -QueenOnly       build and verify just Widowbite
#   ./art/build_art.ps1 -FaderOnly       build and verify just Cindermaw
#   ./art/build_art.ps1 -Worn      also repaint the worn-armor overlays (needs a game dump,
#                                  see BossSpoils/README.md, "For developers")
param(
    [switch]$Quick,
    [switch]$Worn,
    [switch]$EikthyrOnly,
    [switch]$ElderOnly,
    [switch]$BoneSwordOnly,
    [switch]$ModerOnly,
    [switch]$YagluthOnly,
    [switch]$QueenOnly,
    [switch]$FaderOnly,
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
    throw 'Blender not found. Install Blender 5.3 or set BLENDER_EXE.'
}

function Invoke-Blender([string]$script, [string[]]$scriptArgs) {
    $all = @('-b', '--factory-startup', '--python-exit-code', '1', '--python', (Join-Path $blenderDir $script))
    if ($scriptArgs) { $all += '--'; $all += $scriptArgs }
    & $Blender @all
    if ($LASTEXITCODE -ne 0) { throw "$script failed with exit code $LASTEXITCODE" }
}

$itemArgs = @()
if ($Quick) { $itemArgs += '--quick' }
if ($FaderOnly) {
    Invoke-Blender 'fader_items.py' $itemArgs
    return
}
if ($QueenOnly) {
    Invoke-Blender 'queen_items.py' $itemArgs
    return
}
if ($BoneSwordOnly) {
    Invoke-Blender 'bonemass_items.py' @('--sword-only')
    return
}
if ($ElderOnly) {
    Invoke-Blender 'old_growth.py' ($itemArgs + @('--thornheart'))
    return
}
$stormArgs = $itemArgs + @('--stormcrest')
$dragonArgs = @('--rimefang')
if ($Worn) { $dragonArgs += '--worn' }
if ($Worn) { $stormArgs += '--worn' }
$previousDumps = $env:BOSSSPOILS_DUMPS
try {
    if ($Dumps) { $env:BOSSSPOILS_DUMPS = $Dumps }
    if ($YagluthOnly) {
        Invoke-Blender 'yagluth_items.py' @()
        return
    }
    if (-not $ModerOnly -and -not $EikthyrOnly) { Invoke-Blender 'yagluth_items.py' @() }
    if (-not $ModerOnly) { Invoke-Blender 'first_hunt.py' $stormArgs }
    if (-not $EikthyrOnly) { Invoke-Blender 'high_pass.py' $dragonArgs }
} finally {
    $env:BOSSSPOILS_DUMPS = $previousDumps
}
if ($ModerOnly) { return }
if ($EikthyrOnly) {
    Invoke-Blender 'verify_vmesh.py' @((Join-Path $here '../BossSpoils/Assets/meshes/eikthyr'))
    return
}
Invoke-Blender 'old_growth.py' @('--thornheart')
Invoke-Blender 'bonemass_items.py' $itemArgs
Invoke-Blender 'queen_items.py' $itemArgs
Invoke-Blender 'fader_items.py' $itemArgs

Invoke-Blender 'verify_vmesh.py' @()
Write-Host 'Art rebuilt and verified.'
