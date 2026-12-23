# MRC R3 — guarda de domínio para sensores sintéticos

Candidata científica isolada, executada no Dot Cloud Computer (Linux,
Python 3.12.16, NumPy 2.3.5, uma thread numérica). A base R2b publicada
`c47f746faa2b6f5643a550bc9b3b10047ea29aed` permanece intacta. R3 importa
somente a fonte sintética R2b e exige seu SHA256 exato. Nenhum arquivo
externo, dado real, modelo pesado, previsão, aposta ou decisão foi usado.
Não houve uso do computador pessoal nem integração operacional.

## Protocolo e resultados

O pré-registro local `acc96c7267d38ae968f3cdeb9038dd7b6105de42` foi
congelado antes de desenvolvimento/reserva; desenvolvimento (20 seeds)
congelado em `044e6189c0b77fd5bd2978895c3ed14b9fc180bd`, sem alteração
da regra. As partições novas de suporte e deriva (400 cada), score (600),
desenvolvimento (20) e reserva (250) são disjuntas entre si e das anteriores.
R2b é recalibrado na mesma nova partição para comparação justa com R3.

R3 mede mediana de lag1 nos nove sinais durante a referência+monitor
(240 instantes, sem usar a janela de associação) e exige estimativa dentro
de intervalo conformal bilateral calibrado **somente** no nulo rho=.78.
Em seguida aplica a guarda temporal R2b e calcula p-valor empírico
condicionado às duas guardas. O intervalo de estimativas marginais é
[0,7335231237; 0,7996612944], não um intervalo de parâmetros verdadeiros.
Das 600 famílias de calibração do score, 579 passaram R2b e 538 passaram R3.

Reserva executada uma vez: 250 seeds × 14 cenários = **3.500 famílias**.
Duração 46,36 s, incluindo 16,24 s de calibração. Nenhum reajuste após
a reserva. Cada célula abaixo é alertas / abstenções, denominador 250.

| Cenário | B calibrado sem guarda | R2b deriva | R3 suporte + deriva |
|---|---:|---:|---:|
| Nulo estável .78 | 12/0 | 13/14 | 11/30 |
| Plantado estável .78 | 243/0 | 227/16 | 215/31 |
| Nulo fronteira .72 | 3/0 | 3/8 | 0/220 |
| Plantado fronteira .72 | 244/0 | 236/8 | 28/220 |
| Nulo fronteira .84 | 42/0 | 36/37 | 0/247 |
| Plantado fronteira .84 | 237/0 | 201/40 | 3/247 |
| Nulo OOD .50 | 0/0 | 0/58 | 0/250 |
| Plantado OOD .50 | 247/0 | 188/59 | 0/250 |
| Nulo OOD .92 | 137/0 | 32/190 | 0/250 |
| Plantado OOD .92 | 237/0 | 54/191 | 0/250 |
| Degrau nível | 12/0 | 0/250 | 0/250 |
| Mudança escala | 12/0 | 3/229 | 2/232 |
| Tendência | 48/0 | 0/250 | 0/250 |
| Choque tardio | 81/0 | 0/250 | 0/250 |

**Gate experimental pré-registrado 14/14 aprovado.** Nulo estável R3:
4,4% alertas incondicionais, 11/220=5% condicionais, cobertura 88%.
Plantado estável: 215/250=86% detecção incondicional, 215/219=98,17%
condicional, cobertura 87,6%; 4,8 p.p. menos detecção incondicional
que R2b (227/250=90,8%), o custo de limitar suporte.
O teste exige cobertura e recall estável >=85%; não seria aprovado
se abstivesse de todas as famílias.

No nulo OOD .92, a contraprova nova de R2b deu 32 falsos alertas em
60 decisões (53,33%), enquanto R3 recusou todas as 250 famílias por
suporte, sem emitir alerta. **Taxa condicional R3 é indefinida, não 0%**.
O mesmo ocorreu em ambas as classes OOD .50 e .92. Isto é recusa
justificada pelo suporte calibrado, não evidência de previsão/diagnóstico
fora do domínio. Nas fronteiras .72/.84 a cobertura cai a 12% e 1,2%,
inclusive nos sinais plantados; a regra estreita não resolve essas famílias.
Na ruptura de escala, R3 ainda emite 2 alertas entre 18 decisões
(11,11% condicional). Não há garantia de eliminar falso alarme.
Todos os denominadores, motivos e IC Wilson95 estão em holdout.json.

## Regressão e transferência de experiência

R1 6/6, R2b 10/10, R3 10/10 invariantes. Teste CLI rejeitou entrada
externa `--test --data hypothetical.csv` com exit 2 e sem leitura.
O CLI só fornece `--test`, `--dev`, `--holdout` para casos sintéticos;
regimes não declarados rejeitados pelo gerador. A avaliação OOD é
contraprova, **não** autorização operacional. Qualquer extensão exige
protocolo e reserva futuros novos; não treinar/ajustar com esta reserva.

`experience_index.json` fornece índice versionado, 14 IDs de casos
agregados, dedupe por chave baseada em SHA256 da reserva, compatibilidade
da fonte R2b e contagens verificadas. Serve para importar evidência local
sem executar novamente o experimento, sem pesos, aprendizado fictício,
rede neural ou alteração automática de parâmetros. Importação deve conferir
SHA256SUMS e manter separadas as partições de dev e reserva. A própria
máquina pode guardar o índice junto ao arquivo, sem recalcular.
Não se declara integração com MRCF, grafo, motor neural ou produção.

Para auditoria externa deliberada, Python/NumPy já instalados:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B audit_domain.py --test
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B audit_domain.py --dev
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B audit_domain.py --holdout
```

A reprodução da reserva é opcional para auditor independente, não requerida
para transferência, aprendizado de histórico ou uso local; não deve ser
usada para seleção de parâmetros. Os recibos contêm apenas agregados e
seeds declaradas, não arrays de sensores nem dados privados.
