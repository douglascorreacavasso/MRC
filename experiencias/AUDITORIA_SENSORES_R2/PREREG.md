# Pré-registro: auditoria de sensores não circulares R2

Congelado antes de executar desenvolvimento ou reserva. Escopo fechado: somente
famílias de sensores sintéticos AR(1) com 8 canais, ruído Student t(6), componente
comum nos canais (alvo independente no nulo) e 64 passos de burn-in. Sem entradas
externas, previsões, apostas, recomendações, decisões ou aplicações reais.

## Separação e hipóteses

- Blocos temporais disjuntos: referência 160, monitor 80, avaliação 128
  (subdividida em duas metades de 64 para verificar rupturas tardias).
- Seeds de desenvolvimento 1000–1011; calibração da guarda 20000–20399;
  calibração da estatística 24000–24599; reserva 50000–50199. A reserva é selada
  até finalizar testes técnicos e desenvolvimento; cada família é independente
  entre seeds; cenários emparelhados pela mesma seed.
- Nulo estável autocorrelacionado rho=.78; sinal plantado contemporâneo .65
  somente no bloco de avaliação. Quatro nulos com perturbações: degrau 3.5 do
  alvo, mudança de escala 3x de um canal, tendência gradual 0→6, choque tardio
  4.5 na segunda metade da avaliação. Um nulo OOD com rho=.92 é desafio
  exploratório **fora da garantia**; não entra no gate.
- A: controle negativo IID, aproximação normal Fisher-z e Bonferroni de 8
  canais, deliberadamente inadequado para autocorrelação.
- B: calibração empírica split da estatística máxima de correlação absoluta
  em 600 réplicas independentes do nulo estável, sem guarda.
- C: guarda das mudanças marginais (mediana, escala robusta IQR, autocorrelação
  lag1) usando referência vs monitor e cada metade da avaliação. Limiar de
  quantil conformal 95% calibrado em 400 famílias independentes. Depois,
  calibração do máximo de correlação apenas nas famílias da outra partição
  que passaram a mesma guarda. p=(1+# calibrações >= observado)/(1+ncal).
- A guarda vê os blocos de avaliação, mas não rótulos nem relações alvo-canal;
  mesma política na calibração e na reserva. Não é previsão futura; a tarefa é
  auditoria retrospectiva de janelas independentes em seeds. O p é válido em
  regime conhecido sob intercambiabilidade das famílias (condicionado à
  passagem da guarda e ao limiar congelado), não para sensores arbitrários.
- Empates conservadores. Métricas: alertas, abstenções, não-alertas por regime;
  FPR incondicional e condicional (denominador explícito), Wilson95.
  Abstenção não conta como acerto nem como falso positivo; não-alerta não
  comprova independência.

## Gate fixo experimental

C: taxa de alertas no nulo estável (total e entre não-abstenções) <=10%;
detecção plantada incondicional >=50%; abstenção estável <=15% no nulo e
plantada; abstenção >=70% em cada um dos quatro regimes de ruptura. A
comparação com A e B reporta sempre todos os resultados, mesmo falhas.
Não reajustar o protocolo com a reserva. OOD será reportado separadamente.
Sem módulo neural/grafo: benefício não demonstrado, evitar complexidade.

## Revisão R2b antes da reserva (mudança única)

O primeiro desenvolvimento R2a (12 seeds, recibo dev_r2a.json) detectou
rupturas de nível/tendência/tardias em 12/12 mas escala em apenas 3/12;
misturar mediana, log-escala e lag1 num máximo único penalizou escalas de
unidade diferente. A reserva 50000–50199 não foi executada. R2b substitui o
máximo misto por três máximos marginais separados (sobre sensores e janelas),
cada um calibrado com quantil conformal de alpha=0.05/3, união Bonferroni.
A guarda exige passar os três. A/B, seeds, gerador, limiares de aprovação e
métricas da reserva continuam idênticos. Não haverá ajuste após a reserva.
