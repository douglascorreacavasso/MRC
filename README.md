# MRC — Procurador de padrões

O núcleo reutilizável está em `programa/motores/MCR_V4` e `programa/motores/MCR_V6`. O projeto Mega é uma bancada de pesquisa com resultados oficiais, fórmulas, grupos, cruzamentos e auditorias. Os estudos de cobertura ficam em `programa/pesquisas/SIGNO_SORTE_HOLDOUT10_06DEZ`.


## MRC 0.1.32 — adaptação cognitiva de domínio

- Quatro fábricas canônicas fixadas nas revisões do contrato PLAYER R4.6.1: Regras, Fórmulas, Receitas e Metacognição. O adaptador verifica os sete arquivos por SHA-256/Git blob, gera DAG/decisão antes de fila e verifica a conformidade e os resultados nativos antes de registrar memória.
- Pulsos 1–10 correspondem a eventos reais de identificação, plano, regra, registro de fórmula, DAG, recibo, conformidade, contraprova, reflexão e persistência. Escopos live/reconciliação diferenciados. Dados históricos protegidos, reserva, futuro e pesos do PLAYER/NERAEL não são copiados.
- Memória semântica operacional: seis características de custo das operações puras, PCA 3D, peso empírico de recibos, re-instanciação por contrato tipado e cache exato versionado. Parâmetros novos sempre passam pela execução e contraprova; não há geração irrestrita nem promessa de ganho para todo caso.
- Nova rede incremental 6→8→1, 65 parâmetros por operador, aprende latência de cálculos nativos verificados e medidos. Holdout por assinatura nunca treina, referências média/ridge e gate de ganho; autoridade permanece no motor nativo. Rede anterior preservada. Nenhum modelo prevê resultados de loteria.
- Grafo > Bancada cognitiva: quatro fábricas, pulsos, memórias 3D, rede e estado real. Reconciliação de recibos antigos apenas comprova evidência; não recria latência nem treino não realizado.


## MRC 0.1.31 — catálogo e grafo vivo de receitas

- Varredura e Configuração de hipóteses exibem o catálogo único, com progresso da versão vigente e todas as combinações, separado de execuções anteriores. Uma receita a 100% não significa conclusão do catálogo.
- Grafo de receitas: versões, etapas, combinações, operadores, execuções e recibos verificados por SHA/corpo; filtros, rotação 3D, pesos explícitos de relações (organização, operador comum, recibo) e pulsos de eventos reais. O grafo histórico e a rede local anterior são preservados. Cadastro não é evidência, evento não é pulso cognitivo neural, e peso visual não é probabilidade.
- Atalhos matemáticos persistentes por projeto: binomial/hipergeométrica elegíveis com parâmetros idênticos, mesmo motor e versão Python; rótulo não muda a matemática. Recibos distinguem cálculo novo de reutilização. Operações de dependência externa não são reutilizadas. Não é treino neural nem generalização aproximada.
- O motor neural incremental anterior fica identificado com métricas reais, sem promoção automática. A ligação neural das novas receitas, pulsos cognitivos Nerael e generalização ampliada permanecem etapas distintas de pesquisa.
- Nenhum resultado sintético estabelece vantagem preditiva. Reserva e futuro preservados.


## MRC 0.1.27 — rastreador automático de padrões e download da leva (23/12/2026)

- `rastreador.py`: o programa cria as próprias hipóteses, testa milhões por rodada e refina as melhores. Tipos novos: eco transformado de sorteios antigos (somado, multiplicado, espelhado), pares e trios que puxam outra dezena, ciclos por posição, soma e diferença entre dois sorteios, sinais e dezenas que só valeriam em certas situações (céu, dinheiro, calendário, desenho do último sorteio) e fórmulas que evoluem.
- Três trechos fixos: procura, validação e reserva. Os concursos a partir do 3100 nunca entram na procura. Cada rodada tem uma gêmea com sorteios inventados, para mostrar quanto o acaso faz sozinho. Todas as tentativas são contadas.
- Roda uma vez no ciclo e continua com o PC parado há 5 minutos (até 60 rodadas por concurso). O comitê dos melhores (6, 12, 16 e 20 dezenas) entra na previsão gravada antes do sorteio como `rastreio:comite`. Painel "Rastreador automático" e botão para baixar. Resultado em `automatico/rastreador.json`.
- O arquivo das levas de cobertura termina com uma linha `"tipo":"resumo"`: total calculado, fechamentos por grupo, controle e concursos-alvo. Antes, a leva que não fechava nenhum alvo (caso da 14 e da 15) era baixada como arquivo vazio.

