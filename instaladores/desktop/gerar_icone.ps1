Add-Type -AssemblyName System.Drawing
$bmp = [System.Drawing.Bitmap]::new(48,48)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.Clear([System.Drawing.Color]::FromArgb(10,25,39))
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$brush = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(83,230,255))
$pen = [System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(95,244,174),3)
$g.DrawLines($pen,[System.Drawing.Point[]]@([System.Drawing.Point]::new(9,36),[System.Drawing.Point]::new(19,12),[System.Drawing.Point]::new(29,27),[System.Drawing.Point]::new(39,9)))
foreach($x in 9,19,29,39){foreach($y in 9,19,29,39){$g.FillEllipse($brush,$x-2,$y-2,5,5)}}
$ms = [System.IO.MemoryStream]::new()
$bmp.Save($ms,[System.Drawing.Imaging.ImageFormat]::Png)
$bytes = $ms.ToArray()
[System.IO.File]::WriteAllBytes((Join-Path $PSScriptRoot "../../programa/interface/mrc-logo.png"),$bytes)
$target = Join-Path $PSScriptRoot 'MRC.ico'
$writer = [System.IO.BinaryWriter]::new([System.IO.File]::Create($target))
try {
  $writer.Write([uint16]0); $writer.Write([uint16]1); $writer.Write([uint16]1)
  $writer.Write([byte]48); $writer.Write([byte]48); $writer.Write([byte]0); $writer.Write([byte]0)
  $writer.Write([uint16]1); $writer.Write([uint16]32); $writer.Write([uint32]$bytes.Length); $writer.Write([uint32]22)
  $writer.Write($bytes)
} finally { $writer.Dispose(); $ms.Dispose(); $pen.Dispose(); $brush.Dispose(); $g.Dispose(); $bmp.Dispose() }
