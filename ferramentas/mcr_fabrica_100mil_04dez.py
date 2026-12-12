#!/usr/bin/env python3
"""Inventário do MCR/Mega + catálogo ampliado + 100 mil receitas causais.

Infraestrutura criada pelo Codex em 04/12/2026. Não altera as 47 técnicas
originais. Todas as receitas usam somente informação disponível até t-1.
"""
from __future__ import annotations

import ast
import csv
import hashlib
import itertools
import json
import re
import shutil
import sqlite3
from pathlib import Path

MCR = Path(r"E:\PROJETOS\MCR - padro de dados massivos")
SAIDA = MCR / "FABRICA_100MIL_04DEZ"

# Famílias adicionais: métodos conhecidos de probabilidade, estatística,
# séries temporais, sinais, finanças, grafos, ML e busca combinatória.
ADICIONAIS = {
    "probabilidade_discreta": "Bernoulli Binomial Hipergeometrica Multinomial Poisson Geometrica BinomialNegativa BetaBinomial PoissonBinomial Wallenius FisherNaoCentral UrnaPolya MarkovDiscreta CadeiaAbsorvente ProcessoRenovacao ProcessoPontual Hawkes CouponCollector Occupancy BootstrapParametrico MonteCarlo QuasiMonteCarlo LatinHypercube ImportanceSampling RejectionSampling SequentialMonteCarlo MCMC Gibbs MetropolisHastings HamiltonianMonteCarlo NestedSampling".split(),
    "distribuicoes_continuas": "Normal Lognormal Exponencial Gamma Beta Weibull Gumbel Frechet Pareto Cauchy StudentT ChiQuadrado F LevyEstavel GeneralizedExtremeValue GeneralizedPareto JohnsonSU SkewNormal VonMises Dirichlet Wishart GaussianMixture KernelDensity CopulaGaussiana CopulaT CopulaClayton CopulaGumbel CopulaFrank".split(),
    "inferencia_testes": "TesteBinomial FisherExato QuiQuadrado CressieRead KolmogorovSmirnov AndersonDarling CramerVonMises ShapiroWilk JarqueBera TTeste Wilcoxon MannWhitney KruskalWallis Friedman Permutacao Randomizacao BootstrapCI BayesFactor LikelihoodRatio Wald ScoreTest CorrecaoBonferroni Holm Hochberg BenjaminiHochberg BenjaminiYekutieli StoreyQ HigherCriticism LocalFDR EValue SequentialProbabilityRatio ConformalPValue".split(),
    "associacao_informacao": "Pearson Spearman Kendall ChatterjeeXi DistanceCorrelation MutualInformation ConditionalMutualInformation MIC HSIC HoeffdingD MaximalCorrelation CanonicalCorrelation PartialCorrelation TransferEntropy GrangerCausality DirectedInformation EntropiaShannon EntropiaRenyi EntropiaTsallis SampleEntropy ApproximateEntropy PermutationEntropy LempelZiv ComplexidadeKolmogorovAprox JensenShannon KullbackLeibler Wasserstein EnergyDistance MMD".split(),
    "series_temporais": "NaiveMean NaiveSeasonal NaiveDrift MovingAverage EWMA Holt HoltWinters ETS AR ARMA ARIMA SARIMA ARIMAX VAR VARMA VARIMA VECM AutoReg DistributedLag StateSpace KalmanFiltro KalmanSuavizador FiltroParticulas HiddenMarkov HiddenSemiMarkov RegimeSwitching MarkovSwitching StructuralTimeSeries DynamicLinearModel GaussianProcess Croston SBA TSB Theta FourTheta TBATS BATS Prophet MSTL STL DecomposicaoClassica SSA SingularSpectrum MatrixProfile MotifDiscovery DiscordDiscovery ChangePointCUSUM PELT BinarySegmentation BayesianChangePoint BOCPD RupturesTrend SeasonalHybridESD".split(),
    "sinais_caos": "FFT STFT WaveletDWT WaveletCWT HilbertTransform Cepstrum Autocorrelation PartialAutocorrelation CrossCorrelation Coherence Periodogram Welch Multitaper LombScargle SavitzkyGolay Butterworth Chebyshev KalmanDenoise EMD EEMD CEEMDAN RecurrencePlot RecurrenceQuantification LyapunovExponent HurstExponent DFA DetrendedCrossCorrelation CorrelationDimension FalseNearestNeighbors TakensEmbedding ReservoirComputing EchoStateNetwork KoopmanDMD SINDy CellularAutomata SymbolicDynamics".split(),
    "econometria_bolsa": "RetornoSimples RetornoLog VolatilidadeRealizada ATR TrueRange ParkinsonVolatility GarmanKlass RogersSatchell YangZhang ARCH GARCH EGARCH GJRGARCH APARCH FIGARCH HARVolatility EWMAvol ValueAtRisk ExpectedShortfall Drawdown MaxDrawdown Calmar Sharpe Sortino Omega Treynor JensenAlpha InformationRatio BetaCAPM FamaFrench3 FamaFrench5 Carhart MomentumCrossSection MomentumTimeSeries CointegracaoEngleGranger CointegracaoJohansen PairTrading SpreadZScore OrnsteinUhlenbeck HalfLife MeanReversion HurstMarket ADF KPSS PhillipsPerron VarianceRatio AmihudLiquidity KyleLambda RollSpread OrderImbalance VPIN VolumeProfile VWAP TWAP OBV AccumulationDistribution MoneyFlowIndex RSI MACD ROC StochasticOscillator WilliamsR CCI BollingerBands KeltnerChannels DonchianChannels Ichimoku ParabolicSAR ADX Aroon ChaikinOscillator TRIX DPO FisherTransform FractalDimension MarketRegime RiskParity MinimumVariance MaximumDiversification BlackLitterman KellyCriterion CVaROptimization HierarchicalRiskParity".split(),
    "aprendizado_maquina": "RegressaoLinear Ridge Lasso ElasticNet LogisticRegression NaiveBayes KNN SVM OneClassSVM DecisionTree RandomForest ExtraTrees GradientBoosting AdaBoost HistGradientBoosting XGBoost LightGBM CatBoost IsolationForest LocalOutlierFactor EllipticEnvelope DBSCAN HDBSCAN KMeans MiniBatchKMeans GaussianMixture SpectralClustering AgglomerativeClustering Birch PCA IncrementalPCA KernelPCA ICA NMF FactorAnalysis UMAP TSNE Autoencoder VariationalAutoencoder RNN LSTM GRU TCN Transformer TFT NBEATS NHiTS DLinear NLinear TiDE TSMixer PatchTST GraphNeuralNetwork TemporalGraphNetwork BayesianNetwork MarkovRandomField RuleFit SymbolicRegression GeneticProgramming CrossEntropyMethod BayesianOptimization Hyperband SuccessiveHalving Stacking Bagging Boosting MixtureOfExperts ConformalPrediction QuantileRegression IsotonicCalibration PlattCalibration".split(),
    "combinatoria_grafos": "Combinacoes Permutacoes InclusaoExclusao GeradoraOrdinaria GeradoraExponencial RecorrenciaLinear ProgramacaoDinamica BranchAndBound BeamSearch AStar SimulatedAnnealing TabuSearch GeneticAlgorithm DifferentialEvolution ParticleSwarm AntColony HarmonySearch ConstraintProgramming SAT MaxSAT IntegerProgramming SetCover ExactCover DancingLinks BlockDesign BalancedIncompleteBlockDesign CoveringDesign LottoDesign GrayCode DeBruijnSequence LatinSquare OrthogonalArray SteinerSystem RamseyGraph ErdosRenyi SmallWorld ScaleFree CommunityLouvain CommunityLeiden PageRank HITS CentralidadeBetweenness CentralidadeEigenvector MotifGrafo GraphKernel WeisfeilerLehman RandomWalk Node2Vec".split(),
}

