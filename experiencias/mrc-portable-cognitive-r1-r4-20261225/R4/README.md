# MRC R4 – admissão consultiva + HTTP nativo intacto (25/12/2026)
**19/20 gates, REPROVADO no não-regressão temporal; MRC permanece pendente, sem promoção.**
Último ensaio autorizado. R1/R2/R3 intactos e resultados negativos preservados. 22 arquivos públicos canônicos fixados (15 MRC inclusive Handler e dependências, 7 Fábricas), manifesto SHA-256 da2c309b57de46669f01ee83b277b75332e16379b13c681c85f5cf1c1dcad840; adapter SHA256 140234f1a007e05edcba81e03fba0bba13be7c8912e74bb9463b07c22bebbff7. Nenhum arquivo instalado, dados anteriores (15.200), neural weights, lottery, aposta ou computador físico utilizados. Apenas séries artificiais.
## Resultado estrutural
24/24 novas admissões nativas exatas com 4 Fábricas, ticket imutável objetivo/entrada/pinos/revisão, rejeição de ticket modificado/contexto/objetivo, fonte adulterada fail-closed, restauração byte-exata. Pulsos persistidos e grafo XYZ/peso de experiência verificada, recuperação ponderada e composição de duas operações nativas no mesmo prefixo com dois recibos reais. 26 preflights, 26 runs de admissão (inclui composição 2), 16 provas no grafo, 18 nós/16 arestas. Holdout separado, nenhuma atualização de pesos.
**Repetição no endpoint real da aplicação**: calculos_servidor.Handler, POST /api/run (launch devolve imediatamente se concluído), GET /api/results. Servidor loopback original em processo separado, sem importar candidato/admission e sem orquestrador/worker, sem tocar no cache nativo. 24 pares HTTP com resultados iguais, nenhum job novo, sha audit.sqlite idêntico antes/depois 881770a859be1fa4b74e724048e25be82a2274dbc9249d358994a08c0e38e558. Não há wrapper cognitivo no repeat. Apenas CLI lateral para nova admissão; não entregou nova tela, instalação estável ou EXE Windows.
## Benchmark pré-registrado (par A/B intercalado, ambos caminhos HTTP nativos idênticos)
| Grupo | n | admitido p50/p95 ms | controle nativo p50/p95 ms | Δ p50/p95 |
|---|---:|---|---|---|
| Todos |24|13.2424 / 33.5178|12.0371 / 22.7831|+10.0125%/+47.1164%|
| Limiar |12|13.3002 /25.2825|13.1114 /22.7831|+1.44%/+10.97%|
| Condicional |12|10.5272 /150.8387|10.1592 /27.2852|+3.62%/+452.82%|
Pré-registro limite agregado p50 <=10% e p95 <=20%; falhou. Como ambos braços usam mesmo Handler sem importar o sidecar, essa variação observada não comprova custo causal da cognição. O critério foi rejeitado sem reteste/ajuste. Não anunciar aceleração, melhor IA ou homologação.
R1 qualidade 25/26, R2 qualidade 32/33, R3 desempenho 24/25, R4 não-regressão 19/20. Preservar evidências, não retunar. R1/R2 MLP rejeitada; R3/R4 não treinam nem promovem peso.
## Reproduzir
Python3.12 NumPy/SciPy, fontes públicas exatas no manifesto, executar test_candidate.py em pasta descartável nova; a bancada usa loopback efêmero e encerra o processo. Não usar perfil real. Documentos e ZIP contêm apenas séries sintéticas e código público. O código atual da aplicação calculos_servidor permanece integral e o fluxo de admissão ainda separado.
