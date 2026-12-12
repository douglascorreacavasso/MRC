# Referências técnicas da ampliação do MCR

O catálogo usa como régua documentação primária/oficial. A presença de um método na lista não significa que ele prevê loteria; significa apenas que existe um adaptador candidato a ser testado causalmente.

- SciPy Statistics: distribuições, testes, correlações, KDE e quasi-Monte Carlo — https://docs.scipy.org/doc/scipy/reference/stats.html
- scikit-learn: regressão, classificação, clustering, seleção e detecção de anomalias — https://scikit-learn.org/stable/user_guide.html
- statsmodels: modelos estatísticos, econometria e séries temporais — https://www.statsmodels.org/stable/user-guide.html
- Darts: modelos estatísticos, ML, redes temporais, ensembles e previsão conformal — https://unit8co.github.io/darts/generated_api/darts.models.forecasting.html
- PyOD: famílias de detecção de anomalias — https://pyod.readthedocs.io/en/latest/pyod.html

Contrato: entrada disponível até `t-1`; alvo em `t`; treino/validação/teste temporal; correção por múltiplas comparações; três confirmações prospectivas antes de promover uma candidata.
