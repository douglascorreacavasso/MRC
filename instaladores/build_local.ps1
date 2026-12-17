# Build local do MRC (usado pelo GERAR_INSTALADOR.bat). Monta dist/publish com MRC.exe,
# o motor Python (MrcBackend) e as bases iniciais. Não roda os testes de CI.
$ErrorActionPreference = 'Stop'
Set-Location (Resolve-Path (Join-Path $PSScriptRoot '..'))
function Check([string]$Etapa) { if ($LASTEXITCODE -ne 0) { throw "$Etapa falhou ($LASTEXITCODE)" } }

$dotnet = Get-Command dotnet -ErrorAction SilentlyContinue
$sdk = if ($dotnet) { (& dotnet --list-sdks 2>$null) -join "`n" } else { '' }
if ($sdk -notmatch '(^|\n)([89]|1\d)\.') {
    $r = Read-Host '.NET SDK 8 (ou mais novo) não encontrado. Instalar agora pelo winget? (S/N)'
    if ($r -notmatch '^[sS]') { throw 'O MRC precisa do .NET SDK 8: https://dotnet.microsoft.com/download/dotnet/8.0' }
    winget install -e --id Microsoft.DotNet.SDK.8 --accept-source-agreements --accept-package-agreements
    $env:PATH = "$env:ProgramFiles\dotnet;$env:PATH"
}

$env:PYTHONPATH = "$PWD\programa;$PWD\programa\motores"
python -m pip install --disable-pip-version-check -q -r instaladores/requirements-local.txt
Check 'Dependências do motor'

& ./instaladores/desktop/gerar_icone.ps1

if (Test-Path dist/publish) { Remove-Item dist/publish -Recurse -Force }
dotnet publish instaladores/desktop/MRC.csproj -c Release -r win-x64 --self-contained true -o dist/publish
Check 'Aplicativo desktop'

python -m PyInstaller --noconfirm --clean --onedir --name MrcBackend --paths programa/ferramentas --paths programa/motores --hidden-import MCR_V4.perfis_recorrentes --distpath dist/backend --workpath dist/backend-work --specpath dist programa/ferramentas/mrc_backend.py
Check 'Motor'

New-Item -ItemType Directory -Force dist/publish/motor, dist/publish/seed | Out-Null
Copy-Item dist/backend/MrcBackend/* dist/publish/motor -Recurse -Force
Copy-Item programa/pesquisas/MEGA_REAL/entradas/real/sorteios.csv dist/publish/seed/
Copy-Item programa/pesquisas/RODADA_CONTINUA_03DEZ/astral_mega_detalhado.csv dist/publish/seed/
Copy-Item programa/pesquisas/ASTRAL_X_MEGA/entrada_astral/astral_mega_tabela.csv dist/publish/seed/
Set-Content -LiteralPath dist/publish/package-version.txt -Value ((Get-Content VERSION -Raw).Trim()) -Encoding ascii
Write-Host 'Build local do MRC concluído: dist/publish'
