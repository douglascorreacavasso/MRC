# Varredura COMPLETA da Mega (cru), 01/12/2026

Fontes alinhadas por concurso: **3089 sorteios (1 a 3089)**; cálculos da Caixa até 3033; céu do ASTRAL até 3010; 47 técnicas de chute regeradas de 11 a 3089. Tabela mestra: `tabela_mestra.csv` (3089 concursos × 339 colunas); cobertura de cada coluna: `cobertura.csv`.

- M_cheia (só fontes completas: sorteio e técnicas): 3079 concursos × 176 colunas.
- M_cruz (tudo que existe no trecho comum 11 a 3010): 2971 concursos × 334 colunas.

## Cruzamentos crus entre fontes diferentes (400 maiores de cada tipo em `cruzamentos_mesmo_instante.csv` e `cruzamentos_com_atraso.csv`)

Correlação entre os RESÍDUOS (memória própria de cada coluna retirada) de uma coluna (concurso t) e de outra (t+atraso). Sem filtro de lógica. 'z aprox' = |r|·√n; varrendo 334×334×13 comparações o acaso sozinho chega a z ≈ 5.2; acima disso a coluna 'acima do acaso?' diz SIM. No mesmo instante, relações por construção (a mesma conta escrita de dois jeitos) aparecem no topo e não são descoberta.

- Com atraso (1 a 12), entre fontes diferentes: 105 acima do acaso entre as 19239 maiores. Mesmo instante: 124 acima do acaso (a maioria por construção).

### 25 maiores COM ATRASO

| |r| | atraso | A (t) | B (t+atraso) | r | z aprox |
|---|---|---|---|---|---|
| 0.419 | 1 | ceu_ura_vel | caixa_mes | -0.419 | 22.8 |
| 0.360 | 1 | ceu_sat_lon_cos | caixa_mes | -0.360 | 19.6 |
| 0.355 | 6 | ceu_mes_ramo | caixa_mes | +0.355 | 19.3 |
| 0.354 | 1 | ceu_plu_lon_cos | caixa_mes | -0.354 | 19.3 |
| 0.350 | 1 | ceu_net_lon_sen | caixa_mes | -0.350 | 19.0 |
| 0.339 | 1 | ceu_plu_lon | caixa_mes | -0.339 | 18.5 |
| 0.328 | 1 | ceu_net_lon_cos | caixa_mes | -0.328 | 17.9 |
| 0.302 | 1 | caixa_ganhadores_4 | ceu_sat_lon_cos | -0.302 | 16.5 |
| 0.299 | 1 | caixa_ganhadores_4 | ceu_ura_vel | -0.299 | 16.3 |
| 0.262 | 5 | ceu_mes_ramo | caixa_ganhadores_4 | -0.262 | 14.3 |
| 0.246 | 1 | caixa_ganhadores_6 | ceu_sat_lon_cos | -0.246 | 13.4 |
| 0.214 | 8 | ceu_mes_ramo | caixa_mes | +0.214 | 11.7 |
| 0.212 | 7 | ceu_asp_plu_nod | caixa_ganhadores_6 | +0.212 | 11.5 |
| 0.210 | 1 | caixa_ganhadores_5 | ceu_sat_lon_cos | -0.210 | 11.4 |
| 0.207 | 4 | caixa_ganhadores_4 | ceu_nod_lon | +0.207 | 11.3 |
| 0.204 | 1 | caixa_ganhadores_4 | ceu_plu_lon_cos | -0.204 | 11.1 |
| 0.202 | 2 | soma | caixa_premio_4 | -0.202 | 11.0 |
| 0.201 | 4 | caixa_ganhadores_4 | ceu_nod_signo | +0.201 | 11.0 |
| 0.200 | 1 | soma | caixa_premio_4 | -0.200 | 10.9 |
| 0.198 | 1 | caixa_ganhadores_4 | ceu_jup_lon_cos | -0.198 | 10.8 |
| 0.195 | 1 | caixa_ganhadores_6 | ceu_ura_vel | -0.195 | 10.6 |
| 0.192 | 1 | caixa_ganhadores_4 | ceu_plu_lon | -0.192 | 10.5 |
| 0.188 | 7 | ceu_mes_ramo | caixa_mes | +0.188 | 10.3 |
| 0.187 | 1 | caixa_ganhadores_5 | ceu_ura_vel | -0.187 | 10.2 |
| 0.186 | 5 | ceu_mes_ramo | caixa_ganhadores_6 | -0.186 | 10.1 |

