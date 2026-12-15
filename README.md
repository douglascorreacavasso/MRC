# MRC — Procurador de padrões

O núcleo reutilizável está em `programa/motores/MCR_V4` e `programa/motores/MCR_V6`. O projeto Mega é uma bancada de pesquisa com resultados oficiais, fórmulas, grupos, cruzamentos e auditorias. Os estudos de cobertura ficam em `programa/pesquisas/SIGNO_SORTE_HOLDOUT10_06DEZ`.

## Reproduzir os cálculos

Instale NumPy em um ambiente Python e execute na raiz do repositório:

```sh
python -m pip install numpy
python programa/ferramentas/mega_cruzamentos_temporais.py
python programa/ferramentas/mcr_sexta_dezena.py programa/pesquisas/SIGNO_SORTE_HOLDOUT10_06DEZ/FUSAO_HISTORICA_20_36/CONCURSO_A_CONCURSO.json auditoria.json
```

O primeiro comando de análise cruza frequência recente e transições entre sorteios anteriores, com grupos de 6, 20, 36 e 40. A base empacotada inclui o [concurso 3097 da Caixa](https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena/3097). O segundo comando reproduz a auditoria de cobertura com os grupos históricos gravados até o concurso 3094.

Rotinas legadas e geradores do painel em `programa/interface` ainda têm dependências e caminhos da estação original. O inventário local de projetos fica fora da publicação. Os resultados históricos são experimentais.


## Baixar MRC 0.1.3 — candidato aprovado em CI Windows

**[Baixar instalador 0.1.3 com os botões na Varredura](https://github.com/douglascorreacavasso/MRC/actions/runs/49485921599/artifacts/16853966479)** (ZIP do GitHub Actions; exige login). Extraia e execute `Instalar_Windows.exe`. [Testes e evidências reais](https://github.com/douglascorreacavasso/MRC/actions/runs/49485921599). O arquivo anterior na raiz ainda é 0.1.1 enquanto a promoção do binário aprovado não for confirmada.

## Projetos e importação de padrões — candidato 0.1.3

O código da nova funcionalidade foi integrado à `main`, na estrutura organizada `programa/`. **O instalador 0.1.1 da raiz ainda é o painel anterior e não contém o importador.** Consulte [a compilação do candidato](https://github.com/douglascorreacavasso/MRC/actions/workflows/projetos-candidato.yml) e [o estado da correção](documentos/PROJETOS_CANDIDATO.md). O binário anterior permanece preservado até homologação.

## Estrutura organizada (15/12/2026)

- `programa/interface/`: painel APP_V3 e geradores de dados.
- `programa/motores/`: MCR_V4, MCR_V6 e núcleo comum.
- `programa/config/`: configuração da pesquisa.
- `programa/ferramentas/`: utilitários de cálculo e auditoria.
- `programa/pesquisas/`: experimentos, bases históricas e experiências externas, separados da interface e dos motores.
- `Instalar_Windows.exe`: instalador candidato 0.1.1 do painel, testado no Windows CI; atualiza a mesma instalação. Requer WebView2 Runtime. Sem integração de motores Python no EXE ou homologação física integral.
- `release.json`: versão, tamanho e SHA-256 do instalador.
- `documentos/`: documentação e homologação.
- `scripts/`: auditoria de manutenção.
- `instaladores/`: fonte do instalador e testes, não entradas do usuário.
- `index.html`: vitrine de distribuição.

A reorganização não reexecuta experimentos antigos nem integra dependências ausentes da estação original. O inventário privado de projetos continua fora da distribuição. A interface existente trabalha com os resultados empacotados; seleção de arquivos inéditos e integração completa dos motores não são comprovadas por abrir o painel.

Normas: [PTSA](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/main/PTSA_PROTOCOLO_V1.0.md) e [Protocolo Universal](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/main/PROTOCOLO.md).

## Compatibilidade de pesquisa legada

Para scripts que esperam as antigas pastas irmãs, prepare uma cópia de trabalho com `python scripts/preparar_workspace.py --destino <nova-pasta-vazia-ou-inexistente>` e use os caminhos antigos dentro dela. Não é necessário para abrir o painel instalado nem para os dois comandos de cálculo acima. A cópia não executa motores e não modifica os dados de origem. Dependências e caminhos absolutos antigos continuam sujeitos à validação.
