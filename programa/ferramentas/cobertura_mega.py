"""Leva de COBERTURA (tipo "catalogo_cobertura"): procura fórmulas que fechem os 6 nos concursos que ainda não
foram fechados por nenhuma fórmula/grupo de até 20 dezenas.

Receita = perfil de ausência (mesma conta das levas 2/3: mrc_duas_levas.pontuar) + ajuste astral opcional (mesma
conta da leva 4: setor de 30° do astro no período + regime de atraso no microperíodo, peso intensidade/20)
+ faixa do ranking (de onde começa o grupo: 0 = as primeiras colocadas, como nas levas antigas; 20 = da 21ª em diante…)
+ grupo.
  total = nº de perfis × (1 + nº de combinações astrais) × nº de faixas × nº de grupos
  id    = inicio + ((índice_do_perfil × (1 + A) + índice_astral) × F + índice_da_faixa) × G + índice_do_grupo
          (índice_astral 0 = perfil puro)
Por que a faixa: numa amostra de 2.000 perfis, o grupo de 20 começando na 21ª colocada fechou 62 dos concursos que
nenhuma fórmula tinha fechado; começando na 1ª (como nas levas 2/3/4), 1.
Os eixos vêm do JSON (listas em ordem de prioridade); nada é fixo no código.

Para não gerar centenas de GB, o resultado por receita NÃO é guardado inteiro. Fica no banco do trabalho:
  cobertura(concurso, grupo, receitas, controle)  quantas receitas fecharam cada concurso (e o controle)
  fechos_alvo(id, grupo, concursos)              receitas que fecharam algum concurso-alvo (até N por concurso)
  resumo_param(eixo, valor, grupo, n, fech, fech_controle, fech_alvo)   padrão dos parâmetros que fecham
CONTROLE: a mesma ordenação conferida com o sorteio de 977 concursos adiante (deslocamento circular) — mede quanto
de cobertura aparece só pela quantidade/variedade de receitas.
Usa vários processos (até núcleos-1, máx. 12). Retoma do último perfil concluído.
"""
import base64
import contextlib
import hashlib
import json
import math
import os
import shutil
import sqlite3
import time
import zlib
from itertools import product

import numpy as np

TIPO = "catalogo_cobertura"
KIND = "cobertura"
PERFIS = ("ausencia", "janela_curta", "janela_longa", "regularizacao", "peso")
ASTRAIS = ("astro", "periodo", "microperiodo", "intensidade")
ASTROS = ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu")
# MRC-PATCH-0121-IMPORTACAO-LIVRE: astros calculados por efeméride (formulas_livres.longitudes_extras) e limites
# largos — a importação traz estratégias NOVAS; o motor só recusa o que não dá para calcular (ex.: janela > histórico).
ASTROS_EXTRA = ("nod_n", "nod_s", "lil", "asc", "dsc", "mc", "fc", "ver")
LIMITES = {"ausencia": (1, 3000), "janela_curta": (1, 3000), "janela_longa": (1, 3000), "regularizacao": (1, 5000),
           "peso": (1, 1000), "periodo": (2, 3000), "microperiodo": (2, 3000), "intensidade": (1, 1000),
           "grupo": (6, 60)}
WARMUP = 300
DESLOCAMENTO_CONTROLE = 977
MAX_TOTAL = 2_000_000_000


# ------------------------------------------------------------------ manifesto
def _lista(doc, chave, sub):
    v = (doc.get(sub) or {}).get(chave) if sub else doc.get(chave)
    if not isinstance(v, list) or not v or len(v) != len(set(map(str, v))):
        raise ValueError(f"eixo {chave}: lista não vazia e sem repetição")
    if chave == "astro":
        if any(a not in ASTROS + ASTROS_EXTRA for a in v):   # MRC-PATCH-0121-ASTROS-EXTRA
            raise ValueError("astro desconhecido")
        return v
    lo, hi = LIMITES[chave]
    if any(type(x) is not int or not lo <= x <= hi for x in v):
        raise ValueError(f"eixo {chave}: inteiros entre {lo} e {hi}")
    return v


