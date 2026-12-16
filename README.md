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


## Baixar MRC 0.1.11 — aprovado em CI Windows

**[Baixar instalador 0.1.11 (ZIP)](https://github.com/douglascorreacavasso/MRC/actions/runs/49650552697/artifacts/16933140119)** — extraia e execute Instalar_Windows.exe. [60 testes e instalação Windows aprovados](https://github.com/douglascorreacavasso/MRC/actions/runs/49650552697). O executável da raiz é legado 0.1.3, não é o instalador atual. A tentativa de publicação no Releases retornou HTTP 403. A revisão 0.1.12 de interface e lista ativa ainda exige validação; não confundir as versões. Resultados históricos permanecem preservados.

## MRC 0.1.13 — importar e executar na Varredura (16/12/2026)

- Importar e executar padrões saiu de dentro do projeto e foi para a aba **Varredura**, disponível em qualquer projeto aberto. A tela mostra: Procurar arquivos…, a lista dos itens importados com Executar/Retomar em cada item, Executar todos e Baixar resultados de todos (um arquivo por execução, numerado).
- A lista vale só enquanto o MRC está aberto: ao reabrir, ela começa vazia. Progresso e resultados continuam em disco e no Histórico; reimportar o mesmo arquivo retoma do ponto salvo. Com lote em execução, a lista não é limpa.
- A aba "Dobro 07/12" passou a se chamar **Técnicas × acaso**.
- Instalador 0.1.13 é gerado pelo workflow Windows a cada push em `main`; homologação física pendente.

## Estrutura organizada (15/12/2026)

- `programa/interface/`: painel APP_V3 e geradores de dados.
- `programa/motores/`: MCR_V4, MCR_V6 e núcleo comum.
- `programa/config/`: configuração da pesquisa.
- `programa/ferramentas/`: utilitários de cálculo e auditoria.
- `programa/pesquisas/`: experimentos, bases históricas e experiências externas, separados da interface e dos motores.
- `Instalar_Windows.exe`: instalador candidato 0.1.3, testado no Windows CI; atualiza a mesma instalação, com motor local integrado. Requer WebView2 Runtime. Homologação física integral pendente.
- `release.json`: versão, tamanho e SHA-256 do instalador.
- `documentos/`: documentação e homologação.
- `scripts/`: auditoria de manutenção.
- `instaladores/`: fonte do instalador e testes, não entradas do usuário.
- `index.html`: vitrine de distribuição.

A reorganização não reexecuta experimentos antigos nem integra dependências ausentes da estação original. O inventário privado de projetos continua fora da distribuição. A interface existente trabalha com os resultados empacotados; seleção de arquivos inéditos e integração completa dos motores não são comprovadas por abrir o painel.

Normas: [PTSA](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/main/PTSA_PROTOCOLO_V1.0.md) e [Protocolo Universal](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/main/PROTOCOLO.md).

## Compatibilidade de pesquisa legada

Para scripts que esperam as antigas pastas irmãs, prepare uma cópia de trabalho com `python scripts/preparar_workspace.py --destino <nova-pasta-vazia-ou-inexistente>` e use os caminhos antigos dentro dela. Não é necessário para abrir o painel instalado nem para os dois comandos de cálculo acima. A cópia não executa motores e não modifica os dados de origem. Dependências e caminhos absolutos antigos continuam sujeitos à validação.
