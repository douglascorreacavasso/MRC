"""As 500.000 ideias do Douglas viram conta (MRC 0.1.25).

O arquivo MRC_500000_IDEIAS.txt combina 10 sinais × 10 tratamentos × 10 aplicações (1.000 receitas) com 10 controles,
10 testes e 5 métricas. O MRC só guardava as frases. Aqui cada peça tem uma fórmula, sempre só com o passado, e cada uma
das 500.000 combinações recebe um número. O ID da frase original é a posição do resultado:
    id = 1 + aplicação + 10·sinal + 100·tratamento + 1000·métrica + 5000·teste + 50000·controle   (cada um a partir de 0)

Motores: 16 rankings completos das 60 dezenas em 5 famílias (massa, retorno, povo, quântico, astros). O consenso é a média.
Peças que precisaram de uma escolha estão descritas em FORMULAS; é ali que se corrige se a intenção era outra.
Julgamento: contra o acaso exato, em 70% dos concursos, com correção pelas 1.000 receitas (FDR), e de novo nos 30% finais.
Saídas em <MEGA_DATA>/automatico: ideias_500mil.json (resumo), ideias_500mil_receitas.csv (1.000 linhas) e
ideias_500mil.npy (500.000 números, na ordem dos IDs). Roda uma vez e de novo a cada 25 concursos novos.
"""
import contextlib
import csv
import io
import json
import math
import time
from pathlib import Path

import numpy as np

VERSAO = 1
INICIO = 400                 # antes disso as janelas longas ainda estão enchendo
A_CADA = 25
TOTAL = 500000
SINAIS = ("tempo desde a última inclusão da dezena por cada motor", "frequência com que a dezena fica imediatamente abaixo do corte",
          "ganho exclusivo da dezena no último bloco avaliado de cada motor", "variação da posição da dezena entre versões consecutivas de um motor",
          "persistência da dezena no grupo após retirar uma família de sinais", "mudança na coocorrência da dezena com o sorteio anterior entre janelas",
          "erro de calibração histórico da dezena fora do grupo de 36", "diferença de posição da dezena entre calendário real e calendário deslocado",
          "estabilidade da posição da dezena sob pequenas mudanças no horário astral", "divergência entre posição prevista e posição reconstituída para a dezena")
TRATAMENTOS = ("percentis só com o passado", "encolhimento em direção à média global", "diferença entre janelas recente e longa",
               "sem a parte explicada pela frequência recente", "ponderado pela consistência entre blocos", "extremos limitados por quantis do passado",
               "limite inferior por blocos", "faixas com calibração monotônica", "normalizado por faixa de concordância entre motores",
               "menos a média de calendários desalinhados")
APLICACOES = ("seis das 60", "desempate entre a sexta e a sétima", "grupo de 20 direto das 60", "de 36 para 20 protegendo o consenso",
              "20 com vagas para divergência", "até duas trocas no grupo de 36", "36 com limite por família de motores", "36 mais quatro externas",
              "40 com vagas para dezenas sem apoio", "escolha entre dois grupos candidatos")
CONTROLES = ("grupo uniforme (acaso exato)", "grupo original com desempate rotativo", "frequência dos 60 anteriores", "frequência dos 240 anteriores",
             "aleatória só nas vagas alteráveis", "mesmo sinal sem transformação", "comitê com pesos iguais", "comitê com pesos congelados no primeiro bloco",
             "sinal permutado dentro do concurso", "notas deslocadas em um bloco temporal")
TESTES = ("sem uma família inteira de motores", "fonte atrasada um concurso", "variável suprimida de vez em quando", "dois contra três sorteios semanais",
          "metade da janela de ajuste", "empates artificiais", "sem variantes de grupos idênticos", "sem os concursos especiais",
          "junção por data", "versão anterior dos dados")
METRICAS = ("saldo de fechamentos por concurso", "ganho de acertos por vaga alterada", "estabilidade entre blocos (fração de blocos com ganho)",
            "ganho na inclusão das dezenas da faixa do meio (21ª a 40ª)", "fração do histórico até o ganho ficar positivo de vez")