## MRC 0.1.26 — as 110 ideias calculadas em sequência (23/12/2026)

- `ideias_110.py` calcula as 110 ideias uma a uma, grava depois de cada uma e continua de onde parou se o programa fechar. Concurso novo refaz a lista. O que depende de internet (Sol, clima, Quina e Lotofácil) volta sozinho para a fila. Resultado em `automatico/ideias_110.json`.
- Contas em `ideias_premio.py` (16 a 35), `ideias_campo.py` (36 a 55), `ideias_ceu.py` (56 a 74), `ideias_aprendizado.py` (1 a 15 e 75 a 86), `fechamentos.py` (87 a 92) e `ideias_prova.py` (84, 85 e 93 a 100).
- Nas dezenas, o que passa na reserva é chamado de "candidata". Só as previsões gravadas antes do sorteio confirmam. Os concursos 3100 a 3299 ficam reservados para a prova final.
- Painel novo: nota do jogo, jogos pouco jogados, pacote pelo orçamento, fechamento com garantia, ideia em texto, busca de padrões em outras tabelas, relatório da semana e fila que se ordena arrastando.
- Tela de início: último resultado, próxima previsão e se o MRC está calculando ou por que parou.
- Correções: o painel do cruzamento automático era criado mas não aparecia na tela; a base única parava no concurso 3096, fim da tabela astral embutida, e agora a tabela é calculada (`astral_continuo.py`).
- Ficou de fora: levas na placa de vídeo (109), peso das bolas e vídeos dos sorteios (71 e 74, sem dado) e o código das técnicas do Machine_Learning_2 (86).

## MRC 0.1.25 — as 500.000 ideias viram conta e a fila volta sozinha (22/12/2026)

- `ideias_500mil.py`: cada frase de `MRC_500000_IDEIAS.txt` recebe um número. São 1.000 receitas (sinal × tratamento × aplicação) medidas com 10 controles, 10 testes e 5 métricas. A tela mostra o resumo e consulta qualquer ideia pelo número. As fórmulas escolhidas para cada peça estão em `FORMULAS`.
- Cinco receitas e o consenso dos motores (20, 36 e 40 dezenas) entram na previsão gravada antes do sorteio.
- Levas postas em espera pela leva 19 voltam à fila quando ela termina, menos as de mesmos eixos das LEVA_8 e LEVA_9. O cálculo automático aparece na lista da tela.

## MRC 0.1.24 — junção total e resultados novos sozinhos (22/12/2026)

- `juncao_total.py`: massa das dezenas, mapa do povo, astros, caminhadas quânticas, acúmulo, movimento das massas, micro/mini/período e Lua no **mesmo modelo** (442 variáveis), refeito só com o passado e comparado com resultados embaralhados. Vira a série `JUNCAO_TOTAL` no placar, no ensemble e na previsão congelada.
- Correção: o ciclo só consultava a Caixa quando outra coisa mudava; agora consulta antes (no máximo a cada 3 horas).
- Versão nova com cálculo novo dispara um ciclo ao abrir.

## MRC 0.1.23 — data oficial do próximo concurso e placar no prazo (22/12/2026)

- A previsão do próximo concurso usa a **data publicada pela Caixa** (ex.: 3100, Mega da Virada, 01/01/2027), não a estimada. Se a data mudar antes do sorteio, grava nova versão, encadeada à anterior.
- O **placar** só conta previsão gravada antes do dia do sorteio; as atrasadas ficam listadas em `fora_do_prazo`. Ensemble e analogia deixaram de ser contados em dobro.

## MRC 0.1.22 — massas × quântico × acúmulo × períodos (22/12/2026)

