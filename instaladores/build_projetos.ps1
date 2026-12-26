$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Set-Location (Resolve-Path (Join-Path $PSScriptRoot '..'))
function Check([string]$Stage) { if ($LASTEXITCODE -ne 0) { throw "$Stage falhou ($LASTEXITCODE)" } }
$env:PYTHONPATH = "$PWD\programa;$PWD\programa\motores"
python -m pip install -r instaladores/requirements-motor.txt
Check "Dependencias"
python -m unittest discover -s testes -v
Check "Testes"
& ./instaladores/desktop/gerar_icone.ps1
python -m playwright install chromium
Check "Chromium"
python instaladores/testar_projetos_browser.py
Check "Interface e execucao"
dotnet publish instaladores/desktop/MRC.csproj -c Release -r win-x64 --self-contained true -o dist/publish
Check "Desktop"
python -m PyInstaller --noconfirm --clean --onedir --noconsole --name MrcBackend --hidden-import astro_mapas --hidden-import astronomy --hidden-import receitas_rastreio --collect-data tzdata --paths programa/ferramentas --paths programa/motores --hidden-import MCR_V4.perfis_recorrentes --hidden-import fila_cruzamento --hidden-import cruzamento_total --hidden-import geometria_imagem --hidden-import seis_periodos --hidden-import mrc_duas_levas --distpath dist/backend --workpath dist/backend-work --specpath dist programa/ferramentas/mrc_backend.py
Check "Motor"
New-Item -ItemType Directory -Force dist/publish/motor,dist/publish/seed | Out-Null
Copy-Item dist/backend/MrcBackend/* dist/publish/motor -Recurse -Force
Copy-Item programa/pesquisas/MEGA_REAL/entradas/real/sorteios.csv dist/publish/seed/
Copy-Item programa/pesquisas/RODADA_CONTINUA_03DEZ/astral_mega_detalhado.csv dist/publish/seed/
Copy-Item programa/pesquisas/ASTRAL_X_MEGA/entrada_astral/astral_mega_tabela.csv dist/publish/seed/
if($env:GITHUB_ACTIONS -ne "true" -or $env:RUNNER_ENVIRONMENT -ne "github-hosted"){throw "Homologacao do instalador restrita ao runner isolado."}
& ./instaladores/testar_instalador_projetos.ps1
