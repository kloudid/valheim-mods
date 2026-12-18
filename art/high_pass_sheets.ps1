# Compose the Blender fit renders, world models and inventory icons.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$root=Join-Path $PSScriptRoot 'concepts/moder/high_pass'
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
    $width=[int]($size*$img.Width/$img.Height)
    $g.DrawImage($img,[Drawing.Rectangle]::new(($x-$width/2),($y-$size/2),$width,$size))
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
$gold='e7c08b'
$ivory='fff4df'
$blue='bbd1df'
$names='Rimefang','Dreadwing','Aurora'
$tints='a2e4f9','ffb589','8effdd'
function Add-Header($title,$right) {
    $rect=[Drawing.Rectangle]::new(0,0,$sheet.Width,$sheet.Height)
    $bg=[Drawing.Drawing2D.LinearGradientBrush]::new($rect,(Get-Ink '24334b'),(Get-Ink '080f1c'),[single]85)
    $g.FillRectangle($bg,$rect)
    $bg.Dispose()
    $g.SmoothingMode='AntiAlias'
    $g.InterpolationMode='HighQualityBicubic'
    $g.PixelOffsetMode='HighQuality'
    $g.TextRenderingHint='AntiAliasGridFit'
    # Winged lozenge and a mountain ridge.
    foreach($s in -1,1){
        Add-Line 98 49 (98+14*$s) 88 $gold 4
        Add-Line (98+14*$s) 88 98 125 $gold 4
        Add-Line 98 103 (98+42*$s) 49 $gold 4
        Add-Line (98+42*$s) 49 (98+33*$s) 90 $gold 4
        Add-Line (98+33*$s) 90 (98+9*$s) 114 $gold 4
        Add-Line (98+9*$s) 98 (98+37*$s) 72 $gold 3
    }
    Write-Legend 'B O S S   S P O I L S    /    M O D E R' 176 51 21 $gold 'Bahnschrift' $false
    Write-Legend $title 171 111 60 $ivory 'Georgia' $false
    Write-Legend $right 1310 87 21 $blue
    Add-Line 48 165 1512 165 '987e5c' 2
    for($j=0;$j -lt 3;$j++){
        $x=276+504*$j
        $k=@('A','B','C')[$j]
        Add-Line ($x-71) 215 ($x-28) 215 $tints[$j]
        Add-Line ($x+28) 215 ($x+71) 215 $tints[$j]
        Write-Legend $k $x 215 29 $tints[$j]
        Write-Legend $names[$j] $x 268 48 $ivory 'Georgia'
    }
}
function Save-Sheet($file){
    $g.Dispose()
    $sheet.Save((Join-Path $root $file),[Drawing.Imaging.ImageFormat]::Png)
    $sheet.Dispose()
}
$sheet=[Drawing.Bitmap]::new(1560,1650)
$g=[Drawing.Graphics]::FromImage($sheet)
Add-Header 'Dragon armor' 'M O U N T A I N S'
foreach($x in 528,1032){Add-Line $x 202 $x 1610 '39485c'}
for($j=0;$j -lt 3;$j++){
    $x=276+504*$j
    $k=@('A','B','C')[$j]
    Add-Mist $x 718 655 1075 @('6cb2d9','d26c54','378e99')[$j]
    $shadow=[Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(77,2,5,10))
    $g.FillEllipse($shadow,($x-133),1111,266,33)
    $shadow.Dispose()
    Add-Model "$k/renders/worn_0.png" $x 738 920
    Add-Line ($x-202) 1178 ($x+202) 1178 '405064'
    Write-Legend 'D R A G O N   L E A T H E R' $x 1219 17 $tints[$j]
    Add-Model "$k/renders/dragon_leather.png" $x 1361 238
    Add-Line ($x-172) 1498 ($x+172) 1498 '405064'
    $i=0
    foreach($item in 'leather','helmet','tunic','pants'){
        Add-Model "$k/icons/dragon_$item.png" ($x-162+108*$i) 1568 95
        $i++
    }
}
Save-Sheet 'comparison.png'

$sheet=[Drawing.Bitmap]::new(1560,2180)
$g=[Drawing.Graphics]::FromImage($sheet)
Add-Header 'Dragon armor' 'E Q U I P M E N T'
foreach($x in 528,1032){Add-Line $x 202 $x 2130 '39485c'}
for($j=0;$j -lt 3;$j++){
    $x=276+504*$j
    $k=@('A','B','C')[$j]
    for($i=0;$i -lt 4;$i++){
        $y=537+459*$i
        $item=@('leather','helmet','tunic','pants')[$i]
        $label=@('Dragon Leather','Dragon Helmet','Dragon Tunic','Dragon Trousers')[$i]
        Add-Mist $x $y 470 478 @('6cb2d9','d26c54','378e99')[$j]
        Add-Model "$k/renders/dragon_$item.png" $x $y 400
        Write-Legend $label $x ($y+204) 23 $tints[$j]
    }
}
Save-Sheet 'equipment.png'