def validar(doc):
    if not isinstance(doc, dict) or doc.get("tipo") != TIPO or doc.get("versao") != 2:
        raise ValueError("manifesto de cobertura inválido")
    perfis = {k: _lista(doc, k, "perfis") for k in PERFIS}
    astral = {k: _lista(doc, k, "astral") for k in ASTRAIS} if doc.get("astral") else None
    grupos = _lista(doc, "grupo", None)
    faixas = doc.get("faixa_ranking", [0])
    if (not isinstance(faixas, list) or not faixas or len(set(faixas)) != len(faixas)
            or any(type(x) is not int or x < 0 for x in faixas) or max(faixas) + max(grupos) > 60):
        raise ValueError("faixa_ranking: inteiros ≥ 0, sem repetição, com faixa + grupo ≤ 60")
    P = math.prod(len(v) for v in perfis.values())
    A = math.prod(len(v) for v in astral.values()) if astral else 0
    amostra = doc.get("amostra_perfis")          # MRC-PATCH-0121-AMOSTRA: orçamento menor que o espaço → amostra espalhada
    if amostra is not None and (type(amostra) is not int or not 1 <= amostra <= P):
        raise ValueError(f"amostra_perfis: inteiro entre 1 e {P}")
    total = (amostra or P) * (1 + A) * len(faixas) * len(grupos)
    if doc.get("total") != total:
        raise ValueError(f"total declarado {doc.get('total')} difere do produto dos eixos ({total})")
    if total > MAX_TOTAL:
        raise ValueError("catálogo acima de 2 bilhões de receitas")
    if type(doc.get("inicio")) is not int or doc["inicio"] < 1:
        raise ValueError("inicio inválido")
    alvo = doc.get("alvo", [])
    if not isinstance(alvo, list) or any(type(x) is not int for x in alvo):
        raise ValueError("alvo: lista de concursos")
    return perfis, astral, grupos, P, A


def faixas_de(doc):
    return doc.get("faixa_ranking", [0])


def perfis_execucao(doc, P):      # MRC-PATCH-0121-AMOSTRA-B
    return doc.get("amostra_perfis") or P


def _passo(P):
    s = max(1, int(P * 0.6180339887498949))
    while math.gcd(s, P) != 1:
        s += 1
    return s


def perfil_real(doc, P, k):
    """k-ésimo perfil executado → índice no espaço completo (passo coprimo: espalha sem repetir)."""
    return (k * _passo(P)) % P if doc.get("amostra_perfis") else k


def _mq(doc):          # 0.1.22: leva de massas × quântico usa o mesmo tipo de trabalho, com motor próprio
    try:
        from . import massas_quantico as mq
    except ImportError:
        import massas_quantico as mq
    return mq if mq.eh(doc) else None


def receita(doc, rid):
    if _mq(doc):
        return _mq(doc).receita(doc, rid)
    perfis, astral, grupos, P, A = validar(doc)
    k = rid - doc["inicio"]
    if not 0 <= k < doc["total"]:
        raise ValueError("id fora do catálogo")
    faixas = faixas_de(doc)
    k, gi = divmod(k, len(grupos))
    k, fi = divmod(k, len(faixas))
    pi, ai = divmod(k, 1 + A)
    pi = perfil_real(doc, P, pi)                 # MRC-PATCH-0121-AMOSTRA-C
    out = dict(zip(PERFIS, _decodifica(pi, [perfis[c] for c in PERFIS])))
    out["perfil_indice"] = pi
    if ai:
        out.update(zip(ASTRAIS, _decodifica(ai - 1, [astral[c] for c in ASTRAIS])))
    else:
        out["astro"] = None
    out["inicio_ranking"] = faixas[fi]
    out["grupo"] = grupos[gi]
    out["operacao"] = "cobertura_seis_v1"
    return out


def _decodifica(i, eixos):
    vals = []
    for vs in reversed(eixos):
        i, j = divmod(i, len(vs))
        vals.append(vs[j])
    return list(reversed(vals))


def submit(e, project, doc):
    existente = doc.pop("_existente", None)      # MRC-PATCH-0121-EXISTENTE-B
    if existente:
        return existente
    substituir = doc.pop("_substituir", None)    # MRC-PATCH-0121-SUBSTITUI: conversão antiga não iniciada é atualizada
    validar(doc)
    if substituir:                               # MRC-PATCH-0121-SUBSTITUI-RESET-B
        pasta = e.job_path(substituir)
        for _ in range(120):                     # MRC-PATCH-0121-SUBSTITUI-PAUSA: pede pausa e espera o checkpoint
            with e.worker_lock(pasta) as livre:
                if livre:
                    break
            with contextlib.suppress(sqlite3.Error), contextlib.closing(e.connect(pasta / "job.sqlite")) as db, db:
                e.put(db, pause=1, pausa_motivo="substituicao")
            time.sleep(1)
        with e.worker_lock(pasta) as livre:
            if not livre:
                raise ValueError("a versão anterior deste arquivo não pausou em 2 minutos; pause-a e importe de novo")
            with contextlib.closing(e.connect(pasta / "job.sqlite")) as db, db:
                for tabela in ("cobertura", "fechos_alvo", "resumo_param"):
                    db.execute(f"DROP TABLE IF EXISTS {tabela}")
                e.put(db, manifesto=json.dumps(doc), total=doc["total"], leva=doc.get("leva", 6), finished=0,
                      pause=0, pausa_motivo="", fase="refeito com a interpretação nova do arquivo", error="",
                      state="pronto", updated=time.time())
        return substituir
    if project != "mega":
        raise ValueError("a leva de cobertura usa a base Mega; selecione o projeto mega")
    try:
        from . import catalogos_mrc as c
    except ImportError:
        import catalogos_mrc as c
    return c.init_job(e, project, doc, doc["total"], KIND, {"leva": doc.get("leva", 6), "manifesto": json.dumps(doc)})


