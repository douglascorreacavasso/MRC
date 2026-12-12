# Varredura COMPLETA da Mega (cru), 01/12/2026

Fontes alinhadas por concurso: **3089 sorteios (1 a 3089)**; cálculos da Caixa até 3033; céu do ASTRAL até 3010; 47 técnicas de chute regeradas de 11 a 3089. Tabela mestra: `tabela_mestra.csv` (3089 concursos × 749 colunas); cobertura de cada coluna: `cobertura.csv`.

- M_cheia (só fontes completas: sorteio e técnicas): 3079 concursos × 176 colunas.
- M_cruz (tudo que existe no trecho comum 11 a 3010): 2971 concursos × 744 colunas.

## Cruzamentos crus entre fontes diferentes (400 maiores de cada tipo em `cruzamentos_mesmo_instante.csv` e `cruzamentos_com_atraso.csv`)

Correlação entre os RESÍDUOS (memória própria de cada coluna retirada) de uma coluna (concurso t) e de outra (t+atraso). Sem filtro de lógica. 'z aprox' = |r|·√n; varrendo 744×744×13 comparações o acaso sozinho chega a z ≈ 5.5; acima disso a coluna 'acima do acaso?' diz SIM. No mesmo instante, relações por construção (a mesma conta escrita de dois jeitos) aparecem no topo e não são descoberta.

- Com atraso (1 a 12), entre fontes diferentes: 3476 acima do acaso entre as 37637 maiores. Mesmo instante: 493 acima do acaso (a maioria por construção).

### 25 maiores COM ATRASO

| |r| | atraso | A (t) | B (t+atraso) | r | z aprox |
|---|---|---|---|---|---|
| 0.988 | 1 | dna_mega_formu_Megasena_Sugestao Fut B - Num 6 | maior_dezena | +0.988 | 53.8 |
| 0.986 | 1 | dna_mega_formu_Megasena_Sugestao Fut B - Num 1 | menor_dezena | +0.986 | 53.7 |
| 0.654 | 7 | dna_mega_histo_dados_hi_r_h_3 | ceu_net_lon_sen | +0.654 | 35.7 |
| 0.654 | 7 | dna_mega_histo_Planilha_r_h_3 | ceu_net_lon_sen | +0.654 | 35.7 |
| 0.654 | 7 | dna_mega_formu_MOPS_Res_r_h_3 | ceu_net_lon_sen | +0.654 | 35.7 |
| 0.640 | 10 | ceu_net_lon_sen | dna_mega_histo_dados_hi_r_h_0 | +0.640 | 34.9 |
| 0.640 | 10 | ceu_net_lon_sen | dna_mega_histo_Planilha_r_h_0 | +0.640 | 34.9 |
| 0.640 | 10 | ceu_net_lon_sen | dna_mega_formu_MOPS_Res_r_h_0 | +0.640 | 34.9 |
| 0.613 | 1 | caixa_ganhadores_6 | dna_Valores_P__Visual_Valor_Acumulado | -0.613 | 33.4 |
| 0.613 | 1 | caixa_ganhadores_6 | dna_Valores_P__ML_Valor_Acumulado | -0.613 | 33.4 |
| 0.613 | 1 | caixa_ganhadores_6 | dna_mega_histo_dados_hi_valor_acumulado | -0.613 | 33.4 |
| 0.613 | 1 | caixa_ganhadores_6 | dna_mega_histo_Planilha_valor_acumulado | -0.613 | 33.4 |
| 0.596 | 1 | caixa_premio_6 | dna_mega_histo_dados_hi_valor_acumulado | -0.596 | 32.5 |
| 0.596 | 1 | caixa_premio_6 | dna_mega_histo_Planilha_valor_acumulado | -0.596 | 32.5 |
| 0.596 | 1 | caixa_premio_6 | dna_Valores_P__Visual_Valor_Acumulado | -0.596 | 32.5 |
| 0.596 | 1 | caixa_premio_6 | dna_Valores_P__ML_Valor_Acumulado | -0.596 | 32.5 |
| 0.560 | 1 | caixa_premio_6 | dna_mega_histo_dados_hi_valor_arrecadado | -0.560 | 30.5 |
| 0.560 | 1 | caixa_premio_6 | dna_mega_histo_Planilha_valor_arrecadado | -0.560 | 30.5 |
| 0.559 | 1 | caixa_premio_6 | dna_Valores_P__Visual_Valor_Arrecadado | -0.559 | 30.5 |
| 0.559 | 1 | caixa_premio_6 | dna_Valores_P__ML_Valor_Arrecadado | -0.559 | 30.5 |
| 0.537 | 1 | ceu_plu_lon_cos | dna_mega_histo_dados_hi_r_h_3 | +0.537 | 29.2 |
| 0.537 | 1 | ceu_plu_lon_cos | dna_mega_histo_Planilha_r_h_3 | +0.537 | 29.2 |
| 0.537 | 1 | ceu_plu_lon_cos | dna_mega_formu_MOPS_Res_r_h_3 | +0.537 | 29.2 |
| 0.537 | 1 | ceu_plu_lon | dna_mega_histo_dados_hi_r_h_3 | +0.537 | 29.2 |
| 0.537 | 1 | ceu_plu_lon | dna_mega_histo_Planilha_r_h_3 | +0.537 | 29.2 |

