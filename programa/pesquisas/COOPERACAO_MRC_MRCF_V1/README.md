# Cooperação MRC + MRCF — séries técnicas V1 (23/12/2026)
Pesquisa isolada, sem Nerael, dados de produção, apostas, instalação ou alterações de antivírus. 
- MRC pin `d47088ce824acfc5915441f9a73ed01666e4fcf0`, rotas reais `curvatura_series`, `curvatura_series_v2` e fila `calculos_json.submit/process` em CPU.
- MRCF pin `11a22e5546e295db703a8400938fd9ba28b00967`, repositório `douglascorreacavasso/MCRF---padr-es-de-dados-menores`, arquivo `BANCADA_TECNICA/micro_series.py` e dependência `motor_tecnico.py`; adaptador verifica blobs exatos antes da importação, não copia fontes para este repositório.
- Contrato `series-experience/v1`; amostra extra de consulta com y=null, jamais observação futura no motor. MRCF V1 calibra um passo; não extrapolamos a calibração para h3/6/12. As rotas MRC são testadas em todos os horizontes, mas comparação comum exclusivamente h=1.
- Novas sementes +400000/+500000, grupos disjuntos dos experimentos anteriores e entre treino/holdout. 8 famílias, 2 precisões, 3 réplicas/grupos, 3 escalas correlatas por grupo, 144 séries/48 grupos por partição, 60 pontos observados + futuro. Modelo não recebe rótulo de família. Macro: escolha e curvatura robustas. Micro: geometria local e previsão pré-sequencial de um passo do próprio MRCF. Híbrido: previsão pontual sempre do micro, não fabrica prognóstico se micro recusou. Requer calibração micro >=9 resíduos, tolerância nativa válida, mesmo domínio/unidades, curvatura macro válida e discrepância máxima entre as três previsões macro V1/V2/micro <=0,12 normalizado, sem flag de regime V2. Calibração externa de micro e híbrido, separada por precisão e grupos treino elegíveis, máximo residual por grupo (intervalo empírico), representante fixo para Brier de extremos. Mínimo nove grupos; raio normalizado híbrido <=0,25. Não há independência entre variantes de escala.
- Gate fixado antes do novo holdout: aceitação >=70%, cobertura aceita >=85%, MAE e Brier melhores que persistência, reta local e ambas macro no MESMO subconjunto, não inferior ao micro (o ponto é idêntico por desenho; não há ganho pontual possível no subconjunto). Comparação macro usa pontos diagnósticos; micro/híbrido apenas pontos efetivamente disponíveis, com denominadores explícitos. Faixa nativa micro e faixa externa reportadas separadamente. Recusa e contraexemplos preservados. Nenhuma promoção automática.
## Reexecução
Com Python e NumPy já disponíveis, extraia somente os dois arquivos MRCF pelo pin acima em pasta isolada. Não instale, não use perfil real. Execute:
`python -B programa/pesquisas/COOPERACAO_MRC_MRCF_V1/test_coop.py`
`python -B programa/pesquisas/COOPERACAO_MRC_MRCF_V1/benchmark.py --profile <perfil-isolado> --out <relatorio> --micro <pasta-do-pin-MRCF>`
TEMP/TMP e perfil devem estar em área de testes. Dados e bancos não publicados; gerador e resultados sintéticos publicados, sem pacote. Os testes são prova de interoperabilidade técnica e não de implantação/ou de domínio real.

## Resultado
576 tarefas MRC (4 filas nativas, 144 séries por partição × 2 rotas), 288 chamadas reais MRCF, 10/10 testes de adaptador. Fonte micro confirmada por SHA-1 bruto CRLF e dependência por blob. Execução CPU Windows, perfil segregado E:. Nenhum banco publicado. Resultados de holdout: 144 consultas de um passo.

| Modelo | Aceitas | MAE (todos pontos disponíveis) | Cobertura disponível |
|---|---:|---:|---:|
| Persistência |144/144|0,157505|93,75%|
| Linear local |144/144|0,158558|95,83%|
| Macro V1 |144/144|0,222306|91,67%|
| Macro V2 |66/144 (144 diagnósticos)|0,215496|93,75% diagnósticos|
| Micro |84/144|0,087895|81,25% externa (48); 78,57% nativa (84)|
| Híbrido |36/144|0,003576|58,33% (36)|

Não comparar MAE bruto de macro e micro/híbrido com denominadores diferentes. No MESMO subconjunto micro de 84, persistência 0,108880 e linear 0,101174; micro 0,087895. Somente 48 micro de alta precisão têm calibração externa; no mesmo subconjunto de 48, Brier micro 0,000772 vs persistência 0,003000, reta 0,001200, macro V1 0,061 e macro V2 0,0748. Cobertura externa 81,25% insuficiente. Micro baixa precisão só 8 grupos elegíveis de calibração (mínimo 9), portanto sem Brier externo; não extrapolar.

No MESMO subconjunto híbrido de 36, MAE: persistência 0,040910; reta 0,016248; macro V1 0,003254; macro V2 0,003290; micro e híbrido 0,003576. Brier híbrido 0,001479 vs micro 0,000772 e reta 0,000400. Cobertura híbrido 58,33%, micro 83,33% externa e macro/base 100% nesse subset. Híbrido calibrou 12 grupos de alta, 6 de baixa; 108 recusas (60 micro, 15 grupos insuficientes, 33 discordância). Aceitação 25% abaixo do mínimo e cobertura reprovada. **Não promover.** O híbrido é seleção, não melhora o ponto micro; seleção excessiva resultou em faixa mais estreita e pior cobertura. A menor MAE condicional não compensa as recusas. Próximo estudo deve ampliar grupos calibrados de baixa precisão e rever calibração condicional (novos grupos, holdout intacto), mantendo a evidência negativa.
`evidence-summary.json` contém agregados, `cases-alta.json` e `cases-baixa.json` contêm as 864 linhas de casos sintéticos (tabular com colunas), inclusive recusas. Não são amostras pessoais.
