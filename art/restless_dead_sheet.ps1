# Render the three Bone Swords at matching scale with their inventory icons.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$root=Join-Path $PSScriptRoot 'concepts/bonemass/restless_dead'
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
$sheet=[Drawing.Bitmap]::new(1440,1540)
$g=[Drawing.Graphics]::FromImage($sheet)
$g.SmoothingMode='AntiAlias'
$g.InterpolationMode='HighQualityBicubic'
$g.PixelOffsetMode='HighQuality'
$g.TextRenderingHint='AntiAliasGridFit'
$rect=[Drawing.Rectangle]::new(0,0,$sheet.Width,$sheet.Height)
$bg=[Drawing.Drawing2D.LinearGradientBrush]::new($rect,(Get-Ink '1e322e'),(Get-Ink '0a0f1b'),[single]83)
$g.FillRectangle($bg,$rect)
$bg.Dispose()
$gold='e3be82'
$ivory='fff3d9'
$dim='b6c6be'
# Crossguard and double lozenge
Add-Line 94 43 94 131 $gold 4
foreach($s in -1,1){
    Add-Line 94 40 (94+16*$s) 79 $gold 4
    Add-Line (94+16*$s) 79 94 112 $gold 4
    Add-Line 94 112 (94+34*$s) 93 $gold 4
    Add-Line (94+34*$s) 93 (94+29*$s) 111 $gold 4
    Add-Line 94 121 (94+8*$s) 131 $gold 4
    Add-Line (94+8*$s) 131 94 141 $gold 4
}
Write-Legend 'B O S S   S P O I L S    /    B O N E M A S S' 165 52 20 $gold 'Bahnschrift' $false
Write-Legend 'Bone Sword' 161 111 62 $ivory 'Georgia' $false
Write-Legend 'S W A M P     /     S P I R I T' 1219 105 20 $dim
Add-Line 50 173 1390 173 'a3875b' 2
foreach($x in 493,947){ Add-Line $x 201 $x 1497 '374646' }
for($j=0;$j -lt 3;$j++){
    $x=266+454*$j
    $k=@('A','B','C')[$j]
    $name=@('Graveward','Mirefang','Wispwake')[$j]
    $tint=@('bcdf87','f4ae6e','86e5de')[$j]
    Add-Line ($x-68) 225 ($x-30) 225 $tint
    Add-Line ($x+30) 225 ($x+68) 225 $tint
    Write-Legend $k $x 226 30 $tint
    Write-Legend $name $x 280 45 $ivory 'Georgia'
    Add-Mist $x 832 465 1110 @('779543','b45432','339fbb')[$j]
    Add-Model "$k/renders/bone_sword.png" $x 818 @(1068,1078,1084)[$j]
    Add-Line ($x-163) 1345 ($x+163) 1345 '405050'
    Add-Model "$k/icons/bone_sword.png" $x 1429 128
}
$g.Dispose()
$sheet.Save((Join-Path $root 'comparison.png'),[Drawing.Imaging.ImageFormat]::Png)
$sheet.Dispose()
