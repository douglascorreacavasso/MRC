$ErrorActionPreference="Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$target=Join-Path $env:TEMP ("MRC-install-test-"+[guid]::NewGuid().ToString("N"))
$installer=(Resolve-Path dist/Instalar_MRC.exe).Path
$smoke=Join-Path $env:TEMP ("MRC-install-smoke-"+[guid]::NewGuid().ToString("N")+".json")
$sentinel=Join-Path $target "user-data-test.txt"
function Run-Checked([string]$Exe,[string[]]$Arguments,[string]$Label) {
    $proc=Start-Process -FilePath $Exe -ArgumentList $Arguments -Wait -PassThru
    if ($proc.ExitCode -ne 0) {throw "$Label falhou: $($proc.ExitCode)"}
}
try {
    $options=@("/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART",('/DIR="{0}"' -f $target),"/LANG=ptbr","/TASKS=",'/LOG="'+(Join-Path $PWD "dist/install-clean.log")+'"')
    Run-Checked $installer $options "Instalacao limpa"
    $exe=Join-Path $target "MRC.exe"
    if (!(Test-Path $exe)) {throw "Executavel instalado ausente"}
    Run-Checked $exe @("--self-test",('"{0}"' -f $smoke)) "Smoke do aplicativo instalado"
    if (!(Test-Path $smoke)) {throw "Resultado do smoke ausente"}
    "dados-de-teste" | Set-Content $sentinel -Encoding utf8
    Run-Checked $installer $options "Reinstalacao mesma versao"
    if ((Get-Content $sentinel -Raw).Trim() -ne "dados-de-teste") {throw "Reinstalacao alterou arquivo de usuario"}
    $uninstaller=Join-Path $target "unins000.exe"
    if (!(Test-Path $uninstaller)) {throw "Desinstalador ausente"}
    Run-Checked $uninstaller @("/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART") "Desinstalacao"
    if (Test-Path $exe) {throw "Executavel ainda presente"}
    if (!(Test-Path $sentinel) -or (Get-Content $sentinel -Raw).Trim() -ne "dados-de-teste") {throw "Desinstalacao removeu arquivo de usuario"}
    @{status="ok";platform="Windows x64";clean_install=$true;installed_smoke=$true;reinstall_same_version=$true;uninstall=$true;sentinel_preserved=$true;limitations="no GUI, no historical upgrade, synthetic sentinel only"} | ConvertTo-Json | Set-Content dist/installation-smoke.json -Encoding utf8
} finally {
    Remove-Item $smoke -Force -ErrorAction SilentlyContinue
    # Exclusivamente o diretório temporário criado para este teste.
    if (Test-Path $target) {Remove-Item $target -Recurse -Force -ErrorAction SilentlyContinue}
}
