# Auditoria de sensores ciclicos R1 — candidata experimental

**Escopo:** controle de falsas descobertas em 12 canais Gaussianos sinteticos de sensores com autocorrelacao e estrutura circular estacionaria conhecida. Nao aceita dados externos, nao faz previsao de sorteios, recomendacoes, ranking de numeros ou decisoes financeiras. Nao e uma rotina de producao e nao altera nenhum motor existente.

## Protocolo

- Gerador local fechado: ruido Gaussiano independente convolvido em anel de 128 amostras, largura 9, componente comum entre canais.
- Nulo: alvo independente; alternativa claramente plantada: pequena combinacao do canal 0 e ruido independente. A amostra tem forte dependencia temporal.
- Estatistica global: maior correlacao absoluta sobre os 12 canais; todas as 128 rotacoes do alvo, incluindo a observada, preservam a autocorrelacao e a dependencia da familia. Sob esse nulo sintetico especifico, a invariancia circular garante a interpretacao do teste exato por grupo. Empates tratados conservadoramente.
- Controle negativo comparativo: 511 permutacoes IID (inadequadas por construcao), aplicando a mesma estatistica global. Nao representa o MRC valido.
- 12 seeds de desenvolvimento separadas de 80 seeds de reserva; limites fixados no codigo antes da execucao, sem ajuste posterior. O gate exploratorio e taxa nula observada <=15% e taxa de deteccao >=40%, com alpha nominal de 5%. O gate tolerante nao significa calibracao exata em dados reais.
- O protocolo MRC existente, `programa/ferramentas/protocolos_cientificos.py` (commit ff9a00bf123bbd7daaca0b814eba1b348934c98f, blob 9ef7142e1e88592c09b3ff0c132acf59416652ca), foi realmente chamado no Windows e **absteve corretamente** quando a independencia foi declarada falsa. O novo recorte nao o substitui.

## Resultado real Windows

| Grupo | Familias | Rotacao | Controle IID invalido |
|---|---:|---:|---:|
| Sem dependencia (reserva) | 80 | 5 (6,25%) | 78 (97,5%) |
| Dependencia plantada (reserva) | 80 | 79 (98,75%) | 80 (100%) |

IC Wilson 95% para rotacao no nulo: 2,70–13,81%. Seis invariantes passaram. Uma dependencia plantada nao foi detectada e cinco nulos foram rejeitados; estes casos nao devem ser ocultados. A evidencia JSON contem desenvolvimento e reserva, com ambiente e hashes.

Reproducao com Python/NumPy ja disponiveis, sem instalar:
```text
python audit_sensores.py --test
python audit_sensores.py --dev
python audit_sensores.py
```

## Como os materiais da pasta podem enriquecer o ecossistema sem repetir funcoes

Inventario por metadados da pasta autorizada: 161 arquivos (74 XLSX, 58 PNG, restante documentos, scripts e arquivos compactados, entre outros). O executor historico V3 anuncia 500 mil IDs, 9.288 combinacoes implementadas e 490.712 explicitamente bloqueadas. Nada disso equivale a 500 mil evidencias. Nenhum macro, arquivo comprimido, BAT ou experimento de loteria foi executado, e nao houve leitura/publicacao de resultados de apostas. Conteudo nao verificado permanece fonte pendente; nao foi copiado para GitHub.

| Ideia tecnicamente transferivel | Sobreposicao existente | Proxima prova neutra |
|---|---|---|
| Recibos, retomada e versao/hashes do executor | MRC V3 descreve checkpoint; MRC 0.1.27 declara rastreador, fila e reserva | Contrato de ledger e invalidacao em cadeia para testes sintéticos de sensores, sem alterar a fila original |
| Multiplicidade e falsos padroes sob dependencia | MRC tem auditoria temporal por blocos e protocolo de permutacao com abstencao; MRCF tem incerteza/curvatura | Este R1 circular isolado; extensao para dados nao circulares exigiria justificativa nova e validacao independente |
| Contagens, simetria, formas e series | MRC/MRCF ja investigam padroes e curvaturas; acervos antigos contem referencias visuais e tabelas | Testes metamorfos de invariancia, reconstrucoes geometricas artificiais e controles negativos, sem extrapolar para sorteios |
| Incerteza sob deriva e extremos | MRCF candidato de 23/12 usa abstencao por ruptura observada; limites explicitados | Experimentos de sensores com mudancas de regime e choques nao observaveis, sem prometer previsibilidade |
| Evidencia e comparacao estatistica | PREGÃO 0.0.32 ja declara simulacao temporal, risco e trilha documental | Apenas reuso de validacao e proveniencia em cenarios didaticos ficticios; nenhum mercado/ordem real |
| Historico de experimentos e avaliacao de aprendizado | MRC V3 e 0.1.27 ja tem registros e selecao; quatro Fabricas/MOTRIZ oferecem gates | Integracao eventual de recibos PACTO/MAR e familias bloqueadas; nenhuma rede neural treinada nesta rodada. Evitar automatizar escolhas se nao houver ganho em holdout independente. |

Mega-Sena permanece acervo cientifico sem instalador homologado. MRC 0.1.27 ja tinha desenvolvimento posterior ao material V3; nao iniciar duplicata nem modificar processos. A coleta nova foi restrita ao inventario e aos documentos tecnicos da fila, nao aos dados pessoais, previsoes ou estrategias de apostas. A branch candidata contem apenas fonte e evidencias sinteticas deste experimento. Nao declara conclusao da fila dos 500 mil nem homologacao dos projetos MRCF, PREGÃO ou Mega.

**Limite:** a invariancia circular nao pode ser pressuposta para series cronologicas reais, sujeitas a tendencia, quebra estrutural, sazonalidade nao estacionaria ou correlacoes entre fontes. Para esses casos o resultado e desconhecido; o teste nao aceita entrada externa. Nao representa uma descoberta causal nem uma politica de decisao.
