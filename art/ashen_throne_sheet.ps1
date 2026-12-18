# Compose the fitted crown views, standalone render and 128 px icon.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$root=Join-Path $PSScriptRoot 'concepts/yagluth/ashen_throne'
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
$sheet=[Drawing.Bitmap]::new(1620,1510)
$g=[Drawing.Graphics]::FromImage($sheet)
$g.SmoothingMode='AntiAlias'
$g.InterpolationMode='HighQualityBicubic'
$g.PixelOffsetMode='HighQuality'
$g.TextRenderingHint='AntiAliasGridFit'
$rect=[Drawing.Rectangle]::new(0,0,$sheet.Width,$sheet.Height)
$bg=[Drawing.Drawing2D.LinearGradientBrush]::new($rect,(Get-Ink '271d27'),(Get-Ink '0b101b'),[single]84)
$g.FillRectangle($bg,$rect)
$bg.Dispose()
$gold='efbd7b'
$ivory='fff1d7'
# A crown cut into a double lozenge.
foreach($s in -1,1){
    Add-Line 98 40 (98+17*$s) 85 $gold 4
    Add-Line (98+17*$s) 85 98 110 $gold 4
    Add-Line (98+17*$s) 85 (98+44*$s) 62 $gold 4
    Add-Line (98+44*$s) 62 (98+31*$s) 104 $gold 4
    Add-Line (98+31*$s) 104 98 110 $gold 4
    Add-Line (98+30*$s) 117 98 126 $gold 4
}
Add-Line 98 70 98 87 $gold 4
Write-Legend 'B O S S   S P O I L S    /    T H E   P L A I N S' 182 52 21 $gold 'Bahnschrift' $false
Write-Legend 'Crown of Yagluth' 178 112 64 $ivory 'Georgia' $false
Write-Legend 'B O S S   D R O P     /     H E L M E T' 1359 101 19 'd2c6bd'
Add-Line 50 180 1570 180 '9e7b54' 2
foreach($x in 550,1070){ Add-Line $x 220 $x 1463 '4b3e43' }
for($j=0;$j -lt 3;$j++){
    $x=290+520*$j
    $k=@('A','B','C')[$j]
    $name=@('Coalheart','Bonefather','Veilfire')[$j]
    $tint=@('ffa25e','f3c881','96e9fb')[$j]
    $mist=@('dc6d3d','cd8c49','6e80dc')[$j]
    Add-Line ($x-74) 237 ($x-30) 237 $tint
    Add-Line ($x+30) 237 ($x+74) 237 $tint
    Write-Legend $k $x 238 31 $tint
    Write-Legend $name $x 298 49 $ivory 'Georgia'
    Add-Mist $x 572 578 626 $mist
    Add-Model "$k/renders/worn.png" $x 594 504
    Add-Line ($x-197) 854 ($x+197) 854 '55454c'
    Write-Legend 'C R O W N' $x 900 18 $tint
    Add-Mist $x 1113 475 422 $mist
    Add-Model "$k/renders/yagluth_crown.png" $x 1111 458
    Add-Line ($x-158) 1320 ($x+158) 1320 '55454c'
    Add-Model "$k/icons/yagluth_crown.png" $x 1403 128
}
$g.Dispose()
$sheet.Save((Join-Path $root 'comparison.png'),[Drawing.Imaging.ImageFormat]::Png)
$sheet.Dispose()
