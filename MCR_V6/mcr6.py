# -*- coding: utf-8 -*-
"""MCR v6 (Claude, 22/11/2026). Um programa só: aponta uma PASTA e ele descobre sozinho o que há nela (tabelas, sorteios, imagens, áudio, vídeo),
transforma cada tipo em séries (extratores) e roda as MESMAS ferramentas de padrão. Dois jeitos de usar:
  AUTOMÁTICO : python mcr6.py --pasta <pasta> --saida <pasta>                      (analisa tudo que achar)
  DIRIGIDO   : python mcr6.py --pasta <pasta> --saida <pasta> --pista COLUNA:INI:FIM  (procura as variações de um padrão que você mostrou)
              ou  --foco "tabelas,audio"  para limitar os tipos.
Tudo fora do Nerael, sem modelo de IA. O v5 (mcr5.py) continua intacto e roda junto com --com-v5 (relações com atraso, fórmulas, fantasmas, gatilhos, sorteios)."""
import argparse
import json
import os
import sys
import time

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
V4 = os.path.join(AQUI, "..", "MCR_V4")
for p in (AQUI, V4):
    if p not in sys.path:
        sys.path.insert(0, p)

import mcr6_crivo as CR
import mcr6_extratores as EX
import mcr6_ferramentas as FE
import mcr6_guiado as GU

FERRAMENTAS = [("perfil_matriz", FE.perfil_matriz), ("episodios", FE.episodios), ("ciclos_multiescala", FE.ciclos_multiescala), ("grupos", FE.grupos),
               ("fatores_latentes", FE.fatores_latentes), ("decompor_ciclos", FE.decompor_ciclos), ("direcao_causal", FE.direcao_causal),
               ("previsao_conformal", FE.previsao_conformal), ("mic_relacoes", FE.mic_relacoes), ("padrao_de_padrao", GU.padrao_de_padrao)]

EXT_IMG = (".png", ".jpg", ".jpeg", ".bmp", ".webp")
EXT_AUD = (".wav", ".flac", ".ogg")
EXT_VID = (".mp4", ".avi", ".mov", ".mkv", ".webm")


def rodar_matriz(X, nomes, rng=None, alvo=None, so=None, ordem_ar=1, derivadas=False):
    """derivadas=True: as colunas saem do MESMO sinal (áudio, vídeo, imagem): 'andam juntas' é verdade por construção, então grupos, fator oculto e pares de colunas ficam de fora"""
    """roda todas as ferramentas numa matriz de séries; devolve {ferramenta: [achados]}"""
    rng = rng or np.random.default_rng(0)
    FE.ORDEM_AR = int(ordem_ar)                  # mídia (áudio/vídeo/imagem): substituto AR de ordem maior, senão a textura do sinal vira "padrão"
    X = np.asarray(X, float)
    def erro(msg): return {"entrada":[dict(ferramenta="entrada",tipo="erro",descricao=msg,escore=0,p=1,detalhes={})]}
    if X.ndim!=2 or X.shape[1]!=len(nomes) or X.shape[0]<4:
        return erro("matriz inválida ou menos de quatro observações")
    ok = np.isfinite(X).all(0) & (X.std(0) > 1e-12)
    if not ok.any(): return erro("nenhuma coluna finita com variância suficiente")
    if alvo is not None:
        if not isinstance(alvo,(int,np.integer)) or not 0<=alvo<len(ok) or not ok[alvo]:
            return erro("coluna-alvo inválida, constante ou não finita")
        alvo=int(ok[:alvo].sum())
    X, nomes = X[:, ok], [nomes[i] for i in range(len(nomes)) if ok[i]]
    res = {}
    for nome, f in FERRAMENTAS:
        if so and nome not in so:
            continue
        t0 = time.time()
        try:
            if derivadas and nome in ('grupos', 'fatores_latentes'):
                continue
            res[nome] = f(X, nomes, rng, cruzado=False) if (derivadas and nome == 'perfil_matriz') else f(X, nomes, rng)
        except Exception as ex:
            res[nome] = [dict(ferramenta=nome, tipo="erro", descricao=f"{type(ex).__name__}: {ex}", escore=0, p=1, detalhes={})]
        res[nome + "__s"] = round(time.time() - t0, 2)
    if X.shape[1] >= 3 and (not so or "gerar_variaveis_beam" in so):
        al = alvo if alvo is not None else int(np.argmax(X.std(0) / (np.abs(X.mean(0)) + 1e-9)))
        try:
            res["gerar_variaveis_beam"] = CR.gerar_variaveis_beam(X, nomes, al, rng)
        except Exception as ex:
            res["gerar_variaveis_beam"] = [dict(ferramenta="gerar_variaveis_beam", tipo="erro", descricao=f"{type(ex).__name__}: {ex}", escore=0, p=1, detalhes={})]
    if not so or "fontes_papeis" in so:
        try:
            res["fontes_papeis"] = CR.fontes_papeis(X, nomes, alvo)
        except Exception as ex:
            res["fontes_papeis"] = [dict(ferramenta="fontes_papeis",tipo="erro",descricao=f"{type(ex).__name__}: {ex}",escore=0,p=1,detalhes={})]
    return res


