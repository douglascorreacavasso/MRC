$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Set-Location (Resolve-Path (Join-Path $PSScriptRoot '..'))
if($env:GITHUB_ACTIONS -ne "true" -or $env:RUNNER_ENVIRONMENT -ne "github-hosted"){throw "Somente runner Windows hospedado e isolado."}
$registry='HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\DouglasCorreaCavasso.MRC_is1'
if(Test-Path $registry){throw "Instalacao existente; teste bloqueado."}
$compiler=Join-Path $([Environment]::GetFolderPath("ProgramFilesX86")) "Inno Setup 6\ISCC.exe"
if(!(Test-Path $compiler)){choco install innosetup --no-progress -y;if($LASTEXITCODE -ne 0){throw "Inno Setup indisponivel"}}
$root=(Get-Location).Path
$logs=Join-Path $root "evidencias-installer"
New-Item -ItemType Directory -Force $logs | Out-Null
$version=(Get-Content -Raw VERSION).Trim()
Set-Content -LiteralPath dist/publish/package-version.txt -Value $version -Encoding ascii
& $compiler "/DPackageVersion=$version" "/DOutputFile=Instalar_Windows" 'instaladores\mrc.iss'
if($LASTEXITCODE -ne 0){throw "Compilacao Inno Setup falhou"}
# Versao anterior sintetica (0.0.1) gerada do mesmo pacote: testa atualizacao e bloqueio de downgrade
& $compiler "/DPackageVersion=0.0.1" "/DOutputFile=Anterior_0.0.1" 'instaladores\mrc.iss'
if($LASTEXITCODE -ne 0){throw "Compilacao da versao anterior falhou"}
$installer=(Resolve-Path dist/installer/Instalar_Windows.exe).Path
$target=Join-Path $env:RUNNER_TEMP "MRC-projetos-instalado"
$fixture=Join-Path $env:LOCALAPPDATA "MRC\dados\fixture-projetos.txt"
New-Item -ItemType Directory -Force (Split-Path $fixture -Parent) | Out-Null
Set-Content $fixture "dados-preservados" -Encoding ascii
function Run-Setup([string]$Exe,[string]$Log,[string[]]$Extra=@(),[bool]$ExpectSuccess=$true){
  $arguments=@('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-','/NOICONS',('/LOG="'+(Join-Path $logs $Log)+'"'))+$Extra
  $p=Start-Process -FilePath $Exe -ArgumentList $arguments -Wait -PassThru
  if(($ExpectSuccess -and $p.ExitCode -ne 0)-or(!$ExpectSuccess -and $p.ExitCode -eq 0)){throw "$Log falhou: $($p.ExitCode)"}
}
function Confirm-Version([string]$Expected){
  if((Get-ItemProperty -LiteralPath $registry).DisplayVersion -ne $Expected){throw "Versao incorreta"}
  if((Get-Content -Raw $fixture).Trim() -ne "dados-preservados"){throw "Dados alterados"}
}
$old=(Resolve-Path dist/installer/Anterior_0.0.1.exe).Path
Run-Setup $old "01-versao-anterior.log" @(('/DIR="'+$target+'"'))
Confirm-Version "0.0.1"
Run-Setup $installer "02-update.log"
Confirm-Version $version
$env:MRC_SMOKE_PRINT=Join-Path $logs "03-importador-webview2.png"
$p=Start-Process -FilePath (Join-Path $target "MRC.exe") -ArgumentList "--smoke" -PassThru
if(!$p.WaitForExit(120000)){ $p.Kill();throw "Smoke WebView2 expirou"}
if($p.ExitCode -ne 0 -or !(Test-Path $env:MRC_SMOKE_PRINT)){throw "Smoke WebView2 falhou"}
Run-Setup $old "04-downgrade.log" @() $false
Confirm-Version $version
Run-Setup $installer "05-repair.log"
Confirm-Version $version
Run-Setup (Join-Path $target "unins000.exe") "06-uninstall.log"
if(Test-Path (Join-Path $target "MRC.exe")){throw "Desinstalacao incompleta"}
if((Get-Content -Raw $fixture).Trim() -ne "dados-preservados"){throw "Perda de dados"}
Get-FileHash $installer -Algorithm SHA256 | Format-List | Out-File (Join-Path $logs "SHA256.txt")
"PASS: upgrade de 0.1.3 real, WebView2/importador, reparo, bloqueio downgrade, desinstalacao e fixture preservada." | Set-Content (Join-Path $logs "resultado.txt")
