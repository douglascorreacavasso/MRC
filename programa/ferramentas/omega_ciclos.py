"""OMEGA — ciclos, prova sequencial e cobertura honesta (MRC 0.1.21, v5).

Soma ao cruzamento automático o que faltava da especificação (Partes C/D), lendo só o que
já existe em disco (nada recalcula efemérides):

  C23  Rayleigh: as classes ASTRO8 (IGUAL, OPOSTO, ESPELHO…) se concentram em alguma fase do
       ciclo lunar/sinódico? p aproximado = exp(-n·R²), corrigido por Bonferroni.
  C21  FFT: busca de ciclos na série da distância ao natal e no acumulado relativo, com
       significância contra 200 deslocamentos circulares da própria série (limiar 95%).
  D12  Soma/paridade/amplitude: autocorrelação de lag 1 vs. nulo por deslocamento circular (z).
  D4   SPRT: cada série de palpites é ABANDONADA ou CONFIRMADA assim que a prova sequencial
       decide (α=0,05, β=0,20), contra o acaso da mesma forma (hipergeométrica exata).
  D3   Cobertura honesta: para k em 12–30, o grupo das k mais frequentes da janela anterior
       contém os 6? Cobertura medida no passado, IC binomial 95% (Wilson) e o menor k honesto.
  D5   Competidor nulo: k dezenas aleatórias fixas (semente), mesmo teste, mesmo tamanho.

  BLOCO 1 (v3):
  C24  Linha de padrão POR DEZENA (60 linhas): frequência total e recente, z vs. acaso 10%,
       atraso atual/médio/máximo e autocorrelação de presença (lag 1) vs. nulo circular —
       a série individual de cada dezena ao longo dos 3.097 concursos.
  C25  Melhor grupo de 20 POR CLASSE astronômica: dentro de cada classe do astro8, o grupo
       das 20 mais frequentes nos concursos ANTERIORES da própria classe — cobertura medida
       em walk-forward (só passado), IC 95% e o grupo-20 pronto para o próximo concurso
       daquela classe. Liga o astro8 ao objetivo de cobertura das levas 6/7.
  C34  Ficha por concurso: dezenas, soma/paridade/amplitude, data, classe e distâncias do
       astro8 (quando existirem), acumulado relativo e "resultado vs. acaso" (as 6 sorteadas
       estavam mais ou menos frequentes que a média nos 100 concursos anteriores? z).
       Gravado em <MEGA_DATA>/automatico/omega_fichas.jsonl.

v2: a cobertura usa contagem em Python puro (a versão vetorizada falhava em silêncio na
contenção). v3: todo cálculo vetorial novo (autocorrelação da C24) carrega autoverificação
contra o cálculo puro de amostras — divergência vira erro visível, nunca resultado errado.
v5: prior bayesiano apertado (força 150 na janela longa, 20 na curta, atraso mais morno) —
corrige a inflação de ruído que a calibração C32 pegou (2/10 faixas); o astro8 entra como
4º especialista do C31 (frequência da dezena nos concursos anteriores da MESMA classe
astro8, walk-forward; sem dados do astro8 fica uniforme e o combinado não muda).

Saídas: <MEGA_DATA>/automatico/omega_ciclos_resumo.json e omega_fichas.jsonl. Incremental e
barato; roda no ciclo automático a cada 10 minutos como etapa própria ("omega_ciclos") e pode
rodar avulso: py -3 programa/ferramentas/omega_ciclos.py
"""
from __future__ import annotations

import csv
import json
import math
import random
import time
from collections import Counter, deque
from pathlib import Path

import numpy as np

VERSAO = 5
JANELA = 300
KS = (12, 16, 20, 25, 30)
ALFA, BETA = 0.05, 0.20
N_PERM = 200
SEMENTE = 20261220
GRUPO_CLASSE = 20
MINIMO_CLASSE = 60          # concursos mínimos de uma classe para testar o grupo-20 dela


def _ler_csv(p: Path):
    if not p.is_file():
        return []
    return list(csv.DictReader(p.read_text(encoding="utf-8-sig").splitlines(), delimiter=";"))


def _sorteios(md: Path):
    h = {}
    for r in _ler_csv(md / "entradas/real/sorteios.csv"):
        try:
            h[int(r["concurso"])] = sorted(int(r[f"d{i}"]) for i in range(1, 7))
        except (KeyError, ValueError):
            continue
    return h


def _datas(md: Path):
    out = {}
    for arq in ("datas_concursos.csv", "financeiro_completo.csv"):
        for r in _ler_csv(md / "entradas/real/legado" / arq):
            try:
                k = int(r["concurso"])
                d = (r.get("data") or "").strip()
            except (KeyError, ValueError):
                continue
            if d and k not in out:
                out[k] = d
    return out


def _comb_p0(k_min: int) -> float:
    """P(acertos >= k_min) num palpite de 6 de 60 contra o sorteio real (hipergeométrica exata)."""
    from math import comb
    total = comb(60, 6)
    return sum(comb(6, i) * comb(54, 6 - i) for i in range(k_min, 7)) / total