# Escolhidas em 22/12/2026 com dados até o concurso 3099 (as 5 melhores na descoberta e o consenso puro). Daqui em diante só vale
# o que acertarem em previsões gravadas antes do sorteio. A lista só cresce; não se troca uma receita por outra que "ficou melhor".
SEGUIDAS = ((5, 2, 2), (2, 7, 3), (5, 0, 2), (8, 3, 7), (5, 0, 3))
# As mesmas 1.000 receitas em 40 históricos embaralhados (3.097 concursos): o que o acaso produz sozinho. (média, desvio)
ACASO = {"z_medio": (0.318, 0.492), "maior_z": (3.036, 0.462), "maior_z_descoberta": (3.025, 0.497), "correlacao_descoberta_reserva": (0.095, 0.204)}
FORMULAS = {
    "inclusao": "motor inclui a dezena quando ela está no top 20 dele",
    "abaixo do corte": "posição 21 a 26, média dos últimos 60 concursos",
    "ganho exclusivo": "sorteadas que só um motor tinha no top 20, últimos 60 concursos",
    "versoes": "mesmo motor com janelas vizinhas (60 e 240; quântico 12 e 60)",
    "calendario deslocado": "céu de 7 sorteios antes", "horario astral": "uma hora para mais e para menos",
    "posicao reconstituida": "ranking refeito depois de conhecer o sorteio, últimos 10 concursos",
    "limite inferior": "média de 200 concursos menos 1,64 erro-padrão entre blocos de 20 (no lugar de sorteios repetidos)",
    "junção por data": "as colunas são ligadas pela data; o resultado é igual ao da ligação por número, e isso é conferido",
    "calendario de dois ou tres": "vale o ganho nos anos com três sorteios semanais menos o ganho nos anos com dois",
}


def _imp(nome):
    try:
        return __import__(f"{__package__}.{nome}", fromlist=[nome]) if __package__ else __import__(nome)
    except ImportError:
        return __import__(nome)


# ------------------------------------------------------------------ peças
def _pos(x):
    """Posição 0..59 em cada concurso (0 = maior nota). Empate gira com o concurso, para nenhuma dezena levar vantagem."""
    n = len(x)
    giro = ((np.arange(60)[None] + np.arange(n)[:, None] * 7) % 60) * 1e-7
    x = np.nan_to_num(x)
    x = (x - x.mean(1, keepdims=True)) / (x.std(1, keepdims=True) + 1e-9) + giro
    o = np.argsort(-x, axis=1)
    p = np.empty_like(o)
    np.put_along_axis(p, o, np.broadcast_to(np.arange(60), o.shape), 1)
    return p.astype(np.int16)


def _rol(x, w):
    """Média dos w valores que terminam na própria linha."""
    s = np.concatenate([np.zeros((1, 60)), np.cumsum(x, axis=0, dtype=float)])
    i = np.arange(1, len(x) + 1)
    a = np.maximum(i - w, 0)
    return (s[i] - s[a]) / (i - a)[:, None]


def _z(x):
    return (x - x.mean(1, keepdims=True)) / (x.std(1, keepdims=True) + 1e-9)


def _lag(x, k=1):
    """Desce k linhas: o que se soube depois do concurso só vale k concursos à frente."""
    return np.concatenate([np.repeat(np.zeros((1, 60)), k, axis=0), x[:-k]])


def motores(C, fator=1.0):
    """{motor: (família, nota n+1 × 60)}; fator 0,5 = metade de cada janela."""
    mq = _imp("massas_quantico")
    n = C["n"]
    i = np.arange(n + 1)
    j = lambda w: max(2, int(round(w * fator)))  # noqa: E731
    freq = lambda w: (C["S"][i] - C["S"][np.maximum(i - j(w), 0)]) / j(w)  # noqa: E731
    M = {f"freq{w}": ("massa", freq(w)) for w in (12, 60, 240)}
    M["atraso"] = ("massa", np.minimum(C["idade"], j(60)).astype(float))
    for w in (120, 600):
        M[f"retorno{w}"] = ("retorno", _retorno(C, j(w)))
    M["povo"] = ("povo", C["povo"])
    M["antipovo"] = ("povo", -C["povo"] * (freq(60) + 0.1))
    cache = {}
    for nome, (f, w, a, fo, ac, t) in {"q_massa12": ("massa", 12, "nenhum", 0, 8, 12), "q_massa60": ("massa", 60, "nenhum", 0, 8, 12),
                                       "q_lua": ("massa", 60, "lua", 5, 8, 5), "q_todos": ("massa", 60, "todos", 5, 0, 12),
                                       "q_antipovo": ("antipovo", 60, "nenhum", 0, 8, 12)}.items():
        M[nome] = ("quantico", np.log(mq.caminhada(C, f, j(w), a, fo, ac, [t], cache)[t] + 1e-6).astype(float))
    for a in ("sol", "lua", "todos"):
        M["ceu_" + a] = ("astros", mq.potencial(C, a).astype(float))
    return M


