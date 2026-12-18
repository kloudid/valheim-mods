$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$root=Join-Path $PSScriptRoot 'concepts/fader/cinder_court'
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
$sheet=[Drawing.Bitmap]::new(1920,1350)
$g=[Drawing.Graphics]::FromImage($sheet)
$g.Clear((Get-Ink '0c1516'))
$g.SmoothingMode='AntiAlias'
$g.InterpolationMode='HighQualityBicubic'
$g.TextRenderingHint='AntiAliasGridFit'
Add-Mist 960 300 2150 1350 '39564c'
Write-Legend 'B O S S   S P O I L S     /     F A D E R' 960 43 21 'd4c7a1'
Write-Legend 'Emerald Flame Staff' 960 103 66 'fff5dd' 'Georgia'
Add-Line 48 167 1872 167 '897355'
foreach($x in 650,1270){Add-Line $x 195 $x 1315 '3e5149'}
foreach($i in 0..2){
    $x=340+620*$i
    $letter=@('A','B','C')[$i]
    $name=@('Cindermaw','Pyrewheel','Wyrmspire')[$i]
    $color=@('ffbf89','ffd97a','86ffda')[$i]
    $mist=@('a76742','ad8036','309590')[$i]
    $caption=@('Horned skull and emerald fire','Gold sun wheel and cut emerald','Jade wings and a silver crest')[$i]
    Add-Mist ($x+51) 635 560 1050 $mist
    Add-Mist ($x-180) 735 235 1210 '958a73'
    Write-Legend "$letter   /   $name" $x 220 39 $color 'Georgia'
    Write-Legend $caption $x 265 23 'dedbd4'
    Add-Model "$letter/renders/emerald_flame_staff.png" ($x-185) 786 1030
    Add-Model "$letter/renders/detail.png" ($x+103) 670 691
    Add-Line ($x-54) 1016 ($x+260) 1016 '897355' 2
    Add-Model "$letter/icons/emerald_flame_staff.png" ($x+103) 1130 155
    Write-Legend 'I N V E N T O R Y' ($x+103) 1241 17 'b8cfc6'
}
Add-Line 48 1310 1872 1310 '897355'
$g.Dispose()
$sheet.Save((Join-Path $root 'comparison.png'),[Drawing.Imaging.ImageFormat]::Png)
$sheet.Dispose()
