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
$version=(Get-Content -Raw instaladores/versao.txt).Trim()
if($version -notmatch '^\d+\.\d+\.\d+$'){throw "versao.txt invalido"}
$cfgPath=(Resolve-Path instaladores/atualizador/atualizacao.json).Path
$cfg=Get-Content -Raw $cfgPath|ConvertFrom-Json
$cfg.versao=$version
[IO.File]::WriteAllText($cfgPath,($cfg|ConvertTo-Json),[Text.UTF8Encoding]::new($false))
Set-Content -LiteralPath dist/publish/package-version.txt -Value $version -Encoding ascii
& $compiler "/DPackageVersion=$version" "/DOutputFile=Instalar_Windows" 'instaladores\mrc.iss'
if($LASTEXITCODE -ne 0){throw "Compilacao Inno Setup falhou"}
$installer=(Resolve-Path dist/installer/Instalar_Windows.exe).Path
$target=Join-Path $env:RUNNER_TEMP "MRC-projetos-instalado"
$fixture=Join-Path $env:LOCALAPPDATA "MRC\dados\fixture-projetos.txt"
New-Item -ItemType Directory -Force (Split-Path $fixture -Parent) | Out-Null
Set-Content $fixture "dados-preservados" -Encoding ascii
function Run-Setup([string]$Exe,[string]$Log,[string[]]$Extra=@(),[bool]$ExpectSuccess=$true,[switch]$Uninstall){
  $logPath=Join-Path $logs $Log
  $arguments=@('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',('/LOG="'+$logPath+'"'))
  if(!$Uninstall){$arguments+=@('/SP-','/NOICONS')}
  $arguments+=$Extra
  $p=Start-Process -FilePath (Resolve-Path $Exe).Path -ArgumentList $arguments -WorkingDirectory $logs -Wait -PassThru
  if(($ExpectSuccess -and $p.ExitCode -ne 0)-or(!$ExpectSuccess -and $p.ExitCode -eq 0)){
    if(Test-Path $logPath){Get-Content $logPath -Tail 35|Write-Host}
    throw "$Log falhou: $($p.ExitCode)"
  }
}
function Confirm-Version([string]$Expected){
  if((Get-ItemProperty -LiteralPath $registry).DisplayVersion -ne $Expected){throw "Versao incorreta"}
  if((Get-Content -Raw $fixture).Trim() -ne "dados-preservados"){throw "Dados alterados"}
}
$old=$null
$oldVersion=$null
try {
  $rel=Invoke-RestMethod "https://api.github.com/repos/$env:GITHUB_REPOSITORY/releases/latest" -Headers @{'User-Agent'='mrc-ci';Authorization="Bearer $env:GH_TOKEN"}
  $tag=$rel.tag_name -replace '^v',''
  if([version]$tag -lt [version]$version){
    $asset=$rel.assets|Where-Object name -eq 'Instalar_Windows.exe'|Select-Object -First 1
    $hashAsset=$rel.assets|Where-Object name -eq 'SHA256.txt'|Select-Object -First 1
    if(!$asset -or !$hashAsset){throw 'Release anterior sem instalador ou SHA256'}
    $old=Join-Path $env:RUNNER_TEMP 'MRC-anterior.exe'
    $hashFile=Join-Path $env:RUNNER_TEMP 'MRC-anterior-SHA256.txt'
    Invoke-WebRequest $asset.browser_download_url -OutFile $old -UseBasicParsing
    Invoke-WebRequest $hashAsset.browser_download_url -OutFile $hashFile -UseBasicParsing
    $expected=[regex]::Match((Get-Content -Raw $hashFile),'[0-9a-fA-F]{64}').Value
    if(!$expected -or (Get-FileHash $old -Algorithm SHA256).Hash -ne $expected){throw 'SHA-256 anterior divergente'}
    $oldVersion=$tag
  }
} catch {
  if($_.Exception.Message -match 'SHA-256'){throw}
  Write-Warning "Release anterior não utilizável: $($_.Exception.Message)"
  $old=$null
}
if(!$old){$old=(Resolve-Path Instalar_Windows.exe).Path;$oldVersion='0.1.3'}
function Tarefa {Get-ScheduledTask -TaskPath '\Douglas Cavasso\' -TaskName 'Atualizar MRC' -ErrorAction SilentlyContinue}
Run-Setup $old "01-versao-anterior.log" @(('/DIR="'+$target+'"'))
Confirm-Version $oldVersion
Run-Setup $installer "02-update.log"
Confirm-Version $version
$task=Tarefa
if(!$task){throw 'Tarefa de atualizacao nao registrada'}
$tipos=@($task.Triggers|ForEach-Object {$_.CimClass.CimClassName})
if('MSFT_TaskDailyTrigger' -notin $tipos -or 'MSFT_TaskLogonTrigger' -notin $tipos){throw "Gatilhos incorretos: $tipos"}
$diario=@($task.Triggers|Where-Object {$_.CimClass.CimClassName -eq 'MSFT_TaskDailyTrigger'})[0]
if([datetime]::Parse([string]$diario.StartBoundary).ToString('HH:mm') -ne '12:30' -or $diario.DaysInterval -ne 1){throw 'Horario da tarefa divergente'}
$task|ConvertTo-Json -Depth 8|Set-Content (Join-Path $logs '02a-tarefa.json')
$atualizador=Join-Path $target '_atualizador\atualizador.ps1'
$travaTeste=New-Object System.Threading.Mutex($false,"Local\Atualizador.DouglasCorreaCavasso.MRC")
if(!$travaTeste.WaitOne(0)){$travaTeste.Dispose();throw 'Trava de teste ocupada'}
try{
  $ocupado=& powershell.exe -NoProfile -ExecutionPolicy Bypass -File $atualizador -SomenteVerificar
  $codigoOcupado=$LASTEXITCODE
  $estadoOcupado=($ocupado|Select-Object -Last 1)|ConvertFrom-Json
  if($codigoOcupado -ne 4 -or $estadoOcupado.estado -ne 'ocupado'){throw 'Consulta concorrente nao informou ocupado'}
  & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $atualizador -Remover
  if($LASTEXITCODE -ne 0 -or (Tarefa)){throw 'Remocao bloqueada pela trava'}
  & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $atualizador -Registrar
  if($LASTEXITCODE -ne 0 -or !(Tarefa)){throw 'Registro bloqueado pela trava'}
  $ocupado|Set-Content (Join-Path $logs '02c-concorrencia.json')
  Write-Host 'OK: concorrencia, remocao e registro da tarefa sob trava'
}finally{$travaTeste.ReleaseMutex();$travaTeste.Dispose()}
$saida=$null;$codigo=-1
for($tentativa=1;$tentativa -le 3;$tentativa++){
  $saida=& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $target '_atualizador\atualizador.ps1') -SomenteVerificar
  $codigo=$LASTEXITCODE
  if($codigo -ne 3 -or ($saida -join ' ') -notmatch '403|429|rate limit|502|503|504|timed out'){break}
  if($tentativa -lt 3){Start-Sleep -Seconds (5*$tentativa)}
}
$saida|Set-Content (Join-Path $logs '02b-atualizador.json')
$estado=($saida|Select-Object -Last 1)|ConvertFrom-Json
if($codigo -ne 0 -or $estado.estado -notin @('ok','sem_release') -or $estado.instalada -ne $version){throw "Atualizador falhou ($codigo): $saida"}
Write-Host "OK: upgrade $oldVersion -> $version, tarefa e consulta ao atualizador"
$env:MRC_SMOKE_PRINT=Join-Path $logs "03-importador-webview2.png"
$p=Start-Process -FilePath (Join-Path $target "MRC.exe") -ArgumentList "--smoke" -PassThru
if(!$p.WaitForExit(120000)){ $p.Kill();throw "Smoke WebView2 expirou"}
if($p.ExitCode -ne 0 -or !(Test-Path $env:MRC_SMOKE_PRINT)){throw "Smoke WebView2 falhou"}
Run-Setup $old "04-downgrade.log" @() $false
Confirm-Version $version
Remove-Item (Join-Path $target 'MRC.exe') -Force
Run-Setup $installer "05-repair.log"
if(!(Test-Path (Join-Path $target 'MRC.exe'))){throw 'Reparo nao restaurou executavel'}
Confirm-Version $version
Run-Setup (Join-Path $target "unins000.exe") "06-uninstall.log" -Uninstall
for($i=0;$i -lt 30 -and ((Test-Path $registry) -or (Tarefa));$i++){Start-Sleep -Seconds 1}
if(Test-Path $registry){throw 'Registro permaneceu'}
if(Tarefa){throw 'Tarefa permaneceu'}
if(Test-Path (Join-Path $target "MRC.exe")){throw "Desinstalacao incompleta"}
if((Get-Content -Raw $fixture).Trim() -ne "dados-preservados"){throw "Perda de dados"}
Get-FileHash $installer -Algorithm SHA256 | Format-List | Out-File (Join-Path $logs "SHA256.txt")
"PASS: MRC $version; upgrade de $oldVersion real, tarefa, concorrencia e atualizador R4, WebView2/importador, reparo, downgrade, desinstalacao e dados preservados." | Set-Content (Join-Path $logs "resultado.txt")
Get-Content (Join-Path $logs 'resultado.txt')
exit 0