# MRC-PATCH-0121-CONVERSOR-LIVRE: qualquer catálogo de eixos → leva de cobertura. O arquivo traz a estratégia; o MRC
# calcula o que tem conta definida e registra em "ajustes" cada coisa que precisou interpretar ou não pôde usar.
PESO_PADRAO = list(range(1, 11))
PADRAO_PERFIL = {"ausencia": [11], "janela_curta": [56], "janela_longa": [280], "regularizacao": [5], "peso": [1]}
ALIAS_EIXO = {"ausencia": "ausencia", "atraso_minimo": "ausencia", "ausencia_minima": "ausencia",
              "janela_curta": "janela_curta", "curta": "janela_curta", "janela_longa": "janela_longa",
              "longa": "janela_longa", "regularizacao": "regularizacao", "shrink": "regularizacao",
              "peso": "peso", "forca": "peso", "astro": "astro", "astros": "astro", "periodo": "periodo",
              "periodos": "periodo", "microperiodo": "microperiodo", "microperiodos": "microperiodo",
              "intensidade": "intensidade", "grupo": "grupo", "grupos": "grupo", "faixa_ranking": "faixa",
              "faixa": "faixa", "faixas": "faixa", "inicio_ranking": "faixa"}
SECOES_EIXOS = ("perfis", "eixos", "astral", "eixos_astrais", "eixos_astrais_complementares")
META_CONHECIDA = {"versao", "tipo", "leva", "inicio", "total", "recursos", "metodo", "objetivo", "observacao",
                  "descricao", "nome", "alvo", "parar_quando_cobrir", "max_receitas_por_concurso", "processos",
                  "exclusao_levas_anteriores", "perfis_base", "receitas_prioritarias", "amostra_perfis"} | set(SECOES_EIXOS)


def _como_int(x):
    if type(x) is int:
        return x
    if type(x) is float and math.isfinite(x) and x.is_integer():
        return int(x)
    if isinstance(x, str) and x.strip().lstrip("-").isdigit():
        return int(x.strip())
    return None


def _br(n):
    return f"{n:,}".replace(",", ".")