## O que as ferramentas do MCR v6 acharam (régua do acaso de cada uma; cru, sem julgar se faz sentido)

### grupos (M_cruz): 20 achado(s)
- grupo de 2 colunas que andam juntas: ceu_jup_lon, ceu_jup_signo (p ≈ 0.00333)
- grupo de 2 colunas que andam juntas: ceu_ven_lon, ceu_ven_signo (p ≈ 0.00333)
- grupo de 2 colunas que andam juntas: ceu_mar_lon, ceu_mar_signo (p ≈ 0.00333)
- grupo de 3 colunas que andam juntas: ceu_sol_lon, ceu_sol_signo, ceu_taro_sol (p ≈ 0.00333)
- grupo de 4 colunas que andam juntas: ceu_sol_lon_sen, ceu_ura_lon_sen (e contra elas, no sentido oposto: ceu_sol_vel, ceu_plu_vel) (p ≈ 0.00333)
- grupo de 5 colunas que andam juntas: ceu_sol_lon_cos, ceu_ura_vel, ceu_net_vel, ceu_plu_lon, ceu_plu_lon_cos (p ≈ 0.00333)
- grupo de 2 colunas que andam juntas: ceu_sat_lon, ceu_sat_signo (p ≈ 0.00333)
- grupo de 2 colunas que andam juntas: ceu_ura_lon, ceu_ura_signo (p ≈ 0.00333)
- grupo de 2 colunas que andam juntas: ceu_lua_fase, ceu_tithi (p ≈ 0.00333)
- grupo de 2 colunas que andam juntas: ceu_lua_lon, ceu_lua_signo (p ≈ 0.00333)
- grupo de 2 colunas que andam juntas: ceu_mer_lon, ceu_mer_signo (p ≈ 0.00333)
- grupo de 2 colunas que andam juntas: ceu_net_lon, ceu_net_signo (p ≈ 0.00333)
- grupo de 4 colunas que andam juntas: repete_do_anterior, caixa_repetidas_do_anterior, acertos_TEC_Particula_Direcional, acertos_VET_Repetidos (p ≈ 0.00333)
- grupo de 2 colunas que andam juntas: acertos_TEC_CLASSES_FELIZES, acertos_TEC_Quentes (p ≈ 0.00333)
- grupo de 2 colunas que andam juntas: acertos_VET_Media_Movel, acertos_VET_Soma_Alvo (p ≈ 0.00333)
- grupo de 2 colunas que andam juntas: caixa_fibonacci, acertos_VET_Fibonacci (p ≈ 0.00333)
- grupo de 2 colunas que andam juntas: amplitude, caixa_desvio (p ≈ 0.00333)
- grupo de 2 colunas que andam juntas: caixa_premio_5, caixa_premio_4 (p ≈ 0.00333)
- grupo de 2 colunas que andam juntas: soma (e contra elas, no sentido oposto: caixa_baixas_1a30) (p ≈ 0.00333)
- grupo de 2 colunas que andam juntas: ceu_nod_lon, ceu_nod_signo (p ≈ 0.00333)
### fatores_latentes (M_cruz): 5 achado(s)
- fator oculto nº 1: move juntas 1 colunas (lab_soma_acertos); explica 3% da variação (acaso: 1%) (p ≈ 1e-06)
- fator oculto nº 2: move juntas 92 colunas (lab_data_e_hex_concurso__mesma_terminacao, lab_data_e_mes_dia__mesma_terminacao, lab_data_e_semana__mesma_terminacao, lab_mes_dia_e_hex_concurso__mesma_terminacao, lab_data_e_semana__mesma_raiz, lab_mes_dia_e_semana__mesma_terminacao, lab_concurso_e_semana__mesma_raiz, lab_semana_e_hex_concurso__mesma_terminacao); explica 3% da variação (acaso: 1%) (p ≈ 1e-06)
- fator oculto nº 3: move juntas 14 colunas (ceu_net_vel, ceu_sol_lon_cos, ceu_plu_lon, ceu_plu_lon_cos, ceu_ura_vel, ceu_ven_lon_cos, ceu_sol_vel, ceu_mer_lon_cos); explica 2% da variação (acaso: 1%) (p ≈ 1e-06)
- fator oculto nº 4: move juntas 11 colunas (tecnicas_soma_acertos, acertos_TEC_IA_COMBINADA, acertos_TEC_CLASSES_FELIZES, acertos_TEC_Quentes, acertos_TEC_Pendulo_Quente, acertos_TEC_EVIL_ODIOUS, acertos_VET_Grafos, acertos_TEC_Caos_Modular); explica 2% da variação (acaso: 1%) (p ≈ 1e-06)
- fator oculto nº 5: move juntas 14 colunas (ceu_net_lon_sen, ceu_net_lon_cos, ceu_sol_lon_sen, ceu_ura_lon_sen, ceu_plu_vel, ceu_sol_vel, ceu_ven_lon_sen, ceu_mer_lon_sen); explica 2% da variação (acaso: 1%) (p ≈ 1e-06)
### direcao_causal (M_cruz): 0 achado(s)
- nada passou da régua.
### ciclos_multiescala (M_cruz): 0 achado(s)
- nada passou da régua.
### mic_relacoes dirigido (sorteio x outras fontes): 5 achado(s)
- amplitude × caixa_desvio: relação de qualquer forma (MIC 0.56; correlação comum só 0.91) (p ≈ 1e-06)
- soma × caixa_baixas_1a30: relação de qualquer forma (MIC 0.45; correlação comum só 0.82) (p ≈ 1e-06)
- maior_salto × caixa_desvio: relação de qualquer forma (MIC 0.21; correlação comum só 0.67) (p ≈ 1e-06)
- menor_dezena × caixa_desvio: relação de qualquer forma (MIC 0.17; correlação comum só 0.57) (p ≈ 1e-06)
- maior_dezena × caixa_desvio: relação de qualquer forma (MIC 0.17; correlação comum só 0.56) (p ≈ 1e-06)
### episodios (M_cheia: sorteio + técnicas + Laboratório): 0 achado(s)
- nada passou da régua.
### Laboratório: técnica contra o acaso (z da média de acertos): 15 achado(s)
- data_e_semana__mesma_raiz: média 1.307 contra 0.600 esperado (z +38.97); 1ª metade +0.712, 2ª metade +0.701 (p ≈ 0)
- semana_e_hex_data__mesma_raiz: média 1.285 contra 0.600 esperado (z +38.31); 1ª metade +0.717, 2ª metade +0.652 (p ≈ 4.34e-321)
- data_e_hex_data__mesma_raiz: média 1.271 contra 0.600 esperado (z +37.37); 1ª metade +0.697, 2ª metade +0.645 (p ≈ 1.12e-305)
- concurso_e_hex_data__mesma_terminacao: média 1.171 contra 0.600 esperado (z +34.35); 1ª metade +0.564, 2ª metade +0.579 (p ≈ 1.23e-258)
- data_e_semana__mesma_terminacao: média 1.129 contra 0.600 esperado (z +31.99); 1ª metade +0.500, 2ª metade +0.557 (p ≈ 1.34e-224)
- semana_e_hex_concurso__mesma_terminacao: média 1.135 contra 0.600 esperado (z +31.64); 1ª metade +0.525, 2ª metade +0.546 (p ≈ 1.04e-219)
- data_e_hex_concurso__mesma_terminacao: média 1.121 contra 0.600 esperado (z +31.57); 1ª metade +0.503, 2ª metade +0.540 (p ≈ 1.1e-218)
- concurso_e_dia__mesma_raiz: média 1.269 contra 1.400 esperado (z -7.43); 1ª metade -0.132, 2ª metade -0.130 (p ≈ 1.07e-13)
- semana__mesma_raiz: média 0.702 contra 0.600 esperado (z +7.40); 1ª metade +0.107, 2ª metade +0.096 (p ≈ 1.38e-13)
- concurso_e_runa_data__mesma_raiz: média 1.285 contra 1.400 esperado (z -6.47); 1ª metade -0.112, 2ª metade -0.118 (p ≈ 9.56e-11)
- dia_e_runa_data__mesma_raiz: média 1.287 contra 1.400 esperado (z -6.45); 1ª metade -0.114, 2ª metade -0.111 (p ≈ 1.11e-10)
- concurso_e_mes_dia__mesma_raiz: média 1.290 contra 1.400 esperado (z -6.10); 1ª metade -0.074, 2ª metade -0.146 (p ≈ 1.06e-09)
- data__mesma_raiz: média 0.678 contra 0.600 esperado (z +5.77); 1ª metade +0.074, 2ª metade +0.082 (p ≈ 7.75e-09)
- concurso_data__mesma_raiz: média 0.676 contra 0.600 esperado (z +5.71); 1ª metade +0.053, 2ª metade +0.098 (p ≈ 1.11e-08)
- concurso_data_e_semana__mesma_raiz: média 1.300 contra 1.200 esperado (z +5.63); 1ª metade +0.096, 2ª metade +0.104 (p ≈ 1.77e-08)
### previsao_conformal (M_cheia): 0 achado(s)
- nada passou da régua.
## Família própria: Laboratório Esotérico (o teste exato abaixo substitui o provisório de antes, que usava o esperado típico do catálogo antigo)
## Laboratório Esotérico: teste exato por concurso (versão 2 da entrega)

