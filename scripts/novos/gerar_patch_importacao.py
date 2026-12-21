"""Gera scripts/patch_0121_importacao_livre.py lendo os textos ATUAIS dos arquivos (old_string exatos)."""
import pathlib, sys

RAIZ = pathlib.Path(sys.argv[1])
F = RAIZ / "programa" / "ferramentas"
cob = (F / "cobertura_mega.py").read_text("utf-8")
cat = (F / "catalogos_mrc.py").read_text("utf-8")
cj = (F / "calculos_json.py").read_text("utf-8")


def entre(txt, a, b):
    i = txt.index(a)
    j = txt.index(b, i)
    return txt[i:j]


ED = {"cobertura_mega.py": [], "catalogos_mrc.py": [], "calculos_json.py": []}

# ---------------------------------------------------------------- cobertura_mega.py
ED["cobertura_mega.py"].append((
'''ASTROS = ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu")
LIMITES = {"ausencia": (1, 60), "janela_curta": (2, 600), "janela_longa": (10, 3000), "regularizacao": (1, 500),
           "peso": (1, 60), "periodo": (4, 3000), "microperiodo": (2, 600), "intensidade": (1, 200),
           "grupo": (6, 44)}''',
'''ASTROS = ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu")
# MRC-PATCH-0121-IMPORTACAO-LIVRE: astros calculados por efeméride (formulas_livres.longitudes_extras) e limites
# largos — a importação traz estratégias NOVAS; o motor só recusa o que não dá para calcular (ex.: janela > histórico).
ASTROS_EXTRA = ("nod_n", "nod_s", "lil", "asc", "dsc", "mc", "fc", "ver")
LIMITES = {"ausencia": (1, 3000), "janela_curta": (1, 3000), "janela_longa": (1, 3000), "regularizacao": (1, 5000),
           "peso": (1, 1000), "periodo": (2, 3000), "microperiodo": (2, 3000), "intensidade": (1, 1000),
           "grupo": (6, 60)}'''))
ED["cobertura_mega.py"].append((
'''        if any(a not in ASTROS for a in v):
            raise ValueError("astro desconhecido")''',
'''        if any(a not in ASTROS + ASTROS_EXTRA for a in v):   # MRC-PATCH-0121-ASTROS-EXTRA
            raise ValueError("astro desconhecido")'''))
ED["cobertura_mega.py"].append((
'''    P = math.prod(len(v) for v in perfis.values())
    A = math.prod(len(v) for v in astral.values()) if astral else 0
    total = P * (1 + A) * len(faixas) * len(grupos)''',
'''    P = math.prod(len(v) for v in perfis.values())
    A = math.prod(len(v) for v in astral.values()) if astral else 0
    amostra = doc.get("amostra_perfis")          # MRC-PATCH-0121-AMOSTRA: orçamento menor que o espaço → amostra espalhada
    if amostra is not None and (type(amostra) is not int or not 1 <= amostra <= P):
        raise ValueError(f"amostra_perfis: inteiro entre 1 e {P}")
    total = (amostra or P) * (1 + A) * len(faixas) * len(grupos)'''))
ED["cobertura_mega.py"].append((
'''def faixas_de(doc):
    return doc.get("faixa_ranking", [0])
''',
'''def faixas_de(doc):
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
'''))
ED["cobertura_mega.py"].append((
'''    pi, ai = divmod(k, 1 + A)
    out = dict(zip(PERFIS, _decodifica(pi, [perfis[c] for c in PERFIS])))''',
'''    pi, ai = divmod(k, 1 + A)
    pi = perfil_real(doc, P, pi)                 # MRC-PATCH-0121-AMOSTRA-C
    out = dict(zip(PERFIS, _decodifica(pi, [perfis[c] for c in PERFIS])))
    out["perfil_indice"] = pi'''))
ED["cobertura_mega.py"].append((
'''        _G["macros"] = {a: per.adjustment(draws, sectors[:, ASTROS.index(a)], astral["periodo"])
                        for a in astral["astro"]}''',
'''        _G["macros"] = {a: per.adjustment(draws, _setores_astro(a, sectors, events), astral["periodo"])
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
    return np.where(np.isfinite(lon), np.floor(np.nan_to_num(lon) / 30), 12).astype(np.int8)'''))
