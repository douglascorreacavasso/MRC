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


## Instalar o MRC no Windows

Na pasta do projeto, clique em **`GERAR_INSTALADOR.bat`**. Ele gera `instalador_gerado\MRC-Setup-<versão>.exe` com o código que está na pasta naquele momento; depois execute o instalador gerado. Os dados ficam em `%LOCALAPPDATA%\MRC` e não são apagados.

## MRC 0.1.17 — Machine_Learning_3 dentro do MRC (17/12/2026)

- **Técnicas da Machine_Learning_3 recalculadas pelo próprio MRC** (`tecnicas_legado.py`), com o código original copiado sem mudança na matemática para `programa/ferramentas/legado_mega/`: 16 técnicas TEC_*, TEC_IA_COMBINADA e 30 estratégias VET_*. São chutes walk-forward do concurso 11 ao último, mais o próximo. Na conferência com o `CHUTES_POR_TECNICA.xlsx` antigo, **138.462 chutes iguais e 0 diferentes** (concursos 11–2956). A série agora vai até o 3097.
- **Cálculo incremental**: o que já está gravado não é recalculado. Ao abrir o programa e em cada Cruzar, só entram os concursos novos. O resultado é idêntico ao do cálculo completo, e há teste conferindo isso.
- **TEC_IA_COMBINADA_SO_PASSADO**: no original, o peso da IA_COMBINADA já inclui o acerto do próprio concurso. A versão original continua gravada para bater com a planilha antiga. A variante que usa só concursos anteriores é a que entra nas análises.
- **Dados da pasta antiga** (`dados_legado_mega.py`), gravados em `MEGA_REAL/entradas/real/legado/`:
  - **financeiro**: ganhadores e prêmio da sena em 3095 concursos (antes eram 108); quina e quadra em 3037; arrecadação; acumulado; estimativa; Virada; cidade/UF do ganhador; local e cidade do sorteio.
  - **ordem de saída** das bolas em 2723 concursos.
  - **Lua às 20:00 de São Paulo** (altitude, azimute, distância, perigeu/apogeu, iluminação, fase detalhada, signo).
  - **calendário do coletor antigo**: 5º dia útil, último dia útil, Black Friday, 13º, férias, feriado e dia especial do ano.
  - **geradores GER_*** (histórico fixo).
- **Cruzar** ganha a seção "Técnicas da Machine_Learning_3":
  - menor grupo de técnicas cuja união (até 20 dezenas) contém os 6;
  - grupos e técnicas que mais fecham;
  - repetição no mesmo período (60–300 concursos) e microperíodo (4–40), comparada com um controle de deslocamento circular;
  - detalhes do dia dos concursos fechados.
- Os detalhes novos (financeiro, Lua 20h, calendário, ordem de saída) entram também no contexto do dia das fórmulas (`seis_periodos`) e nas bases do cruzamento por concurso. Os signos do dia passam a ir até o 3096, pelas datas do legado.
- **Instalador**: leva os CSVs do legado em `seed/legado` e acrescenta `pandas` nas dependências do motor.

## MRC 0.1.16 — Cruzar: fórmulas que capturam os 6 por período e microperíodo (17/12/2026)
- Quando várias fórmulas pegam mais de um concurso: **assinatura do dia** de cada família (detalhes astrológicos e estatísticos em comum entre os dias, comparados com concursos à mesma distância em outro trecho — corrige o efeito dos astros lentos), **fórmula × detalhe do dia** (V de Cramér com p por permutação e FDR), **rotas múltiplas** (fórmulas diferentes que chegam ao mesmo concurso e o que é comum a todas) e **validação deixando um concurso de fora**. Detalhes do dia: 156, incluindo signo/decanato/retrógrado/dignidade de cada astro, aspectos, lua, calendários, ascendente/MC na hora do sorteio, ascendente a cada 2 h, regente do dia e hora planetária (aproximada).
- Botão **Cruzar** (com número da fila). Além dos cruzamentos da 0.1.15, identifica as fórmulas que fecharam os 6 em grupos de 12, 16 e 20 dezenas, recupera os concursos exatos (levas 2/3: recálculo conferido com a contagem gravada; leva 4: bits gravados) e agrupa por fórmula, famílias de fórmulas que fecham os mesmos concursos, concursos mais capturados, período/microperíodo da fórmula (leva 4) e contexto do concurso: regime de atraso, setor de cada astro, lua, mês e dados financeiros da Caixa quando existem.