def _retorno(C, w):
    """Para cada dezena: quantas vezes ela saiu logo depois das dezenas do último sorteio, na janela w."""
    D = C["D"].astype(np.float32)
    n = C["n"]
    T, out = np.zeros((60, 60), np.float32), np.zeros((n + 1, 60))
    for t in range(1, n + 1):                                # na linha t conhecem-se os sorteios 0..t-1
        if t >= 2:
            T[D[t - 2] > 0] += D[t - 1]
        if t - w >= 2:
            T[D[t - w - 2] > 0] -= D[t - w - 1]
        out[t] = T[D[t - 1] > 0].sum(0)
    return out / w


def _ceu(C, dias_antes=0, horas=0.0):
    """Notas dos três motores de astros com o céu de outro concurso ou de outra hora (Lua 0,549°/h, Sol 0,041°/h)."""
    mq = _imp("massas_quantico")
    ang = (np.arange(60) + 0.5) * 6
    v = {"sol": 0.0411, "lua": 0.549, "mer": 0.05, "ven": 0.045, "mar": 0.022, "jup": 0.0035, "sat": 0.0014}
    out = {}
    for a in mq.ASTROS:
        lon = np.asarray(mq.longitude(C, a), float)
        lon = np.concatenate([np.repeat(lon[:1], dias_antes), lon[:len(lon) - dias_antes]]) + horas * v.get(a, 0.0005)
        out[a] = np.cos(np.radians(ang[None] - lon[:, None]))
    return {"ceu_sol": out["sol"], "ceu_lua": out["lua"], "ceu_todos": sum(out.values()) / math.sqrt(len(out))}


def preparar(C, fator=1.0, sem_familia=None, atraso=0):
    """Tudo que as receitas usam, já sem olhar o próprio sorteio."""
    n, D = C["n"], C["D"].astype(float)
    M = {k: v for k, v in motores(C, fator).items() if v[0] != sem_familia}
    P = {k: _pos(v) for k, (_, v) in M.items()}
    fam = sorted({f for f, _ in M.values()})
    w = lambda x: max(5, int(round(x * fator)))  # noqa: E731
    percentil = {k: 1 - p / 59.0 for k, p in P.items()}
    por_fam = {f: np.mean([percentil[k] for k in M if M[k][0] == f], axis=0) for f in fam}
    cons = np.mean(list(por_fam.values()), axis=0)
    pc = _pos(cons)
    dentro = {k: p < 20 for k, p in P.items()}
    apoio = np.sum(list(dentro.values()), axis=0)
    D1 = np.vstack([D, np.zeros((1, 60))])                   # linha do próximo concurso, sem resultado
    S = []
    s = []
    for d in dentro.values():                                # 1 tempo desde a última inclusão
        t = np.zeros((n + 1, 60))
        for i in range(1, n + 1):
            t[i] = np.where(d[i - 1], 0, t[i - 1] + 1)
        s.append(np.minimum(t, 300))
    S.append(np.mean(s, axis=0))
    S.append(np.mean([_rol((p >= 20) & (p < 26), w(60)) for p in P.values()], axis=0))
    S.append(_lag(_rol(D1 * (apoio == 1), w(60))) * w(60))                       # 3 ganho exclusivo
    pares = [(a, b) for a, b in (("freq60", "freq240"), ("freq12", "freq60"), ("retorno120", "retorno600"), ("q_massa12", "q_massa60")) if a in P and b in P]
    S.append(np.mean([P[b].astype(float) - P[a] for a, b in pares], axis=0))     # 4 subiu na versão mais recente
    S.append(np.sum([_pos(np.mean([por_fam[g] for g in fam if g != f], axis=0)) < 20 for f in fam], axis=0) + cons * 1e-3)
    S.append(_retorno(C, w(120)) - _retorno(C, w(600)))                          # 6
    fora = pc >= 36
    ac, qt = _lag(np.cumsum(D1 * fora, axis=0)), _lag(np.cumsum(fora, axis=0).astype(float))
    S.append((ac - 0.1 * qt) / (qt + 50))                                       # 7
    base = _ceu(C) if any(k.startswith("ceu_") for k in M) else {}
    if base:
        outro = _ceu(C, dias_antes=7)
        S.append(np.mean([_pos(outro[k]).astype(float) - _pos(base[k]) for k in base], axis=0))
        mais, menos = _ceu(C, horas=1), _ceu(C, horas=-1)
        S.append(-np.mean([np.abs(_pos(mais[k]).astype(float) - _pos(menos[k])) for k in base], axis=0) + cons * 1e-3)
    else:
        S += [np.zeros((n + 1, 60)), np.zeros((n + 1, 60))]
    dif = np.mean([np.vstack([np.zeros((1, 60)), p[:-1].astype(float) - p[1:]]) for p in P.values()], axis=0)
    S.append(_rol(dif, w(10)))                                                   # 10: na linha t só usa rankings até t
    f60 = M["freq60"][1] if "freq60" in M else (C["S"][np.arange(n + 1)] - C["S"][np.maximum(np.arange(n + 1) - 60, 0)]) / 60.0
    f240 = M["freq240"][1] if "freq240" in M else f60
    pesos = {f: max(0.0, float((D[INICIO:INICIO + 300] * (por_fam[f][INICIO:INICIO + 300] - 0.5)).sum(1).mean())) + 1e-3 for f in fam}
    cong = sum(pesos[f] * por_fam[f] for f in fam)
    A = {"sinais": S, "cons": cons, "apoio": apoio, "f60": f60, "f240": f240, "congelado": cong, "por_fam": np.stack([por_fam[f] for f in fam]), "w": w}
    if atraso:
        for k in ("cons", "f60", "f240", "congelado"):
            A[k] = _lag(A[k], atraso)
        A["apoio"] = _lag(A["apoio"].astype(float), atraso)
        A["por_fam"] = np.stack([_lag(x, atraso) for x in A["por_fam"]])
        A["sinais"] = [_lag(x, atraso) for x in S]
    A["D1"], A["pc"] = D1, _pos(A["cons"])
    A["fam_de"] = A["por_fam"].argmax(0)
    return A