- **Módulo novo** `massas_quantico.py`. Junta a massa de pessoas (dinheiro apostado, dezenas que o povo joga), o prêmio acumulado, o micro (3), mini (12), período (60) e longo (240) das apostas, os astros e a massa das dezenas em uma **caminhada quântica dirigida**: a massa é a semente, o acúmulo gira a moeda, o movimento das massas dá o sentido e o astro cria a fase.
- **15 hipóteses** testadas a cada concurso novo, com controle, correção por múltiplos testes e reserva de 30%: `automatico/massas_quantico.json`, painel "Massas × quântico" e botão para baixar.
- **8 séries novas** (`MQ_*`) no placar, no ensemble e na previsão congelada (6, 12, 16 e 20 dezenas), e colunas `pre_mq_*` na base única.
- **Leva nova** (tipo `catalogo_massas_quantico`, importável por JSON): busca os concursos ainda abertos, compara todos os rankings com o controle, conta rankings distintos, escolhe os 20 melhores no passado e confere na reserva. Entra na lista sozinha uma vez; as levas de cobertura antigas ficam em espera (pausa com checkpoint; **Calcular** retoma).
- **Resultados da Caixa** (`atualizar_resultados.py`): busca os concursos que faltam, para a previsão congelada ser conferida. Nunca troca dezena já gravada.
- **Correções**: Rayleigh compara com a distribuição real do céu (Vênus–Sol dava falso achado); SPRT conta eventos só até a decisão; cruzar uma leva sem fechamentos diz "Nada a cruzar"; leva de cobertura reaproveita e conta rankings repetidos; o ciclo automático devolve memória entre etapas e repete uma vez o que faltou memória; a busca adaptativa não gera leva cega quando não há concurso aberto.
- Cobertura retroativa cresce com a quantidade de rankings: fechar um concurso antigo não prova chance maior no próximo.

## MRC 0.1.20 — mapas das 08:00, memória e motor sem janelas (18/12/2026)

- **Módulo astronômico das 08:00** (`programa/ferramentas/astro_mapas.py`): mapa natal (concurso 1), mapa do dia e do alvo, cruzamentos, espelhos, vizinhos, ponto de melhor reflexão, progressão, eclipses, acumulado e variável "quântica"; engenharia reversa com classes (igual, oposto, espelho, vizinho, próprio, natal, nenhum) contra céus falsos e datas embaralhadas. Roda sozinho no ciclo automático, entra na base única, nos cruzamentos com FDR e na previsão congelada. Especificação e status: `documentos/ESPEC_ASTRO_08H.md`.
- **Memória:** a cobertura usa processos conforme a RAM livre (antes: até 12 fixos, causou MemoryError em 18/12).
- **Motor sem console:** os processos `MrcBackend.exe` não abrem mais janelas.
- **Erro 400** de importação/execução agora grava o motivo no log.
- Primeiro resultado (3.096 concursos): classes × datas embaralhadas p = 0,34; séries ASTRO8 com acerto igual ao acaso (0,6 por palpite).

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

## MRC 0.1.19 — cruzamento automático, descobertas, previsão congelada e busca adaptativa (17/12/2026)

Com o programa aberto, a aba de cálculos tem o painel **Cruzamento automático**. A cada 10 minutos (ou em "Rodar agora"), se algo mudou (concurso novo, cálculo que avançou ou terminou, dado novo), ele roda sozinho, nesta ordem:

1. **Séries do legado**: técnicas TEC/VET, Mega Formula, pêndulo/laboratórios e **dinâmica** (`dinamica_mega.py`):
   - **quântico**: caminhada quântica do `arch_modulo41` da ML3, T = 5…100, walk-forward, pools de 6/12/16/20/36;
   - **movimentação em massa**, só com o passado: entropia, divergência entre janelas, centro de massa e velocidade, fluxo entre linhas do volante, caminhada quântica sobre a massa;
   - **mapa de posições**: posição dos 6 no ranking dos perfis de referência e faixa ótima do grupo de 20.
2. **Base única por concurso** (`base_concursos.py`, cerca de 470 colunas). Separa o que é conhecido **antes** do sorteio (`pre_`) do que só existe **depois** (`pos_`). Ganhou o financeiro do concurso anterior e o céu extra: ingressos de signo, estação e temporada de eclipse.
3. **Cruzamentos automáticos** (`padroes_auto.py`), procurados nos 70% mais antigos e conferidos nos 30% finais, com correção por múltiplos testes:
   - regras de 1 e 2 detalhes, informação mútua com embaralhamento, recorrência c→c+k, sequências que se repetem e mudança de regime;
   - alvos: fechado por qualquer fonte ou pelas levas, por ≤3 técnicas, cabe em 20, faixa ótima, quântico, acumulou e cada dezena.