## O que as ferramentas do MCR v6 acharam (régua do acaso de cada uma; cru, sem julgar se faz sentido)

### grupos (M_cruz): 96 achado(s)
- grupo de 3 colunas que andam juntas: ceu_sat_lon, ceu_sat_signo, ceu_sat_dign (p ≈ 0.000362)
- grupo de 2 colunas que andam juntas: ceu_ura_lon, ceu_ura_signo (p ≈ 0.000362)
- grupo de 3 colunas que andam juntas: dna_mega_formu_MOPS_Res_w_base_4, dna_mega_histo_dados_hi_w_base_4, dna_mega_histo_Planilha_w_base_4 (p ≈ 0.000362)
- grupo de 2 colunas que andam juntas: ceu_jup_lon, ceu_jup_signo (p ≈ 0.000362)
- grupo de 10 colunas que andam juntas: ceu_lua_fase, ceu_tithi, dna_saida_trat_Analise__Fase (°), dna_saida_trat_Analise__Idade da Lua (dias), dna_Valores_P__Visual_IdadeDaLua, dna_Valores_P__ML_IdadeDaLua, dna_mega_histo_dados_hi_idadedalua, dna_mega_histo_dados_hi_angulolunar, dna_mega_histo_Planilha_idadedalua, dna_mega_histo_Planilha_angulolunar (p ≈ 0.000362)
- grupo de 4 colunas que andam juntas: dna_saida_trat_Analise__Altitude (°), dna_mega_histo_dados_hi_energialunar, dna_mega_histo_Planilha_energialunar (e contra elas, no sentido oposto: dna_saida_trat_Analise__Vel. Angular Lua (°/h)) (p ≈ 0.000362)
- grupo de 3 colunas que andam juntas: dna_Valores_P__ML_FaseDaLua, dna_mega_histo_dados_hi_fasedalua, dna_mega_histo_Planilha_fasedalua (p ≈ 0.000362)
- grupo de 8 colunas que andam juntas: dna_saida_trat_Analise__Dist. Sol-Lua (°), dna_saida_trat_Analise__Iluminação (%), dna_mega_histo_dados_hi_percentualiluminado, dna_mega_histo_Planilha_percentualiluminado (e contra elas, no sentido oposto: dna_Valores_P__Visual_DistanciaLua_km, dna_Valores_P__ML_DistanciaLua_km, dna_mega_histo_dados_hi_distancialua_km, dna_mega_histo_Planilha_distancialua_km) (p ≈ 0.000362)
- grupo de 4 colunas que andam juntas: ceu_lua_vel, dna_saida_trat_Analise__Paralaxe Horizontal (°) (e contra elas, no sentido oposto: dna_saida_trat_Analise__Distância (km), dna_saida_trat_Analise__Dist. Terra-Lua (km)) (p ≈ 0.000362)
- grupo de 2 colunas que andam juntas: dna_mega_formu_Megasena_MMP DP 10 Sorteios/20 Sorteios/50 Sortei, dna_mega_formu_Megasena_MMP Amplitude 10 Sorteios/20 Sorteios/50 (p ≈ 0.000362)
- grupo de 2 colunas que andam juntas: ceu_mar_lon, ceu_mar_signo (p ≈ 0.000362)
- grupo de 5 colunas que andam juntas: ceu_lua_lon, ceu_lua_signo, dna_saida_trat_Analise__Ascensão Reta (°), dna_saida_trat_Analise__Ascensão Reta Lua (h), dna_saida_trat_Analise__Ecl. Longitude (°) (p ≈ 0.000362)
- grupo de 3 colunas que andam juntas: ceu_lua_lon_sen, dna_saida_trat_Analise__Declinação (°), dna_saida_trat_Analise__Declinação Lua (deg) (p ≈ 0.000362)
- grupo de 2 colunas que andam juntas: ceu_ven_lon, ceu_ven_signo (p ≈ 0.000362)
- grupo de 6 colunas que andam juntas: dna_mega_histo_dados_hi_DiaAstronomico, dna_mega_histo_dados_hi_Dia_Juliano, dna_mega_histo_dados_hi_dia_juliano, dna_mega_histo_Planilha_DiaAstronomico, dna_mega_histo_Planilha_Dia_Juliano, dna_mega_histo_Planilha_dia_juliano (p ≈ 0.000362)
- grupo de 3 colunas que andam juntas: dna_mega_formu_MOPS_Res_r_h_3, dna_mega_histo_dados_hi_r_h_3, dna_mega_histo_Planilha_r_h_3 (p ≈ 0.000362)
- grupo de 3 colunas que andam juntas: dna_mega_formu_MOPS_Res_w_base_1, dna_mega_histo_dados_hi_w_base_1, dna_mega_histo_Planilha_w_base_1 (p ≈ 0.000362)
- grupo de 4 colunas que andam juntas: dna_mega_formu_MOPS_Res_r_h_1, dna_mega_histo_dados_hi_r_h_1, dna_mega_histo_Planilha_r_h_1 (e contra elas, no sentido oposto: dna_mega_formu_AI_Adjus_Corrective2) (p ≈ 0.000362)
- grupo de 3 colunas que andam juntas: dna_mega_formu_MOPS_Res_w_base_2, dna_mega_histo_dados_hi_w_base_2, dna_mega_histo_Planilha_w_base_2 (p ≈ 0.000362)
- grupo de 3 colunas que andam juntas: dna_mega_formu_MOPS_Res_r_h_2, dna_mega_histo_dados_hi_r_h_2, dna_mega_histo_Planilha_r_h_2 (p ≈ 0.000362)
- grupo de 3 colunas que andam juntas: dna_mega_formu_MOPS_Res_w_base_5, dna_mega_histo_dados_hi_w_base_5, dna_mega_histo_Planilha_w_base_5 (p ≈ 0.000362)
- grupo de 3 colunas que andam juntas: dna_mega_formu_MOPS_Res_r_h_0, dna_mega_histo_dados_hi_r_h_0, dna_mega_histo_Planilha_r_h_0 (p ≈ 0.000362)
- grupo de 3 colunas que andam juntas: dna_mega_formu_MOPS_Res_r_h_5, dna_mega_histo_dados_hi_r_h_5, dna_mega_histo_Planilha_r_h_5 (p ≈ 0.000362)
- grupo de 3 colunas que andam juntas: dna_mega_formu_MOPS_Res_r_h_4, dna_mega_histo_dados_hi_r_h_4, dna_mega_histo_Planilha_r_h_4 (p ≈ 0.000362)
- grupo de 2 colunas que andam juntas: dna_mega_histo_dados_hi_elementozodiacal, dna_mega_histo_Planilha_elementozodiacal (p ≈ 0.000362)
- grupo de 6 colunas que andam juntas: ceu_sol_lon, ceu_sol_signo, ceu_taro_sol, dna_Valores_P__ML_SignoSolar, dna_mega_histo_dados_hi_signosolar, dna_mega_histo_Planilha_signosolar (p ≈ 0.000362)
- grupo de 2 colunas que andam juntas: ceu_ura_lon_sen, ceu_net_lon_sen (p ≈ 0.000362)
- grupo de 2 colunas que andam juntas: ceu_plu_lon, ceu_plu_lon_cos (p ≈ 0.000362)
- grupo de 3 colunas que andam juntas: dna_mega_formu_MOPS_Res_w_base_0, dna_mega_histo_dados_hi_w_base_0, dna_mega_histo_Planilha_w_base_0 (p ≈ 0.000362)
- grupo de 2 colunas que andam juntas: ceu_nod_lon, ceu_nod_signo (p ≈ 0.000362)
### fatores_latentes (M_cruz): 5 achado(s)
- fator oculto nº 1: move juntas 153 colunas (dna_mega_formu_Megasena_Score_PI_Phi_Harmonico, dna_mega_formu_Megasena_Soma dos Números, dna_mega_formu_Megasena_Média Aritmética, soma, dna_saida_trat_Megasena_Soma dos Números, dna_saida_trat_Megasena_Média Aritmética, dna_analise_me_Analise__Média Aritmética.1, dna_analise_me_Analise__Média Aritmética); explica 8% da variação (acaso: 0%) (p ≈ 1e-06)
- fator oculto nº 2: move juntas 117 colunas (dna_mega_histo_Planilha_DiasRestantesAno, dna_mega_histo_dados_hi_diasrestantesano, dna_mega_histo_Planilha_diasrestantesano, dna_mega_histo_dados_hi_DiasRestantesAno, dna_analise_me_Analise__Dia_Ano, dna_saida_trat_Analise__Dia_Ano, dna_mega_histo_Planilha_NumeroDiaNoAno, dna_mega_histo_dados_hi_diadoano); explica 7% da variação (acaso: 0%) (p ≈ 1e-06)
- fator oculto nº 3: move juntas 48 colunas (dna_mega_formu_Megasena_Desvio Padrão, dna_saida_trat_Megasena_Desvio Padrão, caixa_desvio, dna_analise_me_Analise__Desvio Padrão.1, dna_analise_me_Analise__Desvio Padrão, dna_mega_formu_Megasena_Amplitude_Dezenas, dna_analise_me_Analise__Amplitude_Dezenas, dna_analise_me_Analise__Amplitude_Dezenas.1); explica 4% da variação (acaso: 0%) (p ≈ 1e-06)
- fator oculto nº 4: move juntas 24 colunas (dna_analise_me_Analise__Números Ímpares, dna_analise_me_Analise__Proporcao_Par_Impar, dna_analise_me_Analise__Proporcao_Par_Impar.1, dna_analise_me_Analise__Números Pares.1, dna_analise_me_Analise__Números Ímpares.1, dna_analise_me_Analise__Números Pares, dna_mega_formu_Megasena_Números Pares, dna_mega_formu_Megasena_Números Ímpares); explica 3% da variação (acaso: 0%) (p ≈ 1e-06)
- fator oculto nº 5: move juntas 20 colunas (dna_Valores_P__ML_Dia, dna_Valores_P__Visual_Dia, dna_mega_histo_Planilha_DiaDoMes, dna_mega_histo_dados_hi_DiaDoMes, dna_mega_histo_dados_hi_dia, dna_mega_histo_Planilha_Dia, dna_mega_histo_dados_hi_Dia, dna_mega_histo_Planilha_dia); explica 2% da variação (acaso: 0%) (p ≈ 1e-06)
### direcao_causal (M_cruz): 0 achado(s)
- nada passou da régua.
### ciclos_multiescala (M_cruz): 4 achado(s)
- dna_Valores_P__Visual_Valor_Acumulado: ritmo de 5 em 5 (fase mais alta = 3 de 5) (p ≈ 1e-06)
- dna_Valores_P__ML_Valor_Acumulado: ritmo de 5 em 5 (fase mais alta = 3 de 5) (p ≈ 1e-06)
- dna_mega_histo_dados_hi_valor_acumulado: ritmo de 5 em 5 (fase mais alta = 3 de 5) (p ≈ 1e-06)
- dna_mega_histo_Planilha_valor_acumulado: ritmo de 5 em 5 (fase mais alta = 3 de 5) (p ≈ 1e-06)
### mic_relacoes dirigido (sorteio x outras fontes): 5 achado(s)
- soma × dna_saida_trat_Megasena_Média Aritmética: relação de qualquer forma (MIC 0.96; correlação comum só 1.00) (p ≈ 1e-06)
- soma × dna_saida_trat_Megasena_Soma dos Números: relação de qualquer forma (MIC 0.96; correlação comum só 1.00) (p ≈ 1e-06)
- maior_dezena × dna_saida_trat_Numeros_Número 6: relação de qualquer forma (MIC 0.92; correlação comum só 1.00) (p ≈ 1e-06)
- maior_dezena × dna_saida_trat_dados_AI_N6: relação de qualquer forma (MIC 0.92; correlação comum só 1.00) (p ≈ 1e-06)
- soma_digitos × dna_saida_trat_Megasena_Soma_Digitos_Dezenas: relação de qualquer forma (MIC 0.90; correlação comum só 1.00) (p ≈ 1e-06)
### episodios (M_cheia: sorteio + técnicas + Laboratório): 0 achado(s)
- nada passou da régua.
### Laboratório: técnica contra o acaso (z da média de acertos): 15 achado(s)
- data_e_mes_dia__mesma_raiz: média 1.290 contra 1.244 esperado (z +2.55); 1ª metade +0.099, 2ª metade -0.007 (p ≈ 0.0107)
- mes_dia_e_runa_data__mesma_raiz: média 1.308 contra 1.264 esperado (z +2.47); 1ª metade +0.090, 2ª metade -0.002 (p ≈ 0.0135)
- mes_dia_e_runa_data__mesma_terminacao: média 1.174 contra 1.137 esperado (z +2.23); 1ª metade +0.033, 2ª metade +0.042 (p ≈ 0.0258)
- mes_dia__mesma_raiz: média 0.696 contra 0.667 esperado (z +2.13); 1ª metade +0.068, 2ª metade -0.010 (p ≈ 0.0335)
- hex_data__unica: média 0.112 contra 0.100 esperado (z +2.06); 1ª metade +0.019, 2ª metade +0.004 (p ≈ 0.0392)
- mes_dia_e_semana__mesma_raiz: média 1.323 contra 1.286 esperado (z +2.06); 1ª metade +0.068, 2ª metade +0.005 (p ≈ 0.0394)
- concurso_e_hex_data__mesma_terminacao: média 1.171 contra 1.137 esperado (z +2.06); 1ª metade +0.027, 2ª metade +0.042 (p ≈ 0.0394)
- hex_data_e_runa_data__mesma_terminacao: média 1.174 contra 1.140 esperado (z +1.97); 1ª metade +0.023, 2ª metade +0.044 (p ≈ 0.049)
- mes_dia_e_concurso_data__mesma_raiz: média 1.294 contra 1.260 esperado (z +1.92); 1ª metade +0.045, 2ª metade +0.023 (p ≈ 0.055)
- concurso_e_mes_dia__mesma_terminacao: média 1.166 contra 1.134 esperado (z +1.89); 1ª metade +0.047, 2ª metade +0.017 (p ≈ 0.0585)
- concurso_e_runa_data__mesma_terminacao: média 1.166 contra 1.135 esperado (z +1.83); 1ª metade +0.024, 2ª metade +0.038 (p ≈ 0.0666)
- mes_dia_e_hex_data__mesma_terminacao: média 1.163 contra 1.132 esperado (z +1.83); 1ª metade +0.027, 2ª metade +0.036 (p ≈ 0.067)
- runa_data__mesma_terminacao: média 0.622 contra 0.600 esperado (z +1.72); 1ª metade +0.017, 2ª metade +0.027 (p ≈ 0.0858)
- concurso_data_e_runa_data__mesma_terminacao: média 1.174 contra 1.145 esperado (z +1.71); 1ª metade +0.010, 2ª metade +0.048 (p ≈ 0.0872)
- concurso_e_mes_dia__mesma_raiz: média 1.290 contra 1.260 esperado (z +1.65); 1ª metade +0.066, 2ª metade -0.006 (p ≈ 0.0999)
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