def tratar(x, t, A):
    """Um dos dez tratamentos. Maior = melhor; só linhas anteriores ou a própria."""
    w = A["w"]
    m = _rol(x, w(200))
    if t == 0:                                               # percentil da dezena no passado dela (200 anteriores)
        out = np.full(x.shape, 0.5)
        k = w(200)
        J = np.lib.stride_tricks.sliding_window_view(x, k, axis=0)       # linhas i..i+k-1
        for a in range(0, len(J), 256):
            b = min(a + 256, len(J))
            u = x[a + k - 1:b + k - 1][:, :, None]
            out[a + k - 1:b + k - 1] = ((J[a:b] < u).mean(2) + 0.5 * (J[a:b] == u).mean(2))
        return out
    if t == 1:
        v = np.maximum(_rol(x * x, w(200)) - m * m, 0)
        return m.mean(1, keepdims=True) + (x - m.mean(1, keepdims=True)) / (1 + v / (v.mean(1, keepdims=True) + 1e-12))
    if t == 2:
        return _rol(x, w(10)) - m
    if t == 3:
        f, y = _z(A["f60"]), _z(x)
        return y - (y * f).mean(1, keepdims=True) * f
    if t in (4, 6):
        k = w(200) // (4 if t == 4 else 10)
        b = _rol(_z(x), k)
        B = np.stack([_lag(b, k * i) if i else b for i in range(4 if t == 4 else 10)])
        if t == 4:
            return _z(x) * np.abs(np.sign(B).mean(0))
        return B.mean(0) - 1.64 * B.std(0, ddof=1) / math.sqrt(10)
    if t == 5:
        y = _z(x)
        dp = np.sqrt(_rol(y * y, w(200)).mean(1, keepdims=True))
        return np.clip(y, -1.28 * dp, 1.28 * dp)
    if t == 7:                                               # dez faixas, chance observada no passado, monotônica
        fx = _pos(x) // 6
        D1, out = A["D1"], np.zeros(x.shape)
        cont = np.stack([(D1 * (fx == q)).sum(1) for q in range(10)], 1).cumsum(0)
        for i in range(0, len(x), 50):
            p = cont[i - 1] / (6.0 * i) if i else np.full(10, 0.1)
            out[i:i + 50] = _monotona((p * i + 0.1 * 200) / (i + 200))[fx[i:i + 50]]
        return out + _z(x) * 1e-6 * np.sign(cont[min(len(cont) - 1, INICIO)][:5].sum() - cont[min(len(cont) - 1, INICIO)][5:].sum() + 0.5)
    if t == 8:
        g = np.minimum(A["apoio"] // 3, 4)
        out = np.zeros(x.shape)
        for q in range(5):
            k = g == q
            c = np.maximum(k.sum(1, keepdims=True), 1)
            mu = (x * k).sum(1, keepdims=True) / c
            sd = np.sqrt((((x - mu) * k) ** 2).sum(1, keepdims=True) / c)
            out += k * (x - mu) / (sd + 1e-9)
        return out
    return x - (_lag(x, 7) + _lag(x, 13) + _lag(x, 29)) / 3


def _monotona(p):
    """Regressão isotônica (blocos vizinhos fundidos) no sentido que ajusta melhor."""
    def pav(v):
        b = []
        for x in v:
            b.append([x, 1])
            while len(b) > 1 and b[-2][0] < b[-1][0]:
                x2, n2 = b.pop()
                b[-1] = [(b[-1][0] * b[-1][1] + x2 * n2) / (b[-1][1] + n2), b[-1][1] + n2]
        return np.concatenate([[x] * k for x, k in b])
    a, b = pav(p), pav(p[::-1])[::-1]
    return a if ((a - p) ** 2).sum() <= ((b - p) ** 2).sum() else b


def _top(x, k):
    return _pos(x) < k


def aplicar(y, a, A):
    """Grupo escolhido (n+1 × 60, sim/não) por uma das dez aplicações."""
    pc = A["pc"]
    y = _z(y)
    G = 1e3
    if a == 0:
        return _top(y, 6)
    if a == 1:
        return _top(np.where(pc < 5, G, np.where(pc < 7, y, -G)), 6)
    if a == 2:
        return _top(y, 20)
    if a == 3:
        return _top(np.where(pc < 10, G, np.where(pc < 36, y, -G)), 20)
    if a == 4:
        return _top(np.where(pc < 14, G, y), 20)
    if a == 5:                                               # troca só se a de fora vencer a de dentro por um desvio
        nota = np.where(pc < 34, G, np.where(pc < 36, y + 1.0, y))
        return _top(nota, 36)
    if a == 6:                                               # até 9 vagas por família dominante, depois completa pela nota
        o = np.argsort(-(y + (59 - pc) * 1e-6), axis=1)
        f = np.take_along_axis(A["fam_de"], o, 1)
        vez = np.stack([(f == q).cumsum(1) * (f == q) for q in range(len(A["por_fam"]))]).sum(0)
        extra = np.zeros(y.shape)
        np.put_along_axis(extra, o, (vez <= 9) * 10.0, 1)
        return _top(y + extra, 36)
    if a == 7:
        return _top(np.where(pc < 36, G, y), 40)
    if a == 8:                                               # 32 do consenso e 8 vagas para quem tem menos apoio
        return _oito(y, pc, A["apoio"])
    g1, g2 = _top(A["f60"], 20), _top(A["cons"], 20)
    so1, so2 = g1 & ~g2, g2 & ~g1
    q = (y * so1).sum(1) > (y * so2).sum(1)
    return np.where(q[:, None], g1, g2)


def _oito(y, pc, apoio):
    livre = pc >= 32
    nota = np.where(livre, y - 100.0 * np.minimum(apoio, 5), -1e6)
    return (pc < 32) | (_pos(nota) < 8)


TAM = (6, 6, 20, 20, 20, 36, 36, 40, 40, 20)
VAGAS = (6, 1, 20, 10, 6, 2, 36, 4, 8, 8)                   # quantas vagas a receita pode mudar


# ------------------------------------------------------------------ medida
def _medir(d_h, d_f, d_meio, vagas, blocos=10):
    """As cinco métricas para diferença receita − controle por concurso."""
    n = len(d_h)
    ac = np.cumsum(d_h)
    neg = np.flatnonzero(ac <= 0)
    b = [x.mean() for x in np.array_split(d_h, blocos)]
    return (d_f.mean(), d_h.mean() / vagas, float(np.mean(np.array(b) > 0)), d_meio.mean(), (neg[-1] + 1) / n if len(neg) else 0.0)


def _p2(z):
    return math.erfc(abs(z) / math.sqrt(2))


def calcular_tudo(C, log=print, sinais=range(10), tratamentos=range(10), progresso=None):
    n = C["n"]
    D = C["D"].astype(bool)
    rng = np.random.default_rng(500)
    R = np.full((10, 10, 5, 10, 10, 10), np.nan, np.float32)        # controle, teste, métrica, tratamento, sinal, aplicação
    fatia = slice(INICIO, n)
    m = n - INICIO
    datas = C["datas"][INICIO:n]
    ano_3 = np.array([d is not None and d.isoformat() >= "2023-07-01" for d in datas])      # três sorteios semanais
    especial = np.array([d is not None and d.month == 12 and d.day >= 31 for d in datas])
    prob = {k: math.comb(k, 6) / math.comb(60, 6) for k in set(TAM)}
    permut = np.argsort(rng.random((n + 1, 60)), axis=1)
    ruido = rng.random((n + 1, 60))
    some = rng.random(n + 1) < 0.1
    cenarios = {"base": {}, "familia": {"sem_familia": "quantico"}, "atraso": {"atraso": 1}, "metade": {"fator": 0.5}}
    usa = {0: "familia", 1: "atraso", 2: "suprime", 4: "metade", 5: "empates"}      # os outros testes saem da base
    receitas, grupos_vistos, grupo_prox = [], {}, {}
    repetida = np.zeros((10, 10, 10), bool)
    feito = 0

    def acertos(g, faixa):
        x = g[fatia]
        h = (x & D[fatia]).sum(1).astype(np.float32)
        return h, (h == 6).astype(np.float32), (x & D[fatia] & faixa).sum(1).astype(np.float32)

    for cen in ("base", "familia", "atraso", "metade", "suprime", "empates"):
        A = preparar(C, **cenarios.get(cen, {}))
        faixa = ((A["pc"] >= 20) & (A["pc"] < 40))[fatia]
        fixos = {}
        for k in set(TAM):
            fixos[k] = {1: acertos(_top(A["cons"], k), faixa), 2: acertos(_top(A["f60"], k), faixa), 3: acertos(_top(A["f240"], k), faixa),
                        7: acertos(_top(A["congelado"], k), faixa)}
            fixos[k][6] = fixos[k][1]
        alea = {a: acertos(aplicar(ruido, a, A), faixa) for a in range(10)}
        for s in sinais:
            x = np.asarray(A["sinais"][s], float)
            if cen == "suprime":
                x = np.where(some[:, None], 0.0, x)
            if cen == "empates":
                x = np.round(_z(x))
            cru = {a: acertos(aplicar(x, a, A), faixa) for a in range(10)}
            for t in tratamentos:
                y = tratar(x, t, A)
                yp = np.take_along_axis(y, permut, 1)
                yd = _lag(y, 100)
                for a in range(10):
                    k = TAM[a]
                    g = aplicar(y, a, A)
                    r = acertos(g, faixa)
                    exato = (np.full(m, k / 10, np.float32), np.full(m, prob[k], np.float32), g[fatia].astype(np.float32).__mul__(faixa).sum(1) / 10)
                    ctr = {0: exato, 4: alea[a], 5: cru[a], 8: acertos(aplicar(yp, a, A), faixa), 9: acertos(aplicar(yd, a, A), faixa), **fixos[k]}
                    if cen == "base":
                        ch = g[fatia].tobytes().__hash__()
                        repetida[t, s, a] = ch in grupos_vistos
                        grupos_vistos.setdefault(ch, (s, t, a))
                        grupo_prox[(s, t, a)] = np.flatnonzero(g[n]) + 1
                        receitas.append((s, t, a, r[0], r[1]))
                    for c, q in ctr.items():
                        d = [u - v for u, v in zip(r, q)]
                        if cen != "base":
                            e_ = next(i for i, v in usa.items() if v == cen)
                            R[c, e_, :, t, s, a] = _medir(*d, VAGAS[a])
                            continue
                        tudo = _medir(*d, VAGAS[a])
                        a3, a2 = _medir(*[u[ano_3] for u in d], VAGAS[a]), _medir(*[u[~ano_3] for u in d], VAGAS[a])
                        R[c, 3, :, t, s, a] = np.array(a3) - np.array(a2)
                        R[c, 6, :, t, s, a] = tudo
                        R[c, 7, :, t, s, a] = _medir(*[u[~especial] for u in d], VAGAS[a])
                        R[c, 8, :, t, s, a] = tudo
                        R[c, 9, :, t, s, a] = _medir(*[u[:-100] for u in d], VAGAS[a])
            feito += 1
            if progresso:
                progresso(feito / (6 * len(list(sinais))))
        log(f"ideias: cenário {cen} pronto")
    R[:, 6][:, :, repetida] = np.nan                         # teste 7: variante repetida não conta de novo
    corte = int(m * 0.7)
    linhas = []
    for s, t, a, h, f in receitas:
        k = TAM[a]
        v = 6 * (k / 60) * (1 - k / 60) * (54 / 59)
        z = [float((x.mean() - k / 10) / math.sqrt(v / len(x))) for x in (h[:corte], h[corte:], h)]
        linhas.append({"sinal": s, "tratamento": t, "aplicacao": a, "grupo": k, "acertos": float(h.mean()), "acaso": k / 10,
                       "z_descoberta": z[0], "z_reserva": z[1], "z": z[2], "fechou": int(f.sum()), "fechou_acaso": prob[k] * m,
                       "repetida": bool(repetida[t, s, a]), "testes_a_favor": int(np.nansum(R[0, [0, 1, 2, 4, 5, 7, 9], 1, t, s, a] > 0)),
                       "proximo": grupo_prox[(s, t, a)].tolist()})
    return R, linhas


def embaralhar(C, rng):
    """Outro histórico possível: os mesmos resultados em ordem sorteada, com tudo que depende deles recalculado."""
    o = rng.permutation(C["n"])
    F = {**C, "D": C["D"][o], "popular": C["popular"][o]}
    n, D = C["n"], F["D"]
    F["S"] = np.vstack([np.zeros((1, 60), np.int32), np.cumsum(D, axis=0, dtype=np.int32)])
    idade = np.zeros((n + 1, 60), np.int32)
    for i in range(1, n + 1):
        idade[i] = np.where(D[i - 1] == 1, 0, idade[i - 1] + 1)
    F["idade"], F["povo"] = idade, _imp("massas_quantico").mapa_do_povo(D, F["popular"])
    return F


def so_receitas(C):
    """As 1.000 receitas contra o acaso exato, sem os testes e controles (rápido; usado nos históricos embaralhados)."""
    n, D = C["n"], C["D"].astype(bool)[INICIO:]
    m = n - INICIO
    corte = int(m * 0.7)
    A = preparar(C)
    out = np.zeros((10, 10, 10, 3))
    for s in range(10):
        for t in range(10):
            y = tratar(np.asarray(A["sinais"][s], float), t, A)
            for a in range(10):
                k = TAM[a]
                h = (aplicar(y, a, A)[INICIO:n] & D).sum(1)
                v = 6 * (k / 60) * (1 - k / 60) * (54 / 59)
                out[s, t, a] = [(x.mean() - k / 10) / math.sqrt(v / len(x)) for x in (h[:corte], h[corte:], h)]
    return out


def _julgar(linhas):
    unicas = [r for r in linhas if not r["repetida"]]
    p = np.array([_p2(r["z_descoberta"]) for r in unicas])
    o = np.argsort(p)
    q = np.minimum.accumulate((p[o] * len(p) / np.arange(1, len(p) + 1))[::-1])[::-1]
    for i, j in enumerate(o):
        unicas[j]["q"] = float(min(q[i], 1))
    for r in linhas:
        r.setdefault("q", 1.0)
        r["passou"] = r["q"] < 0.05
        r["confirmou"] = bool(r["passou"] and r["z_descoberta"] * r["z_reserva"] > 0 and abs(r["z_reserva"]) > 1.96)
    zd, zr = np.array([r["z_descoberta"] for r in unicas]), np.array([r["z_reserva"] for r in unicas])
    topo = np.argsort(-zd)[:20]
    return {"receitas": len(linhas), "receitas_distintas": len(unicas), "passaram": sum(r["passou"] for r in linhas),
            "confirmadas": sum(r["confirmou"] for r in linhas), "maior_z_descoberta": round(float(zd.max()), 2),
            "z_medio": round(float(np.mean([r["z"] for r in unicas])), 3), "maior_z": round(float(max(r["z"] for r in unicas)), 2),
            "z_medio_na_reserva": round(float(zr.mean()), 3), "z_medio_do_top20_na_reserva": round(float(zr[topo].mean()), 3),
            "correlacao_descoberta_reserva": round(float(np.corrcoef(zd, zr)[0, 1]), 3)}


def frase_do_id(i):
    j = int(i) - 1
    if not 0 <= j < TOTAL:
        raise ValueError("ID fora de 1 a 500000")
    a, s, t, m, e, c = j % 10, j // 10 % 10, j // 100 % 10, j // 1000 % 5, j // 5000 % 10, j // 50000
    return {"id": j + 1, "sinal": SINAIS[s], "tratamento": TRATAMENTOS[t], "aplicacao": APLICACOES[a], "metrica": METRICAS[m],
            "teste": TESTES[e], "controle": CONTROLES[c]}


def consultar(mega_data, i):
    r = frase_do_id(i)
    arq = Path(mega_data) / "automatico/ideias_500mil.npy"
    v = float(np.load(arq, mmap_mode="r")[r["id"] - 1]) if arq.is_file() else float("nan")
    return {**r, "resultado": None if math.isnan(v) else round(v, 6),
            "nota": "" if not math.isnan(v) else "grupo idêntico ao de outra receita" if arq.is_file() else "ainda não calculada"}


def _marcar_biblioteca(e, log):
    """A lista original passa a aparecer como calculada; nada é apagado. Só se for mesmo a lista de 500.000."""
    cat = _imp("catalogos_mrc")
    for s in e.jobs("mega"):
        if s.get("kind") != "ideias" or int(s["total"]) != TOTAL:
            continue
        with contextlib.closing(cat.open_library(e, "mega")) as db, db:
            x = db.execute("SELECT id_original,campos FROM ideias WHERE origem=? AND id_original IN (1,12,123457,500000)", (s["digest"],)).fetchall()
            for r in x:
                f, g = json.loads(r[1]), frase_do_id(r[0])
                if f.get("sinal") != g["sinal"]:
                    log("ideias: a lista guardada tem outra ordem; estado não alterado")
                    return False
            if len(x) != 4:
                return False
            db.execute("UPDATE ideias SET estado='formalizada' WHERE origem=? AND estado<>'formalizada'", (s["digest"],))
        with contextlib.closing(e.connect(e.job_path(s["id"]) / "job.sqlite")) as db, db:
            e.put(db, state="concluido", finished=TOTAL, fase="calculado", backend="receitas das ideias", updated=time.time())
        return True
    return False


def proximo(e, log=print):
    """Grupos do próximo concurso para as receitas seguidas e o consenso (leve: roda em todo ciclo)."""
    md = Path(e.MEGA_DATA)
    mq = _imp("massas_quantico")
    C = mq.contexto(md)
    A = preparar(C)
    lista = lambda g: [int(x) + 1 for x in np.flatnonzero(g[-1])]  # noqa: E731
    pools = {f"CONSENSO:{k}": lista(_top(A["cons"], k)) for k in (20, 36, 40)}
    for s, t, a in SEGUIDAS:
        pools[f"S{s + 1}T{t + 1}A{a + 1}:{TAM[a]}"] = lista(aplicar(tratar(np.asarray(A["sinais"][s], float), t, A), a, A))
    mq._texto(md / "entradas/real/legado/ideias_proximo.json", json.dumps({"concurso": C["ids"][-1] + 1, "pools": pools}, indent=1))
    return {"concurso": C["ids"][-1] + 1, "grupos": len(pools)}


def calcular(e, log=print):
    md = Path(e.MEGA_DATA)
    pasta = md / "automatico"
    saida = pasta / "ideias_500mil.json"
    C = _imp("massas_quantico").contexto(md)
    chave = f"{VERSAO}:{C['n'] // A_CADA}"
    if saida.is_file():
        ja = json.loads(saida.read_text(encoding="utf-8"))
        if ja.get("chave") == chave:
            return {"sem_mudanca": True, **ja["resumo"]}
    t0 = time.time()
    R, L = calcular_tudo(C, log)
    res = _julgar(L)
    v = R.reshape(-1)
    mq = _imp("massas_quantico")
    pasta.mkdir(parents=True, exist_ok=True)
    tmp = pasta / "ideias_500mil.tmp.npy"
    np.save(tmp, v)
    tmp.replace(pasta / "ideias_500mil.npy")
    b = io.StringIO()
    w = csv.writer(b, delimiter=";")
    w.writerow(["sinal", "tratamento", "aplicacao", "grupo", "acertos", "acaso", "z", "z_descoberta", "z_reserva", "q", "passou", "confirmou",
                "fechou", "fechou_acaso", "testes_a_favor_de_7", "repetida", "grupo_do_proximo"])
    for r in sorted(L, key=lambda r: -r["z"]):
        w.writerow([SINAIS[r["sinal"]], TRATAMENTOS[r["tratamento"]], APLICACOES[r["aplicacao"]], r["grupo"], f"{r['acertos']:.4f}", r["acaso"],
                    *(f"{r[k]:.3f}" for k in ("z", "z_descoberta", "z_reserva", "q")), int(r["passou"]), int(r["confirmou"]), r["fechou"],
                    f"{r['fechou_acaso']:.4f}", r["testes_a_favor"], int(r["repetida"]), " ".join(map(str, r["proximo"]))])
    mq._texto(pasta / "ideias_500mil_receitas.csv", "\ufeff" + b.getvalue())
    res.update(ideias=TOTAL, com_numero=int(np.isfinite(v).sum()), variantes_repetidas=int(np.isnan(v).sum()), segundos=round(time.time() - t0, 1))
    melhores = [{**{k: r[k] for k in ("grupo", "acertos", "acaso", "z", "z_descoberta", "z_reserva", "q", "testes_a_favor", "proximo")},
                 "sinal": SINAIS[r["sinal"]], "tratamento": TRATAMENTOS[r["tratamento"]], "aplicacao": APLICACOES[r["aplicacao"]]}
                for r in sorted((r for r in L if not r["repetida"]), key=lambda r: -r["z_descoberta"])[:10]]
    por = {nome: [{"nome": rot[i], "z_medio": round(float(np.mean([r["z"] for r in L if r[nome] == i])), 3)} for i in range(10)]
           for nome, rot in (("sinal", SINAIS), ("tratamento", TRATAMENTOS), ("aplicacao", APLICACOES))}
    mq._texto(saida, json.dumps({"chave": chave, "gerado_em": time.strftime("%Y-%m-%d %H:%M:%S"), "concurso_seguinte": C["ids"][-1] + 1, "resumo": res,
                                 "melhores": melhores, "por_peca": por, "acaso_em_historicos_embaralhados": ACASO, "formulas": FORMULAS,
                                 "leitura": "z perto de 0 = acaso. Só vale a receita que passa na correção e se repete nos 30% finais."},
                                ensure_ascii=False, indent=1))
    with contextlib.suppress(Exception):
        res["lista_marcada"] = _marcar_biblioteca(e, log)
    return res