4. **Base de descobertas** (`descobertas.py`), com ciclo de vida: candidata → confirmada na reserva → confirmada nos concursos seguintes → caiu. É reavaliada sozinha a cada concurso novo.
5. **Previsão congelada do próximo concurso** (`previsao_mega.py`):
   - palpites: todas as séries, pools quânticos, ensemble com peso só do passado, analogia de contexto, faixa prevista do ranking e portfólio de grupos de técnicas (set cover);
   - fica gravada **antes** do sorteio em `automatico/previsoes.jsonl`, com hash encadeado, e nunca é trocada;
   - **placar** automático contra o acaso e **placar retroativo** separado.
6. **Busca adaptativa** (`busca_adaptativa.py`): quando uma leva de cobertura termina e ainda sobram concursos, gera a próxima a partir dos valores que fecharam alvos (com vizinhos e além das bordas) e coloca na lista. Se nada pesado estiver rodando, inicia o próximo cálculo pendente do projeto mega.

Outras mudanças:
- **Botões**: baixar descobertas, previsões/placar e estado.
- **Importação**: o arquivo de mapa de cobertura (relatório) agora é recusado com aviso claro.

## MRC 0.1.18 — todos os geradores da Machine_Learning_3 e leva de COBERTURA (17/12/2026)

- **Mais geradores da ML3 recalculados pelo MRC**, walk-forward e com o código original copiado sem mudança na matemática:
  - `formulas_ml3.py` (20 geradores): Quase Planetas 1–5, Ondulações pico/vale, Dezenas Oscilantes principal/periferia, Linguagem Geométrica físico/analogia/combinado, Partícula Direcional V1/V2, Escoltas 1–4 e Polos 1–2.
  - `formulas_ml3_lab.py`: Pêndulo Triplo nos três braços, Laboratório de Dinâmica e Laboratório Extras.
  - Conferência com a planilha antiga: Partícula V1/V2 iguais em todos os concursos conferidos; Pêndulo 1956/1956; Lab Dinâmica 1456/1456; Lab Extras 1956/1956.
  - Os dois módulos são incrementais (só calculam concursos novos), já vêm calculados até o 3097 e têm trava contra gravação simultânea.
- **Séries gravadas na planilha antiga** (`CHUTES_MEGA_SENA.xlsx`) importadas como dado fixo até 2955: escoltas, massas, caos, meta 3 IAs, vetores, DATASET1/2.
- **Fora do porte**:
  - âncora astronômica, polos 3–5 e escolta 5: dependem de planilhas que não existem para todos os concursos;
  - massas e caos: o gerador usa dados externos e entram só como série histórica.
- **Grupos que fecham os 6**: agora usam 101 séries de chutes.
- **Nova leva de COBERTURA** (`cobertura_mega.py`, tipo `catalogo_cobertura`):
  - receita = perfil de ausência (conta das levas 2/3) + ajuste astral opcional (conta da leva 4) + **faixa do ranking** (o grupo pode começar na 1ª, 11ª, 21ª… colocada) + grupo;
  - eixos livres no JSON;
  - roda em vários processos;
  - guarda só a cobertura por concurso, as receitas que fecharam concursos-alvo e o resumo por parâmetro, com controle de sorteio deslocado;
  - para sozinha quando todos os alvos fecharem.
- **Interface**: botão "Baixar resumo da cobertura" e a fase do cálculo na fila.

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

## MRC 0.1.38 — Explorar com CAIN

Candidato de exploração retrospectiva, por projeto, com pré-processamento confirmado, fila própria e memória CAIN separada. Consulte [arquitetura, limites e provas](documentos/MRC_0_1_38_EXPLORAR_CAIN.md).

## MRC 0.1.39 — Campanha contínua CAIN

Extensão cumulativa do Explorar 0.1.38, com supervisor finito, pausa/retoma/cancelamento, e novidades sem repetir assinaturas. [Documentação e limites](documentos/MRC_0_1_39_CONTINUA_CAIN.md).