FEATURES = [
    "freq_dezena", "atraso_dezena", "tempo_desde_ultimo", "coocorrencia", "coocorrencia_condicional",
    "eco_lag", "soma", "soma_digitos", "amplitude", "saltos", "paridade", "primalidade", "fibonacci",
    "triangular", "quadrado", "residuo_modular", "terminacao", "decada", "quadrante", "moldura",
    "centroide", "excentricidade", "grafo_dezenas", "comunidade_grafo", "pagerank_dezena", "entropia",
    "informacao_mutua", "hurst", "lyapunov", "fft_potencia", "wavelet_energia", "matrix_profile",
    "mudanca_regime", "volatilidade_acertos", "retorno_log_score", "momentum_score", "reversao_media",
    "bollinger_score", "rsi_score", "macd_score", "garch_score", "var_score", "cvar_score", "copula_score",
    "bayes_posterior", "markov_transicao", "hmm_estado", "kalman_inovacao", "poisson_intensidade",
    "hawkes_intensidade", "fantasma_residuo", "fantasma_completa_soma", "fantasma_periodico",
    "astral_signo", "astral_aspecto", "astral_lua", "numerologia_data", "bazi", "tzolkin", "taro",
    "votos_tecnicas", "forca_tecnica", "erro_grupo", "persistencia_grupo", "cobertura_uniao",
]
TRANSFORMS = ["identidade", "diferenca", "segunda_diferenca", "log1p", "raiz", "quadrado", "cubo", "reciproco_seguro", "rank", "quantil", "zscore", "robust_z", "winsor", "clip", "sigmoide", "tanh", "seno", "cosseno", "fase_circular", "residuo_mod"]
WINDOWS = [5, 8, 10, 13, 20, 25, 30, 34, 43, 50, 75, 100, 150, 250, 400, 610]
LAGS = [1, 2, 3, 5, 8, 13, 21, 34, 43, 47, 52, 89]
AGGREGATORS = ["media", "mediana", "soma", "min", "max", "desvio", "mad", "quantil25", "quantil75", "ewma", "slope", "entropy", "mutual_info", "tail_prob", "bayes_mean"]
NORMALIZERS = ["nenhuma", "zscore_janela", "robust_janela", "rank_60", "softmax", "minmax", "quantile", "l1", "l2", "calibracao_isotonica"]
MODELS = ["score_linear", "naive_bayes", "logistica", "ridge", "elastic_net", "random_forest", "gradient_boost", "hmm", "kalman", "arima", "garch", "copula", "graph_rank", "symbolic", "rulefit", "isolation", "matrix_profile", "change_point", "ensemble_rank", "conformal"]
SELECTORS = ["top6", "top10", "top15", "top20", "diversidade_decada", "paridade_3x3", "cobertura_gulosa", "portfolio_min_corr", "pareto_score_risco", "amostragem_calibrada"]
VALIDATORS = ["walk_forward", "expanding_window", "rolling_window", "blocked_cv", "purged_cv", "bootstrap_blocos", "permutacao_temporal", "mega_simulada", "controle_desalinhado", "prospectivo_regra3"]


