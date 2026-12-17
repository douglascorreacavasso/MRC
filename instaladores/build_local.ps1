# Build local do MRC (usado pelo GERAR_INSTALADOR.bat). Monta dist/publish com MRC.exe,
# o motor Python (MrcBackend) e as bases iniciais. Não roda os testes de CI.
$ErrorActionPreference = 'Stop'
Set-Location (Resolve-Path (Join-Path $PSScriptRoot '..'))
function Check([string]$Etapa) { if ($LASTEXITCODE -ne 0) { throw "$Etapa falhou ($LASTEXITCODE)" } }

# O .NET SDK 8 é instalado automaticamente pelo GERAR_INSTALADOR.bat ("requisitos": ["dotnet8"]).
if (-not (Get-Command dotnet -ErrorAction SilentlyContinue)) { throw '.NET SDK 8 ausente. Rode pelo GERAR_INSTALADOR.bat, que instala sozinho.' }

$env:PYTHONPATH = "$PWD\programa;$PWD\programa\motores"
python -m pip install --disable-pip-version-check -q -r instaladores/requirements-local.txt
Check 'Dependências do motor'

& ./instaladores/desktop/gerar_icone.ps1

if (Test-Path dist/publish) { Remove-Item dist/publish -Recurse -Force }
dotnet publish instaladores/desktop/MRC.csproj -c Release -r win-x64 --self-contained true -o dist/publish
Check 'Aplicativo desktop'

python -m PyInstaller --noconfirm --clean --onedir --name MrcBackend --paths programa/ferramentas --paths programa/motores --hidden-import MCR_V4.perfis_recorrentes --hidden-import fila_cruzamento --hidden-import cruzamento_total --hidden-import geometria_imagem --hidden-import seis_periodos --hidden-import mrc_duas_levas --hidden-import dados_legado_mega --hidden-import tecnicas_legado --hidden-import tecnicas_fechamento --hidden-import legado_mega.universal --hidden-import legado_mega.vetores10 --hidden-import legado_mega.calendario_doug --add-data "../programa/ferramentas/legado_mega/feriados_br.json;legado_mega" --distpath dist/backend --workpath dist/backend-work --specpath dist programa/ferramentas/mrc_backend.py
Check 'Motor'

New-Item -ItemType Directory -Force dist/publish/motor, dist/publish/seed, dist/publish/seed/legado | Out-Null
Copy-Item dist/backend/MrcBackend/* dist/publish/motor -Recurse -Force
Copy-Item programa/pesquisas/MEGA_REAL/entradas/real/sorteios.csv dist/publish/seed/
Copy-Item programa/pesquisas/RODADA_CONTINUA_03DEZ/astral_mega_detalhado.csv dist/publish/seed/
Copy-Item programa/pesquisas/ASTRAL_X_MEGA/entrada_astral/astral_mega_tabela.csv dist/publish/seed/
Copy-Item programa/pesquisas/MEGA_REAL/entradas/real/legado/* dist/publish/seed/legado/ -Force
Set-Content -LiteralPath dist/publish/package-version.txt -Value ((Get-Content VERSION -Raw).Trim()) -Encoding ascii
Write-Host 'Build local do MRC concluído: dist/publish'
