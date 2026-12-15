param([string]$Python="python")
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
function Assert-Exit([string]$Stage) { if ($LASTEXITCODE -ne 0) { throw "$Stage falhou ($LASTEXITCODE)" } }
& $Python -c "import sys; assert sys.version_info[:2]==(3,12), 'Use Python 3.12 x64'"
Assert-Exit "Versao Python"
& $Python -m pip install -r desktop/requirements-build.txt
Assert-Exit "Dependencias"
& $Python -m unittest discover -s testes -v
Assert-Exit "Testes"
if ($env:GITHUB_ACTIONS -eq "true" -and $env:RUNNER_ENVIRONMENT -eq "github-hosted") {
    & $Python -m pip install playwright==1.51.0
    Assert-Exit "Playwright"
    & $Python -m playwright install chromium
    Assert-Exit "Chromium"
    & $Python desktop/testar_projetos_browser.py
    Assert-Exit "Navegacao projetos"
}
& $Python desktop/gerar_icone.py
Assert-Exit "Icone"
$argsBuild=@("--noconfirm","--clean","--windowed","--onedir","--name","MRC","--icon","desktop/mrc.ico","--collect-all","webview","--hidden-import","ferramentas.catalogos_mrc","--hidden-import","ferramentas.mrc_duas_levas","--hidden-import","MCR_V4.perfis_recorrentes")
Get-ChildItem APP_V3 -File | Where-Object { $_.Extension -in @(".html",".js",".css",".json") -and $_.Name -ne "dados_projetos.js" } | ForEach-Object { $argsBuild+=@("--add-data","$($_.FullName);APP_V3") }
$argsBuild+=@("--add-data","MEGA_REAL/entradas/real/sorteios.csv;seed","MRC.py")
& $Python -m PyInstaller @argsBuild
Assert-Exit "Build"
$smoke=Join-Path $env:TEMP ("mrc-smoke-"+[guid]::NewGuid()+".json")
$proc=Start-Process -FilePath (Resolve-Path "dist/MRC/MRC.exe") -ArgumentList @("--self-test",('"{0}"' -f $smoke)) -Wait -PassThru
if ($proc.ExitCode -ne 0 -or !(Test-Path $smoke)) { throw "Smoke test do executavel falhou" }
Copy-Item $smoke dist/smoke.json
Remove-Item $smoke
$iscc=(Get-Command ISCC.exe -ErrorAction SilentlyContinue)
if ($iscc) {$compiler=$iscc.Source} else {$compiler=Join-Path $([Environment]::GetFolderPath("ProgramFilesX86")) "Inno Setup 6\ISCC.exe"}
if (!(Test-Path $compiler)) { throw "Inno Setup 6 nao encontrado. Instale-o pelo fornecedor oficial." }
& $compiler "Instalar_MRC.iss"
Assert-Exit "Instalador"
if ($env:GITHUB_ACTIONS -eq "true" -and $env:RUNNER_ENVIRONMENT -eq "github-hosted") {
    & "$PSScriptRoot/desktop/testar_instalador.ps1"
} else {
    @{status="not_tested";reason="Installation test only on isolated GitHub-hosted runner"} | ConvertTo-Json | Set-Content dist/installation-smoke.json -Encoding utf8
}
$kit=Join-Path $PSScriptRoot "dist/Kit_MRC"
New-Item -ItemType Directory -Force $kit | Out-Null
Copy-Item dist/MRC/* $kit -Recurse -Force
Copy-Item dist/Instalar_MRC.exe $kit -Force
Copy-Item dist/installation-smoke.json $kit -Force
Copy-Item dist/smoke.json $kit -Force
Copy-Item desktop/LEIA-ME.txt $kit -Force
$commit=git rev-parse HEAD
& $Python -m pip freeze | Set-Content -Encoding utf8 "$kit/dependencias-build.txt"
@{schema=1;product_id="MRC.Desktop";version="0.1.1";commit="$commit";channel="beta";os="windows";arch="x64";entrypoint="MRC.exe";data_schema=1;min_data_schema=1;signature_ref=$null;health_check="MRC.exe --self-test <arquivo.json>"} | ConvertTo-Json | Set-Content -Encoding utf8 "$kit/manifesto.json"
Get-ChildItem $kit -File -Recurse | Sort-Object FullName | ForEach-Object { "$((Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower())  $($_.FullName.Substring($kit.Length+1).Replace('\','/'))" } | Set-Content -Encoding utf8 "$kit/SHA256SUMS.txt"
Write-Host "Kit pronto em dist/Kit_MRC. Nao mova apenas o EXE: _internal e parte do programa."
