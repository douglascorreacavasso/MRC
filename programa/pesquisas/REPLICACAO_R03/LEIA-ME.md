# R03 — Triagem de hipóteses binárias no MRC

Analisa tabelas locais independentes. O teste nativo `padroes_auto._regras1`
calcula sinais em um bloco de descoberta. Um segundo bloco mede replicação
na direção fixada no primeiro; BH aplicado às listas completas de cada bloco.
A bancada ordena hipóteses para revisão, sem inventar descoberta, confirmar
causalidade ou prever sequências aleatórias. Não opera no projeto Mega.
Os valores q são os controles metodológicos desta bancada e não são uma
certificação, sobretudo com linhas dependentes/agrupadas.

## Fluxo

- `POST /api/triagem-replicacao` do servidor MRC, com origem/session token
  existentes, recebe `project`, `X` (linhas de indicadores binários),
  `y` (alvo técnico observado), `corte` e `policy`. Políticas:
  `native` (ordem nativa por descoberta), `replication` (prioriza regra
  com evidência nos dois blocos), `learned` (bloqueado em replicação),
  `shadow` (ordem **experimental** do modelo,
  somente para comparação com histórico suficiente). Linhas originais
  não são persistidas por este endpoint.
- Em `POST /api/triagem-confirmar`, reenvie os mesmos dois blocos e inclua
  `evidence_id`, `proof_id` técnico opaco, `positive` booleano e
  `independent_review: true`. O servidor reconstrói a hipótese e não
  aceita vetor de atributos arbitrário. A revisão externa é declarada pelo
  avaliador e não pode ser certificada automaticamente pela API.
- Feedback idempotente por projeto, evidência e prova, com rede MRC nativa
  incremental 6→4→1 e aresta visível no grafo local do projeto por
  `/api/learning` e `/api/knowledge`. Não se exportam dados pessoais nem
  séries das fontes. Provas experimentais não foram inseridas em banco de usuário.
  Não há promoção automática, nem alteração de hipóteses nativas, pesquisas
  existentes, valores q, instalador ou banco instalado.

## Prova reproduzível

    PYTHONPATH=programa OPENBLAS_NUM_THREADS=1 python programa/pesquisas/REPLICACAO_R03/avaliar.py
    PYTHONPATH=programa python -m unittest discover -s testes -p test_triagem_replicacao.py

São 135 tabelas de treino em três geradores; reserva com 90 tabelas em três
geradores diferentes, mais 30 controles sem sinal. Cada tabela tem dois
blocos; as regras estáveis semeadas são conhecidas pelo simulador.
A reserva não é usada para ajustar o grafo. Precision@4 na reserva:
25,6% ordem nativa (92/360), 32,2% replicação (116/360), 15,8%
rede neural em sombra (57/360). A rede ficou pior em todas as três famílias
reservadas e **não foi promovida**. Nenhum dos 30 controles nulos registrou
hipótese com q ≤ 0,05 nos dois blocos, mas isso não prova calibração universal.
A colocação no top-4 por si só não significa aprovação pelo limiar.

Dados inteiramente sintéticos. Sem dados de câmera, sensores ou produção;
sem afirmação de generalização. Rodada experimental por API autenticada,
sem mudança de interface ou instalador.

Validação focada no Linux: **21/21** (2 novos e 19 do grafo,
projetos, motor condicional, protocolos e salvaguardas).
A suíte ampla foi interrompida; dois testes legados astrais já tinham
apontado ausência de `astronomy-engine`. Não houve teste do instalador.
