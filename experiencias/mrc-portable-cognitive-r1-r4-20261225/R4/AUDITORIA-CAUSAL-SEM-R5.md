# MRC R4 — auditoria causal de latência; R5 não executada (25/12/2026)

**Estado preservado: MRC pendente, não homologado.** Apenas código e evidência previamente publicada. Nenhum holdout reexecutado, peso treinado, perfil privado ou 15.200 experiências acessados, dados reais, apostas ou programa instalado alterado.

## Linhagem

Candidato R1–R4 `f11939812ac8502b9cd3b5b374b7745832f4ce6c`: R4 candidate.py blob `4b3bf22042fec8fd052fb8f3f04b290494f82147`, admission.py `3b316e87d2760aad2c60cda64085b16772a18b83`, native_http_only.py `1cceddca8845e6183942d337e2ec7b9ff1f09aca`, test_candidate.py `56cc1485abfd78bc8f6dc33d9af748d3de7d4b19`, proof.json `1885c459bd383220b19436282f0c1221ba71a96d`. Documentação Base anterior `f6eadf664b731f01b758c5d2122752ec2ff58763`, README blob `86e95073f335b617e2006206b4ef0973d19ca95e`. Fonte nativa `ff9a00bf123bbd7daaca0b814eba1b348934c98f`, calculos_servidor.py blob `c5d50e322dd3043b1282867956672f6431454aa8`, calculos_json.py blob `649efac22580901ec375ae7554be7a388ff104b6`.

## Caminho efetivamente cronometrado

- test_candidate.py fecha audit.sqlite **antes** de criar servidor HTTP e verifica SHA antes/depois. native_http_only.py importa somente calculos_json/calculos_servidor, sem candidate ou admission e sem scheduler/worker automático.
- POST /api/run autentica Host, Origin e token; launch, calculos_servidor.py L72–78, consulta engine.status e retorna quando concluído, antes de locks do executor, escrita de estado e subprocesso. status, calculos_json.py L277–292, executa SELECT de meta e tarefa, sem commit de mutação.
- GET /api/results autentica, consulta status e outro SELECT para emitir resultado armazenado (calculos_servidor.py L297–308, 325–331). Presença L47–49 atualiza memória sob lock, não SQLite. Native submit já cria job.sqlite com PRAGMA journal_mode=WAL (calculos_json.py L227).
- Portanto o repeat abre/fecha três conexões nativas de leitura por POST+GET, não transações de escrita da sidecar. Ambas pernas admissão/controle executam precisamente o mesmo Handler, com IDs/resultados preservados.
- Alteração DELETE/FULL→WAL/FULL observada em outro programa com escrita de recibos não corrige causalmente o benchmark R4. Os commits da sidecar existem na admissão nova, mas a sidecar estava fechada e fora do cronômetro. Alterá-la, reduzir durabilidade/guardas, trocar comparador ou repetir bateria não resolve esse gate.

## Decisão

R4 19/20, falha agregada p50 12,0371→13,2424 ms (+10,0125%), p95 22,7831→33,5178 ms (+47,1164%), 24 pares; limites +10%/+20%. Variação entre rotas nativas idênticas não prova overhead causal da cognição, mas não permite reclassificar aprovação. R3 já mostrou cache nativo forte mais rápido (2,09 vs 5,78 ms p50). MLP R1/R2 reprovada em qualidade, R3/R4 sem treino.

Reduzir conexões no GET ou medir admissão nova seria otimização nativa/distinta, não vantagem cognitiva comprovada. Exigiria contrato independente, equivalência de snapshot/autenticação e comparação honesta. Não há mecanismo novo demonstrado no caminho medido que autorize R5. **Não executar R5, não retunar/repetir holdout por ruído, não promover.** R4 consultiva e quatro fábricas preservadas; main intacta.
