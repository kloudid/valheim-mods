# Compose the six rendered assets and their actual icons into a selection sheet.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$root=Join-Path $PSScriptRoot 'concepts/elder/old_growth'
function Get-Ink($hex){ [Drawing.ColorTranslator]::FromHtml("#$hex") }
function Write-Legend($msg,$x,$y,$size,$color,$face='Bahnschrift',$center=$true){
    $font=[Drawing.Font]::new($face,$size,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
    $ink=[Drawing.SolidBrush]::new((Get-Ink $color))
    $fmt=[Drawing.StringFormat]::new()
    if($center){$fmt.Alignment='Center'}
    $fmt.LineAlignment='Center'
    $g.DrawString($msg,$font,$ink,[Drawing.PointF]::new($x,$y),$fmt)
    $font.Dispose()
    $ink.Dispose()
    $fmt.Dispose()
}
function Add-Line($x,$y,$u,$v,$color='425451',$weight=1){
    $pen=[Drawing.Pen]::new((Get-Ink $color),$weight)
    $g.DrawLine($pen,[single]$x,[single]$y,[single]$u,[single]$v)
    $pen.Dispose()
}
function Add-Model($path,$x,$y,$size){
    $img=[Drawing.Image]::FromFile((Join-Path $root $path))
    $g.DrawImage($img,[Drawing.Rectangle]::new(($x-$size/2),($y-$size/2),$size,$size))
    $img.Dispose()
}
function Add-Mist($x,$y,$w,$h,$color){
    $path=[Drawing.Drawing2D.GraphicsPath]::new()
    $path.AddEllipse(($x-$w/2),($y-$h/2),$w,$h)
    $brush=[Drawing.Drawing2D.PathGradientBrush]::new($path)
    $brush.CenterColor=[Drawing.Color]::FromArgb(47,(Get-Ink $color))
    $brush.SurroundColors=@([Drawing.Color]::FromArgb(0,(Get-Ink $color)))
    $g.FillPath($brush,$path)
    $brush.Dispose()
    $path.Dispose()
}
$sheet=[Drawing.Bitmap]::new(1440,1640)
$g=[Drawing.Graphics]::FromImage($sheet)
$g.SmoothingMode='AntiAlias'
$g.InterpolationMode='HighQualityBicubic'
$g.PixelOffsetMode='HighQuality'
$g.TextRenderingHint='AntiAliasGridFit'
$rect=[Drawing.Rectangle]::new(0,0,1440,1640)
$bg=[Drawing.Drawing2D.LinearGradientBrush]::new($rect,(Get-Ink '192f2c'),(Get-Ink '090f17'),[single]83)
$g.FillRectangle($bg,$rect)
$bg.Dispose()
$gold='e3be82'
$ivory='fff3d9'
$dim='b3c9ba'
# Branching rune with mirrored roots.
Add-Line 95 49 95 142 $gold 4
foreach($s in -1,1){
    foreach($v in -1,1){
        Add-Line 95 93 (95+24*$s) (93+19*$v) $gold 4
        Add-Line (95+24*$s) (93+19*$v) (95+24*$s) (93+36*$v) $gold 4
        Add-Line (95+24*$s) (93+19*$v) (95+42*$s) (93+25*$v) $gold 4
    }
}
Write-Legend 'B O S S   S P O I L S    /    T H E   E L D E R' 168 55 20 $gold 'Bahnschrift' $false
Write-Legend 'Roots & Rootbound Mace' 162 120 61 $ivory 'Georgia' $false
Write-Legend 'B L A C K   F O R E S T' 1240 107 20 $dim
Add-Line 50 185 1390 185 'a3875b' 2
foreach($x in 493,947){ Add-Line $x 217 $x 1596 '344a46' }
$accents='ecaf66','8fe2a1','81e5ec'
for($j=0;$j -lt 3;$j++){
    $x=266+454*$j
    $k=@('A','B','C')[$j]
    $name=@('Thornheart','The Warden','Moonseed')[$j]
    $tint=$accents[$j]
    Add-Line ($x-70) 242 ($x-30) 242 $tint
    Add-Line ($x+30) 242 ($x+70) 242 $tint
    Write-Legend $k $x 243 30 $tint
    Write-Legend $name $x 303 48 $ivory 'Georgia'
    Add-Mist $x 521 432 404 $tint
    Add-Model "$k/renders/elder_roots.png" $x 521 @(368,304,306)[$j]
    Add-Line ($x-145) 700 ($x-76) 700
    Add-Line ($x+76) 700 ($x+145) 700
    Write-Legend 'R O O T S' $x 701 19 $dim
    Add-Mist ($x+57) 905 470 560 $tint
    Add-Model "$k/renders/rootbound_mace.png" $x 1057 656
    Write-Legend 'R O O T B O U N D   M A C E' $x 1410 19 $dim
    Add-Line ($x-195) 1453 ($x+195) 1453
    Add-Model "$k/icons/elder_roots.png" ($x-86) 1536 128
    Add-Model "$k/icons/rootbound_mace.png" ($x+86) 1536 128
}
$sheet.Save((Join-Path $root 'comparison.png'),[Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$sheet.Dispose()
