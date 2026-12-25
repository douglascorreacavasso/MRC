# MRC — integração cognitiva portátil R1 (25/12/2026)
**Resultado: REPROVADO para promoção neural/entrega completa; 25/26 gates.** Subcorredor estrutural das quatro Fábricas passou; nenhuma versão instalada, dados privados, experiências anteriores ou pesos de produção foram alterados. Sem lottery, apostas, dados reais, inferência de números futuros ou promessa estatística. Apenas séries binárias e limiares sintéticos genéricos.

## Fonte e escopo
- Native MRC `programa/ferramentas/calculos_json.py` no ref ff9a00bf123bbd7daaca0b814eba1b348934c98f: execução real `submit → process_core → status` e leitura de job.sqlite. Operações permitidas neste candidato: `frequencia` e `padrao_condicional`. O worker/observer automático não foi ativado; sem abrir dados Mega, arquivos locais do usuário ou os 15.200 registros anteriores. A entrada é CLI candidata isolada, não UI nativa/EXE homologado.
- Quatro Fábricas: sete arquivos canônicos exatos, pinados por Git blob e SHA-256. Revisão R461 cb92224c35e9826e7e1dcfdd786a24fbf6295ef5f63b4c767818cc0446bcca75. [Contrato portátil PLAYER](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/c3be6adefb425d887b31b18280c29683b2a52a52/programas/PLAYER/R461-quatro-fabricas-20261225/PORTABLE-CONTRACT.json). Não copia receitas de jogo/weights; adaptador específico séries sintéticas.
- MLP próprio nativo 6→4→1: `aprendizado_local.py` fresh/extract/update; 40 casos de treino, 24 holdout de famílias disjuntas, 32 épocas; modelo isolado consultivo, nunca ativo na execução do MRC. Não chama treinamento/observador de produção.
- O manifesto lista 18 blobs (11 MRC, incluindo teste upstream copiado mas não reexecutado nesta rodada, e 7 Fábricas). Incluir cópia exata nos pacotes locais autorizados para reprodutibilidade; não replicar os motores originais em main.

## Provas
| Gate | Real |
|---|---:|
| Native cases únicos, oracle independente frequência/rolling-window | 82/82 |
| Categorias de resultados | 40 verified_positive / 12 verified_counterevidence / 30 holdout |
| Quatro Fábricas, regra e conformidade mapeadas à execução | 82/82 |
| Warm reexecuta rotina nativa, resultado exato e grafo não duplica | 12/12 |
| Restart: auditoria de recibo já persistido, nenhuma reexecução | 1/1 + replay idempotente |
| Rejeições escopo/NaN/split/unknown/stale/tamper sem grafo | conforme proof.json |
| Grafo exportado | 42 nós / 40 arestas / 40 provas únicas |
| Pesos MLP holdout congelados | 1280 updates; 24 holdouts, SHA 1d85d6b3… antes/depois |
| Qualidade MLP | **REPROVADA** |
| Total | 25/26 |

### Benchmark
| Caminho | n | p50 ms | p95 ms |
|---|---:|---:|---:|
| Native fresh |12|29,51|33,36|
| Adaptador cold|12|51,09|92,34|
| Adaptador warm + native fresh|12|41,52|53,19|
| Preflight warm|12|1,10|1,55|

Warm reduziu 18,73% contra cold do adaptador, mas ficou 40,70% mais lento que native fresh. Não alegar aumento universal de produtividade. Cache reusa preflight validado, não saída de cálculo. A auditoria, verificação de fonte, oracle independente e SQLite têm custo real. Benchmark rodou em ordem fixa nesta execução; conclusão descritiva, sem teste de velocidade causal replicado.

### Neural
MSE agregado MLP 0,00253609, média 0,00262985, ridge 0,00271929, zero 0,00533569. Ganho agregado 3,57% contra melhor controle média, abaixo dos 5% pré-registrados; perdeu para controle forte em 2/3 famílias. Pesos mantidos como evidência rejeitada; nunca promover ou aproveitar holdout no treino. Graph não sofreu alterações por contraevidências/holdouts, embora os resultados científicos negativos sejam preservados/auditados e alvos explicitamente rotulados da amostra de treino neural.

## Semântica e limites
Pulso = observação medida (contagem, controle, novidade e saldo Brier quando aplicável); Hz físico não é afirmado. Grafo de proveniência com centróide atualizado a partir de características verificadas e peso de confirmação, não embeddings semânticos treinados. Cache de contrato/revisão exata; não generaliza rota nova. Four-factory metacog valida sequência estrutural e registra afirmação após oracle e recibo; não prova cognição. Sem UI/EXE Windows; sem promoção, sem ✓.
Próxima hipótese causal R2 (não executada): a entrada MLP existente contém hiperparâmetros/tamanho, não descritores dinâmicos da série; desenhar features temporais somente do passado, registrar nova versão/pinos e usar coortes de famílias e seeds **inéditas**. Comparar a mesma função objetivo e controles fortes, sem retunar R1. Otimizar latência só mantendo preflight/fresh native/checks; medir perfil por etapa e comparar com native equivalente, sem apagar trabalhos. A homologação requer um fluxo de interface apropriado ao MRC em etapa posterior.
## Reproduzir em pasta descartável
1. Copiar os sete arquivos de Fábricas e onze arquivos MRC listados em source-pins.json aos destinos indicados; validar hashes (candidate.py faz isso ao importar). Não apontar para HOME real; perfis somente sob pasta isolada.
2. Python 3.12, NumPy/SciPy disponíveis; executar em pasta nova: OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B test_candidate.py. A rotina recusa sobrescrever perfil existente. Relatórios JSON foram produzidos pela execução; o resultado de qualidade foi negativo. Fontes canônicas não foram modificadas.
3. Nunca use a base de produção ou dados lotéricos para este ensaio.
