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

## Geração baseada em evidências e validação adicional
A geração automática inicia junto ao trabalhador (projeto cadastrado). O motor deriva hipóteses concorrentes dos resultados persistidos: correlações tabulares, ganho Brier, perfis retrospectivos e falhas de auditoria; registra job/task de origem, hipótese nula, protocolo e contrapontos. Limite de 300 propostas derivadas por projeto, até 8 resultados por passagem; deduplicação por estrutura. Audita o Brier, o suporte, invariância ao futuro no motor condicional e reconta saldo e teste de sinal no motor temporal. O resultado observado não confirma a nova hipótese. O objetivo informado é registrado, não interpretado por um LLM; seleção por modalidades e inventário de fontes. A execução dos novos protocolos científicos completos permanece manual. Testes de unidade e de navegador adicionados.

## Priorização e grafo de hipóteses
O relatório ordena propostas por correspondência lexical com o objetivo declarado (não equivale à relevância científica nem compreensão semântica). Os contrapontos presentes no mesmo projeto são registrados como relações de questionamento, não como relações confirmadas; até 80 propostas/contrapontos aparecem no grafo de evidências. A base não é reclassificada automaticamente por palavras-chave. Versão de desenvolvimento 0.1.6, instalador anterior preservado enquanto a compilação desta revisão não for confirmada.

## Revisão de mídia e regressões
Adicionados WAV PCM (8/16/32 bits) e vídeo via OpenCV/FFmpeg, 64 MiB por arquivo, até 30 segundos iniciais, 120 quadros amostrados, áudio por canal e espectro/energia, vídeo com brilho, contraste, mudança visual e tempo nominal. Sem reconhecimento semântico, rastreamento de objetos ou sincronização multimodal validada. Hipóteses derivadas dos descritores alimentam a auditoria existente. Corrigidos dois testes que selecionavam o último nó do grafo em vez de um nó de evidência após a inclusão de hipóteses; preservadas as verificações de resultado e isolamento. Testes sintéticos WAV 440 Hz e vídeo com mudança de luminosidade. Referências: https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.periodogram.html e https://docs.opencv.org/4.x/d4/d15/group__videoio__flags__base.html. Instalador e testes ainda dependem da confirmação CI.

### Primeiro cruzamento audiovisual executável
Seleção explícita de WAV e vídeo pertencentes ao mesmo projeto e deslocamento informado pelo pesquisador. A operação declarativa `cruzar_audiovisual` entra na fila persistente, compara energia RMS e diferença visual em janelas de 0,5 s, informa suporte e correlação separadamente nas duas metades, rejeita séries constantes/insuficientes. Sem p-valores indevidos para séries autocorrelacionadas. Não estima sincronização, nem comprova causalidade. Teste sintético de alinhamento e suporte incluído. Permanecem pendentes outros cruzamentos multimodais, execução científica independente e integração Nerael.

## Estimativa de alinhamento audiovisual
Modo opcional `offset_s: "auto"`, procura 21 deslocamentos predefinidos de -5 a +5 s, passo 0,5 s, com suporte comum no trecho inicial de 20 s e avaliação no trecho posterior. Rejeita constantes, suporte insuficiente, pico pouco distinto ou baixa replicação. O candidato é uma associação exploratória, não confirmação física; não é aplicado automaticamente. Testes sintéticos de deslocamento conhecido e ausência de informação. CI do commit 3d42f25 aprovado: 43 testes, Chromium e instalador; artefato 16907008248. Novo código de estimativa ainda não validado por CI.

## 0.1.7 — cruzamentos por entidade
Operação `cruzar_entidades`: 20–49 pares de fontes distintas, manifesto JSON explícito com `id,a,b`, nomes exatos, rejeição de reuso de conteúdo, modalidade selecionada, métricas congeladas antes do cálculo. Imagem, texto, WAV e vídeo podem ser combinados dois a dois por descritores de arquivo. Partições de descoberta/reserva por hash de entidade, sem sobreposição; associação exploratória, não compreensão semântica nem confirmação científica. Testes de ponta a ponta com 20 imagens e textos sintéticos, reuso de fonte e série constante. Limites preservam teto de 100 fontes. Novo código requer CI; versão anterior 0.1.6 aprovada permanece disponível.