def _wilson(hits: int, n: int) -> list:
    if not n:
        return [0.0, 1.0]
    p = hits / n
    z = 1.959963984540054
    d = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / d
    raio = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, centro - raio), 4), round(min(1.0, centro + raio), 4)]


# ------------------------------------------------------------------ C23 Rayleigh
def rayleigh(rows: dict, fases=("fase_lua_sol", "fase_ven_sol", "fase_jup_sat"), minimo=30):
    if not rows:
        return {"erro": "astro8_por_concurso.csv ausente nesta pasta de dados (o astro8 cria no próximo ciclo)"}
    # 0.1.22: a fase de um planeta não é uniforme no céu (Vênus nunca fica longe do Sol). O nulo certo é a
    # distribuição daquela fase em TODOS os concursos: sorteia subconjuntos do mesmo tamanho e compara.
    rng = np.random.default_rng(SEMENTE)
    ceu = {}
    for f in fases:
        v = []
        for r in rows.values():
            try:
                v.append(float(r.get(f"pre_astro8_{f}", "")))
            except (TypeError, ValueError):
                continue
        ceu[f] = np.exp(2j * np.pi * np.asarray(v))
    classes = {}
    for k, r in rows.items():
        c = r.get("pos_astro8_classe", "")
        if c:
            classes.setdefault(c, []).append(k)
    testes = 0
    brutos = []
    for classe, ks in sorted(classes.items()):
        for fase in fases:
            phis = []
            for k in ks:
                bruto = rows[k].get(f"pre_astro8_{fase}", "")
                try:
                    phis.append(float(bruto))
                except (TypeError, ValueError):
                    continue
            if len(phis) < minimo:
                continue
            ph = np.asarray(phis)
            vet = np.exp(2j * np.pi * ph)
            R = float(np.abs(vet.mean()))
            n = len(phis)
            p_uniforme = math.exp(-n * R * R)
            C = ceu[fase]
            d = float(np.abs(vet.mean() - C.mean()))
            nulo = np.array([np.abs(C[rng.integers(0, len(C), n)].mean() - C.mean()) for _ in range(2000)])
            p = float((1 + (nulo >= d).sum()) / 2001)
            testes += 1
            brutos.append({"classe": classe, "fase": fase, "n": n, "R": round(R, 4), "p": round(p, 6),
                           "R_do_ceu": round(float(np.abs(C.mean())), 4), "p_contra_circulo_uniforme": round(p_uniforme, 6)})
    for b in brutos:
        b["p_bonferroni"] = min(1.0, b["p"] * max(testes, 1))
    achados = [b for b in brutos if b["p_bonferroni"] < 0.05]
    if not testes:
        return {"erro": "nenhuma classe com fase utilizável (minimo %d concursos)" % minimo, "classes_vistas": len(classes)}
    return {"testes_feitos": testes, "achados": achados,
            "todos": sorted(brutos, key=lambda b: b["p"])[:12],
            "leitura": "p_bonferroni < 0,05 = classe concentrada naquela fase além do que o próprio céu já concentra."}


# ------------------------------------------------------------------ C21 FFT com surrogados
def fft_ciclos(serie: dict, rotulo: str, n_perm=N_PERM, semente=SEMENTE):
    """serie: {indice_sequencial: valor}. Busca picos de período acima do nulo circular (95%)."""
    serie = {i: v for i, v in serie.items() if not (isinstance(v, float) and math.isnan(v))}
    if len(serie) < 120:
        return {"serie": rotulo, "erro": "série curta (%d valores; precisa do astro8 por concurso)" % len(serie)}
    idx = np.array(sorted(serie))
    x = np.array([serie[i] for i in idx], dtype=float)
    x = x - np.linspace(x[0], x[-1], len(x))          # remove tendência linear
    n = len(x)
    w = np.hanning(n)
    F = np.abs(np.fft.rfft(x * w))
    freqs = np.fft.rfftfreq(n)
    rng = np.random.default_rng(semente)
    nulos = []
    for _ in range(n_perm):
        s = np.roll(x, int(rng.integers(1, n)))
        nulos.append(np.abs(np.fft.rfft(s * w)).max())
    limiar = float(np.quantile(nulos, 0.95))
    picos = []
    ordem = np.argsort(F)[::-1]
    for i in ordem:
        f = float(freqs[i])
        if f <= 0 or f > 0.45:
            continue
        if F[i] <= limiar:
            continue
        if any(abs(i - j) <= 1 for _, j in picos):
            continue
        picos.append((F[i], i))
        if len(picos) == 3:
            break
    return {"serie": rotulo, "n": n, "limiar_95_nulo": round(limiar, 4),
            "picos": [{"periodo_concursos": round(1 / float(freqs[i]), 1), "potencia": round(float(F[i]), 3)}
                      for _, i in picos],
            "leitura": "Período em concursos; só conta se a potência vencer o nulo circular (95%)."}