ED["cobertura_mega.py"].append((
'''    pi, grupos, faixas, alvo_mask = args
    g = _G
    vals = _decodifica(pi, [g["perfis"][c] for c in PERFIS])
    a, c, ll, reg, p = vals
    score, _ = g["legacy"].pontuar(g["draws"], g["ages"], g["atrasadas"], a, c, ll, reg, p, p > 10, g["bases"], g["cache"])''',
'''    pi, grupos, faixas, alvo_mask = args[:4]
    g = _G
    vals = _decodifica(args[4] if len(args) > 4 else pi, [g["perfis"][c] for c in PERFIS])   # MRC-PATCH-0121-PERFIL-REAL
    a, c, ll, reg, p = vals
    # peso: 1–10 fixo p/11; 11–60 = 5 famílias × 10 forças; acima de 60 = peso fixo amplificado p/11
    score, _ = g["legacy"].pontuar(g["draws"], g["ages"], g["atrasadas"], a, c, ll, reg, p, 10 < p <= 60, g["bases"], g["cache"])'''))
ED["cobertura_mega.py"].append((
'''                perfis, astral, grupos, P, A = validar(doc)
                faixas = faixas_de(doc)
                por_perfil = (1 + A) * len(faixas) * len(grupos)''',
'''                perfis, astral, grupos, P_TOTAL, A = validar(doc)
                P = perfis_execucao(doc, P_TOTAL)        # MRC-PATCH-0121-AMOSTRA-D
                faixas = faixas_de(doc)
                por_perfil = (1 + A) * len(faixas) * len(grupos)'''))
ED["cobertura_mega.py"].append((
'''                tarefas = ((pi, grupos, faixas, alvo_mask) for pi in range(inicio_pi, P))''',
'''                tarefas = ((pi, grupos, faixas, alvo_mask, perfil_real(doc, P_TOTAL, pi))
                           for pi in range(inicio_pi, P))   # MRC-PATCH-0121-AMOSTRA-E'''))

ED["cobertura_mega.py"].append((
'''def submit(e, project, doc):
    validar(doc)''',
'''def submit(e, project, doc):
    substituir = doc.pop("_substituir", None)    # MRC-PATCH-0121-SUBSTITUI: conversão antiga não iniciada é atualizada
    validar(doc)
    if substituir:
        with contextlib.closing(e.connect(e.job_path(substituir) / "job.sqlite")) as db, db:
            if int(e.meta(db).get("finished") or 0) == 0:
                e.put(db, manifesto=json.dumps(doc), total=doc["total"], leva=doc.get("leva", 6),
                      state="pronto", updated=time.time())
                return substituir'''))
velho_conv = entre(cob, "# MRC-PATCH-0121-CONVERSOR", "# ------------------------------------------------------------------ cálculo (processos)")
novo_conv = (pathlib.Path(__file__).with_name("conversor_livre.py.txt")).read_text("utf-8")
ED["cobertura_mega.py"].append((velho_conv, novo_conv))

# ---------------------------------------------------------------- catalogos_mrc.py
velho_rota = entre(cat, "def submit_manifest(e,project,doc):", '    lea=doc.get("leva")\n    if doc != manifest(lea):')
ED["catalogos_mrc.py"].append((velho_rota, '''def submit_manifest(e,project,doc):
    # MRC-PATCH-0121-ROTA-LIVRE: a importação recebe estratégias NOVAS. Formatos com validador próprio (cobertura,
    # períodos astrais, levas 2/3 oficiais) passam por ele; se não baterem, ou se o tipo for novo, o adaptador
    # livre transforma os eixos em leva de cobertura e registra cada ajuste no manifesto. Só recusa o que não dá
    # para calcular de jeito nenhum (sem eixo reconhecível).
    try:
        from . import cobertura_mega as cobertura
    except ImportError:
        import cobertura_mega as cobertura
    tipo=doc.get('tipo')
    oficial=doc.get('leva') in (2,3) and tipo=='catalogo_perfis' and doc==manifest(doc['leva'])
    if not oficial:
        erro_estrito=None
        try:
            if tipo=='catalogo_cobertura':
                return cobertura.submit(e,project_name(project),doc)
            if tipo=='catalogo_periodos_astrais':
                try:
                    from . import periodos_mega as periodos
                except ImportError:
                    import periodos_mega as periodos
                return periodos.submit(e,project,doc)
        except ValueError as exc:
            erro_estrito=exc
        project=project_name(project)
        if project.casefold()!="mega":
            raise ValueError("este catálogo usa a fonte histórica Mega; selecione o projeto mega")
        try:
            convertido=cobertura.converter_livre(e,doc)
        except ValueError as exc:
            raise ValueError(f"{exc}" + (f" (validador do tipo: {erro_estrito})" if erro_estrito else "")) from None
        return cobertura.submit(e,"mega",convertido)
'''))

