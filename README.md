# MRC — Procurador de padrões

## Entrada do programa Windows

[Manual e histórico consolidado de homologação](documentos/MRC.md) — beta 0.1.1.

**Distribuição desktop beta:** [consultar execução e artefatos do build](https://github.com/douglascorreacavasso/MRC/actions/workflows/windows-beta.yml). O kit, quando gerado com sucesso, contém `MRC.exe` e `Instalar_MRC.exe` na raiz. Veja [organização e limites](desktop/ORGANIZACAO.md). Para compilar a partir do código use Python 3.12 x64 e Inno Setup 6, então `./build_windows.ps1` no PowerShell. Os BAT abaixo são legados, não a entrega desktop. Não mova os diretórios de pesquisa existentes.


O núcleo reutilizável está em `MCR_V4` e `MCR_V6`. O projeto Mega é uma bancada de pesquisa com resultados oficiais, fórmulas, grupos, cruzamentos e auditorias. Os estudos de cobertura ficam em `SIGNO_SORTE_HOLDOUT10_06DEZ`.

## Reproduzir os cálculos

Instale NumPy em um ambiente Python e execute na raiz do repositório:

```sh
python -m pip install numpy
python ferramentas/mega_cruzamentos_temporais.py
python ferramentas/mcr_sexta_dezena.py SIGNO_SORTE_HOLDOUT10_06DEZ/FUSAO_HISTORICA_20_36/CONCURSO_A_CONCURSO.json auditoria.json
```

O primeiro comando de análise cruza frequência recente e transições entre sorteios anteriores, com grupos de 6, 20, 36 e 40. A base empacotada inclui o [concurso 3097 da Caixa](https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena/3097). O segundo comando reproduz a auditoria de cobertura com os grupos históricos gravados até o concurso 3094.

Rotinas legadas e geradores do painel em `APP_V3` ainda têm dependências e caminhos da estação original. O inventário local de projetos fica fora da publicação. Os resultados históricos são experimentais.

## Fila de ideias do projeto Mega

A estratégia permanente de perfis e seu contrato para outros projetos estão em [Perfis recorrentes](MCR_V4/PERFIS_RECORRENTES.md). O orquestrador local é `python ferramentas/mrc_duas_levas.py`.

Execute `rodar_ideias_mega.bat` no Windows após instalar NumPy. O comando cria a fila SQLite local de 500 mil IDs, executa as combinações implementadas e grava os resultados por ID. Execute novamente após atualizar as rotinas ou os dados. IDs sem resultado aguardam implementação. `python ferramentas/listar_ideias_mrc.py MRC_500000_IDEIAS.txt` gera o texto correspondente aos IDs.

## Laboratório local de cálculos JSON

Abra `iniciar_mrc_local.bat` no Windows. Em Projetos, importe um arquivo de instruções e execute/retome os cálculos com salvamento local. Veja [contrato e exemplos](CALCULOS_JSON.md).
