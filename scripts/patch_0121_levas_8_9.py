"""MRC 0.1.21 — (1) lote não morre mais com 'WinError 5 Acesso negado' em batch.tmp -> batch.json;
(2) levas de perfis fora do catálogo oficial (ex.: MRC_LEVA_8 tipo catalogo_perfis_ineditos, MRC_LEVA_9 versao 1)
passam a ser aceitas: convertidas para o motor de cobertura (eixos livres), com os ajustes registrados no manifesto.

Uso: python patch_0121_levas_8_9.py --status | --dry-run | --apply | --rollback
"""
import argparse, ast, pathlib, shutil, sys, time

SENT = "# MRC-PATCH-0121-LOTE-ROBUSTO"
RAIZ = pathlib.Path(__file__).resolve().parent.parent / "programa" / "ferramentas"

EDICOES = {
    "calculos_json.py": [(
'''def write_batch(project,data):
    target=batch_folder(project)/"batch.json"
    temp=target.with_suffix(".tmp")
    data={**data,"updated":time.time()}
    temp.write_text(canonical(data),encoding="utf8");temp.replace(target)
    return data
''',
'''# MRC-PATCH-0121-LOTE-ROBUSTO: no Windows, renomear por cima de um arquivo que outro processo está lendo dá
# PermissionError (WinError 5). Antes isso derrubava o trabalhador do lote. Agora: temporário único por processo,
# várias tentativas com espera, e por último gravação direta (os leitores toleram leitura parcial e tentam de novo).
def _gravar_json_robusto(target,texto,tentativas=40):
    temp=target.with_name(f"{target.stem}.{os.getpid()}.{time.time_ns()}.tmp")
    temp.write_text(texto,encoding="utf8")
    atraso=0.02
    for _ in range(tentativas):
        try:
            os.replace(temp,target);return True
        except PermissionError:
            time.sleep(atraso);atraso=min(atraso*1.5,0.3)
    for _ in range(tentativas):
        try:
            target.write_text(texto,encoding="utf8");break
        except PermissionError:
            time.sleep(0.1)
    else:
        print("aviso: estado do lote não gravado agora (arquivo ocupado); próxima gravação atualiza",flush=True)
    with contextlib.suppress(OSError):
        temp.unlink()
    return False

def ler_json_robusto(path,tentativas=30):
    erro=None
    for _ in range(tentativas):
        try:
            return json.loads(path.read_text(encoding="utf8"))
        except (PermissionError,ValueError) as exc:
            erro=exc;time.sleep(0.05)
    raise erro

def write_batch(project,data):
    target=batch_folder(project)/"batch.json"
    data={**data,"updated":time.time()}
    _gravar_json_robusto(target,canonical(data))
    return data
'''), (
'''    data=json.loads(target.read_text(encoding="utf8"))
    if data["state"] in ("iniciando","executando","aguardando") and time.time()-data["updated"]>15:''',
'''    data=ler_json_robusto(target)   # MRC-PATCH-0121-LEITURA-A
    if data["state"] in ("iniciando","executando","aguardando") and time.time()-data["updated"]>15:'''), (
'''        data=json.loads(target.read_text(encoding="utf8"))
        if data["state"] not in ("iniciando","aguardando"):return''',
'''        data=ler_json_robusto(target)   # MRC-PATCH-0121-LEITURA-B
        if data["state"] not in ("iniciando","aguardando"):return'''), (
'''        active=set(json.loads(old.read_text(encoding="utf8")).get("jobs",[])) if old.is_file() else set()''',
'''        active=set(ler_json_robusto(old).get("jobs",[])) if old.is_file() else set()   # MRC-PATCH-0121-LEITURA-C'''), (
'''    if isinstance(doc,dict) and doc.get("versao")==2:
        try:
            from . import catalogos_mrc as catalogos''',
'''    # MRC-PATCH-0121-CATALOGO-V1: catálogos (tipo "catalogo_*") vão para o adaptador mesmo com versao 1
    if isinstance(doc,dict) and (doc.get("versao")==2 or str(doc.get("tipo","")).startswith("catalogo_")):
        try:
            from . import catalogos_mrc as catalogos'''
    )],
    "catalogos_mrc.py": [(
'''    lea=doc.get("leva")
    if doc != manifest(lea):''',
'''    # MRC-PATCH-0121-PERFIS-LIVRES: perfis fora do catálogo oficial (leva 2/3 exata) viram leva de cobertura
    if doc.get('tipo') in ('catalogo_perfis','catalogo_perfis_ineditos') and isinstance(doc.get('eixos'),dict) \\
            and not (doc.get('leva') in (2,3) and doc==manifest(doc['leva'])):
        try:
            from . import cobertura_mega as cobertura
        except ImportError:
            import cobertura_mega as cobertura
        project=project_name(project)
        if project.casefold()!="mega":
            raise ValueError("este catálogo usa a fonte histórica Mega; selecione o projeto mega")
        return cobertura.submit(e,"mega",cobertura.converter_de_perfis(e,doc))
    lea=doc.get("leva")
    if doc != manifest(lea):'''
    )],
    "cobertura_mega.py": [(
'''

# ------------------------------------------------------------------ cálculo (processos)
_G = {}
''',
'''

# MRC-PATCH-0121-CONVERSOR: catálogo de perfis com eixos livres -> leva de cobertura (sem inventar significado)
PESO_PADRAO = list(range(1, 11))     # peso fixo p/11 (mesma conta da leva 2); 11–60 = 5 famílias × 10 forças


def converter_de_perfis(e, doc):
    import hashlib
    origem_sha = hashlib.sha256(e.canonical(doc).encode()).hexdigest()
    for s in e.jobs("mega"):            # reimportar o mesmo arquivo = mesmo trabalho (retoma do checkpoint)
        if s.get("kind") == KIND:
            with contextlib.suppress(Exception):
                m = json.loads(s.get("manifesto") or "{}")
                if (m.get("origem") or {}).get("sha256") == origem_sha:
                    return m
    eixos = doc.get("eixos")
    if not isinstance(eixos, dict):
        raise ValueError("catálogo de perfis sem 'eixos'")
    ajustes, perfis = [], {}
    for k in PERFIS:
        v = eixos.get(k)
        if not isinstance(v, list) or not v:
            raise ValueError(f"eixo {k} ausente no catálogo")
        lo, hi = LIMITES[k]
        ok = list(dict.fromkeys(x for x in v if type(x) is int and lo <= x <= hi))
        if len(ok) < len(v):
            ajustes.append(f"{k}: {len(v) - len(ok)} valor(es) fora de {lo}–{hi} descartados")
        if not ok:
            if k != "peso":
                raise ValueError(f"eixo {k} sem nenhum valor entre {lo} e {hi}")
            ok = PESO_PADRAO
            ajustes.append("peso: o motor só define 1–60 (1–10 peso fixo; 11–60 = 5 famílias × 10 forças); "
                           "nenhum valor do arquivo tinha significado, usado 1–10")
        perfis[k] = ok
    lo, hi = LIMITES["grupo"]
    grupos = list(dict.fromkeys(x for x in (eixos.get("grupo") or [6]) if type(x) is int and lo <= x <= hi)) or [6]
    if doc.get("eixos_astrais_complementares"):
        ax = doc["eixos_astrais_complementares"].get("astro") or []
        fora = [a for a in ax if a not in ASTROS]
        ajustes.append("eixos astrais complementares não usados" + (f" (astros sem dado na base: {', '.join(fora)})" if fora else "")
                       + "; cada combinação astral multiplica o custo de cada perfil")
    total = math.prod(len(v) for v in perfis.values()) * len(grupos)
    if doc.get("total") != total:
        ajustes.append(f"total declarado {doc.get('total')} ≠ produto dos eixos válidos ({total}); vale o produto")
    if type(doc.get("inicio")) is not int or doc["inicio"] < 1:
        raise ValueError("inicio inválido")
    cob = sorted((s for s in e.jobs("mega") if s.get("kind") == KIND), key=lambda s: int(s.get("leva") or 0))
    leva = doc.get("leva")
    if type(leva) is not int or leva <= 5:
        leva = max([5] + [int(s.get("leva") or 0) for s in e.jobs("mega")]) + 1
        ajustes.append(f"leva declarada {doc.get('leva')} é de catálogo oficial; registrada como leva {leva}")
    alvo = []
    for s in reversed(cob):
        with contextlib.suppress(Exception):
            alvo = json.loads(s.get("manifesto") or "{}").get("alvo") or []
        if alvo:
            break
    novo = {"versao": 2, "tipo": TIPO, "leva": leva, "inicio": doc["inicio"], "total": total, "recursos": "cpu",
            "perfis": perfis, "grupo": grupos, "faixa_ranking": [0], "alvo": alvo,
            "parar_quando_cobrir": False, "max_receitas_por_concurso": 50,
            "origem": {"sha256": origem_sha, "tipo": doc.get("tipo"), "versao": doc.get("versao"), "leva_declarada": doc.get("leva"),
                       "total_declarado": doc.get("total"), "metodo": doc.get("metodo"), "objetivo": doc.get("objetivo")},
            "ajustes": ajustes}
    validar(novo)
    return novo


# ------------------------------------------------------------------ cálculo (processos)
_G = {}
'''
    )],
}

