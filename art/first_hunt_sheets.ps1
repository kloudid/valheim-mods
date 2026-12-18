# Compose the comparison sheet and inventory strip from the Blender outputs.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$root = Join-Path $PSScriptRoot 'concepts/eikthyr/first_hunt'
function Get-Ink([string]$hex) {
    [Drawing.ColorTranslator]::FromHtml("#$hex")
}
function Write-Label($value,$x,$y,$size,$hex,$fontName='Bahnschrift',$center=$false) {
    $font = [Drawing.Font]::new($fontName,$size,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
    $brush = [Drawing.SolidBrush]::new((Get-Ink $hex))
    $fmt = [Drawing.StringFormat]::new()
    if ($center) { $fmt.Alignment = [Drawing.StringAlignment]::Center }
    $fmt.LineAlignment = [Drawing.StringAlignment]::Center
    $g.DrawString($value,$font,$brush,[Drawing.PointF]::new($x,$y),$fmt)
    $font.Dispose()
    $brush.Dispose()
    $fmt.Dispose()
}
function Add-Rule($x,$y,$x2,$y2,$hex,$width=1) {
    $pen = [Drawing.Pen]::new((Get-Ink $hex),$width)
    $g.DrawLine($pen,[single]$x,[single]$y,[single]$x2,[single]$y2)
    $pen.Dispose()
}
function Add-Emblem($x,$y,$size,$hex) {
    foreach ($s in @(-1,1)) {
        Add-Rule $x $y ($x+$s*$size*.58) ($y-$size*.32) $hex 4
        Add-Rule ($x+$s*$size*.58) ($y-$size*.32) ($x+$s*$size*.69) ($y-$size*.83) $hex 4
        Add-Rule ($x+$s*$size*.58) ($y-$size*.32) ($x+$s*$size) ($y-$size*.53) $hex 4
        Add-Rule ($x+$s*$size) ($y-$size*.53) ($x+$s*$size) ($y-$size*.89) $hex 4
        Add-Rule $x $y ($x+$s*$size*.24) ($y+$size*.32) $hex 4
        Add-Rule ($x+$s*$size*.24) ($y+$size*.32) $x ($y+$size*.76) $hex 4
    }
}
function Add-Asset($path,$x,$y,$size) {
    $img = [Drawing.Image]::FromFile((Join-Path $root $path))
    $g.DrawImage($img,[Drawing.Rectangle]::new(($x-$size/2),($y-$size/2),$size,$size))
    $img.Dispose()
}
function New-Sheet($width,$height) {
    $b = [Drawing.Bitmap]::new($width,$height)
    $ctx = [Drawing.Graphics]::FromImage($b)
    $ctx.SmoothingMode = 'AntiAlias'
    $ctx.InterpolationMode = 'HighQualityBicubic'
    $ctx.PixelOffsetMode = 'HighQuality'
    $ctx.TextRenderingHint = 'AntiAliasGridFit'
    $rect = [Drawing.Rectangle]::new(0,0,$width,$height)
    $bg = [Drawing.Drawing2D.LinearGradientBrush]::new($rect,(Get-Ink '172630'),(Get-Ink '0b1019'),[single]74)
    $ctx.FillRectangle($bg,$rect)
    $bg.Dispose()
    return $b,$ctx
}
$names = 'Hartwood','Stormcrest','Duskveil'
$keys = 'A','B','C'
$accents = 'ecab72','90d8fc','74dcc5'
$pieces = 'hide','hood','tunic','pants'
$labels = 'Leather','Hood','Tunic','Pants'
$board,$g = New-Sheet 1536 2032
Add-Emblem 104 99 47 'dfb97a'
Write-Label 'B O S S   S P O I L S     /     E I K T H Y R' 193 54 21 'dfb97a'
Write-Label 'Mystical Leather' 187 119 71 'f5efde' 'Georgia'
Write-Label 'T H E   F I R S T   H U N T' 1305 105 21 'a9bdc8' 'Bahnschrift' $true
Add-Rule 56 193 1480 193 '987951' 2
for ($j=0;$j -lt 3;$j++) {
    $cx = 424+420*$j
    $set = $keys[$j]
    Write-Label $set $cx 235 29 $accents[$j] 'Bahnschrift' $true
    Write-Label $names[$j] $cx 282 43 'f6efdf' 'Georgia' $true
    for ($i=0;$i -lt 4;$i++) {
        $y = @(508,891,1310,1750)[$i]
        $r = @(324,380,408,416)[$i]
        $path = [Drawing.Drawing2D.GraphicsPath]::new()
        $path.AddEllipse(($cx-208),($y-194),416,388)
        $halo = [Drawing.Drawing2D.PathGradientBrush]::new($path)
        $halo.CenterColor = [Drawing.Color]::FromArgb(61,(Get-Ink $accents[$j]))
        $halo.SurroundColors = @([Drawing.Color]::FromArgb(0,(Get-Ink $accents[$j])))
        $g.FillPath($halo,$path)
        $halo.Dispose()
        $path.Dispose()
        Add-Asset "$set/renders/$($pieces[$i]).png" $cx $y $r
        if ($j -eq 0) {
            Write-Label "0$($i+1)" 57 ($y-25) 22 'dfb97a'
            Write-Label $labels[$i] 54 ($y+20) 36 'f5efde' 'Georgia'
        }
    }
}
foreach ($y in 686,1096,1522) { Add-Rule 56 $y 1480 $y '35414a' }
Add-Rule 56 1972 1480 1972 '987951'
Write-Label 'GROUND MODELS    /    HOODS ALSO SHOWN WHEN EQUIPPED' 56 2000 17 'a9bdc8'
Write-Label 'BLENDER    /    CYCLES' 1263 2000 17 'a9bdc8'
$board.Save((Join-Path $root 'comparison.png'),[Drawing.Imaging.ImageFormat]::Png)
$board.Dispose()
$g.Dispose()
$board,$g = New-Sheet 900 556
Write-Label 'INVENTORY' 34 48 21 'dfb97a'
for ($i=0;$i -lt 4;$i++) {
    Write-Label $labels[$i] (300+$i*164) 48 27 'f5efde' 'Georgia' $true
}
for ($j=0;$j -lt 3;$j++) {
    $y=157+154*$j
    Add-Rule 36 ($y-77) 864 ($y-77) '39484d'
    Write-Label $keys[$j] 34 ($y-21) 23 $accents[$j]
    Write-Label $names[$j] 34 ($y+15) 27 'f5efde' 'Georgia'
    for ($i=0;$i -lt 4;$i++) {
        $suffix = if ($i -eq 0) { '' } else { '_'+$pieces[$i] }
        Add-Asset "$($keys[$j])/icons/mystical_leather$suffix.png" (300+$i*164) $y 128
    }
}
$board.Save((Join-Path $root 'inventory.png'),[Drawing.Imaging.ImageFormat]::Png)
$board.Dispose()
$g.Dispose()