# ------------------------------------------------------------------ D12 séries temporais
def series_temporais(hist: dict, concs: list):
    out = {}
    matrizes = {
        "soma": np.array([sum(hist[k]) for k in concs], float),
        "pares": np.array([sum(1 for d in hist[k] if d % 2 == 0) for k in concs], float),
        "amplitude": np.array([max(hist[k]) - min(hist[k]) for k in concs], float),
    }
    rng = np.random.default_rng(SEMENTE + 2)
    for nome, x in matrizes.items():
        r = float(np.corrcoef(x[:-1], x[1:])[0, 1])
        nulos = []
        for _ in range(N_PERM):
            s = np.roll(x, int(rng.integers(1, len(x))))
            nulos.append(float(np.corrcoef(s[:-1], s[1:])[0, 1]))
        z = (r - np.mean(nulos)) / (np.std(nulos) or 1e-9)
        out[nome] = {"autocorrelacao_lag1": round(r, 4), "z_vs_nulo_circular": round(float(z), 2),
                     "n": len(x)}
    out["leitura"] = "|z| > 2 = o concurso anterior diz algo sobre o próximo nessa medida (nulo: deslocamento circular)."
    return out


# ------------------------------------------------------------------ D4 SPRT
def sprt(chutes: list, alvos=(3, 4)):
    """chutes: linhas concurso;tecnica;...;acertos. SPRT por série, evento = acertos >= alvo."""
    por_serie = {}
    for linha in chutes:
        try:
            por_serie.setdefault(linha["tecnica"], []).append((int(linha["concurso"]), int(linha["acertos"])))
        except (KeyError, ValueError):
            continue
    if not por_serie:
        return {"erro": "astro8_chutes.csv ausente (o astro8 cria no próximo ciclo)"}
    A = math.log((1 - BETA) / ALFA)      # confirma
    B = math.log(BETA / (1 - ALFA))      # abandona
    out = {}
    for tecnica, pares in sorted(por_serie.items()):
        pares.sort()
        decisoes = {}
        for alvo in alvos:
            p0 = _comb_p0(alvo)
            p1 = min(0.999, p0 * 1.5)
            soma, decisao, n = 0.0, "continua", 0
            for _, acertos in pares:
                x = 1 if acertos >= alvo else 0
                soma += math.log((p1 ** x) * ((1 - p1) ** (1 - x)) / ((p0 ** x) * ((1 - p0) ** (1 - x))))
                n += 1
                if soma >= A:
                    decisao = "CONFIRMA (p1)"
                    break
                if soma <= B:
                    decisao = "abandona (p0)"
                    break
            decisoes[f"alvo_{alvo}"] = {"decisao": decisao, "palpites": n,
                                        "eventos": sum(1 for _, a in pares[:n] if a >= alvo),
                                        "eventos_no_historico_todo": sum(1 for _, a in pares if a >= alvo),
                                        "esperado_acaso": round(p0 * n, 2)}
        out[tecnica] = decisoes
    return {"series": out,
            "leitura": "CONFIRMA = evidência sequencial de que a série bate mais que o acaso; "
                       "abandona = que bate menos; continua = prova ainda não decidiu."}


# ------------------------------------------------------------------ D3/D5 cobertura honesta (Python puro, validado)
def cobertura(hist: dict, concs: list, janela=JANELA, ks=KS):
    T = len(concs)
    if T <= janela + 10:
        return {"erro": "histórico curto"}
    contagem = Counter()
    hits = {k: 0 for k in ks}
    nulos = {k: 0 for k in ks}
    rng = random.Random(SEMENTE + 3)
    nulo_fixo = rng.sample(range(1, 61), max(ks))
    testes = 0
    for i, t in enumerate(concs):
        if i >= janela:
            top = [d for d, _ in sorted(contagem.items(), key=lambda x: (-x[1], x[0]))]
            draw = set(hist[t])
            for k in ks:
                if draw <= set(top[:k]):
                    hits[k] += 1
                if draw <= set(nulo_fixo[:k]):
                    nulos[k] += 1
            testes += 1
        for d in hist[t]:
            contagem[d] += 1
    from math import comb
    linhas = {}
    menor_honesto = None
    for k in ks:
        esperado = comb(54, k - 6) / comb(60, k)     # P(os 6 sorteados ⊂ k dezenas escolhidas)
        e, h, hn = esperado * testes, hits[k], nulos[k]
        linhas[k] = {"cobertura_medida": round(h / testes, 4), "esperado_acaso": round(esperado, 4),
                     "razao": round(h / e, 3) if e else None,
                     "ic95_wilson": _wilson(h, testes),
                     "nulo_fixo_medido": round(hn / testes, 4),
                     "alvos": h, "acaso_contagem": round(e, 1)}
        if menor_honesto is None and _wilson(h, testes)[0] > esperado:
            menor_honesto = k
    return {"janela": janela, "testes": testes, "por_k": linhas,
            "menor_k_acima_do_acaso_com_confianca": menor_honesto,
            "leitura": "Cobertura = fração dos concursos em que o grupo das k mais frequentes da janela "
                       "anterior contém os 6. Honestidade: IC binomial 95%; o nulo fixo é o D5."}


