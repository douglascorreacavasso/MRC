"""Ideias 84, 85 e 93 a 100: a prova dos resultados (MRC 0.1.26). Previsão gravada antes, reserva, controle e autoteste."""
import hashlib
import json
import math
import time
import urllib.request

import numpy as np

try:
    from .ideias_nucleo import INICIO, _imp, fdr, julgar, mil, p2, z_acertos
except ImportError:
    from ideias_nucleo import INICIO, _imp, fdr, julgar, mil, p2, z_acertos

# montadas olhando a parte de descoberta: o histórico delas já nasce bonito e só vale o placar gravado antes
ESCOLHIDAS = {"FORMULA_EVOLUIDA", "MOTORES_DIFERENTES"}
VIRGEM_INICIO, VIRGEM_TAMANHO = 3100, 200


def _auto(C):
    p = C["md"] / "automatico"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _ler(p, padrao):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


def _gravar(p, x):
    t = p.with_suffix(".tmp")
    t.write_text(json.dumps(x, ensure_ascii=False, indent=1), encoding="utf-8")
    t.replace(p)


def _validas(C):
    """{concurso: previsão que vale} já com resultado, e a lista de todos os registros."""
    if "validas" not in C:
        pm = _imp("previsao_mega")
        p = _auto(C) / "previsoes.jsonl"
        R = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.is_file() else []
        datas = {k: str(d)[:10] for k, d in zip(C["ids"], C["datas"]) if d}
        ok, _ = pm._validas(R, datas)
        C["validas"] = {k: v for k, v in ok.items() if k in set(C["ids"])}, R
    return C["validas"]


def _placar(C):
    """{família: [(concurso, dezenas no palpite, acertos)]} só com previsões gravadas antes do sorteio."""
    pos = {k: i for i, k in enumerate(C["ids"])}
    out = {}
    for k, r in _validas(C)[0].items():
        real = set((np.flatnonzero(C["D"][pos[k]]) + 1).tolist())
        for nome, ds in r["familias"].items():
            out.setdefault(nome, []).append((k, len(ds), len(real & set(ds))))
    return out


def congelado(C, nome):
    L = [x for k, v in _placar(C).items() if k.split(":")[1:2] == [nome] and v and v[0][1] == 20 for x in v]
    n = len(L)
    if not n:
        return {"n": 0}
    h = [a for _, _, a in L]
    return {"n": n, "acertos": round(float(np.mean(h)), 3), "acaso": 2.0, "z": round(z_acertos(h, 20), 2)}


# ------------------------------------------------------------------ perguntas novas
def i84(C, por_rodada=40):
    """Cria hipóteses novas a partir das que quase passaram: junta duas a duas, testa e guarda para não repetir."""
    M = dict(_imp("ideias_500mil").motores(C))
    N = {k: np.asarray(v, float) for k, (_, v) in M.items()}
    N.update({k: v for k, v in C.get("notas", {}).items() if len(v) == C["n"] + 1 and k not in ESCOLHIDAS})
    P = {k: 1 - _imp("ideias_500mil")._pos(v) / 59.0 for k, v in N.items()}
    arq = _auto(C) / "ideias_hipoteses.json"
    H = _ler(arq, {})
    base = {r["nome"]: r for r in julgar(P, C["D"])}
    nomes = [k for k in base if base[k]["z_descoberta"] > 0][:16]
    pares = []
    for i, a in enumerate(nomes):
        for b in nomes[i + 1:]:
            for op in ("média", "a pior das duas", "a primeira freada pela segunda"):
                chave = f"{a} + {b} ({op})"
                if chave not in H:
                    pares.append((base[a]["z_descoberta"] + base[b]["z_descoberta"], chave, a, b, op))
    pares.sort(key=lambda x: (-x[0], x[1]))
    Z = {}
    for _, chave, a, b, op in pares[:por_rodada]:
        Z[chave] = P[a] + P[b] if op == "média" else np.minimum(P[a], P[b]) if op == "a pior das duas" else P[a] - .5 * P[b]
    novas = julgar(Z, C["D"]) if Z else []
    for r in novas:
        H[r["nome"]] = {**{k: r[k] for k in ("acertos", "z_descoberta", "z_reserva")}, "criada_no": C["ids"][-1]}
    q = fdr([p2(x["z_descoberta"]) for x in H.values()])                 # conta todas as que já foram tentadas, não só as de hoje
    for x, v in zip(H.values(), q):
        x["q"] = round(float(v), 4)
        x["confirmou"] = bool(v < .05 and x["z_descoberta"] > 0 and x["z_reserva"] > 1.645)
    _gravar(arq, H)
    c = [k for k, x in H.items() if x["confirmou"]]
    m = max(H, key=lambda k: H[k]["z_descoberta"])
    return {"veredito": "candidata" if c else "igual ao acaso", "resumo": f"{len(novas)} hipóteses novas criadas a partir das que quase passaram; {len(H)} no total. A melhor ({m}) fez z {H[m]['z_descoberta']:+.1f} na descoberta e {H[m]['z_reserva']:+.1f} na reserva. Confirmadas: {len(c)}.",
            "numeros": {"novas": novas[:10], "total_tentado": len(H), "confirmadas": c, "ainda_por_testar": max(0, len(pares) - por_rodada)}}


