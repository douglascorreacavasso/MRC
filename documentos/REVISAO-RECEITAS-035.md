# MRC 0.1.35 — Revisão das receitas

## Mudança verificável

Revisão explícita da fila anterior: preserva as trinta receitas não integrais, os arquivos de origem e os recibos históricos; registra duas alternativas por receita (sessenta ao todo). As três receitas integrais permanecem ativas. Arquivo não equivale a exclusão. A fila ativa contém 63 receitas e 194 etapas. Na varredura anterior, 28 de 174 etapas foram calculadas, incluindo 14 nas três receitas integrais mantidas; outras 14 de 160 etapas calculadas permanecem no arquivo. Das 60 alternativas, 43 são diagnósticos com dados retrospectivos reais e 17 são calibrações exclusivamente sintéticas. As etapas novas usam o operador tipado pesquisa_retrospectiva, com proveniência, descoberta + controle e validação separada.

## Como efetuar a revisão

Depois de instalar e confirmar que a versão 0.1.35 está ativa, aguarde a fila anterior terminar. A API autenticada local aceita POST /api/receitas-rastreio/review-alternatives com project=mega e confirm_revision=035-aggregate-r1. A operação é idempotente, verifica a integridade dos originais e exige recibos reais da rodada anterior; não sobrescreve originais. Depois iniciar a fila na tela Varredura. O histórico das receitas arquivadas permanece disponível em painel expansível.

## Escopo e limites

A comparação usa conjuntos históricos autorizados (descoberta 1–2019; validação 2020–2559), sem analisar a reserva ou futuro. Não gera números candidatos, rankings, recomendações, modelos causais nem demonstra vantagem preditiva. Quando faltam informações físicas ou catálogo integral, alternativas explicitamente indicam proxy descritivo ou calibração hipotética sintética. A calibração Monte Carlo de 99 controles produz medidas diagnósticas; resolução 1/100 não permite declarar significância familiar corrigida de 5% para 60 testes. Não há promoção estatística automática.

## Registro das 60 alternativas

