$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Set-Location (Resolve-Path (Join-Path $PSScriptRoot '..'))
$compiler = Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'
if (-not (Test-Path $compiler)) {
  choco install innosetup --no-progress -y
  if ($LASTEXITCODE -ne 0) { throw 'Inno Setup unavailable' }
}
if (-not (Test-Path $compiler)) { throw 'ISCC missing' }
$root = (Get-Location).Path
$payload = Join-Path $root 'dist\publish'
$logs = Join-Path $root 'evidencias-installer'
New-Item -ItemType Directory -Force $logs | Out-Null
function Build-Setup([string]$Version, [string]$Name) {
  Set-Content -LiteralPath (Join-Path $payload 'package-version.txt') -Value $Version -Encoding ascii
  & $compiler "/DPackageVersion=$Version" "/DOutputFile=$Name" 'instaladores\mrc.iss' | Out-Host
  if ($LASTEXITCODE -ne 0) { throw "ISCC failed: $Version" }
  $file = Join-Path $root "dist\installer\$Name.exe"
  if (-not (Test-Path $file)) { throw "Missing installer: $file" }
  return $file
}
function Invoke-Setup([string]$Exe, [string]$Log, [string[]]$Extra = @(), [bool]$Success = $true) {
  $arguments = @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-','/NOICONS',('/LOG="' + (Join-Path $logs $Log) + '"')) + $Extra
  $p = Start-Process -FilePath $Exe -ArgumentList $arguments -Wait -PassThru
  if ($Success -and $p.ExitCode -ne 0) { throw "Failed: $Log ($($p.ExitCode))" }
  if (-not $Success -and $p.ExitCode -eq 0) { throw "Unexpected success: $Log" }
}
function Confirm-Version([string]$Expected) {
  $r = Get-ItemProperty -LiteralPath 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\DouglasCorreaCavasso.MRC_is1'
  if ($r.DisplayVersion -ne $Expected) { throw 'Registry version mismatch' }
  if ((Get-Content -Raw (Join-Path $target 'package-version.txt')).Trim() -ne $Expected) { throw 'Payload version mismatch' }
  if (-not (Test-Path (Join-Path $target 'MRC.exe'))) { throw 'Missing executable' }
  if ((Get-Content -Raw $fixture).Trim() -ne 'PTSA fixture') { throw 'Data lost' }
}
function Smoke {
  $p = Start-Process -FilePath (Join-Path $target 'MRC.exe') -ArgumentList '--smoke' -PassThru
  if (-not $p.WaitForExit(90000)) { $p.Kill(); throw 'Window smoke timeout' }
  if ($p.ExitCode -ne 0) { throw "Window smoke failed: $($p.ExitCode)" }
}
$old = Build-Setup '0.1.0' 'MRC-baseline-fixture'
$new = Build-Setup '0.1.1' 'Instalar_Windows'
$target = Join-Path $env:RUNNER_TEMP 'MRC teste instalado'
$data = Join-Path $env:LOCALAPPDATA 'MRC\dados'
New-Item -ItemType Directory -Force $data | Out-Null
$fixture = Join-Path $data 'ptsa-fixture.txt'
Set-Content -LiteralPath $fixture -Value 'PTSA fixture'
Invoke-Setup $old '01-install.log' @(('/DIR="' + $target + '"'))
Confirm-Version '0.1.0'
Smoke
Invoke-Setup $new '02-update.log'
Confirm-Version '0.1.1'
Remove-Item -LiteralPath (Join-Path $target 'package-version.txt')
Invoke-Setup $new '03-repair.log'
Confirm-Version '0.1.1'
Invoke-Setup $old '04-downgrade.log' @() $false
Confirm-Version '0.1.1'
Smoke
Invoke-Setup (Join-Path $target 'unins000.exe') '05-uninstall.log'
if (Test-Path (Join-Path $target 'MRC.exe')) { throw 'Uninstall left app' }
if ((Get-Content -Raw $fixture).Trim() -ne 'PTSA fixture') { throw 'Uninstall removed data' }
$hash = Get-FileHash -Algorithm SHA256 -LiteralPath $new
$hash | Format-List | Out-File (Join-Path $logs 'SHA256.txt')
'PASS: install; actual window and study; upgrade; repair; downgrade refusal; uninstall; local data fixture.' | Set-Content (Join-Path $logs 'resultado.txt')