## MRC 0.1.15 — cruzamento total em fila e geometria/óptica de imagem (16/12/2026)
- **Varredura:** sem botões fixos de catálogo (só o que foi importado aparece); lista atualiza mesmo quando a importação termina durante outra atualização.
- **Cruzar com toda a base** em cada resultado concluído, com **número da fila** ao lado (1 = próximo). Cruza o resultado com: efeitos de cada parâmetro e pares, correlação entre métricas, eventos por concurso × todas as colunas das bases (sorteios, céu detalhado, tabela astral) em transformações (identidade, posto, diferença, |diferença|, curvatura local e normalizada, resíduo da reta e da parábola, seno/cosseno/setor de ângulos, log) e atrasos só do passado (0–3), outros cálculos do projeto e as hipóteses computáveis. FDR de Benjamini-Hochberg; com dados aleatórios dá 0 achados, com sinal plantado acha a coluna e o atraso certos.
- **Imagens:** ~140–220 descritores por imagem em 8 famílias: curvatura das isofotas (3 escalas), retas (Hough, orientações, ortogonalidade), curva→reta (retidão corda/arco, poligonalidade em 4 tolerâncias, inflexões), distorção focal radial k1 (método do fio de prumo, com indicador de confiança), sombreamento × textura (Retinex em 3 escalas, direção da luz, "só sombreamento"), sombras × escuro por cor e largura da penumbra, orientação/perspectiva e simetrias/espectro.

## MRC 0.1.14 — Projetos só lista projetos; cada bloco na sua aba (16/12/2026)
- **Projetos** mostra apenas a lista; abrir um projeto leva ao **Painel** dele.
- **Fontes** (arquivos do projeto e resultados salvos), **Varredura** (lista temporária: Procurar, Calcular por linha, Calcular todos, Baixar por linha e todos), **Hipóteses** e **Grafo** ficam cada um na sua aba, sem a numeração 1·2·3.
- Cada cálculo concluído soma automaticamente ao aprendizado/grafo do projeto e aparece em Fontes.
- Linhas da Varredura compactas. Título sem "candidato". Versão única no arquivo `VERSION`.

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
- **Instalar no Windows:** clique em `GERAR_INSTALADOR.bat` (raiz do projeto). Ele compila o que está na pasta e gera `instalador_gerado\MRC-Setup-<versão>.exe`. A versão vem do arquivo `VERSION`. Requer Python 3.12/3.13, .NET 8 SDK e Inno Setup 6 (o .bat avisa o que faltar).
- `documentos/`: documentação e homologação.
- `scripts/`: auditoria de manutenção.
- `instaladores/`: fonte do instalador e testes, não entradas do usuário.
- `index.html`: vitrine de distribuição.

A reorganização não reexecuta experimentos antigos nem integra dependências ausentes da estação original. O inventário privado de projetos continua fora da distribuição. A interface existente trabalha com os resultados empacotados; seleção de arquivos inéditos e integração completa dos motores não são comprovadas por abrir o painel.

Normas: [PTSA](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/main/PTSA_PROTOCOLO_V1.0.md) e [Protocolo Universal](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/main/PROTOCOLO.md).

## Compatibilidade de pesquisa legada

Para scripts que esperam as antigas pastas irmãs, prepare uma cópia de trabalho com `python scripts/preparar_workspace.py --destino <nova-pasta-vazia-ou-inexistente>` e use os caminhos antigos dentro dela. Não é necessário para abrir o painel instalado nem para os dois comandos de cálculo acima. A cópia não executa motores e não modifica os dados de origem. Dependências e caminhos absolutos antigos continuam sujeitos à validação.