def _variantes(R):
    for n, r in R.items():
        x = r.get("numeros") or {}
        for k in ("variantes", "melhores"):
            for v in x.get(k) or []:
                if isinstance(v, dict) and "z_descoberta" in v and "z_reserva" in v:
                    yield int(n), v


def i85(C):
    """Grafo hipótese → teste → veredito, para não repetir o que já foi respondido."""
    R = C.get("resultados", {})
    nos, arestas = {}, []
    for n, r in R.items():
        nos[f"ideia {n}"] = {"tipo": "hipótese", "titulo": r["titulo"], "area": r["area"]}
        nos.setdefault("veredito " + r["veredito"], {"tipo": "veredito"})
        nos.setdefault("área " + r["area"], {"tipo": "área"})
        arestas += [[f"área {r['area']}", f"ideia {n}", "contém"], [f"ideia {n}", "veredito " + r["veredito"], "resultou em"]]
    for n, v in _variantes(R):
        k = f"teste {n}: {v.get('nome', '')}"
        nos[k] = {"tipo": "teste", "z_descoberta": v["z_descoberta"], "z_reserva": v["z_reserva"]}
        arestas.append([f"ideia {n}", k, "testada por"])
    _gravar(_auto(C) / "ideias_grafo.json", {"nos": nos, "arestas": arestas})
    t = [x["tipo"] for x in nos.values()]
    return {"veredito": "ferramenta pronta", "resumo": f"Grafo com {t.count('hipótese')} hipóteses, {t.count('teste')} testes e {len(arestas)} ligações, gravado em ideias_grafo.json.", "numeros": {"nos": len(nos), "ligacoes": len(arestas)}}


# ------------------------------------------------------------------ prova
def _notas(C, todas=False):
    N = {k: np.asarray(v, float) for k, (_, v) in _imp("ideias_500mil").motores(C).items()}
    N.update({k: v for k, v in C.get("notas", {}).items() if len(v) == C["n"] + 1 and (todas or k not in ESCOLHIDAS)})
    return N