| ID | Receita original | Teste | Método | Controle | Limite |
|---|---|---|---|---|---|
| 00a | mega-rastreio-integrado-r1 | Associação entre soma e paridade | corr | columns | Substituto agregado; não avalia fórmulas históricas sem catálogo executável integral. |
| 00b | mega-rastreio-integrado-r1 | Dependência temporal agregada a 12 eventos | serial | rows | Substituto agregado; não avalia fórmulas históricas sem catálogo executável integral. |
| 01a | mega-sequencia-01 | Heterogeneidade temporal das somas | block_mean | rows | Substituto estatístico; não existem medições físicas confirmadas nem inferência sobre equipamento. |
| 01b | mega-sequencia-01 | Heterogeneidade temporal da paridade | block_mean | rows | Substituto estatístico; não existem medições físicas confirmadas nem inferência sobre equipamento. |
| 02a | mega-sequencia-02 | Sensibilidade a deslocamento agregado de média | sim_mean | synthetic | Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo. |
| 02b | mega-sequencia-02 | Sensibilidade a mudança de dispersão | sim_variance | synthetic | Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo. |
| 03a | mega-sequencia-03 | Interseção adjacente de conjuntos sem ordem | intersection | rows | A ordem original da extração não está comprovada. |
| 03b | mega-sequencia-03 | Dispersão de lacunas de conjuntos ordenados | mean | uniform | Usa a ordenação matemática do conjunto, não a ordem física de extração. |
| 04a | mega-sequencia-04 | Distância MMD ao modelo uniforme | mmd | uniform | Substituto estatístico; não existem medições físicas confirmadas nem inferência sobre equipamento. |
| 04b | mega-sequencia-04 | Distância de energia multivariada ao modelo uniforme | energy | uniform | Substituto estatístico; não existem medições físicas confirmadas nem inferência sobre equipamento. |
| 05a | mega-sequencia-05 | Ruptura por CUSUM de somas | cusum | rows | Substituto estatístico; não existem medições físicas confirmadas nem inferência sobre equipamento. |
| 05b | mega-sequencia-05 | Ruptura de dispersão da paridade | block_var | rows | Substituto estatístico; não existem medições físicas confirmadas nem inferência sobre equipamento. |
| 07a | mega-sequencia-07 | Concentração espectral multiescala (soma) | spectrum | rows | Associação descritiva, sem causalidade ou previsão. |
| 07b | mega-sequencia-07 | Energia Haar da paridade | haar | rows | Associação descritiva, sem causalidade ou previsão. |
| 08a | mega-sequencia-08 | Dependência de transições de estados observáveis | transition | rows | Proxy observável; não infere estados latentes. |
| 08b | mega-sequencia-08 | Comparação BIC de mistura latente marginal | mixture | uniform | Mistura de dois componentes sem estados temporais ocultos. |
| 09a | mega-sequencia-09 | Analogia agregada por distância L1 | nearest | columns | Associação descritiva, sem causalidade ou previsão. |
| 09b | mega-sequencia-09 | Analogia agregada por distância euclidiana | nearest | columns | Associação descritiva, sem causalidade ou previsão. |
| 10a | mega-sequencia-10 | Recorrência de assinaturas de ruptura em janelas de 24 | recurrence | rows | Associação descritiva, sem causalidade ou previsão. |
| 10b | mega-sequencia-10 | Recorrência de assinaturas de ruptura em janelas de 48 | recurrence | rows | Associação descritiva, sem causalidade ou previsão. |
| 11a | mega-sequencia-11 | Arestas de associação entre amplitude e lacunas | corr | columns | Substituto agregado; não avalia fórmulas históricas sem catálogo executável integral. |
| 11b | mega-sequencia-11 | Ablação descritiva de controle de dispersão | ablation | columns | Substituto agregado; não avalia fórmulas históricas sem catálogo executável integral. |
| 12a | mega-sequencia-12 | Recuperação de família polinomial conhecida | sim_poly | synthetic | Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo. |
| 12b | mega-sequencia-12 | Recuperação de família trigonométrica conhecida | sim_trig | synthetic | Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo. |
| 13a | mega-sequencia-13 | Compressibilidade por um componente agregado | pca | columns | Associação descritiva, sem causalidade ou previsão. |
| 13b | mega-sequencia-13 | Compressibilidade por dois componentes agregados | pca | columns | Associação descritiva, sem causalidade ou previsão. |
| 14a | mega-sequencia-14 | Correlação parcial sob controle de dispersão | partial | columns | Substituto agregado; não avalia fórmulas históricas sem catálogo executável integral. |
| 14b | mega-sequencia-14 | Ablação de variável agregada de lacunas | ablation | columns | Substituto agregado; não avalia fórmulas históricas sem catálogo executável integral. |
| 15a | mega-sequencia-15 | Concordância de três detectores temporais | consensus | columns | Associação descritiva, sem causalidade ou previsão. |
| 15b | mega-sequencia-15 | Concordância de quatro detectores de geometria e dispersão | consensus | columns | Associação descritiva, sem causalidade ou previsão. |
| 17a | mega-sequencia-17 | Estabilidade da associação soma-paridade entre épocas | corr_stability | rows | Associação descritiva, sem causalidade ou previsão. |
| 17b | mega-sequencia-17 | Invariância de dispersão dos conjuntos entre épocas | block_mean | rows | Associação descritiva, sem causalidade ou previsão. |
| 19a | mega-sequencia-19 | Colisões de assinaturas agregadas de forma | collision | uniform | Associação descritiva, sem causalidade ou previsão. |
| 19b | mega-sequencia-19 | Entropia de assinaturas agregadas de forma | entropy | uniform | Associação descritiva, sem causalidade ou previsão. |
| 20a | mega-sequencia-20 | Protocolo de avaliação independente de efeito mínimo | sim_mean | synthetic | Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo. |
| 20b | mega-sequencia-20 | Protocolo cego de recuperação de modelo sintético | sim_poly | synthetic | Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo. |
| 21a | mega-sequencia-21 | Identificação de equação linear conhecida | sim_poly | synthetic | Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo. |
| 21b | mega-sequencia-21 | Identificação de equação periódica conhecida | sim_trig | synthetic | Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo. |
| 22a | mega-sequencia-22 | Mudança de regime por CUSUM da amplitude | cusum | rows | Associação descritiva, sem causalidade ou previsão. |
| 22b | mega-sequencia-22 | Mudanças hierárquicas de dispersão em três escalas | hierarchical | rows | Associação descritiva, sem causalidade ou previsão. |
| 23a | mega-sequencia-23 | Controle negativo por associação parcial | partial | columns | Substituto agregado; não avalia fórmulas históricas sem catálogo executável integral. |
| 23b | mega-sequencia-23 | Controle negativo múltiplo com Bonferroni | sim_false_positive | synthetic | Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo. |
| 24a | mega-sequencia-24 | Mundos uniformes versus distribuição observada por MMD | mmd | uniform | Associação descritiva, sem causalidade ou previsão. |
| 24b | mega-sequencia-24 | Mundos uniformes versus distribuição observada por distância de energia | energy | uniform | Associação descritiva, sem causalidade ou previsão. |
| 25a | mega-sequencia-25 | Gêmeo hipotético de variância aumentada | sim_variance | synthetic | Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo. |
| 25b | mega-sequencia-25 | Gêmeo hipotético de média deslocada | sim_mean | synthetic | Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo. |
| 26a | mega-sequencia-26 | Dispersão global das arestas de coocorrência | graph_dispersion | uniform | Associação descritiva, sem causalidade ou previsão. |
| 26b | mega-sequencia-26 | Mudança global de arestas entre épocas | graph_shift | rows | Associação descritiva, sem causalidade ou previsão. |
| 27a | mega-sequencia-27 | Recuperação de dinâmica diferencial conhecida | sim_ode | synthetic | Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo. |
| 27b | mega-sequencia-27 | Sensibilidade a dinâmica diferencial mais intensa | sim_ode | synthetic | Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo. |
| 28a | mega-sequencia-28 | Estabilidade da associação entre amplitude e dispersão | corr_stability | rows | Substituto agregado; não avalia fórmulas históricas sem catálogo executável integral. |
| 28b | mega-sequencia-28 | Contraprova de associação condicional agregada | partial | columns | Substituto agregado; não avalia fórmulas históricas sem catálogo executável integral. |
| 29a | mega-sequencia-29 | Estabilidade de correlação parcial por período | partial_stability | rows | Associação descritiva, sem causalidade ou previsão. |
| 29b | mega-sequencia-29 | Estabilidade de relação paridade-lacunas por período | corr_stability | rows | Associação descritiva, sem causalidade ou previsão. |
| 30a | mega-sequencia-30 | Contraprova de interseção em defasagem de quatro | intersection | rows | Associação descritiva, sem causalidade ou previsão. |
| 30b | mega-sequencia-30 | Contraprova de autocorrelação de lacunas | serial | rows | Associação descritiva, sem causalidade ou previsão. |
| 31a | mega-sequencia-31 | Cobertura Wilson sob parâmetro conhecido | sim_wilson | synthetic | Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo. |
| 31b | mega-sequencia-31 | Controle de avaliações repetidas em dezesseis testes | sim_false_positive | synthetic | Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo. |
| 32a | mega-sequencia-32 | Contraprova de implementação de médias | sim_equiv | synthetic | Teste de equivalência interna; não comprova adaptadores BIM/MRCF/HEUREKA. |
| 32b | mega-sequencia-32 | Contraprova de implementação de variâncias | sim_equiv | synthetic | Teste de equivalência interna; não comprova adaptadores BIM/MRCF/HEUREKA. |

## Testes

Executar python testes/qa_revisao_receitas_035.py. Para integração, recuperar a prova isolada da migração/fila/API, os recibos e as telas reais. Os contadores de elegíveis e escopo original são apresentados separadamente. A memória cognitiva não registra uma aprendizagem positiva somente porque a execução retrospectiva terminou: não confundir recibo de execução com evidência de validade científica.