# ------------------------------------------------------------------ C24 linha de padrão por dezena
def _corr_lag1(x: list) -> float:
    """Autocorrelação lag 1 em Python puro (fonte da verdade)."""
    n = len(x)
    a, b = x[:-1], x[1:]
    ma, mb = sum(a) / (n - 1), sum(b) / (n - 1)
    num = sum((u - ma) * (v - mb) for u, v in zip(a, b))
    da = math.sqrt(sum((u - ma) ** 2 for u in a))
    db = math.sqrt(sum((v - mb) ** 2 for v in b))
    return num / (da * db) if da > 0 and db > 0 else 0.0


def linha_padrao_dezenas(hist: dict, concs: list, janela=100):
    """C24: uma linha por dezena — frequência, atraso e autocorrelação de presença vs. nulo circular."""
    T = len(concs)
    presenca = {d: [] for d in range(1, 61)}          # 0/1 por concurso (ordem dos concs)
    atraso = {d: 0 for d in range(1, 61)}             # concursos desde a última aparição
    gaps = {d: [] for d in range(1, 61)}
    cont_janela = Counter()
    fila = deque()
    for i, k in enumerate(concs):
        draw = set(hist[k])
        for d in range(1, 61):
            atraso[d] += 1
            presenca[d].append(1 if d in draw else 0)
        for d in draw:
            gaps[d].append(atraso[d])
            atraso[d] = 0
            cont_janela[d] += 1
            fila.append(d)
        if len(fila) > janela * 6:                    # janela deslizante de 6 dezenas × 100 concursos
            for _ in range(6):
                cont_janela[fila.popleft()] -= 1
    # autocorrelação vetorial (numpy) + autoverificação contra o cálculo puro
    M = np.array([presenca[d] for d in range(1, 61)], dtype=float)
    r_vec = {}
    for j in range(60):
        a, b = M[j, :-1], M[j, 1:]
        sa, sb = a.std(), b.std()
        r_vec[j] = float(((a - a.mean()) * (b - b.mean())).mean() / (sa * sb)) if sa > 0 and sb > 0 else 0.0
    for j in (0, 29, 59):                             # amostras de verificação (dezenas 1, 30, 60)
        puro = _corr_lag1(presenca[j + 1])
        if abs(puro - r_vec[j]) > 1e-9:
            raise ValueError(f"autoverificação C24 falhou na dezena {j + 1}: numpy {r_vec[j]} vs puro {puro}")
    rng = np.random.default_rng(SEMENTE + 4)
    linhas = {}
    for d in range(1, 61):
        x = presenca[d]
        p = 0.1
        mu = T * p
        z_freq = (sum(x) - mu) / math.sqrt(T * p * (1 - p))
        g = gaps[d]
        r = r_vec[d - 1]
        nulos = []
        arr = np.array(x)
        for _ in range(40):                            # nulo circular da própria série
            s = np.roll(arr, int(rng.integers(1, T)))
            sa, sb = s[:-1].std(), s[1:].std()
            nulos.append(float(((s[:-1] - s[:-1].mean()) * (s[1:] - s[1:].mean())).mean() / (sa * sb)) if sa > 0 and sb > 0 else 0.0)
        z_auto = (r - float(np.mean(nulos))) / (float(np.std(nulos)) or 1e-9)
        linhas[str(d)] = {
            "frequencia": sum(x), "esperado": round(mu, 1), "z_frequencia": round(z_freq, 2),
            "frequencia_ultimos100": cont_janela[d], "esperado_ultimos100": janela * 0.1,
            "atraso_atual": atraso[d], "atraso_medio": round(sum(g) / len(g), 1) if g else None,
            "atraso_maximo": max(g) if g else None,
            "autocorr_lag1": round(r, 4), "z_vs_nulo_circular": round(float(z_auto), 2),
        }
    fora = [d for d in range(1, 61) if abs(linhas[str(d)]["z_frequencia"]) > 2.6]
    return {"concursos": T, "por_dezena": linhas,
            "dezenas_fora_do_acaso_3sigma": fora,
            "leitura": "Esperado ~3 dezenas fora de 2,6σ por puro acaso (60 testes). z_frequencia grande e "
                       "estável = viés de frequência; |z_vs_nulo| > 2 = a dezena repete em sequência."}