# ---------------------------------------------------------------- calculos_json.py
ED["calculos_json.py"].append((
'''OPS = {"binomial", "hipergeometrica",''',
'''OPS = {"formula", "binomial", "hipergeometrica",'''))     # MRC-PATCH-0121-FORMULA (marca na linha abaixo)
ED["calculos_json.py"].append((
'''    if op == "protocolo_permutacao":
        return protocolos.validate(t)''',
'''    if op == "formula":                         # MRC-PATCH-0121-FORMULA-VALIDAR
        return _formulas().validar(t)
    if op == "protocolo_permutacao":
        return protocolos.validate(t)'''))
ED["calculos_json.py"].append((
'''    if op not in OPS:
        raise ValueError(f"operação não suportada: {op}")''',
'''    if op not in OPS:
        raise ValueError(f"operação não suportada: {op}. Para cálculo novo use \\"expressao\\" (fórmula livre); "
                         f"operações prontas: {', '.join(sorted(OPS))}")   # MRC-PATCH-0121-FORMULA-MSG'''))
velho_expand = entre(cj, "def expand(doc):", "    for item in items:\n")
ED["calculos_json.py"].append((velho_expand, '''def _formulas():
    try:
        from . import formulas_livres as fl
    except ImportError:
        import formulas_livres as fl
    return fl

def expand(doc):
    # MRC-PATCH-0121-EXPAND-LIVRE: aceita "calculos" ou "formulas", qualquer versão e campos descritivos extras;
    # item com "expressao"/"formula" vira operação "formula"; "grupo"/"faixa" do topo valem para as fórmulas.
    if not isinstance(doc, dict):
        raise ValueError("o arquivo deve ser um objeto JSON")
    if doc.get("recursos", "auto") not in MODES:
        raise ValueError("recursos: auto, cpu, gpu ou hibrido")
    items = doc.get("calculos", doc.get("formulas"))
    if isinstance(items, dict):
        items = [{"nome": k, "expressao": v} if isinstance(v, str) else {"nome": k, **v} for k, v in items.items()]
    if not isinstance(items, list) or not items or len(items) > MAX_TASKS:
        raise ValueError("o arquivo precisa de \\"calculos\\" ou \\"formulas\\": lista de 1 a 1000000 itens")
    padrao = {k: doc[k] for k in ("grupo", "faixa", "ordem") if k in doc}
    i = 0
    expanded_bytes = 0
    for item in items:
        if isinstance(item, str):
            item = {"expressao": item}
        if isinstance(item, dict) and "operacao" not in item and ("expressao" in item or "formula" in item):
            item = {"operacao": "formula", **{k: v for k, v in item.items() if k != "formula"},
                    "expressao": item.get("expressao", item.get("formula"))}
        if isinstance(item, dict) and item.get("operacao") == "formula":
            item = {**padrao, **item}
            grade_f = item.pop("grade", {}) or {}
            fixos = {k: v for k, v in grade_f.items() if k in ("grupo", "faixa")}
            livres = {k: v for k, v in grade_f.items() if k not in fixos}
            if not isinstance(livres, dict) or any(not isinstance(v, list) or not v or len(v) > 10000 for v in livres.values()):
                raise ValueError("grade da fórmula: cada parâmetro com lista de 1 a 10000 valores")
            item.update({k: (v if isinstance(v, list) else [v]) for k, v in fixos.items()})
            base_par = dict(item.get("parametros") or {})
            nomes = sorted(livres)
            size = math.prod(len(livres[k]) for k in nomes) if nomes else 1
            if i + size > MAX_TASKS:
                raise ValueError("mais de um milhão de cálculos expandidos")
            for valores in (itertools.product(*(livres[k] for k in nomes)) if nomes else [()]):
                spec = {**item, "parametros": {**base_par, **dict(zip(nomes, valores))}}
                if not spec["parametros"]:
                    spec.pop("parametros")
                spec = validate_task(spec)
                i += 1
                encoded = canonical(spec)
                expanded_bytes += len(encoded.encode("utf-8"))
                if expanded_bytes > MAX_EXPANDED_BYTES:
                    raise ValueError("grade excede 2 GiB de instruções expandidas; divida em filas menores")
                yield i, encoded
            continue
'''))
ED["calculos_json.py"].append((
'''    for item in items:
        if not isinstance(item, dict):
            raise ValueError("cálculo inválido")
        t = dict(item)''',
'''        if not isinstance(item, dict):
            raise ValueError("cálculo inválido")
        t = dict(item)                           # MRC-PATCH-0121-EXPAND-LIVRE-B'''))
ED["calculos_json.py"].append((
'''    if op == "protocolo_permutacao":
        return protocolos.run(sys.modules[__name__],t)''',
'''    if op == "formula":                         # MRC-PATCH-0121-FORMULA-EXATO
        return _formulas().avaliar(sys.modules[__name__], t)
    if op == "protocolo_permutacao":
        return protocolos.run(sys.modules[__name__],t)'''))
