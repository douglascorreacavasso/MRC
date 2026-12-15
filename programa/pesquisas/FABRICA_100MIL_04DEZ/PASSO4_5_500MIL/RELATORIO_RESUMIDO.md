# MCR — Passos 4 e 5: 500 mil fórmulas probabilísticas

Foram calculadas **500.000** fórmulas únicas sobre **3.093** concursos calculáveis (2–3094).
Cada fórmula é de grau exato 2, 3 ou 4 e usa apenas dados até t−1.

## Funil

- validação melhor que a base: **145.306**
- teste cego melhor que a base: **47.893**
- positivos nos dois + sinal estável + ≥4/6 blocos: **23.642**

## Interpretação

Ganho positivo significa Brier menor que a probabilidade constante aprendida no treino. O funil ainda é exploratório: com 500 mil tentativas, nenhum candidato vira regra sem correção por múltiplos testes e três concursos futuros.

## Por grau

- grau 2: 166.667 fórmulas; 14.254 passaram o funil; teste da campeã de validação = 0.0293585
- grau 3: 166.667 fórmulas; 9.385 passaram o funil; teste da campeã de validação = 0.00787778
- grau 4: 166.666 fórmulas; 3 passaram o funil; teste da campeã de validação = -0.00225383

## Padrões por alvo

- amplitude_subiu: 4.821 passaram; teste da campeã de validação = 0.0144767
- centro_x_subiu: 1.203 passaram; teste da campeã de validação = 0.00751395
- centro_y_subiu: 3 passaram; teste da campeã de validação = -0.00225383
- dois_ou_mais_primos: 0 passaram; teste da campeã de validação = -0.00209097
- entropia_grupos_subiu: 0 passaram; teste da campeã de validação = -0.00747938
- inercia_subiu: 8.159 passaram; teste da campeã de validação = 0.00787778
- massa_superior_subiu: 19 passaram; teste da campeã de validação = 0.00778117
- quatro_ou_mais_baixas: 0 passaram; teste da campeã de validação = -0.0300268
- quatro_ou_mais_impares: 0 passaram; teste da campeã de validação = -0.0243649
- repetiu_alguma: 23 passaram; teste da campeã de validação = -0.000743569
- soma_subiu: 9.414 passaram; teste da campeã de validação = 0.0293585
- teve_consecutiva: 0 passaram; teste da campeã de validação = -0.007782

## Auditoria e linha de base simples

Amostra direta de 101 fórmulas: maior erro numérico `6.68e-08`; validação passou. A campeã complexa de soma ganhou `0.029358` de Brier no teste. Uma regra trivial de regressão à média usando apenas a soma anterior ganhou `0.075171`. Logo, o padrão principal é sobretudo regressão à média da soma, não evidência de previsão das seis dezenas.
