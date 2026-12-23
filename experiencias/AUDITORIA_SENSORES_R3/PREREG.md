# Pré-registro R3 — guarda do suporte de sensores sintéticos

Experimento fechado independente do holdout R2b. R2b publicado e preservado;
a contraprova rho=.92 revelou 44,2% de alertas dentre decisões. R3 não mede
previsão e não aceita dados externos. A intenção é reduzir decisões quando
a dependência marginal não se encontra no suporte calibrado conhecido.

- Reusar os blocos temporais e gerador AR(1) Student t(6) do R2b: prefixos
  referência 160, monitor 80, avaliação 128, oito canais+alvo, componente
  comum. Sinal plantado .65 só após prefixo. O domínio operacional declarado
  é a família sintética rho=.78, não "todas as séries autocorrelacionadas".
- Quatro partições novas, disjuntas entre si e do R2b: suporte 61000–61399;
  deriva 62000–62399; score 63000–63599; desenvolvimento 64000–64019.
  Reserva independente 70000–70249 (250 famílias por cenário).
- B: calibração empírica do máximo de correlação real no bloco de avaliação,
  sem guarda, com 600 famílias nulas novas. R2b: mesma guarda marginal de
  deriva do candidato anterior, recalibrada com seeds novas; quantis
  Bonferroni por feature e calibração condicional em famílias aceitas.
- R3: antes de medir associação, guarda de domínio usando a mediana da
  autocorrelação lag1 dos nove canais no prefixo inteiro referência+monitor
  (240 samples, sem janela de avaliação). Intervalo conformal bilateral
  alfa=.05 com quantis .975 de rho-estimado e de seu negativo (400 famílias
  nulas rho=.78). Sem dados de fronteira/OOD na calibração. Se fora desse
  intervalo, abstenção com motivo "outside_prefix_support". Caso passe,
  aplicar exatamente a guarda temporal R2b. Calibrar o score em famílias
  da terceira partição que passaram *ambas* as guardas, sem usar labels.
  Se passar, p=(1+#scores >= observado)/(1+n). Empates conservadores.
- 14 cenários emparelhados em seeds: nulos e plantados em rho=.78, .72, .84,
  .50, .92; mais quatro rupturas nulas do R2b (nível, escala, tendência, tardia).
  Para .72/.84 e .50/.92, resultados são testes fora do suporte nominal, não
  garantia de calibração. OOD plantado pode ser recusado; não é falha de
  detecção dentro do domínio. A configuração do gerador não entra como feature.
- Gate fixo: cobertura no nulo e plantado estáveis >=85%; detecção plantada
  estável >=85% de todas as famílias, perda de detecção vs R2b <=10 p.p.;
  alertas falsos no nulo estável incondicional e condicional <=10%;
  abstenção em ambos nulos OOD extremos >=90%, falso alerta incondicional
  <=5%; cada ruptura >=70% abstenção. Alertas condicionais, cobertura,
  motivos de abstenção e Wilson95 reportados separadamente em todos cenários.
  Se não houver decisão, taxa condicional indefinida (null, não zero).
  Amostras decididas OOD pequenas não sustentam garantia; fronteiras
  exploratórias, sem gate. Não aprovar apenas abstendo tudo.
- Após desenvolvimento, congelar e executar nova reserva uma única vez.
  Se falhar, declarar, sem reajustar com a reserva. Sem integração
  neural/grafo ou operacional; sem dados reais, apostas ou decisões.