def catalogo_existente() -> list[dict]:
    itens: list[dict] = []
    def add(tipo: str, nome: str, fonte: str, detalhe: str = "") -> None:
        itens.append({"estado": "existente", "categoria": tipo, "nome": nome, "fonte": fonte, "formula": detalhe})

    arq47 = MCR / "CHUTES_AGRUPADOS_23NOV/fontes/regerado47/linhas_de_chute.csv"
    with arq47.open(encoding="utf-8-sig", newline="") as fh:
        for nome in sorted({r["fonte"] for r in csv.DictReader(fh)}):
            add("tecnica_mega_47", nome, str(arq47), "gera 6 dezenas usando somente histórico anterior")

    lab = MCR / "VARREDURA_COMPLETA_01DEZ/lab_teste_exato.csv"
    if lab.exists():
        with lab.open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        col = next((c for c in rows[0] if c.lower() in ("tecnica", "nome", "id")), None) if rows else None
        if col:
            for nome in sorted({r[col] for r in rows if r.get(col)}):
                add("laboratorio_esoterico_99", nome, str(lab), "marcação por concurso; teste hipergeométrico exato")

    calc = MCR / "MEGA_REAL/entradas/real/calculos.csv"
    with calc.open(encoding="utf-8-sig", newline="") as fh:
        cab = next(csv.reader(fh, delimiter=";"))
    for nome in cab[1:]:
        add("calculo_mega", nome, str(calc), "coluna calculada por concurso")

    alvos = [MCR / p for p in ("MCR_V4", "MCR_V6", "PROGRAMA/mcrmeta", "FANTASMA_FORMULAS_25NOV",
                              "LEVA_CINZA_02DEZ", "VARREDURA_COMPLETA_01DEZ",
                              "SAIDA_FINAL_26NOV/copia_ML2")]
    mega_atual = Path(r"D:\PROGRAMAS\MY_AI\MEGA SENA\Machine_Learning_MEGA\Machine_Learning_3\Machine_Learning_3\Machine_Learning_2")
    if mega_atual.exists():
        alvos.append(mega_atual)
    excluidos = {".venv", "venv", "env", "site-packages", "dist-packages", "node_modules", "__pycache__", ".git", "build", "dist"}
    for alvo in alvos:
        arquivos = alvo.rglob("*.py") if alvo.is_dir() else [alvo]
        for p in arquivos:
            if any(parte.lower() in {x.lower() for x in excluidos} for parte in p.parts):
                continue
            try:
                tree = ast.parse(p.read_text(encoding="utf-8-sig", errors="ignore"))
            except (SyntaxError, OSError):
                continue
            for no in ast.walk(tree):
                if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)) and not no.name.startswith("_"):
                    doc = ast.get_docstring(no) or ""
                    add("metodo_codigo", no.name, f"{p}:{no.lineno}", " ".join(doc.split())[:300])
                elif isinstance(no, ast.ClassDef) and not no.name.startswith("_"):
                    add("classe_metodo", no.name, f"{p}:{no.lineno}", "classe implementada")

    # Deduplica por categoria+nome, preservando a primeira fonte concreta.
    unicos = {}
    for x in itens:
        unicos.setdefault((x["categoria"], x["nome"]), x)
    return sorted(unicos.values(), key=lambda x: (x["categoria"], x["nome"].lower()))