def i93(C, sorteios_falsos=200):
    """Uma tabela só: histórico, controle (as mesmas notas contra sorteios inventados), reserva e placar congelado."""
    N = _notas(C)
    n, i5 = C["n"], _imp("ideias_500mil")
    G = np.stack([(i5._pos(v[:n]) < 20)[INICIO:] for v in N.values()]).astype(np.float32)
    rng = np.random.default_rng(93)
    v = 6 * (1 / 3) * (2 / 3) * (54 / 59)
    maior = []
    for _ in range(sorteios_falsos):
        o = np.argpartition(rng.random((n - INICIO, 60)), 6, axis=1)[:, :6]
        h = np.take_along_axis(G, np.broadcast_to(o[None], (len(G), *o.shape)), 2).sum(2)
        maior.append(float(((h.mean(1) - 2) / math.sqrt(v / h.shape[1])).max()))
    L = julgar(N, C["D"])
    for r in L:
        r["congelado"] = congelado(C, r["nome"])
    m, lim = max(r["z"] for r in L), float(np.quantile(maior, .95))
    p = (1 + sum(x >= m for x in maior)) / (1 + len(maior))
    return {"veredito": "candidata" if p < .05 and any(r["confirmou"] for r in L) else "igual ao acaso", "resumo": f"{len(L)} motores lado a lado. O maior z foi {m:.1f}; em sorteios inventados, o melhor de {len(L)} passa de {lim:.1f} em 5% das vezes (p {p:.3f}).",
            "numeros": {"motores": L, "controle_maior_z": {"mediana": round(float(np.median(maior)), 2), "limite_95": round(lim, 2), "p": round(p, 4)}}}


def i94(C):
    prox = C["ids"][-1] + 1
    R = [r for r in _validas(C)[1] if r["concurso"] == prox]
    f = R[-1]["familias"] if R else {}
    T = {}
    for k in f:
        T[k.split(":")[0]] = T.get(k.split(":")[0], 0) + 1
    r = f"{len(f)} palpites gravados para o {prox} antes do sorteio." if f else f"A previsão do {prox} é gravada na etapa seguinte do ciclo, com todos os motores destas ideias."
    return {"veredito": "em acompanhamento", "resumo": r + " O registro é encadeado: mexer em uma linha antiga quebra as seguintes.", "numeros": {"por_familia": T, "concursos_conferidos": len(_validas(C)[0])}}


def i95(C):
    L = []
    for r in julgar(_notas(C), C["D"]):
        ganho = r["acertos"] - r["acaso"]
        k = math.ceil(((1.645 + .84) / ganho) ** 2 * 6 * (1 / 3) * (2 / 3) * (54 / 59)) if ganho > 0 else None
        L.append({"serie": r["nome"], "ganho_historico": round(ganho, 4), "sorteios_necessarios": k, "ja_conferidos": congelado(C, r["nome"])["n"]})
    v = sorted((x for x in L if x["sorteios_necessarios"]), key=lambda x: x["sorteios_necessarios"])
    L = v + [x for x in L if not x["sorteios_necessarios"]]
    if not v:
        return {"veredito": "ferramenta pronta", "resumo": "Nenhuma série está acima do acaso no histórico.", "numeros": {"series": L}}
    return {"veredito": "ferramenta pronta", "resumo": f"Se o ganho histórico da melhor série ({v[0]['serie']}) for real, são precisos cerca de {mil(v[0]['sorteios_necessarios'])} sorteios novos para provar com 80% de chance. Com 3 por semana, {v[0]['sorteios_necessarios'] / 156:.0f} anos.", "numeros": {"series": L}}


def i96(C):
    """Sai do destaque quem perde para o acaso nas duas metades do histórico, ou em 30+ previsões congeladas. Nada é apagado."""
    P = _placar(C)
    fora = [{"serie": r["nome"], "motivo": f"abaixo do acaso nas duas partes do histórico (z {r['z_descoberta']:+.1f} e {r['z_reserva']:+.1f})"} for r in julgar(_notas(C), C["D"]) if r["z_descoberta"] < 0 and r["z_reserva"] < 0]
    for k, v in P.items():
        if len(v) >= 30:
            z = z_acertos([a for _, _, a in v], v[0][1])
            if z < -1:
                fora.append({"serie": k, "motivo": f"{len(v)} previsões conferidas, z {z:+.1f}"})
    _gravar(_auto(C) / "ideias_fora_do_destaque.json", fora)
    return {"veredito": "ferramenta pronta", "resumo": f"{len(fora)} série(s) saem do destaque e continuam sendo calculadas. Voltam sozinhas se melhorarem.", "numeros": {"fora_do_destaque": fora}}


