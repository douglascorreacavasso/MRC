# R2 perfis de eficácia — correção experimental, ainda não promover

R1 demonstrou que concordância de rede neural e vizinhança não substitui custo. Em R2, as quatro antigas famílias reservadas, já observadas, entraram **somente no treinamento**. Três novas famílias de calibração e quatro novas de reserva foram congeladas antes da execução, com nova semente. O alvo da MLP/vizinhança passou da classe vencedora à vantagem esperada sobre o comparador determinístico.

A decisão usa limite conservador da superestimação de vantagem por família de calibração, tomando o maior quantil 90%. Não é garantia estatística para famílias futuras. Se a vantagem estimada não supera o limite, não troca de método.

Resultado real: em 320 séries novas, a versão sem guarda escolheu o ótimo em 68,44% vs 63,44% determinístico, mas piorou o regret de 0,030354 para 0,037183. A guarda evitou essa regressão integralmente: 0 trocas de método, cobertura 0%, regret exatamente igual ao baseline. Rejeitou 160/160 controles de novidade com limites explícitos. Passou não inferioridade e abstenção, falhou ganho e cobertura. Limite de vantagem 0,567557 determinado exclusivamente na calibração. A versão R2 não deve ser promovida.

O resultado exemplifica por que acurácia não é suficiente: errar em uma série de alto custo pode anular numerosos acertos pequenos. O próximo teste precisa prever custo por algoritmo e intervalos calibrados por região de características com volume suficiente, validando novas famílias. Não reduzir a exigência só para fazer passar. Sem dados reais, pesos instalados, integração efetiva ou alteração da versão atual.

Windows Python 3.14.6, NumPy 2.5.5. Código executado em pasta exclusiva de QA; os resultados e famílias estão na evidência.