def _achados(res):
    return [a for k, v in res.items() if not k.endswith("__s") and isinstance(v, list) for a in v if isinstance(a, dict) and a.get("tipo") != "erro" and "ferramenta" in a]


def detectar_pasta(pasta):
    tipos = dict(tabelas=[], imagens=[], audios=[], videos=[])
    for raiz, _, arqs in os.walk(pasta):
        for a in sorted(arqs):
            e = os.path.splitext(a)[1].lower()
            c = os.path.join(raiz, a)
            if e in (".csv", ".tsv", ".txt", ".xlsx", ".json"):
                tipos["tabelas"].append(c)
            elif e in EXT_IMG:
                tipos["imagens"].append(c)
            elif e in EXT_AUD:
                tipos["audios"].append(c)
            elif e in EXT_VID:
                tipos["videos"].append(c)
    return tipos


def rodar_pasta(pasta, saida, foco=None, pista=None, embaralhar=False, com_v5=False, semente=0):
    t0 = time.time()
    if not os.path.isdir(pasta): raise ValueError("pasta de entrada inexistente")
    try:
        dentro=os.path.commonpath([os.path.realpath(pasta),os.path.realpath(saida)])==os.path.realpath(pasta)
    except ValueError: # unidades diferentes no Windows
        dentro=False
    if dentro:
        raise ValueError("a saída precisa ficar fora da pasta de entrada, para não pesquisar os próprios relatórios")
    os.makedirs(saida, exist_ok=True)
    rng = np.random.default_rng(semente)
    tipos = detectar_pasta(pasta)
    foco = set((foco or "tabelas,imagens,audios,videos").split(","))
    rel = dict(pasta=pasta, detectado={k: len(v) for k, v in tipos.items()}, resultados={}, pista=None, erros=[], limites_midia={"audios":5,"videos":5,"imagens":10}, modo="controle" if embaralhar else "observado")
    if "tabelas" in foco and tipos["tabelas"]:
        import mcr4 as V4m
        tab = V4m.ler_pasta(pasta)
        nomes, X, S = V4m.montar_matriz(tab)
        if embaralhar and X.shape[1]:
            X = np.column_stack([rng.permutation(X[:, j]) for j in range(X.shape[1])])
        if X.shape[1] >= 1 and len(X) > 40:
            X = V4m.preencher(X)
            rel["resultados"]["tabelas"] = rodar_matriz(X, nomes, rng)
            if pista:
                j, a, b = pista
                rel["pista"] = GU.investigar_pista(X, nomes, dict(coluna=int(j) if str(j).isdigit() else nomes.index(j), ini=int(a), fim=int(b)), rng)
        if S is not None:
            rel["resultados"]["sorteios_bateria"] = CR.bateria_acaso(S, rng=rng)
        if com_v5:
            import mcr5
            r5, a5 = mcr5.rodar(pasta, os.path.join(saida, "v5"), embaralhar=embaralhar)
            rel["v5_resumo"] = {k: len(v) if isinstance(v, list) else bool(v) for k, v in a5.items()}
    for chave, lista, ext in (("audios", tipos["audios"], EX.extrair_audio), ("videos", tipos["videos"], EX.extrair_video)):
        if chave in foco:
            for c in lista[:5]:
                try:
                    X, nomes, meta = ext(c)
                    if embaralhar:
                        X = np.column_stack([rng.permutation(X[:, j]) for j in range(X.shape[1])])
                    rel["resultados"][f"{chave}:{os.path.relpath(c,pasta)}"] = rodar_matriz(X, nomes, rng, so={"perfil_matriz", "episodios", "ciclos_multiescala", "grupos", "decompor_ciclos", "padrao_de_padrao"}, ordem_ar=8, derivadas=True)
                except Exception as ex:
                    rel["erros"].append({"arquivo":os.path.relpath(c,pasta),"erro":f"{type(ex).__name__}: {ex}"})
    if "imagens" in foco:
        for c in tipos["imagens"][:10]:
            try:
                im = EX.extrair_imagem(c)
                if embaralhar:
                    im=EX.extrair_imagem(EX._phase_random_2d(im["imagem"],rng))
                r = dict(motivos=EX.motivos_2d(im["imagem"], rng), simetria=EX.simetria_2d(im["imagem"], rng))
                for eixo in ("linhas", "colunas"):
                    X, nomes = im[eixo]
                    r[eixo] = rodar_matriz(X, nomes, rng, so={"perfil_matriz", "ciclos_multiescala", "decompor_ciclos"}, ordem_ar=8, derivadas=True)
                rel["resultados"][f"imagem:{os.path.relpath(c,pasta)}"] = r
            except Exception as ex:
                rel["erros"].append({"arquivo":os.path.relpath(c,pasta),"erro":f"{type(ex).__name__}: {ex}"})
    rel["segundos"] = round(time.time() - t0, 1)
    json.dump(rel, open(os.path.join(saida, "achados_mcr6.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    linhas = [f"# MCR v6 — {pasta}", "", f"Detectado: {rel['detectado']} · {rel['segundos']} s", ""]
    for fonte, res in rel["resultados"].items():
        if isinstance(res, dict) and "veredito" in res:
            linhas.append(f"## {fonte}: {res['veredito']} (menor p {res['menor_p']:.3g}; limite {res['limite_bonferroni']:.3g})")
            continue
        flat = []
        if isinstance(res, dict):
            for k, v in res.items():
                if isinstance(v, list) and v and isinstance(v[0], dict) and "ferramenta" in v[0]:
                    flat += v
                elif isinstance(v, dict):
                    for kk, vv in v.items():
                        if isinstance(vv, list):
                            flat += [a for a in vv if isinstance(a, dict) and "ferramenta" in a]
        falhas=[a for a in flat if a.get("tipo")=="erro"]
        flat=[a for a in flat if a.get("tipo")!="erro"]
        linhas.append(f"## {fonte}: {len(flat)} achado(s) reportados; {len(falhas)} ferramenta(s) com erro")
        for a in falhas:
            linhas.append(f"- ERRO [{a.get('ferramenta')}]: {a.get('descricao')}")
        for a in flat[:40]:
            linhas.append(f"- [{a['ferramenta']}] {a['descricao']} (p ≈ {a['p']:.3g})")
    if rel["erros"]:
        linhas += ["","## Arquivos não analisados por erro"] + [f"- {x['arquivo']}: {x['erro']}" for x in rel["erros"]]
    linhas += ["","Limites de mídia por rodada: "+str(rel["limites_midia"])]
    if rel["pista"]:
        pi = rel["pista"]
        linhas += ["", "## Investigação guiada pela pista", f"confirmadas: {len(pi['confirmadas'])} · variações estruturais: {len(pi['variacoes_estruturais'])} · quase: {len(pi['quase_nao_confirmadas'])} · fantasmas: {len(pi['hipoteses_fantasmas'])}"]
        for k in ("confirmadas", "variacoes_estruturais"):
            for o in pi[k][:10]:
                linhas.append(f"- {k}: {o['coluna']} @ {o['posicao']} · {o['transformacao']} · corr {o['correlacao']:.2f}")
        linhas += ["- pendentes: " + "; ".join(pi["buscas_pendentes"])]
    open(os.path.join(saida, "relatorio_mcr6.md"), "w", encoding="utf-8").write("\n".join(linhas))
    return rel


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pasta", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--foco")
    ap.add_argument("--pista", help="COLUNA:INI:FIM")
    ap.add_argument("--embaralhar", action="store_true")
    ap.add_argument("--com-v5", action="store_true")
    a = ap.parse_args()
    pista = a.pista.split(":") if a.pista else None
    r = rodar_pasta(a.pasta, a.saida, a.foco, pista, a.embaralhar, a.com_v5)
    print(open(os.path.join(a.saida, "relatorio_mcr6.md"), encoding="utf-8").read())
