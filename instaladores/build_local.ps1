# Build local do MRC (usado pelo GERAR_INSTALADOR.bat). Monta dist/publish com MRC.exe,
# o motor Python (MrcBackend) e as bases iniciais. Não roda os testes de CI.
$ErrorActionPreference = 'Stop'
Set-Location (Resolve-Path (Join-Path $PSScriptRoot '..'))
function Check([string]$Etapa) { if ($LASTEXITCODE -ne 0) { throw "$Etapa falhou ($LASTEXITCODE)" } }

# O .NET SDK 8 é instalado automaticamente pelo GERAR_INSTALADOR.bat ("requisitos": ["dotnet8"]).
$env:PATH = 'C:\Users\Douglas\Documents\GitHub\MRC\_build_instalador\venv\Scripts;C:\Program Files\dotnet;C:\Windows\System32;C:\Windows;' + $env:PATH
if (-not (Test-Path 'C:\Program Files\dotnet\dotnet.exe')) { throw '.NET SDK ausente. Rode pelo GERAR_INSTALADOR.bat, que instala sozinho.' }

$env:PYTHONPATH = "$PWD\programa;$PWD\programa\motores"
& 'C:\Users\Douglas\Documents\GitHub\MRC\_build_instalador\venv\Scripts\python.exe' -m pip install --disable-pip-version-check -q -r instaladores/requirements-local.txt
Check 'Dependências do motor'

& ./instaladores/desktop/gerar_icone.ps1

if (Test-Path dist/publish) { Remove-Item dist/publish -Recurse -Force }
dotnet publish instaladores/desktop/MRC.csproj -c Release -r win-x64 --self-contained true -o dist/publish
Check 'Aplicativo desktop'

& 'C:\Users\Douglas\Documents\GitHub\MRC\_build_instalador\venv\Scripts\python.exe' -m PyInstaller --noconfirm --clean --onedir --noconsole --name MrcBackend --hidden-import astro_mapas --hidden-import astronomy --hidden-import receitas_rastreio --hidden-import grafo_receitas --hidden-import atalhos_exatos --hidden-import cognicao_mrc --hidden-import neural_cognitivo --hidden-import formalizacao_adaptativa --hidden-import explorar_cain --hidden-import explorar_continuo --add-data "../programa/ferramentas/cain_explore_runtime;cain_explore_runtime" --add-data "../programa/ferramentas/formalization_model.json;." --add-data "../programa/ferramentas/factory_sources;factory_sources" --collect-data tzdata --paths programa/ferramentas --paths programa/motores --hidden-import MCR_V4.perfis_recorrentes --hidden-import fila_cruzamento --hidden-import cruzamento_total --hidden-import geometria_imagem --hidden-import seis_periodos --hidden-import mrc_duas_levas --hidden-import dados_legado_mega --hidden-import tecnicas_legado --hidden-import tecnicas_fechamento --hidden-import cobertura_mega --hidden-import dinamica_mega --hidden-import base_concursos --hidden-import cobertura_jobs --hidden-import descobertas --hidden-import padroes_auto --hidden-import previsao_mega --hidden-import busca_adaptativa --hidden-import orquestrador --hidden-import massas_quantico --hidden-import juncao_total --hidden-import ideias_500mil --hidden-import ideias_110 --hidden-import ideias_nucleo --hidden-import ideias_premio --hidden-import ideias_campo --hidden-import ideias_ceu --hidden-import ideias_aprendizado --hidden-import ideias_prova --hidden-import rastreador --hidden-import fechamentos --hidden-import astral_continuo --hidden-import atualizar_resultados --hidden-import omega_ciclos --hidden-import experiencia_legado --hidden-import legado_mega.arch_modulo41_quantico --hidden-import formulas_ml3 --hidden-import formulas_ml3_lab --hidden-import legado_mega.f5_quase_planetas --hidden-import legado_mega.f6_ondulacoes --hidden-import legado_mega.f7_dezenas_oscilantes --hidden-import legado_mega.f8_linguagem_geometrica --hidden-import legado_mega.f9_particula_direcional --hidden-import legado_mega.f_vizinhanca_escolta --hidden-import legado_mega.f5_polos_set_cover --hidden-import legado_mega.f_ancora_astronomica --hidden-import legado_mega.f_pendulo_triplo --hidden-import legado_mega.f_lab_dinamica --hidden-import legado_mega.f_lab_extras --hidden-import legado_mega.universal --hidden-import legado_mega.vetores10 --hidden-import legado_mega.calendario_doug --add-data "../programa/ferramentas/legado_mega/feriados_br.json;legado_mega" --distpath dist/backend --workpath dist/backend-work --specpath dist programa/ferramentas/mrc_backend.py
Check 'Motor'

New-Item -ItemType Directory -Force dist/publish/motor, dist/publish/seed, dist/publish/seed/legado | Out-Null
Copy-Item dist/backend/MrcBackend/* dist/publish/motor -Recurse -Force
Copy-Item programa/pesquisas/MEGA_REAL/entradas/real/sorteios.csv dist/publish/seed/
Copy-Item programa/pesquisas/RODADA_CONTINUA_03DEZ/astral_mega_detalhado.csv dist/publish/seed/
Copy-Item programa/pesquisas/ASTRAL_X_MEGA/entrada_astral/astral_mega_tabela.csv dist/publish/seed/
Copy-Item programa/pesquisas/MEGA_REAL/entradas/real/legado/* dist/publish/seed/legado/ -Force
Set-Content -LiteralPath dist/publish/package-version.txt -Value ((Get-Content VERSION -Raw).Trim()) -Encoding ascii
Write-Host 'Build local do MRC concluído: dist/publish'