# ------------------------------------------------------------------ C25 melhor grupo de 20 por classe
def melhor_grupo20_por_classe(rows: dict, hist: dict, concs: list, grupo=GRUPO_CLASSE, minimo=MINIMO_CLASSE):
    """C25: dentro de cada classe do astro8, o grupo-20 das mais frequentes nos concursos ANTERIORES
    da própria classe, medido em walk-forward (só passado). Grupo final = apontamento para o próximo
    concurso daquela classe. Precisa do astro8_por_concurso.csv."""
    if not rows:
        return {"erro": "aguardando astro8_por_concurso.csv (a etapa astro8_mapas_08h cria no próximo ciclo)"}
    from math import comb
    por_classe = {}
    for i, k in enumerate(concs):
        c = rows.get(k, {}).get("pos_astro8_classe", "")
        if c:
            por_classe.setdefault(c, []).append(i)
    p0 = comb(grupo, 6) / comb(60, 6)
    out = {}
    for classe, idxs in sorted(por_classe.items()):
        cont = Counter()
        hits = testes = 0
        grupo_atual = None
        for pos, i in enumerate(idxs):
            if pos >= 30 and len(cont) >= 60:          # histórico mínimo da própria classe
                top = {d for d, _ in sorted(cont.items(), key=lambda x: (-x[1], x[0]))[:grupo]}
                grupo_atual = top
                if set(hist[concs[i]]) <= top:
                    hits += 1
                testes += 1
            for d in hist[concs[i]]:
                cont[d] += 1
        if not testes:
            out[classe] = {"concursos_classe": len(idxs), "erro": "concursos insuficientes na classe"}
            continue
        out[classe] = {"concursos_classe": len(idxs), "testes_walk_forward": testes,
                       "cobertura": round(hits / testes, 5), "esperado_acaso": round(p0, 5),
                       "alvos": hits, "acaso_contagem": round(p0 * testes, 2),
                       "ic95_wilson": _wilson(hits, testes),
                       "grupo20_para_o_proximo_da_classe": sorted(grupo_atual) if grupo_atual else None}
    return {"classes": out, "leitura": "Cobertura = fração dos concursos DA CLASSE em que o grupo-20 das "
                       "mais frequentes nos concursos anteriores DA MESMA CLASSE contém os 6. "
                       "grupo20_para_o_proximo_da_classe é o apontamento atual (só passado)."
            if out else "sem classes com dados"}


# ------------------------------------------------------------------ C34 ficha por concurso
def fichas_por_concurso(hist: dict, concs: list, rows: dict, datas: dict, janela=100, destino: Path = None):
    """C34: uma ficha por concurso — medidas do sorteio, contexto astro8 (quando houver) e o
    confronto com o acaso: as 6 sorteadas estavam mais/menos frequentes que a média recente?"""
    cont = Counter()
    fila = deque()
    linhas = []
    z_somas = []
    for i, k in enumerate(concs):
        draw = hist[k]
        ficha = {"concurso": k, "dezenas": draw,
                 "soma": sum(draw), "pares": sum(1 for d in draw if d % 2 == 0),
                 "amplitude": max(draw) - min(draw)}
        if k in datas:
            ficha["data"] = datas[k]
        if fila:
            medias = sum(cont.values()) / len(fila) if fila else 0.0
            counts = [cont[d] for d in draw]
            todas = [cont[d] for d in range(1, 61)]
            media_todas = sum(todas) / 60
            desvio = math.sqrt(sum((v - media_todas) ** 2 for v in todas) / 60) or 1e-9
            z = (sum(counts) / 6 - media_todas) / desvio
            z_somas.append(z)
            ficha["vs_acaso_100"] = {"media_das_6_no_periodo": round(sum(counts) / 6, 2),
                                     "media_geral_no_periodo": round(media_todas, 2),
                                     "z": round(z, 3)}
        r = rows.get(k)
        if r:
            ficha["classe_astro8"] = r.get("pos_astro8_classe", "")
            for nome in ("igual", "oposto", "espelho", "vizinho", "proprio", "natal"):
                d = r.get(f"pos_astro8_dist_{nome}", "")
                if d:
                    ficha[f"dist_{nome}"] = float(d)
            ar = r.get("pre_astro8_acum_rel", "")
            if ar:
                ficha["acumulado_rel"] = float(ar)
        linhas.append(json.dumps(ficha, ensure_ascii=False, separators=(",", ":")))
        for d in draw:
            cont[d] += 1
            fila.append(d)
        if len(fila) > janela * 6:
            for _ in range(6):
                cont[fila.popleft()] -= 1
    if destino is not None:
        destino.parent.mkdir(parents=True, exist_ok=True)
        tmp = destino.with_suffix(".tmp")
        tmp.write_text("\n".join(linhas) + "\n", encoding="utf-8")
        tmp.replace(destino)
    z_medio = sum(z_somas) / len(z_somas) if z_somas else None
    return {"arquivo": str(destino) if destino else None, "fichas": len(linhas),
            "z_medio_vs_acaso": round(z_medio, 4) if z_medio is not None else None,
            "leitura": "z_medio ≈ 0 = as dezenas sorteadas não estavam nem mais nem menos 'quentes' "
                       "que a média dos 100 concursos anteriores. |z_medio| > 2 séria um viés real."}


