# Contraprovas metodológicas (sintéticas)

Cinco cenários independentes de calibração genérica de testes estatísticos: independência completa, dependência entre testes, contaminação entre duas partições, combinação das duas e efeito positivo conhecido. Cada cenário usa 4.000 replicações, 43 testes por replicação, lotes de 250 com semente determinística e recibo por SHA-256. Nenhum dado de sorteio, palpite, extrapolação ou operador de domínio é usado.

## Resultados

| Cenário | Replicações com pelo menos um par nominal | Replicações com pelo menos um par após correção | Pelo menos seis pares nominais |
| --- | ---: | ---: | ---: |
| Independência | 390/4000 | 0/4000 | 0/4000 |
| Dependência entre testes | 158/4000 | 0/4000 | 20/4000 |
| Contaminação entre partições | 2070/4000 | 32/4000 | 0/4000 |
| Dependência e contaminação | 638/4000 | 6/4000 | 160/4000 |
| Efeito positivo conhecido | 3039/4000 | 658/4000 | 0/4000 |

A correção de multiplicidade não resolve sozinha a dependência entre amostras. Esses parâmetros foram escolhidos para fins de calibração sintética, não estimados do ambiente real. A experiência não comprova que uma série histórica particular sofre contaminação e não serve para previsão.

80 recibos verificados, retomada após três lotes sem perda, reexecução determinística e adulteração de recibo rejeitada em fixture. Próxima contraprova metodológica é exigir independência documentada das partições, registrar previamente hipóteses e controlar o erro familiar. Preservar originais e manter os dados de validação independentes; não selecionar métodos com base na mesma reserva.