def i97(C):
    arq = _auto(C) / "ideias_autoteste.json"
    H = _ler(arq, [])
    mes = time.strftime("%Y-%m")
    if not any(x["mes"] == mes for x in H):
        s = int(hashlib.sha256(mes.encode()).hexdigest()[:8], 16)
        a, z = _imp("ideias_aprendizado").achar_plantado(C, .1, s)
        a0, z0 = _imp("ideias_aprendizado").achar_plantado(C, 0.0, s + 1)
        H.append({"mes": mes, "com_padrao": round(a, 3), "z_com_padrao": round(z, 1), "sem_padrao": round(a0, 3), "z_sem_padrao": round(z0, 1), "passou": bool(z > 3 and z0 < 3)})
        _gravar(arq, H)
    u = H[-1]
    return {"veredito": "autoteste passou" if u["passou"] else "autoteste falhou", "resumo": f"Em {u['mes'][5:]}/{u['mes'][:4]}, o MRC achou o padrão falso plantado (z {u['z_com_padrao']:+.1f}) e não viu nada no histórico sem padrão (z {u['z_sem_padrao']:+.1f})." if u["passou"] else f"Em {u['mes']}, o autoteste falhou: desconfie dos resultados até revisar.", "numeros": {"historico": H}}


LOTERIAS = {"quina": (80, 5, 5), "lotofacil": (25, 15, 15)}
API = "https://servicebus2.caixa.gov.br/portaldeloterias/api/"


