# MRC 0.1.37 — Correção de proveniência e calibração científica separada (candidato)

## Proveniência nativa

A execução 0.1.35 registrou 60 novas receitas tipadas; a fila vigente contém 63 receitas, 194 etapas concluídas e 30 originais arquivadas. A auditoria das três cópias de rollback mostrou 277→1.100→2.300 pulsos e 134 memórias operacionais inalteradas. Na .35 foram adicionados 1.200 pulsos (420 aprovações operacionais, 780 abstenções), 180 recibos retrospectivos concluídos e 601 nós/1.020 relações. Os pesos operacionais da rede permaneceram iguais. Nenhuma etapa de pesquisa retrospectiva tinha prova cognitiva de operação pura; recebimento de artefato não equivale a treinamento.

O grafo anterior localizava o arquivo pelo índice da etapa, mas a execução usa o ordinal de recebimento. Retomadas criavam diferença. A projeção corrigida lê o ordinal e verifica SHA e corpo de todos os 400 recibos, sem reescrever nenhum arquivo: 212 concluídos, 146 abstenções sem cálculo/aprendizagem, 42 erros ou estados históricos. As 30 receitas arquivadas são diferenciadas das ativas e ligadas às respectivas alternativas. Não presume aprovação cognitiva de recibos históricos reconciliados posteriormente.

## Calibração sintética efetivamente executada

R38: 12 recibos externos, 48 condições, 145.152 réplicas sintéticas; falso positivo nominal 4,65–6,00%, familiar 0,45–1,10%; cobertura 94,00–95,55%. Desvio médio padronizado 0,08 na média agregada: potência 83,55% com n=2019, 24,65% com n=540, sob correção familiar. Limitação de sensibilidade, não irregularidade observada.

R39: 32 recibos externos, 294.656 réplicas sintéticas, 320 rótulos de treino, 64 de holdout de tamanhos inéditos em famílias conhecidas, 32 de famílias inéditas. Modelo separado 10→12→2, 250 épocas, pesos realmente modificados. Loss de treino 0,2500495→0,2484819. Gate reprovado: holdout mesma família MAE 0,005705→0,005860 e RMSE 0,009043→0,008945; famílias inéditas MAE 0,006833→0,006584 e RMSE 0,009781→0,009848. A rede candidata NÃO substitui baseline analítico e NÃO atualiza pesos operacionais. Os 37 pulsos externos documentam pré-registro, rótulos, separação, treinamento, avaliação e abstenção, com hashes verificados. Não são pulsos nativos retroativos.

O módulo de calibração sintética e o modelo residual trabalham com efeitos conhecidos, não com resultados reais. As fontes documentais localmente fornecidas permanecem imutáveis por SHA. A projeção valida evidências, modelo, pesos e decisão, sem recalcular, retreinar ou promover. R38/R39 somam 439.808 réplicas exclusivamente sintéticas; são distintas dos 447.888 controles retrospectivos R36/R36B. Reserva/futuro não foram usados para esta pesquisa.

## Integração

`GET /api/scientific-calibration?project=mega` e aba Calibração sintética separam 44 recibos externos, 37 pulsos e modelo rejeitado dos registros nativos. As fontes externas não entram nos cálculos genéricos. A fonte documental R36/R36B já registrada é mantida. O pacote R38/R39 precisa ser registrado explicitamente pela API local após instalação; não embutir documentos privados no instalador ou no Git.

## CI e integridade

A compilação Windows CI anterior falhou por ausência de pandas em requirements-motor.txt. Pin de pandas 3.1.2 e PyInstaller 6.22.3 alinhados ao ambiente Windows homologado; imports e dados de factories/modelo/legado alinhados à compilação local. A bateria integral de testes existentes não é desativada. A regressão direcionada de técnicas/grupos/calendário foi executada apenas sobre o histórico autorizado, sem reserva, 6/6 aprovada.

## Não é uma previsão

O objetivo é capacidade de calibração de métodos e qualidade do experimento. Nenhum dado futuro, ranking de números, aposta ou recomendação foi criado. Resultados externos não são contabilizados como tarefas nativas, e modelo não promovido fica apenas para auditoria.