def normalizar(nome: str) -> str:
    return re.sub(r"[^a-z0-9]", "", nome.lower())


def catalogo_adicional(existentes: list[dict]) -> list[dict]:
    itens = []
    ja = {normalizar(x["nome"]) for x in existentes}
    for categoria, nomes in ADICIONAIS.items():
        for nome in nomes:
            if normalizar(nome) in ja:
                continue
            itens.append({"estado": "acrescentado", "categoria": categoria, "nome": nome,
                          "fonte": "catálogo técnico MCR 04DEZ; implementar/avaliar por adaptador",
                          "formula": f"aplicar {nome} aos vetores causais até t-1; calibrar probabilidade e comparar com hipergeométrica"})
            ja.add(normalizar(nome))
    return itens


def escrever_catalogo(path: Path, itens: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["estado", "categoria", "nome", "fonte", "formula"], delimiter=";")
        w.writeheader(); w.writerows(itens)


def gerar_receitas(n: int = 100_000) -> dict:
    jsonl = SAIDA / "RECEITAS_100MIL.jsonl"
    banco = SAIDA / "receitas_100mil.sqlite"
    if banco.exists():
        banco.unlink()
    db = sqlite3.connect(banco)
    db.execute("CREATE TABLE receitas(id TEXT PRIMARY KEY, ordinal INTEGER UNIQUE, feature TEXT, transformacao TEXT, janela INTEGER, lag INTEGER, agregador TEXT, normalizacao TEXT, modelo TEXT, seletor TEXT, validacao TEXT, formula TEXT, causal INTEGER, status TEXT)")
    db.execute("CREATE INDEX idx_receitas_familia ON receitas(feature, modelo, validacao)")
    dims = [FEATURES, TRANSFORMS, WINDOWS, LAGS, AGGREGATORS, NORMALIZERS, MODELS, SELECTORS, VALIDATORS]
    total_espaco = 1
    for d in dims:
        total_espaco *= len(d)
    lote = []
    with jsonl.open("w", encoding="utf-8") as out:
        # stride coprimo com o espaço garante combinações não repetidas.
        stride = 104_729
        for ordinal in range(n):
            x = (ordinal * stride + 20_261_204) % total_espaco
            vals = []
            for d in reversed(dims):
                vals.append(d[x % len(d)]); x //= len(d)
            feature, trans, janela, lag, agg, norm, model, selector, validator = reversed(vals)
            formula = (f"{selector}({model}({norm}({agg}({trans}({feature}[t-{lag}-w:t-{lag}],w={janela}))))); "
                       f"validar={validator}; alvo=t; dados<=t-1")
            rid = "R" + hashlib.sha256(formula.encode()).hexdigest()[:16].upper()
            rec = {"id": rid, "ordinal": ordinal + 1, "feature": feature, "transformacao": trans,
                   "janela": janela, "lag": lag, "agregador": agg, "normalizacao": norm, "modelo": model,
                   "seletor": selector, "validacao": validator, "formula": formula,
                   "causal": True, "status": "candidata_nao_comprovada"}
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            lote.append((rid, ordinal + 1, feature, trans, janela, lag, agg, norm, model, selector, validator, formula, 1, "candidata_nao_comprovada"))
            if len(lote) == 2000:
                db.executemany("INSERT INTO receitas VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", lote); lote.clear()
        if lote:
            db.executemany("INSERT INTO receitas VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", lote)
    db.commit()
    distintos = db.execute("SELECT COUNT(*),COUNT(DISTINCT id),COUNT(DISTINCT formula) FROM receitas").fetchone()
    por_modelo = dict(db.execute("SELECT modelo,COUNT(*) FROM receitas GROUP BY modelo"))
    db.close()
    return {"solicitadas": n, "gravadas": distintos[0], "ids_unicos": distintos[1], "formulas_unicas": distintos[2],
            "espaco_combinatorio": total_espaco, "por_modelo": por_modelo}


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(__file__), SAIDA / "mcr_fabrica_100mil_04dez.py")
    refs = Path(__file__).with_name("mcr_fabrica_referencias_04dez.md")
    if refs.exists():
        shutil.copy2(refs, SAIDA / "REFERENCIAS.md")
    existentes = catalogo_existente()
    adicionais = catalogo_adicional(existentes)
    escrever_catalogo(SAIDA / "PASSO_1_CATALOGO_EXISTENTE.csv", existentes)
    escrever_catalogo(SAIDA / "PASSO_2_CATALOGO_AMPLIADO.csv", existentes + adicionais)
    resumo_receitas = gerar_receitas()
    resumo = {
        "catalogo_existente": len(existentes),
        "por_categoria_existente": {k: sum(x["categoria"] == k for x in existentes) for k in sorted({x["categoria"] for x in existentes})},
        "metodos_acrescentados": len(adicionais),
        "por_categoria_acrescentada": {k: sum(x["categoria"] == k for x in adicionais) for k in sorted(ADICIONAIS)},
        "receitas": resumo_receitas,
        "regra_de_evidencia": "receita é candidata; só vira regra após vencer linha de base em teste cego e 3 concursos prospectivos",
        "autoria": "catálogo/fábrica criados por Codex; técnicas antigas permanecem atribuídas às fontes originais",
    }
    (SAIDA / "RESUMO.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")
    secoes = ["# Lista legível das técnicas e métodos", ""]
    for titulo, filtro in (("47 técnicas históricas da Mega", "tecnica_mega_47"),
                           ("99 técnicas do Laboratório Esotérico", "laboratorio_esoterico_99"),
                           ("29 cálculos derivados da Mega", "calculo_mega")):
        secoes += [f"## {titulo}", "", ", ".join(x["nome"] for x in existentes if x["categoria"] == filtro), ""]
    secoes += ["## Métodos implementados no código", "",
               f"Há {sum(x['categoria'] in ('metodo_codigo','classe_metodo') for x in existentes)} funções/classes com fonte e linha no `PASSO_1_CATALOGO_EXISTENTE.csv`.", ""]
    for cat in sorted(ADICIONAIS):
        secoes += [f"## Acrescentados — {cat}", "", ", ".join(x["nome"] for x in adicionais if x["categoria"] == cat), ""]
    (SAIDA / "LISTA_LEGIVEL.md").write_text("\n".join(secoes), encoding="utf-8")

    validacao = {"passo1_nao_vazio": bool(existentes), "tecnicas_47": sum(x["categoria"] == "tecnica_mega_47" for x in existentes),
                 "laboratorio_99": sum(x["categoria"] == "laboratorio_esoterico_99" for x in existentes),
                 "adicionais_sem_nome_duplicado": len({normalizar(x["nome"]) for x in adicionais}) == len(adicionais),
                 "receitas_100mil": resumo_receitas["gravadas"] == 100_000,
                 "ids_unicos": resumo_receitas["ids_unicos"] == 100_000,
                 "formulas_unicas": resumo_receitas["formulas_unicas"] == 100_000}
    validacao["passou"] = all(validacao.values())
    (SAIDA / "VALIDACAO.json").write_text(json.dumps(validacao, ensure_ascii=False, indent=2), encoding="utf-8")
    linhas = ["# MCR — inventário, ampliação e fábrica de 100 mil receitas", "",
              "## Resultado", "", f"- Passo 1: **{len(existentes)}** itens existentes inventariados diretamente do código e das tabelas.",
              f"- Passo 2: **{len(adicionais)}** métodos adicionais acrescentados ao catálogo.",
              f"- Passo 3: **{resumo_receitas['gravadas']:,}** receitas causais únicas materializadas.".replace(",", "."),
              f"- Espaço combinatório disponível: **{resumo_receitas['espaco_combinatorio']:,}**.".replace(",", "."), "",
              "## Contrato", "", "Cada receita usa dados até t−1. Nenhuma é declarada vencedora por ter sido criada. A promoção exige linha de base, teste cego temporal, correção por múltiplos testes e três resultados prospectivos.", "",
              "## Arquivos", "", "- `PASSO_1_CATALOGO_EXISTENTE.csv`: lista auditável do que já existia.",
              "- `PASSO_2_CATALOGO_AMPLIADO.csv`: lista anterior + métodos acrescentados.",
              "- `RECEITAS_100MIL.jsonl`: uma receita completa por linha.",
              "- `receitas_100mil.sqlite`: consulta paginada, índices e execução futura.",
              "- `RESUMO.json`: contagens e prova de unicidade."]
    (SAIDA / "LEIA_PRIMEIRO.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    (SAIDA / "INTERFACE.md").write_text("# Interface\n\nTabela SQLite `receitas`: filtre por `feature`, `modelo` e `validacao`. A fórmula é uma DSL causal; adaptadores executores devem aceitar somente `dados<=t-1`.\n", encoding="utf-8")
    (SAIDA / "ESTADO.md").write_text("# Estado\n\nCatálogos e 100 mil receitas gerados. Receitas são candidatas; ainda falta a bateria massiva walk-forward e o funil prospectivo.\n", encoding="utf-8")
    estado_mcr = MCR / "ESTADO.md"
    marca = "FABRICA_100MIL_04DEZ"
    if estado_mcr.exists():
        atual = estado_mcr.read_text(encoding="utf-8-sig")
        if marca not in atual:
            atual += ("\n- 04/12/2026 (Codex): `FABRICA_100MIL_04DEZ`: inventário auditável do MCR/Mega, "
                      "catálogo ampliado e 100.000 receitas causais únicas. São candidatas externas ao NERAEL; "
                      "promoção só após teste cego e três confirmações prospectivas.\n")
            estado_mcr.write_text(atual, encoding="utf-8")
    print(json.dumps(resumo, ensure_ascii=False))
    print("TERMINOU fabrica MCR 100 mil")


if __name__ == "__main__":
    main()