def converter_livre(e, doc):
    import hashlib
    try:
        from . import formulas_livres as fl
    except ImportError:
        import formulas_livres as fl
    if not isinstance(doc, dict):
        raise ValueError("catálogo deve ser um objeto JSON")
    origem_sha = hashlib.sha256(e.canonical(doc).encode()).hexdigest()
    substituir = None
    for s in e.jobs("mega"):            # reimportar o mesmo arquivo = mesmo trabalho (retoma do checkpoint)
        if s.get("kind") == KIND:
            with contextlib.suppress(Exception):
                m = json.loads(s.get("manifesto") or "{}")
                if (m.get("origem") or {}).get("sha256") == origem_sha:
                    if "documento" in m["origem"]:   # MRC-PATCH-0121-EXISTENTE: devolve o trabalho que já tem
                        return {**m, "_existente": s["id"]}
                    if s.get("state") != "concluido":   # MRC-PATCH-0121-SUBSTITUI-RESET: conversão antiga → refaz no mesmo trabalho
                        substituir = s["id"]
    ajustes, ignorados = [], []
    brutos = {}                          # eixo normalizado -> lista de valores (união das seções, ordem preservada)
    for sec in SECOES_EIXOS:
        d = doc.get(sec)
        if not isinstance(d, dict):
            continue
        for k, v in d.items():
            nome = ALIAS_EIXO.get(str(k).casefold())
            if nome is None:
                ignorados.append(f"{sec}.{k}")
                continue
            vs = v if isinstance(v, list) else [v]
            brutos.setdefault(nome, [])
            brutos[nome] += [x for x in vs if x not in brutos[nome]]
    for k in ("grupo", "faixa_ranking", "faixa"):
        if k in doc and not isinstance(doc[k], dict):
            vs = doc[k] if isinstance(doc[k], list) else [doc[k]]
            nome = ALIAS_EIXO[k]
            brutos.setdefault(nome, [])
            brutos[nome] += [x for x in vs if x not in brutos[nome]]
    if not any(k in brutos for k in PERFIS + ASTRAIS):
        raise ValueError("o arquivo não traz nenhum eixo calculável (ausencia, janela_curta, janela_longa, "
                         "regularizacao, peso, astro, periodo, microperiodo, intensidade) nem lista de "
                         "\"calculos\"/\"formulas\" com \"expressao\"")

    def numeros(nome, lo, hi):
        vals, fora = [], []
        for x in brutos.get(nome, []):
            n = _como_int(x)
            (vals if n is not None and lo <= n <= hi else fora).append(n if n is not None else x)
        vals = list(dict.fromkeys(vals))
        if fora:
            ajustes.append(f"{nome}: {len(fora)} valor(es) sem conta possível (fora de {lo}–{hi} ou não inteiros) "
                           f"não usados: {fora[:8]}{'…' if len(fora) > 8 else ''}")
        return vals

    perfis = {}
    for k in PERFIS:
        v = numeros(k, *LIMITES[k])
        if not v:
            v = PADRAO_PERFIL[k]
            ajustes.append(f"{k}: não veio no arquivo; usado o padrão {v}")
        perfis[k] = v
    if any(p > 60 for p in perfis["peso"]):
        ajustes.append("peso acima de 60 calculado como peso fixo amplificado (p/11), a mesma conta do peso 1–10; "
                       "11–60 seguem as 5 famílias × 10 forças")
    astral = None
    if any(k in brutos for k in ASTRAIS):
        astros, sem = [], []
        for a in brutos.get("astro", []):
            n = fl.astro_nome(a)
            if n in ASTROS + ASTROS_EXTRA:
                if n not in astros:
                    astros.append(n)
            else:
                sem.append(str(a))
        if sem:
            ajustes.append("astro(s) sem efeméride no motor, não usados: " + ", ".join(sem))
        extra = [a for a in astros if a in ASTROS_EXTRA]
        if extra:
            ajustes.append("astros calculados por efeméride às 08:00 de Brasília: " + ", ".join(extra))
        astral = {"astro": astros or ["sol", "lua"]}
        if not astros:
            ajustes.append("nenhum astro utilizável; usados sol e lua")
        padrao_astral = {"periodo": [240], "microperiodo": [12], "intensidade": [5]}
        for k in ("periodo", "microperiodo", "intensidade"):
            v = numeros(k, *LIMITES[k])
            if not v:
                v = padrao_astral[k]
                ajustes.append(f"{k}: não veio no arquivo; usado o padrão {v}")
            astral[k] = v
    grupos = numeros("grupo", *LIMITES["grupo"]) or [6, 12, 16, 20]
    if not brutos.get("grupo"):
        ajustes.append("grupo: não veio no arquivo; usados 6, 12, 16 e 20")
    faixas = [f for f in numeros("faixa", 0, 54) if f + max(grupos) <= 60] or [0]
    if ignorados:
        ajustes.append("eixo(s) sem regra de cálculo no motor (guardados no manifesto, não usados): " + ", ".join(ignorados))
    outros = sorted(set(doc) - META_CONHECIDA - {"grupo", "faixa", "faixa_ranking"})
    if outros:
        ajustes.append("campos extras guardados como descrição: " + ", ".join(outros))

    P = math.prod(len(v) for v in perfis.values())
    A = math.prod(len(v) for v in astral.values()) if astral else 0
    por_perfil = (1 + A) * len(faixas) * len(grupos)
    completo = P * por_perfil
    declarado = _como_int(doc.get("total"))
    amostra = None
    teto = declarado if declarado and declarado > 0 else MAX_TOTAL
    if completo > teto:
        amostra = max(1, teto // por_perfil)
        if amostra >= P:
            amostra = None
    total = (amostra or P) * por_perfil
    if amostra:
        ajustes.append(f"espaço completo = {_br(completo)} receitas ({_br(P)} perfis × {_br(por_perfil)}); orçamento "
                       f"{_br(teto)} → amostra espalhada de {_br(amostra)} perfis (passo coprimo, sem repetir) = "
                       f"{_br(total)} receitas")
    elif declarado and declarado != total:
        ajustes.append(f"total declarado {_br(declarado)} ≠ produto dos eixos {_br(total)}; vale o produto")
    inicio = _como_int(doc.get("inicio"))
    if not inicio or inicio < 1:
        inicio = 1_000_000_001 + int(origem_sha[:8], 16) % 1_000_000 * 1000
        ajustes.append(f"inicio ausente; IDs a partir de {inicio}")
    leva = _como_int(doc.get("leva"))
    todas = [_como_int(s.get("leva")) or 0 for s in e.jobs("mega")]
    if not leva or leva <= 5:
        nova = max([5] + todas) + 1
        ajustes.append(f"leva declarada {doc.get('leva')} {'ausente' if not leva else 'é número de catálogo oficial'}; "
                       f"registrada como leva {nova}")
        leva = nova
    alvo = [x for x in (doc.get("alvo") or []) if type(x) is int]
    if not alvo:
        cob = sorted((s for s in e.jobs("mega") if s.get("kind") == KIND), key=lambda s: _como_int(s.get("leva")) or 0)
        for s in reversed(cob):
            with contextlib.suppress(Exception):
                alvo = json.loads(s.get("manifesto") or "{}").get("alvo") or []
            if alvo:
                ajustes.append(f"alvo: {len(alvo)} concursos ainda abertos da leva de cobertura {s.get('leva')}")
                break
    novo = {"versao": 2, "tipo": TIPO, "leva": leva, "inicio": inicio, "total": total, "recursos": "cpu",
            "perfis": perfis, "grupo": grupos, "faixa_ranking": faixas, "alvo": alvo,
            "parar_quando_cobrir": bool(doc.get("parar_quando_cobrir", False)),
            "max_receitas_por_concurso": _como_int(doc.get("max_receitas_por_concurso")) or 50,
            "origem": {"sha256": origem_sha, "documento": doc}, "ajustes": ajustes}
    if astral:
        novo["astral"] = astral
    if amostra:
        novo["amostra_perfis"] = amostra
    if _como_int(doc.get("processos")):
        novo["processos"] = _como_int(doc["processos"])
    validar(novo)
    if substituir:
        novo["_substituir"] = substituir
    return novo


converter_de_perfis = converter_livre      # nome antigo


# ------------------------------------------------------------------ cálculo (processos)
_G = {}


def _inicializar(root, mega_data, perfis, astral):
    os.environ["MRC_PROGRAM_ROOT"] = root
    os.environ["MRC_MEGA_DATA"] = mega_data
    try:
        from . import mrc_duas_levas as legacy, periodos_mega as per
    except ImportError:
        import mrc_duas_levas as legacy
        import periodos_mega as per

    class E:
        ROOT = __import__("pathlib").Path(root)
        MEGA_DATA = __import__("pathlib").Path(mega_data)
    ids, draws, ages, atrasadas, regimes, sectors, events, meta = per.read_source(E, legacy)
    _G.update(legacy=legacy, draws=draws, ages=ages, atrasadas=atrasadas, ids=ids,
              teste=draws[WARMUP:], controle=np.roll(draws[WARMUP:], DESLOCAMENTO_CONTROLE, axis=0),
              bases={}, cache={}, perfis=perfis, astral=astral)
    if astral:
        _G["micros"] = per.adjustment(draws, regimes, astral["microperiodo"])
        _G["macros"] = {a: per.adjustment(draws, _setores_astro(a, sectors, events), astral["periodo"])
                        for a in astral["astro"]}      # MRC-PATCH-0121-ASTROS-EXTRA-B


def _setores_astro(a, sectors, events):
    """Setor de 30° do astro em cada concurso; astros fora da tabela astral vêm da efeméride (12 = sem data)."""
    if a in ASTROS:
        return sectors[:, ASTROS.index(a)]
    try:
        from . import formulas_livres as fl
    except ImportError:
        import formulas_livres as fl
    from datetime import date
    datas = []
    for ev in events:
        try:
            datas.append(date.fromisoformat(str(ev.get("data") or "")[:10]))
        except ValueError:
            datas.append(None)
    lon = fl.longitudes_extras(datas, [a])[a]
    return np.where(np.isfinite(lon), np.floor(np.nan_to_num(lon) / 30), 12).astype(np.int8)


def _perfil(args):
    pi, grupos, faixas, alvo_mask = args[:4]
    g = _G
    vals = _decodifica(args[4] if len(args) > 4 else pi, [g["perfis"][c] for c in PERFIS])   # MRC-PATCH-0121-PERFIL-REAL
    a, c, ll, reg, p = vals
    # peso: 1–10 fixo p/11; 11–60 = 5 famílias × 10 forças; acima de 60 = peso fixo amplificado p/11
    score, _ = g["legacy"].pontuar(g["draws"], g["ages"], g["atrasadas"], a, c, ll, reg, p, 10 < p <= 60, g["bases"], g["cache"])
    score = score[WARMUP:]
    n = len(g["teste"])
    cont = np.zeros((len(grupos), n), np.int32)
    ctrl = np.zeros((len(grupos), n), np.int32)
    alvo_hits = []          # (ai, fi, gi, [posições alvo fechadas])
    stats = {}              # (eixo, valor, gi) -> [n, fech, fech_ctrl, fech_alvo]
    zero = np.zeros((n, 1), np.int16)

    feitos = {}             # 0.1.22: mesma ordenação já conferida neste perfil → reaproveita e conta como repetida

    def avaliar(s, ai, combo):
        ordem = np.argsort(-s, axis=1, kind="stable")
        chave = hashlib.blake2b(ordem.astype(np.int8).tobytes(), digest_size=12).digest()
        repetida = chave in feitos
        if not repetida:
            feitos[chave] = (
                np.hstack((zero, np.cumsum(np.take_along_axis(g["teste"], ordem, axis=1), axis=1, dtype=np.int16))),
                np.hstack((zero, np.cumsum(np.take_along_axis(g["controle"], ordem, axis=1), axis=1, dtype=np.int16))))
            if len(feitos) > 40:                      # memória limitada; repetições vêm quase sempre em sequência
                feitos.pop(next(iter(feitos)))
        h, hc = feitos[chave]
        combo = combo + [("_ranking", "repetido" if repetida else "distinto")]
        for fi, off in enumerate(faixas):
            for gi, gr in enumerate(grupos):
                f = (h[:, off + gr] - h[:, off]) == 6
                fc = (hc[:, off + gr] - hc[:, off]) == 6
                cont[gi] += f
                ctrl[gi] += fc
                fa = f & alvo_mask
                na = int(fa.sum())
                if na:
                    alvo_hits.append((ai, fi, gi, np.flatnonzero(fa).tolist()))
                for eixo, valor in combo + [("inicio_ranking", off)]:
                    st = stats.setdefault((eixo, valor, gi), [0, 0, 0, 0])
                    st[0] += 1
                    st[1] += int(f.sum())
                    st[2] += int(fc.sum())
                    st[3] += na
    base_combo = list(zip(PERFIS, vals))
    avaliar(score, 0, base_combo + [("astro", "nenhum")])
    if g["astral"]:
        ax = g["astral"]
        for ai, (astro, per_, mic, w) in enumerate(product(ax["astro"], ax["periodo"], ax["microperiodo"], ax["intensidade"]), 1):
            delta = (g["macros"][astro][per_][WARMUP:] + g["micros"][mic][WARMUP:]) * .5
            avaliar(score + (w / 20) * delta, ai, base_combo + [("astro", astro), ("periodo", per_),
                                                               ("microperiodo", mic), ("intensidade", w)])
    return pi, cont, ctrl, alvo_hits, stats


def _encode(mask):
    return base64.b64encode(zlib.compress(np.packbits(mask, bitorder="little").tobytes(), 1)).decode("ascii")


GB_POR_PROCESSO = 1.5      # 0.1.20: estimativa conservadora por processo da cobertura
RESERVA_GB = 3.0           # deixa memória para o Windows, o ciclo automático e os outros programas
RAM_MINIMA_GB = 1.0        # abaixo disto a leva pausa com checkpoint em vez de estourar (MemoryError)


def ram_livre_gb():
    """Memória física livre (GB) ou None se não der para medir."""
    try:
        if os.name == "nt":
            import ctypes

            class _MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = _MS()
            m.dwLength = ctypes.sizeof(_MS)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return m.ullAvailPhys / 1024 ** 3
            return None
        return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 1024 ** 3
    except (AttributeError, OSError, ValueError):
        return None


def _imp_ideias():
    try:
        from . import ideias_110
    except ImportError:
        import ideias_110
    return ideias_110


def processos_seguros(pedido=99):
    """0.1.20: no máximo 12, deixa 2 núcleos livres e não passa da RAM livre (evita o MemoryError de 18/12)."""
    folga = 2
    try:                                                     # 0.1.26: PC parado há 15 minutos → um núcleo a mais
        folga = 1 if _imp_ideias().ocioso_s() > 900 else 2
    except Exception:
        pass
    n = max(1, min(12, (os.cpu_count() or 2) - folga, pedido))
    livre = ram_livre_gb()
    if livre is not None:
        n = max(1, min(n, int((livre - RESERVA_GB) // GB_POR_PROCESSO)))
    return n


def process(e, job):
    import multiprocessing as mp
    doc_mq = json.loads(e.status(job).get("manifesto") or "{}")
    if _mq(doc_mq):
        return _mq(doc_mq).process(e, job, doc_mq)
    folder = e.job_path(job)
    with e.worker_lock(folder) as own:
        if not own:
            return
        with contextlib.closing(e.connect(folder / "job.sqlite")) as db:
            m = e.meta(db)
            if m["state"] == "concluido":
                return
            try:
                doc = json.loads(m["manifesto"])
                perfis, astral, grupos, P_TOTAL, A = validar(doc)
                P = perfis_execucao(doc, P_TOTAL)        # MRC-PATCH-0121-AMOSTRA-D
                faixas = faixas_de(doc)
                por_perfil = (1 + A) * len(faixas) * len(grupos)
                with db:
                    db.execute("CREATE TABLE IF NOT EXISTS cobertura(concurso INTEGER, grupo INTEGER, receitas INTEGER, controle INTEGER, PRIMARY KEY(concurso,grupo))")
                    db.execute("CREATE TABLE IF NOT EXISTS fechos_alvo(id INTEGER PRIMARY KEY, grupo INTEGER, concursos TEXT)")
                    db.execute("CREATE TABLE IF NOT EXISTS resumo_param(eixo TEXT, valor TEXT, grupo INTEGER, n INTEGER, fech INTEGER, fech_controle INTEGER, fech_alvo INTEGER, PRIMARY KEY(eixo,valor,grupo))")
                    e.put(db, state="executando", fase="preparando", backend="CPU (processos)", pid=os.getpid(),
                          updated=time.time(), error="")
                done = int(e.meta(db)["finished"])
                if done % por_perfil:
                    raise ValueError("checkpoint incompatível")
                inicio_pi = done // por_perfil
                root, md = str(e.ROOT), str(e.MEGA_DATA)
                _inicializar(root, md, perfis, astral)          # no processo principal: confere a base
                ids = _G["ids"][WARMUP:]
                alvo = set(doc.get("alvo") or [])
                alvo_mask = np.array([k in alvo for k in ids])
                pos_id = np.asarray(ids)
                max_por = int(doc.get("max_receitas_por_concurso", 50))
                contagem_alvo = {}
                cobertos = 0
                for (cs,) in db.execute("SELECT concursos FROM fechos_alvo"):
                    for k in json.loads(cs):
                        contagem_alvo[k] = contagem_alvo.get(k, 0) + 1
                nproc = processos_seguros(int(doc.get("processos", 99)))
                nproc = max(1, min(nproc, P - inicio_pi))   # 0.1.21: nao abre processo sobrando quando resta pouco
                with db:
                    e.put(db, fase=f"calculando com {nproc} processo(s)", processos=nproc)
                ultimo_commit = time.monotonic()   # MRC-PATCH-0121-COMMIT-BLOCO
                ctx = mp.get_context("spawn")
                tarefas = ((pi, grupos, faixas, alvo_mask, perfil_real(doc, P_TOTAL, pi))
                           for pi in range(inicio_pi, P))   # MRC-PATCH-0121-AMOSTRA-E
                with ctx.Pool(nproc, initializer=_inicializar, initargs=(root, md, perfis, astral)) as pool:
                    for pi, cont, ctrl, hits, stats in pool.imap(_perfil, tarefas, chunksize=1):
                        if shutil.disk_usage(folder).free < max(e.RESERVE_BYTES, 512 * 1024 ** 2):
                            raise ValueError("Espaço insuficiente; checkpoint preservado")
                        if True:                          # MRC-PATCH-0121-COMMIT-BLOCO-B: commit em bloco logo abaixo
                            linhas = []
                            for gi, gr in enumerate(grupos):
                                nz = np.flatnonzero(cont[gi] | ctrl[gi])
                                linhas.extend((int(pos_id[j]), gr, int(cont[gi][j]), int(ctrl[gi][j])) for j in nz)
                            db.executemany("INSERT INTO cobertura VALUES (?,?,?,?) ON CONFLICT(concurso,grupo) DO UPDATE SET receitas=receitas+excluded.receitas, controle=controle+excluded.controle", linhas)
                            novos = []
                            for ai, fi, gi, posicoes in hits:
                                ks = [int(pos_id[j]) for j in posicoes]
                                if all(contagem_alvo.get(k, 0) >= max_por for k in ks):
                                    continue
                                for k in ks:
                                    contagem_alvo[k] = contagem_alvo.get(k, 0) + 1
                                rid = doc["inicio"] + ((pi * (1 + A) + ai) * len(faixas) + fi) * len(grupos) + gi
                                novos.append((rid, grupos[gi], json.dumps(ks)))
                            db.executemany("INSERT OR IGNORE INTO fechos_alvo VALUES (?,?,?)", novos)
                            db.executemany("INSERT INTO resumo_param VALUES (?,?,?,?,?,?,?) ON CONFLICT(eixo,valor,grupo) DO UPDATE SET n=n+excluded.n, fech=fech+excluded.fech, fech_controle=fech_controle+excluded.fech_controle, fech_alvo=fech_alvo+excluded.fech_alvo",
                                           [(ex, str(v), grupos[gi], *st) for (ex, v, gi), st in stats.items()])
                            cobertos = sum(1 for k in alvo if contagem_alvo.get(k))
                            e.put(db, finished=(pi + 1) * por_perfil, updated=time.time(),
                                  fase=f"perfil {pi + 1}/{P} · alvos cobertos {cobertos}/{len(alvo)}")   # MRC-PATCH-0121-COMMIT-BRECHA
                        if time.monotonic() - ultimo_commit >= 2 or pi + 1 == P:   # MRC-PATCH-0121-COMMIT-BLOCO-C
                            db.commit()
                            time.sleep(0.2)    # MRC-PATCH-0121-COMMIT-BRECHA: deixa servidor/vigia gravarem a pausa
                            ultimo_commit = time.monotonic()
                        livre = ram_livre_gb()          # 0.1.20: salvaguarda de memória (checkpoint já gravado)
                        if livre is not None and livre < RAM_MINIMA_GB:
                            pool.terminate()
                            with db:
                                e.put(db, state="pausado", updated=time.time(),
                                      fase=f"pausado: memória livre baixa ({livre:.1f} GB); retoma sozinho com menos processos")
                            return
                        if e.meta(db).get("pause") == "1":
                            pool.terminate()
                            with db:
                                e.put(db, state="pausado", fase="pausado", updated=time.time())
                            return
                        if doc.get("parar_quando_cobrir") and alvo and cobertos == len(alvo):
                            pool.terminate()
                            with db:
                                e.put(db, state="concluido", fase="todos os alvos cobertos", updated=time.time())
                            return
                with db:
                    e.put(db, state="concluido", fase="concluído", updated=time.time())
            except Exception as exc:
                db.rollback()                     # MRC-PATCH-0121-COMMIT-BLOCO-D: descarta só o bloco incompleto
                with db:
                    e.put(db, state="erro", error=str(exc)[:500], updated=time.time())
                raise


# ------------------------------------------------------------------ leitura
def _doc(e, job):
    return json.loads(e.status(job)["manifesto"])


def results(e, job):
    """Receitas que fecharam algum concurso-alvo, com os concursos (o resto fica só agregado)."""
    doc = _doc(e, job)
    if _mq(doc):
        yield from _mq(doc).resultados(e, job, doc)
        return
    path = e.job_path(job) / "job.sqlite"
    with contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=30)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='fechos_alvo'").fetchone():
            return
        for rid, gr, cs in db.execute("SELECT id, grupo, concursos FROM fechos_alvo ORDER BY id"):
            ks = json.loads(cs)
            yield {"id": rid, "calculo": receita(doc, rid),
                   "resultado": {"grupo": gr, "fechamentos": len(ks), "fechamentos_alvo": len(ks), "casos_seis": ks,
                                 "status_cientifico": "retrospectivo; leva de cobertura"}}


def linha_resumo(e, job):
    """0.1.27: última linha do download. As fórmulas só são listadas quando fecham um concurso-alvo; sem esta linha,
    a leva que não fechou nenhum alvo saía como arquivo vazio."""
    r = summary(e, job)
    grupos = r.get("por_grupo") or {}
    if grupos:
        partes = [f"grupo de {g}: {_br(v['fechamentos'])} fechamentos, contra {_br(v['fechamentos_controle'])} no controle"
                  for g, v in sorted(grupos.items())]
    else:
        partes = ["nenhuma fórmula fechou os 6 números em nenhum concurso, nem no controle"]
    texto = (f"{_br(r['concluidas'])} de {_br(r['total'])} fórmulas calculadas. {'; '.join(partes)}. "
             f"Concursos-alvo com os 6 fechados: {r.get('alvos_cobertos', 0)} de {r.get('alvos', len(_doc(e, job).get('alvo') or []))}.")
    return {"tipo": "resumo", "leitura": texto, **r}


def summary(e, job):
    doc = _doc(e, job)
    s = e.status(job)
    path = e.job_path(job) / "job.sqlite"
    with contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=30)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='cobertura'").fetchone():
            return {"concluidas": s["finished"], "total": s["total"], "estado": s["state"]}
        alvo = set(doc.get("alvo") or [])
        por_grupo = {}
        for gr, cob, cobc, rec, recc in db.execute(
                "SELECT grupo, SUM(receitas>0), SUM(controle>0), SUM(receitas), SUM(controle) FROM cobertura GROUP BY grupo"):
            por_grupo[gr] = {"concursos_fechados": cob, "controle_concursos": cobc, "fechamentos": rec, "fechamentos_controle": recc}
        cobertos = {k for (k,) in db.execute("SELECT DISTINCT concurso FROM cobertura WHERE receitas>0")}
        param = [dict(zip(("eixo", "valor", "grupo", "n", "fech", "fech_controle", "fech_alvo"), r))
                 for r in db.execute("SELECT * FROM resumo_param ORDER BY eixo, grupo, valor")]
    extra = {}
    if (path.parent / "massas_quantico.json").is_file():     # 0.1.22
        extra["massas_quantico"] = json.loads((path.parent / "massas_quantico.json").read_text(encoding="utf-8"))
    return {**extra, "concluidas": s["finished"], "total": s["total"], "estado": s["state"], "fase": s.get("fase"),
            "alvos": len(alvo), "alvos_cobertos": len(alvo & cobertos), "alvos_faltando": sorted(alvo - cobertos),
            "por_grupo": por_grupo, "parametros": param,
            "controle": f"mesma ordenação contra o sorteio {DESLOCAMENTO_CONTROLE} concursos adiante (circular)"}