def _baixar(jogo, numero=None):
    req = urllib.request.Request(API + jogo + (f"/{int(numero)}" if numero else ""), headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def outra_loteria(C, jogo, buscar=_baixar, por_rodada=600, pausa=0.15):
    """Baixa aos poucos e guarda; na falta de um concurso, segue e tenta de novo na próxima vez."""
    arq = C["md"] / "entradas/real/legado" / f"loteria_{jogo}.json"
    d = {int(k): v for k, v in _ler(arq, {}).items()}
    N, k, _ = LOTERIAS[jogo]
    j = buscar(jogo)
    ultimo = int(j["numero"])
    falhas = 0
    for x in [x for x in range(ultimo, 0, -1) if x not in d][:por_rodada]:
        try:
            y = j if x == ultimo else buscar(jogo, x)
            ds = sorted(int(v) for v in y.get("listaDezenas") or [])
            if len(set(ds)) == k and 1 <= ds[0] and ds[-1] <= N:
                d[x] = ds
            time.sleep(pausa)
        except Exception:
            falhas += 1
            if falhas > 5:
                break
    _gravar(arq, d)
    return d, ultimo


def buscar_padroes(d, N, k):
    """A mesma busca simples da Mega em outra loteria: quentes, atrasadas e uma regressão só com o passado."""
    ids = sorted(d)
    D = np.zeros((len(ids), N), np.int8)
    for i, c in enumerate(ids):
        D[i, np.array(d[c]) - 1] = 1
    n = len(D)
    S = np.vstack([np.zeros((1, N)), np.cumsum(D, 0)])
    i = np.arange(n + 1)
    g = N // 3
    idade = np.zeros((n + 1, N))
    for t in range(1, n + 1):
        idade[t] = np.where(D[t - 1] == 1, 0, idade[t - 1] + 1)
    T = {f"mais sorteadas em {w}": S[i] - S[np.maximum(i - w, 0)] for w in (12, 60, 240, n)}
    T["atrasadas"] = idade
    v = k * (g / N) * (1 - g / N) * (N - k) / (N - 1)
    L = []
    c0 = n // 5
    for nome, x in T.items():
        for sinal, rot in ((1, ""), (-1, " (ao contrário)")):
            o = np.argpartition(-(sinal * x[:n] + np.random.default_rng(1).random((n, N)) * 1e-6), g - 1, axis=1)[:, :g]
            h = np.take_along_axis(D, o, 1).sum(1)[c0:]
            c = int(len(h) * .7)
            z = [float((q.mean() - k * g / N) / math.sqrt(v / len(q))) for q in (h[:c], h[c:])]
            L.append({"nome": nome + rot, "grupo": g, "acertos": round(float(h.mean()), 4), "acaso": round(k * g / N, 4), "z_descoberta": round(z[0], 2), "z_reserva": round(z[1], 2)})
    for r, q in zip(L, fdr([p2(r["z_descoberta"]) for r in L])):
        r["confirmou"] = bool(q < .05 and r["z_descoberta"] > 0 and r["z_reserva"] > 1.645)
    f = D.sum(0)
    e = n * k / N
    chi = float(((f - e) ** 2).sum() / (e * (1 - k / N)) * (N - 1) / N)
    z = ((chi / (N - 1)) ** (1 / 3) - (1 - 2 / (9 * (N - 1)))) / math.sqrt(2 / (9 * (N - 1)))
    a, b = D[:n // 2].sum(0), D[n // 2:].sum(0)
    return {"concursos": n, "variantes": sorted(L, key=lambda r: -r["z_descoberta"]), "bolas": {"z_da_desigualdade": round(z, 2), "mais_sorteada": int(f.argmax()) + 1, "menos_sorteada": int(f.argmin()) + 1,
            "metades_se_parecem": round(float(np.corrcoef(a, b)[0, 1]), 2)}}


def i98(C, fisica=False):
    """98: a mesma busca nas outras loterias. 72: comparar a física das bolas entre elas."""
    out, falta, erro = {}, {}, None
    for jogo, (N, k, _) in LOTERIAS.items():
        chave = "loteria " + jogo
        if chave not in C:
            try:
                d, ultimo = outra_loteria(C, jogo)
            except Exception as exc:
                erro = exc
                d = {int(a): b for a, b in _ler(C["md"] / "entradas/real/legado" / f"loteria_{jogo}.json", {}).items()}
                ultimo = max(d, default=0)
            C[chave] = d, ultimo
        d, ultimo = C[chave]
        falta[jogo] = max(0, ultimo - len(d))
        if len(d) >= 500:
            out[jogo] = buscar_padroes(d, N, k)
    if not out:
        raise _imp("ideias_ceu").SemDado(f"ainda sem os resultados da Quina e da Lotofácil ({erro or 'baixando aos poucos'})")
    nome = {"quina": "Quina", "lotofacil": "Lotofácil"}
    if fisica:
        t = "; ".join(f"{nome[j]}: z {x['bolas']['z_da_desigualdade']:+.1f}, metades {x['bolas']['metades_se_parecem']:+.2f}" for j, x in out.items())
        ok = any(x["bolas"]["z_da_desigualdade"] > 2.6 and x["bolas"]["metades_se_parecem"] > .3 for x in out.values())
    else:
        t = "; ".join(f"{nome[j]} ({mil(x['concursos'])} concursos): melhor {x['variantes'][0]['nome']}, z {x['variantes'][0]['z_descoberta']:+.1f} e reserva {x['variantes'][0]['z_reserva']:+.1f}" for j, x in out.items())
        ok = any(r["confirmou"] for x in out.values() for r in x["variantes"])
    r = {"veredito": "candidata" if ok else "igual ao acaso", "resumo": t + "." + (f" Faltam baixar {mil(sum(falta.values()))} concursos." if any(falta.values()) else ""), "numeros": {"loterias": out, "faltam": falta}}
    if any(falta.values()) or erro:
        r["repetir"] = True
    return r


def i99(C):
    """Conta tudo o que já foi tentado e corrige as confirmações por isso."""
    V = list(_variantes(C.get("resultados", {})))
    s = _ler(_auto(C) / "ideias_500mil.json", {}).get("resumo") or {}
    H = _ler(_auto(C) / "ideias_hipoteses.json", {})
    conta = {"variantes_das_110_ideias": len(V), "500_mil_ideias": s.get("com_numero", 0), "hipoteses_criadas_sozinhas": len(H), "regras_se_entao": ((C.get("resultados", {}).get("80") or {}).get("numeros") or {}).get("regras", 0),
             "formulas_evoluidas": ((C.get("resultados", {}).get("79") or {}).get("numeros") or {}).get("formulas_testadas", 0), "receitas_das_levas": _receitas_das_levas(C)}
    total = sum(conta.values())
    q = fdr([p2(v["z_descoberta"]) for _, v in V])
    sozinhas = [(n, v) for n, v in V if v.get("confirmou") and v.get("grupo")]
    resta = [{"ideia": n, "nome": v["nome"], "q_geral": round(float(x), 3), "z_reserva": v["z_reserva"]} for (n, v), x in zip(V, q) if v.get("confirmou") and v.get("grupo") and x < .05]
    zc = math.sqrt(2 * math.log(max(total, 2)))
    return {"veredito": "ferramenta pronta", "resumo": f"{mil(total)} tentativas contadas. Com tantas, o melhor z esperado só por sorte já chega perto de {zc:.1f}. Das {len(sozinhas)} variantes de dezenas confirmadas isoladamente, {len(resta)} continuam de pé depois de contar as outras {len(V)} variantes das ideias.",
            "numeros": {"tentativas": conta, "z_esperado_por_sorte": round(zc, 2), "confirmadas_isoladas": [{"ideia": n, "nome": v["nome"]} for n, v in sozinhas], "resistem": resta}}


def _receitas_das_levas(C):
    try:
        return int(sum(s["finished"] for s in C["e"].jobs("mega") if s.get("kind") in ("cobertura", "perfis")))
    except Exception:
        return 0


def i100(C):
    """Os próximos 200 concursos são a prova final. As séries que valem são fixadas agora."""
    arq = _auto(C) / "ideias_reserva_virgem.json"
    R = _ler(arq, None)
    if R is None:
        ini = max(VIRGEM_INICIO, C["ids"][-1] + 1)
        nomes = sorted(_notas(C, True))
        R = {"de": ini, "ate": ini + VIRGEM_TAMANHO - 1, "series": nomes, "criada_em": time.strftime("%Y-%m-%d %H:%M:%S"), "regra": "acertos do grupo de 20 nas previsões gravadas antes de cada sorteio; corrige pelo número de séries; o veredito só sai no último concurso"}
        R["hash"] = hashlib.sha256(json.dumps(R, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        _gravar(arq, R)
    feitos = max(0, min(C["ids"][-1], R["ate"]) - R["de"] + 1)
    x = {"veredito": "em acompanhamento", "resumo": f"Concursos {R['de']} a {R['ate']} reservados para {len(R['series'])} séries fixadas. {feitos} de {VIRGEM_TAMANHO} já saíram; o veredito só abre no último.", "numeros": {**R, "ja_sairam": feitos}}
    if feitos >= VIRGEM_TAMANHO:
        P = _placar(C)
        L = []
        for s in R["series"]:
            h = [a for k, v in P.items() if k.split(":")[1:2] == [s] and v[0][1] == 20 for c, _, a in v if R["de"] <= c <= R["ate"]]
            if len(h) > 1:
                z = z_acertos(h, 20)
                L.append({"serie": s, "previsoes": len(h), "acertos": round(float(np.mean(h)), 3), "z": round(z, 2), "passou": bool(z > 0 and p2(z) * len(R["series"]) < .05)})
        k = sum(r["passou"] for r in L)
        x.update(veredito="confirmada" if k else "igual ao acaso", resumo=f"Prova final feita: {k} de {len(L)} séries passaram.")
        x["numeros"]["resultado"] = L
    return x


IDEIAS = {84: i84, 85: i85, 93: i93, 94: i94, 95: i95, 96: i96, 97: i97, 98: i98, 99: i99, 100: i100}
