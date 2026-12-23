# Perfis de eficácia MRC/MRCF – R1, contraprova

**Não promover.** Investigação de como escolher um método de reconstrução de telemetria de software civil, usando somente séries sintéticas e verdade conhecida. Nenhum dado do usuário, sinais financeiros ou loteria. A experiência não descobre padrões reais nem dá autoridade a uma rede para aprovar uma hipótese.

## Desenho congelado antes da execução
- Cinco métodos reais implementados: mediana5, média5, regressão linear/quadrática e média11.
- Oito famílias de treino (640 séries), três de calibração (150), quatro completamente distintas em reserva (320); duas famílias fora do domínio (160). Semente e tamanhos no código.
- Ruído, outliers, quantização, curvatura, orçamento relativo de processamento e características observáveis. O custo de trabalho é proxy explicitamente definido, não tempo real.
- Comparador determinístico reproduz validação por paridade mascarada nos próprios dados observados, usando o mesmo custo. MLP de 16 unidades aprende o melhor método sintético; grafo de similaridade usa 11 vizinhos de treino, não é rede neural de grafos. A combinação só decide quando as duas concordam, há margem e a entrada está dentro do domínio; caso contrário devolve ao determinístico.
- Modelo de referência é o método de menor erro diante da verdade sintética, só utilizado para rotulagem de treino e avaliação. A família não é feature.
- Limiar de novidade estimado na calibração separada; os controles de novidade também extrapolam limites explícitos de precisão ou orçamento, portanto 160/160 rejeições não provam detecção de toda novidade estrutural.

## Resultados em Windows – Python 3.14.6 / NumPy 2.5.5
| Roteamento | Erro adicional médio vs melhor método | Escolha do melhor método |
|---|---:|---:|
| Determinístico | 0,052745 | 57,81% |
| Neural | 0,100474 | 42,19% |
| Grafo vizinhança | 0,092234 | 48,75% |
| Misto sem guarda | 0,089821 | 45,94% |
| Misto com guarda/fallback | 0,073186 | 51,88% |

O misto propôs 55,94% da reserva, porém aumentou o erro adicional médio em **38,76%**. Passou cobertura e novidade, falhou ganho global e não inferioridade por família: não se integra nem altera MRC/MRCF. Houve ganho local em seno amortecido, 0,05831 → 0,03735 de regret, e deterioração acentuada em curva em sino, 0,09333 → 0,16743. As quatro famílias são poucas para inferência populacional. Duas execuções produziram JSON idêntico.

## Compatibilidade e próximos ensaios
Fontes atuais foram efetivamente consultadas e chamadas com fixtures sintéticas: MRC bloqueou a permutação quando independência não foi declarada; MRCF técnico por blocos replicou um sinal positivo forte, não replicou o nulo e se absteve na deriva. Hashes e commits estão na evidência. A rede proposta nunca muda esses resultados determinísticos.

Próximo ensaio independente deve prever vantagem *sobre o comparador* em vez de classe vencedora, com calibração por família, intervalos conservadores e novos padrões integralmente reservados. A hipótese gerada ao observar R1 não pode usar a reserva R1 para promoção; R1 fica congelado como contraprova de regressão. Não há pesos promovidos, exportação de dados reais ou aprendizagem instalada.