# ------------------------------------------------------------------ C30/C31/C32 bloco 2
def especialistas_bayesianos(hist: dict, concs: list, janela_longa=300, janela_curta=30,
                             rows_astro=None, n_perm=N_PERM, semente=SEMENTE + 5):
    """C30: probabilidade por dezena partindo de 1/60 (Bayes; o encolhimento nunca deixa a
    dezena afirmar mais do que os dados sustentam). C31: quatro especialistas (frequencia longa,
    frequencia curta, atraso, astro8 por classe) combinados por pesos do desempenho CONGELADO
    ate t-1 — causal, sem espiar o resultado que preve. O astro8 so participa quando a classe
    do ceu tem historico proprio suficiente; sem dados fica uniforme e o combinado nao muda. C32: curva de calibracao do combinado (previsto x realizado).

    Tudo walk-forward: no concurso t usa apenas concursos < t. Prior apertado (v5): janela longa
    com força 150 (Beta(15,135)), curta com força 20 (Beta(2,18)), atraso com amplificação 0,1 e
    astro8 com força 30 — media 0,1 e soma das 60 probabilidades fecha em 6,0 (checado em runtime)."""
    T = len(concs)
    if T <= janela_longa + 60:
        return {"erro": "histórico curto"}
    Y = np.zeros((T, 60), dtype=bool)
    for i, k in enumerate(concs):
        for d in hist[k]:
            Y[i, d - 1] = True
    cont = np.vstack((np.zeros((1, 60)), Y.cumsum(axis=0)))
    t0 = janela_longa
    steps = T - t0
    last = np.full(60, -1, dtype=int)
    for i in range(t0):
        for d in np.flatnonzero(Y[i]):
            last[d] = i

    def q_long(tt):
        return (cont[tt] - cont[tt - janela_longa] + 15.0) / (janela_longa + 150.0)

    def q_short(tt):
        return (cont[tt] - cont[tt - janela_curta] + 2.0) / (janela_curta + 20.0)

    def q_delay(delays):
        base = np.clip(0.1 * (1.0 + 0.1 * (delays - 10.0) / 10.0), 0.04, 0.20)
        return base * (6.0 / base.sum())

    # --- 4o especialista (v5): astro8 por classe -------------------------------
    UNIFORME = np.full(60, 0.1, dtype=np.float32)
    classe_de = {}
    for k, r in (rows_astro or {}).items():
        c = (r.get("pos_astro8_classe") or "").strip()
        if c:
            classe_de[k] = c
    acc, n_acc = {}, {}
    for i in range(t0):
        c = classe_de.get(concs[i])
        if c:
            if c in acc:
                acc[c] += Y[i]
                n_acc[c] += 1
            else:
                acc[c] = Y[i].astype(np.float64).copy()
                n_acc[c] = 1

    def q_astro(tt):
        """Frequencia da dezena nos concursos ANTERIORES da mesma classe astro8 (encolhida p/ 0,1).
        Sem classe ou historico curto (< 30) -> uniforme (ativa=False, peso 0)."""
        c = classe_de.get(concs[tt])
        if c is None or n_acc.get(c, 0) < 30:
            return UNIFORME.copy(), False
        return ((acc[c] + 3.0) / (n_acc[c] + 30.0)).astype(np.float32), True

    Q = {n: np.empty((steps, 60), dtype=np.float32) for n in ("longa", "curta", "atraso", "astro8", "comb")}
    brier = {n: np.empty(steps) for n in ("longa", "curta", "atraso", "astro8", "comb", "uniforme")}
    pesos_hist = np.empty((steps, 4))
    astro_info = np.zeros(steps, dtype=bool)      # o astro8 participou do combinado naquele passo
    na = 0                                        # passos em que o astro8 foi informativo
    ba = np.empty(steps)                          # brier do astro8 SOMENTE nos passos ativos
    conferidos = 0
    for t in range(t0, T):
        i = t - t0
        dl = (t - 1) - last
        qL, qS, qD = q_long(t), q_short(t), q_delay(dl)
        qA, ativa = q_astro(t)
        astro_info[i] = ativa
        if i == 0:
            w = np.full(4, 0.25) if ativa else np.array([1 / 3, 1 / 3, 1 / 3, 0.0])
        elif not ativa:
            w = np.array([1 / 3, 1 / 3, 1 / 3, 0.0])
        else:
            mL, mS, mD = brier["longa"][:i].mean(), brier["curta"][:i].mean(), brier["atraso"][:i].mean()
            mA = ba[:na].mean() if na else float((mL + mS + mD) / 3.0)
            medias = np.array([mL, mS, mD, mA])
            e = np.exp(-30.0 * (medias - medias.min()))
            w = e / e.sum()
        qc = w[0] * qL + w[1] * qS + w[2] * qD + (w[3] * qA if ativa else 0.0)
        if conferidos < 3 and i in (0, steps // 2, steps - 1):
            if abs(qc.sum() - 6.0) > 1e-6:
                raise ValueError(f"autoverificação C30: soma das probabilidades = {qc.sum()}")
            bruto = sum(1 for tt in range(t - janela_longa, t) for d in hist[concs[tt]] if d == 7)
            if abs(qL[6] - (bruto + 15.0) / (janela_longa + 150.0)) > 1e-9:
                raise ValueError(f"autoverificação C30: posterior da dezena 7 diverge do cálculo puro")
            if ativa and abs(float(qA.sum()) - 6.0) > 1e-6:
                raise ValueError(f"autoverificação C30: soma do especialista astro8 = {qA.sum()}")
            conferidos += 1
        y = Y[t].astype(np.float32)
        for nome, q in (("longa", qL), ("curta", qS), ("atraso", qD), ("comb", qc)):
            Q[nome][i] = q
            brier[nome][i] = float(((q - y) ** 2).mean())
        Q["astro8"][i] = qA
        brier["astro8"][i] = float(((qA - y) ** 2).mean())
        if ativa:
            ba[na] = brier["astro8"][i]
            na += 1
        brier["uniforme"][i] = 0.09
        pesos_hist[i] = w
        for d in np.flatnonzero(Y[t]):
            last[d] = t
        c_t = classe_de.get(concs[t])
        if c_t:
            if c_t in acc:
                acc[c_t] += Y[t]
                n_acc[c_t] += 1
            else:
                acc[c_t] = Y[t].astype(np.float64).copy()
                n_acc[c_t] = 1

    yy = Y[t0:T].astype(np.float32)

    def logloss(q_rows, mascara=None):
        y_ref = yy if mascara is None else yy[mascara]
        qq = np.clip(q_rows, 1e-6, None)
        return round(float(-(y_ref * np.log(qq) + (1 - y_ref) * np.log(1 - qq)).mean()), 5)

    def z_shift(q_rows, semente_, mascara=None):
        y_ref = yy if mascara is None else yy[mascara]
        real = float(((q_rows - y_ref) ** 2).mean())
        rng = np.random.default_rng(semente_)
        nulos = []
        for _ in range(n_perm):
            s = int(rng.integers(1, steps))
            yl = yy if mascara is None else np.roll(yy, s, axis=0)[mascara]
            nulos.append(float(((q_rows - yl) ** 2).mean()))
        nulos = np.array(nulos)
        z = (real - float(nulos.mean())) / (float(nulos.std()) or 1e-9)
        return round(real, 5), round(float(z), 2)

    nomes = {"longa": "frequencia_300", "curta": "frequencia_30", "atraso": "atraso",
             "astro8": "astro8_classe", "comb": "combinado"}
    especialistas = {}
    for j, chave in enumerate(("longa", "curta", "atraso", "astro8")):
        if chave == "astro8" and not astro_info.any():
            especialistas[nomes[chave]] = {
                "nota": "sem dados do astro8 — especialista fica uniforme com peso 0; "
                        "ativa sozinho quando astro8_por_concurso.csv existir",
                "peso_medio": 0.0, "peso_final": 0.0}
            continue
        if chave == "astro8":
            br, z = z_shift(Q[chave][astro_info], semente + j, astro_info)
            ll = logloss(Q[chave][astro_info], astro_info)
            pm = float(pesos_hist[astro_info, 3].mean())
        else:
            br, z = z_shift(Q[chave], semente + j)
            ll = logloss(Q[chave])
            pm = float(pesos_hist[:, j].mean())
        especialistas[nomes[chave]] = {"brier": br, "logloss": ll, "z_vs_nulo_deslocado": z,
                                       "peso_medio": round(pm, 4),
                                       "peso_final": round(float(w[j]), 4)}
    br_c, z_c = z_shift(Q["comb"], semente + 9)
    combinado = {"brier": br_c, "brier_uniforme": 0.09, "logloss": logloss(Q["comb"]),
                 "z_vs_nulo_deslocado": z_c,
                 "ganho_vs_uniforme_pct": round(100 * (0.09 - br_c) / 0.09, 3)}
    # C32: calibracao do combinado (decis de q previsto x realizado)
    qc_all = Q["comb"].ravel()
    y_all = yy.ravel()
    ordem = np.argsort(qc_all)
    faixas = []
    ece = 0.0
    for fatia in np.array_split(ordem, 10):
        qm, rm, n = float(qc_all[fatia].mean()), float(y_all[fatia].mean()), len(fatia)
        lo, hi = _wilson(int(round(rm * n)), n)
        ece += n / len(qc_all) * abs(qm - rm)
        faixas.append({"q_previsto": round(qm, 4), "realizado": round(rm, 4), "n": n,
                       "ic95_realizado": [lo, hi], "previsto_dentro_do_ic": lo <= qm <= hi})
    dentro = sum(1 for f in faixas if f["previsto_dentro_do_ic"])
    calibracao = {"ece": round(ece, 5), "faixas_calibradas": f"{dentro}/10", "faixas": faixas,
                  "leitura": "Calibrado = o realizado cai dentro do IC em quase todas as faixas; "
                             "só aí faz sentido usar as probabilidades para decidir (ex.: D10)."}
    # apontamento para o próximo concurso (só passado)
    dl_prox = (T - 1) - last
    classe_prox = classe_de.get(max(concs) + 1)          # ceu do proximo concurso, quando publicado
    if classe_prox and n_acc.get(classe_prox, 0) >= 30:
        qA_prox = ((acc[classe_prox] + 3.0) / (n_acc[classe_prox] + 30.0)).astype(np.float32)
        qF = w[0] * q_long(T) + w[1] * q_short(T) + w[2] * q_delay(dl_prox) + w[3] * qA_prox
    else:
        wb = w[:3] / w[:3].sum()
        qF = wb[0] * q_long(T) + wb[1] * q_short(T) + wb[2] * q_delay(dl_prox)
    ordem_f = np.argsort(-qF)
    top12 = [[int(d) + 1, round(float(qF[d]), 4)] for d in ordem_f[:12]]
    esperados = {str(k): round(float(np.sort(qF)[::-1][:k].sum()), 3) for k in (6, 12, 20)}
    return {"concursos_testados": steps, "especialistas": especialistas, "combinado": combinado,
            "calibracao": calibracao,
            "proximo": {"concurso": max(concs) + 1, "top12_dezenas": top12, "acertos_esperados_top": esperados},
            "leitura": "z_vs_nulo_deslocado compara o Brier real com o mesmo modelo medido contra "
                       "resultados deslocados (200 rodadas): |z| > 2 = habilidade real de ranquear dezenas. "
                       "O encolhimento bayesiano garante que, sem habilidade, o combinado cola no acaso."}


# ------------------------------------------------------------------ entrada no ciclo
def calcular(md, log=print):
    t0 = time.time()
    md = Path(md)
    hist = _sorteios(md)
    concs = sorted(hist)
    if len(concs) < 320:
        log("omega: histórico insuficiente")
        return {"erro": "histórico insuficiente"}
    rows = {}
    for r in _ler_csv(md / "entradas/real/legado/astro8_por_concurso.csv"):
        try:
            rows[int(r["concurso"])] = r
        except (KeyError, ValueError):
            continue
    chutes = _ler_csv(md / "entradas/real/legado/astro8_chutes.csv")
    datas = _datas(md)
    pasta = md / "automatico"
    pasta.mkdir(parents=True, exist_ok=True)
    saida = {"gerado_em": time.strftime("%Y-%m-%d %H:%M:%S"), "versao": VERSAO, "concursos": len(concs)}
    try:
        saida["rayleigh_classes_fases"] = rayleigh(rows)
    except Exception as exc:
        saida["rayleigh_classes_fases"] = {"erro": str(exc)}
        log(f"omega: rayleigh falhou: {exc}")
    try:
        serie_natal = {}
        for i, k in enumerate(concs):
            bruto = rows.get(k, {}).get("pre_astro8_natal_distancia_media", "")
            if bruto not in ("", None):
                serie_natal[i] = float(bruto)
        saida["fft_natal_distancia"] = fft_ciclos(serie_natal, "distancia_ao_natal")
    except Exception as exc:
        saida["fft_natal_distancia"] = {"erro": str(exc)}
    try:
        serie_acum = {}
        for i, k in enumerate(concs):
            bruto = rows.get(k, {}).get("pre_astro8_acum_rel", "")
            if bruto not in ("", None):
                serie_acum[i] = float(bruto)
        saida["fft_acumulado_relativo"] = fft_ciclos(serie_acum, "acumulado_relativo", semente=SEMENTE + 1)
    except Exception as exc:
        saida["fft_acumulado_relativo"] = {"erro": str(exc)}
    try:
        saida["series_temporais"] = series_temporais(hist, concs)
    except Exception as exc:
        saida["series_temporais"] = {"erro": str(exc)}
    try:
        saida["sprt_palpites"] = sprt(chutes)
    except Exception as exc:
        saida["sprt_palpites"] = {"erro": str(exc)}
    try:
        saida["cobertura_honesta"] = cobertura(hist, concs)
    except Exception as exc:
        saida["cobertura_honesta"] = {"erro": str(exc)}
    try:
        saida["linha_padrao_dezenas"] = linha_padrao_dezenas(hist, concs)
    except Exception as exc:
        saida["linha_padrao_dezenas"] = {"erro": str(exc)}
        log(f"omega: linha por dezena falhou: {exc}")
    try:
        saida["melhor_grupo20_por_classe"] = melhor_grupo20_por_classe(rows, hist, concs)
    except Exception as exc:
        saida["melhor_grupo20_por_classe"] = {"erro": str(exc)}
        log(f"omega: grupo por classe falhou: {exc}")
    try:
        saida["fichas_por_concurso"] = fichas_por_concurso(hist, concs, rows, datas,
                                                           destino=pasta / "omega_fichas.jsonl")
    except Exception as exc:
        saida["fichas_por_concurso"] = {"erro": str(exc)}
        log(f"omega: fichas falharam: {exc}")
    try:
        saida["bayes_especialistas"] = especialistas_bayesianos(hist, concs, rows_astro=rows)
    except Exception as exc:
        saida["bayes_especialistas"] = {"erro": str(exc)}
        log(f"omega: bayes/especialistas falhou: {exc}")
    saida["segundos"] = round(time.time() - t0, 1)
    destino = pasta / "omega_ciclos_resumo.json"
    tmp = destino.with_suffix(".tmp")
    tmp.write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(destino)
    lp = saida.get("linha_padrao_dezenas", {})
    fg = saida.get("fichas_por_concurso", {})
    log(f"omega: {saida['concursos']} concursos · dezenas fora do acaso: {len(lp.get('dezenas_fora_do_acaso_3sigma', []) or [])} "
        f"· fichas: {fg.get('fichas', '—')} (z {fg.get('z_medio_vs_acaso', '—')}) · {saida['segundos']} s")
    return saida


if __name__ == "__main__":
    import os, sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # console cp1252 não imprime símbolos gregos
    raiz = Path(__file__).resolve().parents[1]
    print(json.dumps(calcular(Path(os.environ.get("MRC_MEGA_DATA", raiz / "pesquisas/MEGA_REAL"))),
                     ensure_ascii=False, indent=1, default=str))
