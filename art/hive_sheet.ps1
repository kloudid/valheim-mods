$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$root=Join-Path $PSScriptRoot 'concepts/queen/hive'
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
$sheet=[Drawing.Bitmap]::new(1590,1370)
$g=[Drawing.Graphics]::FromImage($sheet)
$g.Clear((Get-Ink '11101b'))
$g.SmoothingMode='AntiAlias'
$g.InterpolationMode='HighQualityBicubic'
$g.TextRenderingHint='AntiAliasGridFit'
Add-Mist 790 300 1850 1210 '463355'
Write-Legend 'B O S S   S P O I L S     /     T H E   Q U E E N' 795 43 21 'd4c7a1'
Write-Legend 'Poison Fang' 795 103 66 'fff5dd' 'Georgia'
Add-Line 48 167 1542 167 '897355'
foreach($x in 540,1050){Add-Line $x 195 $x 1315 '494050'}
foreach($i in 0..2){
    $x=285+510*$i
    $letter=@('A','B','C')[$i]
    $name=@('Widowbite','Broodthorn','Mistglass')[$i]
    $color=@('c5f683','ffae67','86ffda')[$i]
    $mist=@('ac74b2','c46435','44b7a3')[$i]
    $caption=@('Ivory jaws and a venom eye','Serrated copper-red shell','Jade blade and swept silver fins')[$i]
    Add-Mist ($x+51) 714 495 1050 $mist
    Add-Mist ($x-156) 735 145 1210 'a897b0'
    Write-Legend "$letter   /   $name" $x 220 39 $color 'Georgia'
    Write-Legend $caption $x 265 23 'd7cfd7'
    Add-Model "$letter/renders/poison_fang.png" ($x-155) 795 1100
    Add-Model "$letter/renders/detail.png" ($x+58) 688 820
    Add-Line ($x-78) 1098 ($x+194) 1098 '79667d' 2
    Add-Model "$letter/icons/poison_fang.png" ($x+58) 1192 128
    Write-Legend 'I N V E N T O R Y' ($x+58) 1291 17 'c1b6c4'
}
Add-Line 48 1330 1542 1330 '897355'
$g.Dispose()
$sheet.Save((Join-Path $root 'comparison.png'),[Drawing.Imaging.ImageFormat]::Png)
$sheet.Dispose()