def marca(novo):
    linhas = [l.strip() for l in novo.splitlines() if "MRC-PATCH-0121" in l]
    return linhas[0] if linhas else novo.strip().splitlines()[0]


def ler(p):
    b = p.read_bytes()
    return b.decode("utf-8"), (b"\r\n" in b)


def gravar(p, txt, crlf):
    if crlf:
        txt = txt.replace("\r\n", "\n").replace("\n", "\r\n")
    p.write_bytes(txt.encode("utf-8"))


def status():
    for nome in EDICOES:
        t, _ = ler(RAIZ / nome)
        for _v, n in EDICOES[nome]:
            print(f"{nome} [{marca(n)}]: {'APLICADO' if marca(n) in t else 'pendente'}")


def aplicar(dry):
    novos, ts = {}, time.strftime("%Y%m%d_%H%M%S")
    for nome, eds in EDICOES.items():
        p = RAIZ / nome
        t, crlf = ler(p)
        ast.parse(t)
        u = t.replace("\r\n", "\n")
        pend = [(v, n) for v, n in eds if marca(n) not in u]
        if not pend:
            print(f"{nome}: já aplicado (sentinela) — nada a fazer"); continue
        for velho, novo in pend:
            if u.count(velho) != 1:
                sys.exit(f"ABORTADO: trecho esperado não encontrado 1x em {nome} (achado {u.count(velho)}x). Nada alterado.")
            u = u.replace(velho, novo)
        ast.parse(u)
        novos[nome] = (p, u, crlf)
    if dry:
        for nome in novos: print(f"[dry-run] {nome}: aplicaria")
        return
    feitos = []
    try:
        for nome, (p, u, crlf) in novos.items():
            bak = p.with_name(f"{p.name}.bak_{ts}")
            shutil.copy2(p, bak); feitos.append((p, bak))
            gravar(p, u, crlf)
            ast.parse(p.read_text("utf-8"))
            print(f"{nome}: aplicado (backup {bak.name})")
    except Exception:
        for p, bak in feitos:
            shutil.copy2(bak, p)
        print("ERRO — tudo revertido"); raise


def reverter():
    for nome in EDICOES:
        p = RAIZ / nome
        baks = sorted(p.parent.glob(f"{p.name}.bak_*"))
        if not baks:
            print(f"{nome}: sem backup"); continue
        shutil.copy2(baks[-1], p); print(f"{nome}: restaurado de {baks[-1].name}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--apply", action="store_true"); g.add_argument("--rollback", action="store_true")
    g.add_argument("--status", action="store_true"); g.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.status: status()
    elif a.rollback: reverter()
    else: aplicar(a.dry_run)