- 99 técnicas × 3089 concursos; esperado e variância pela hipergeométrica de cada concurso (n marcadas por concurso). Tabela: `lab_teste_exato.csv`.
- Passam do limite de Bonferroni para 99 técnicas (|z| > 3.35): **0**. Com |z| > 2: 8 (o acaso daria cerca de 4.5).
- Maior |z|: 2.73 (data_e_mes_dia__mesma_raiz); média de acertos 1.2901 contra 1.2436 esperado.
  - data_e_mes_dia__mesma_raiz: z +2.73 (blocos +3.3, +1.2, +0.6, +0.3; 1ª metade +3.2, 2ª metade +0.6)
  - mes_dia_e_runa_data__mesma_raiz: z +2.56 (blocos +3.2, +2.2, -0.5, +0.2; 1ª metade +3.8, 2ª metade -0.2)
  - mes_dia_e_runa_data__mesma_terminacao: z +2.25 (blocos +2.2, +0.0, +0.5, +1.7; 1ª metade +1.6, 2ª metade +1.6)
  - mes_dia__mesma_raiz: z +2.20 (blocos +3.7, +1.4, -0.6, -0.2; 1ª metade +3.7, 2ª metade -0.5)
  - hex_data__unica: z +2.17 (blocos +1.4, +2.1, +0.2, +0.6; 1ª metade +2.5, 2ª metade +0.6)
  - mes_dia_e_semana__mesma_raiz: z +2.12 (blocos +2.8, +1.3, -0.1, +0.3; 1ª metade +2.9, 2ª metade +0.1)
  - concurso_e_hex_data__mesma_terminacao: z +2.05 (blocos +1.2, +0.9, +0.8, +1.2; 1ª metade +1.5, 2ª metade +1.4)
  - hex_data_e_runa_data__mesma_terminacao: z +2.03 (blocos +0.6, +0.9, +1.8, +0.7; 1ª metade +1.1, 2ª metade +1.8)
## Conferência do cruzamento suspeito: ganhadores da sena × longitude de Marte (01/12)
Na varredura (resíduos de AR(2)) deu r = −0,18, z ≈ 9,9 em ganhadores_6(t) × mar_lon(t+1). Conferido com `conferir_marte.py`:
- Com Spearman (que não liga para cauda pesada), a correlação nos atrasos 0 a 12 fica entre −0,001 e +0,024; em Pearson, entre −0,02 e +0,04. Cortando ganhadores_6 no percentil 99 (3 ganhadores), +0,02. Nada perto de −0,18.
- Sem a parte lenta (média móvel de 101 concursos): −0,005. Deslocando Marte em círculo 2.000 vezes: p = 0,24.
- Houve ganhador da sena (0/1) contra seno e cosseno de Marte: −0,002 e −0,016.
- Conclusão: **artefato.** ganhadores_6 tem cauda pesada (máximo 52, 78% dos concursos com 0) e a longitude de Marte pula de 360 para 0; o resíduo de AR(2) amplificou isso. O mesmo vale para os outros pares "ganhadores × longitude" da lista com atraso; eles saem da lista de pistas.
