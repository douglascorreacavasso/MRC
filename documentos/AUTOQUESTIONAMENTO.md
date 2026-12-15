# Motor de levantamento e autoquestionamento

Base inicial: 66 hipóteses estruturadas (geral: 12, valores: 8, mega: 12, imagens: 7, audios: 7, videos: 7, textos: 7, codigo: 6) + 15 cruzamentos multimodais + 20 perguntas de auditoria. São propostas novas de investigação, não resultados confirmados. Cada hipótese inclui nula, protocolo, domínio, origem e estado. Planejamento áudio/vídeo não instala decodificador. A geração seleciona por modalidades e objetivo declarado, e propõe até 40 pares tabulares a partir do inventário de fontes, sem inferir alinhamento. SQLite separado por projeto, IDs estáveis, sem reescrever resultados.

Autoquestionamento em execução: aproveita leitura amostrada dos checkpoints do aprendizado, até oito resultados por passagem; verifica fórmulas probabilísticas com SciPy, caudas, contagens, invariância de frequência, identidade pareada Mega e correção Bonferroni de cruzamentos. Outros testes ficam pendentes e explicitamente rotulados. Auditoria parcial não é comprovação científica. Não gera nem executa código arbitrário; não promove modelo ou estratégia por resultado retrospectivo. A análise multimodal requer extratores e alinhamento independentes, e não está completa. Novos testes de regressão incluem isolamento, idempotência e falha proposital.

Referências de pesquisa:
- https://itl.nist.gov/div898/handbook/eda/eda.htm — exploração, pressupostos e séries
- https://scikit-learn.org/stable/common_pitfalls.html — separação treino/teste e vazamento
- https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html — avaliação cronológica
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.false_discovery_control.html — comparações múltiplas
- https://librosa.org/doc/latest/feature.html — descritores acústicos
- https://docs.opencv.org/4.x/d4/dee/tutorial_optical_flow.html — movimento aparente
- https://pmc.ncbi.nlm.nih.gov/articles/PMC7252536/ — testes metamórficos de software científico