ED["calculos_json.py"].append((
'''    if isinstance(doc,dict) and (doc.get("versao")==2 or str(doc.get("tipo","")).startswith("catalogo_")):''',
'''    # MRC-PATCH-0121-ROTA-SUBMIT: catálogo de eixos (qualquer tipo/versão) → adaptador; lista de cálculos/fórmulas → fila
    eixos_soltos=isinstance(doc,dict) and any(isinstance(doc.get(k),dict) for k in ("eixos","perfis","astral","eixos_astrais","eixos_astrais_complementares"))
    lista=isinstance(doc,dict) and ("calculos" in doc or "formulas" in doc)
    if isinstance(doc,dict) and not lista and (doc.get("versao")==2 or str(doc.get("tipo","")).startswith("catalogo_") or eixos_soltos):'''))

# ---------------------------------------------------------------- script final
FW = (RAIZ / "scripts" / "patch_0121_filho_orfao.py").read_text("utf-8")
fw = FW[FW.index("def marca(novo):"):]
fw = fw.replace('''    for nome in EDICOES:
        p = RAIZ / nome
        baks''', '''    for nome in EDICOES:
        if nome in NOVOS:
            continue
        p = RAIZ / nome
        baks''')
fw = fw.replace('''    if a.status: status()
    elif a.rollback: reverter()
    else: aplicar(a.dry_run)''', '''    if a.status:
        novos_status(); status()
    elif a.rollback:
        reverter(); novos_reverter()
    else:
        novos_aplicar(a.dry_run); aplicar(a.dry_run)''')
fw = fw.replace('''def marca(novo):
    return next(l.strip() for l in novo.splitlines() if "# MRC-PATCH-0121" in l).split(":")[0]''', '''def marca(novo):
    linhas = [l.strip() for l in novo.splitlines() if "MRC-PATCH-0121" in l]
    return linhas[0] if linhas else novo.strip().splitlines()[0]''')
novos_fn = '''
NOVOS = {"formulas_livres.py": pathlib.Path(__file__).resolve().parent / "novos" / "formulas_livres.py"}


def novos_status():
    for nome, origem in NOVOS.items():
        alvo = RAIZ / nome
        print(f"{nome} (novo): {'APLICADO' if alvo.is_file() and alvo.read_bytes() == origem.read_bytes() else 'pendente'}")


def novos_aplicar(dry):
    for nome, origem in NOVOS.items():
        ast.parse(origem.read_text("utf-8"))
        alvo = RAIZ / nome
        if alvo.is_file() and alvo.read_bytes() == origem.read_bytes():
            print(f"{nome}: já aplicado"); continue
        if dry:
            print(f"[dry-run] {nome}: criaria/atualizaria"); continue
        if alvo.is_file():
            shutil.copy2(alvo, alvo.with_name(f"{nome}.bak_{time.strftime('%Y%m%d_%H%M%S')}"))
        shutil.copy2(origem, alvo)
        ast.parse(alvo.read_text("utf-8"))
        print(f"{nome}: criado")


def novos_reverter():
    for nome in NOVOS:
        alvo = RAIZ / nome
        if alvo.is_file():
            alvo.rename(alvo.with_name(f"{nome}.desativado_{time.strftime('%Y%m%d_%H%M%S')}"))
            print(f"{nome}: desativado (renomeado)")

'''
cab = '''"""MRC 0.1.21 — importação LIVRE: o JSON traz estratégias, eixos e fórmulas NOVAS e o MRC calcula.
  * catálogo de eixos de qualquer tipo/versão → leva de cobertura (eixos fora do padrão são calculados; peso > 60 =
    peso fixo amplificado; astros novos por efeméride: nós, Lilith, ASC/DSC/MC/FC, vértice; orçamento "total" menor que
    o espaço → amostra espalhada de perfis; tudo registrado em "ajustes" no manifesto)
  * lista "calculos"/"formulas" com "expressao" → operação nova "formula" (formulas_livres.py): nota por dezena,
    fechamentos, controle, z/p, estabilidade e ranking do próximo concurso
Uso: python patch_0121_importacao_livre.py --status | --dry-run | --apply | --rollback
"""
import argparse, ast, pathlib, shutil, sys, time

SENT = "# MRC-PATCH-0121-IMPORTACAO-LIVRE"
RAIZ = pathlib.Path(__file__).resolve().parent.parent / "programa" / "ferramentas"

EDICOES = ''' + repr(ED) + "\n" + novos_fn
saida = RAIZ / "scripts" / "patch_0121_importacao_livre.py"
saida.write_text(cab + fw, "utf-8")
compile(saida.read_text("utf-8"), str(saida), "exec")
print("gerado", saida, {k: len(v) for k, v in ED.items()})
