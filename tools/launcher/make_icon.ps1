# Draws the icon of the launcher (a flame and a sword on a dark tile, own drawing) into an .ico with PNG frames.
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\launcher\make_icon.ps1 -Out <file.ico>
param([string]$Out)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase
$xaml = @'
<Viewbox xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation">
  <Canvas Width="64" Height="64">
    <Border Width="64" Height="64" CornerRadius="12" Background="#17130F" BorderBrush="#C9A562" BorderThickness="2.5"/>
    <Path Fill="#B4511D" Data="M32,14 C36,25 49,30 48,43 C47.5,51 40,55 32,55 C24,55 16.5,51 16,43 C15.5,34 22,31 23,23 C27,26 28.5,29 28.5,32 C32.5,27 33,20 32,14 Z"/>
    <Path Fill="#EFD08A" Data="M32,33 C34.5,39 40,41 39.5,47 C39,52 36,54 32,54 C28,54 25,52 24.8,47 C24.5,42 30,40 32,33 Z"/>
    <Path Fill="#EAE3D4" Data="M30.6,17 L33.4,17 L33,50 L32,53 L31,50 Z"/>
    <Path Stroke="#EAE3D4" StrokeThickness="2.6" StrokeStartLineCap="Round" StrokeEndLineCap="Round" Data="M25.5,17 L38.5,17 M32,8.5 L32,16"/>
  </Canvas>
</Viewbox>
'@
$pngs = foreach ($size in 16, 24, 32, 48, 64, 256) {
    $v = [Windows.Markup.XamlReader]::Parse($xaml)
    $v.Width = $size; $v.Height = $size
    $v.Measure((New-Object Windows.Size($size, $size))); $v.Arrange((New-Object Windows.Rect(0, 0, $size, $size))); $v.UpdateLayout()
    $bmp = New-Object Windows.Media.Imaging.RenderTargetBitmap($size, $size, 96, 96, [Windows.Media.PixelFormats]::Pbgra32)
    $bmp.Render($v)
    $enc = New-Object Windows.Media.Imaging.PngBitmapEncoder
    $enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($bmp))
    $ms = New-Object IO.MemoryStream
    $enc.Save($ms)
    [pscustomobject]@{ Size = $size; Data = $ms.ToArray() }
}
$fs = [IO.File]::Create($Out)
$w = New-Object IO.BinaryWriter($fs)
try {
    $w.Write([uint16]0); $w.Write([uint16]1); $w.Write([uint16]$pngs.Count)
    $at = 6 + 16 * $pngs.Count
    foreach ($p in $pngs) {
        $w.Write([byte]($p.Size % 256)); $w.Write([byte]($p.Size % 256)); $w.Write([byte]0); $w.Write([byte]0)
        $w.Write([uint16]1); $w.Write([uint16]32); $w.Write([uint32]$p.Data.Length); $w.Write([uint32]$at)
        $at += $p.Data.Length
    }
    foreach ($p in $pngs) { $w.Write([byte[]]$p.Data) }
} finally { $w.Dispose() }
