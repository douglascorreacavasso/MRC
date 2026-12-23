# MRC — Auditoria de sensores não circulares R2b (candidata científica)

Esta é uma bancada **isolada e fechada para sensores sintéticos**, sem entradas
externas e sem alteração de motores ou interface de produção. O problema é
controle de falso alarme em uma família de sinais correlacionados no tempo,
incluindo abstenção quando a distribuição muda. Não é ferramenta de previsão
ou inferência causal. Não usa dados reais, decisões ou apostas.

## Proveniência e pré-registro

Base: candidato R1 `2b201f92e184d10b903bb13db3fb37e14798cb6c`, confirmado
idêntico à branch anterior. R1 circular e seus arquivos permanecem intactos.
`d5043f10dc6ff3cc514077ec9d65414a21390348` congelou protocolo e fonte R2a
antes dos testes. O desenvolvimento revelava 3/12 abstenções por escala.
O commit `a98d4511f9437d5ff064dec2b18fbcb3ad1c5927` corrigiu a diferença de
unidades entre features antes de qualquer execução da reserva. R2a e R2b
têm recibos distintos, os gates e as partições não mudaram. A reserva foi
executada uma única vez após os testes; nenhuma adaptação posterior.

Cada família tem oito canais com autocorrelação AR(1), inovações Student t
e componente comum; alvo independente no nulo. Blocos cronológicos
referência/monitor/avaliação = 160/80/128, com guarda marginal também nas duas
metades da avaliação. A comparação usa três versões, todas sobre exatamente
os mesmos cenários e seeds:

- **A:** controle negativo IID inválido por construção, correção de Bonferroni
  sobre o teste Fisher-z; não representa uma rotina MRC validada.
- **B:** calibração empírica da estatística máxima em null sintético, sem guarda.
- **C:** B com guarda independente, quantis conformais para cada feature (mediana,
  escala IQR, autocorrelação) com divisão Bonferroni; p-valor empírico calculado
  apenas com famílias da calibração que também passaram a guarda.

400 seeds na calibração da guarda; 600 na calibração do teste (575 passaram).
12 seeds de desenvolvimento e 200 de reserva por cenário. Partições
disjuntas e separação temporal verificadas nos testes. O score é a maior
correlação absoluta no bloco de avaliação, sem seleção de janelas futura.

## Reserva real — Dot Cloud Computer, Linux, Python 3.12.16 / NumPy 2.3.5

Uma execução da reserva: 7 cenários × 200 = 1.400 famílias, aproximadamente
22,00 s (calibração 7,42 s). Nenhum uso de computador pessoal.
Valores na tabela: alertas / abstenções, denominador 200 por célula.

| Cenário | A: IID inválido | B: calibrado | C: calibrado + guarda |
|---|---:|---:|---:|
| Nulo estável | 148/0 | 9/0 | 8/6 |
| Sinal plantado | 200/0 | 194/0 | 188/6 |
| Degrau de nível | 148/0 | 9/0 | 0/200 |
| Mudança de escala | 148/0 | 9/0 | 2/180 |
| Tendência gradual | 189/0 | 46/0 | 0/200 |
| Choque tardio | 189/0 | 64/0 | 0/200 |
| OOD rho=.92 (exploratório) | 192/0 | 108/0 | 19/157 |

**Gate experimental: 8/8 aprovado.** No nulo estável, 4,00% de alertas sobre
todas as famílias, 4,12% sobre as 194 que não se abstiveram; abstenção 3%.
No sinal plantado, 94% de detecções (188/200), menor que B (97%, 194/200);
o ganho da guarda é controle das rupturas, não aumento de recall. O JSON
registra denominadores e ICs Wilson 95% para alertas e abstenções.

A mudança de escala produz 2 alertas indevidos em 20 famílias não abstidas:
10% condicional; portanto, não garante eliminação de falso alarme.
O regime OOD estacionário de autocorrelação .92 produz 19 alertas em
43 decisões (44,19% condicional), mesmo abstendo 157/200. Essa é uma falha
de generalização explícita e motivo para **não usar em sensores reais sem
nova calibração independente**. A invariância da família sintética é
necessária à interpretação; abstenção não é acerto, e não-alerta não prova
ausência de relação. O gate exploratório não demonstra validade universal.

## Regressão e reprodução

- R1 6/6 invariantes; benchmark anterior reproduziu nulo 5/80, plantado
  79/80, controle negativo IID inválido 78/80 e 80/80.
- R2b 10/10 invariantes (R2a também 10/10), incluindo seeds disjuntas,
  ausência de vazamento temporal no sinal/choque, escala degenerada,
  valores não finitos, p-valor com empate e estados de abstenção.
- Nenhuma rede neural/graph foi incorporada: não há demonstração independente
  de ganho, e a calibração leve é explicável.
- Inventário de sobreposição por nomes de arquivos na árvore pública MRC:
  auditoria_temporal.py e protocolos_cientificos.py existem; nenhum foi
  modificado. Não se declara integração com MRCF ou com motores existentes,
  nem homologação da interface/instalador ou aplicação em dados reais.

Com Python/NumPy presentes:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B audit_regimes.py --test
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B audit_regimes.py --dev
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B audit_regimes.py --holdout
```

O último comando reproduz a reserva congelada (para auditoria externa,
não seleção/adaptação). `dev_r2a.json`, `dev_r2b.json`, `holdout_r2b.json` e
`regressao_r1_cloud.json` são recibos agregados, sem arrays ou dados privados.
A pré-inscrição, fonte e evidências têm SHA256 registrado no manifesto.

**Política fail-closed:** o único ponto de entrada aceita exclusivamente os
modos sintéticos `--test`, `--dev` e `--holdout`; não recebe arquivo, sensor,
stream, API, modelo ou parâmetro externo. A tentativa de entrada externa
`--test --data hypothetical.csv` devolveu código 2 (`unrecognized arguments`)
sem executar teste ou ler arquivo. O cenário OOD é somente contraprova
experimental, não libera uso operacional: saída fora do domínio calibrado
não pode fundamentar decisão. Qualquer investigação futura sob nova família
sintética exigirá novo pré-registro e reserva independente; não será ajustada
com o holdout atual. A fonte e os resultados congelados permaneceram iguais.
