"""Traz para o MRC os dados por concurso que estavam só na pasta antiga MEGA SENA (Machine_Learning 1/2/3).

Fontes lidas (todas da pasta antiga, sem alterar nada lá):
  * pre_processados/dados_externos/mega_sena_caixa_oficial.csv  → concursos 1..2615: arrecadação, ganhadores e rateio
    de sena/quina/quadra, cidade/UF do ganhador, acumulado, estimativa, acumulado da Virada, local e cidade do
    sorteio e as 6 dezenas NA ORDEM DE SAÍDA.
  * dados_sena/saida_tratada_COMPLETO.xlsx, abas MegasenaEpreCal1 (1..2929: ganhadores/prêmios 6-5-4, acumulou) e
    Visual (1..2931: valor arrecadado, valor acumulado).
  * VARIAVEIS_POR_CONCURSO.xlsx (1..3033: prêmio, ganhadores, acumulou, sequência de acumulados).
  * dados_lua/lua_sp_completa_1996-2030.xlsx → Lua às 20:00 de São Paulo, dia a dia (altitude, azimute, distância,
    declinação, paralaxe, velocidade angular, perigeu/apogeu, iluminação, idade, signo).
  * Resultado/EXCEL/CHUTES_POR_TECNICA.xlsx, abas GER_* (geradores reais do DATASET1 — dado histórico, não recalculável).
  * Resultado/EXCEL/CHUTES_MEGA_SENA.xlsx → séries de chutes por concurso já gravadas pela ML3 (escoltas, massas,
    caos, pêndulo triplo, laboratórios, meta 3 IAs, vetores, DATASET1/2) — dado histórico fixo, até 2955.
  * do próprio MRC: caixa_json/*.json (2933.. em diante), sorteios.csv e a tabela astral (datas).

Saída em <MEGA_DATA>/entradas/real/legado/ (CSV ';' UTF-8), uma linha por concurso:
  datas_concursos.csv, financeiro_completo.csv, lua_sp_20h.csv, calendario_doug.csv, geradores_ger.csv e cobertura.json.
Prioridade quando duas fontes têm o mesmo campo: JSON oficial da Caixa > CSV oficial antigo > saida_tratada > VARIAVEIS.
Nada é inventado: campo sem fonte fica vazio e a cobertura de cada campo vai para cobertura.json.

Uso:  python dados_legado_mega.py "<pasta MEGA SENA antiga>" [<MEGA_DATA do MRC>]
"""
import csv
import datetime as dt
import json
import os
import sys
from pathlib import Path

ML2 = Path("Machine_Learning_MEGA/Machine_Learning_3/Machine_Learning_3/Machine_Learning_2")
CAMPOS_FIN = ("data", "arrecadado", "valor_acumulado", "estimativa_proximo", "acumulado_virada", "acumulou",
              "ganhadores_6", "premio_6", "ganhadores_5", "premio_5", "ganhadores_4", "premio_4",
              "acumulados_seguidos", "cidade_ganhador", "uf_ganhador", "local_sorteio", "cidade_sorteio", "ordem_saida")
LUA = (("Altitude (°)", "lua_altitude"), ("Azimute (°)", "lua_azimute"), ("Distância (km)", "lua_distancia_km"),
       ("Declinação (°)", "lua_declinacao"), ("Ascensão Reta (°)", "lua_ascensao_reta"),
       ("Ecl. Longitude (°)", "lua_ecl_longitude"), ("Ecl. Latitude (°)", "lua_ecl_latitude"),
       ("Paralaxe Horizontal (°)", "lua_paralaxe"), ("Tempo Sideral Local (°)", "tempo_sideral_local"),
       ("Dist. Sol-Lua (°)", "dist_sol_lua"), ("Vel. Angular Lua (°/h)", "lua_vel_angular"),
       ("Estado Orbital", "lua_estado_orbital"), ("Fase (°)", "lua_fase_graus"),
       ("Fase Lunar Detalhada", "lua_fase_detalhada"), ("Iluminação (%)", "lua_iluminacao"),
       ("Idade da Lua (dias)", "lua_idade_dias"), ("Signo Lua", "lua_signo_20h"))


def _data(v):
    if v in (None, ""):
        return None
    if isinstance(v, (dt.datetime, dt.date)):
        return (v.date() if isinstance(v, dt.datetime) else v).isoformat()
    s = str(v).strip().split("T")[0].split(" ")[0]
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%Y/%m/%d"):
        try:
            return dt.datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _num(v):
    if v in (None, ""):
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return v
    s = str(v).strip().replace("R$", "").replace(" ", "")
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def _simnao(v):
    if v in (None, ""):
        return None
    if isinstance(v, bool):
        return int(v)
    s = str(v).strip().lower()
    if s in ("sim", "s", "true", "1", "yes"):
        return 1
    if s in ("não", "nao", "n", "false", "0", "no"):
        return 0
    return None


def _xlsx(path, aba):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        it = wb[aba].iter_rows(values_only=True)
        cab = [str(c).strip() if c is not None else "" for c in next(it)]
        for r in it:
            if r and r[0] is not None:
                yield dict(zip(cab, r))
    finally:
        wb.close()


def _put(tab, k, campo, valor, fonte, fontes):
    if valor in (None, ""):
        return
    linha = tab.setdefault(k, {})
    if campo not in linha or linha[campo] in (None, ""):
        linha[campo] = valor
        fontes.setdefault(k, {})[campo] = fonte


def importar(antiga, mega_data, log=print):
    antiga, mega_data = Path(antiga), Path(mega_data)
    base = antiga / ML2
    real = mega_data / "entradas/real"
    saida = real / "legado"
    saida.mkdir(parents=True, exist_ok=True)
    sorteios = {int(r["concurso"]): r for r in csv.DictReader(
        (real / "sorteios.csv").read_text(encoding="utf-8-sig").splitlines(), delimiter=";")}
    ids = sorted(sorteios)
    fin, fontes = {}, {}

    # 1) JSON oficial da Caixa já guardado no MRC (mais recente, prioridade máxima)
    pasta_json = mega_data / "caixa_json"
    for arq in sorted(pasta_json.glob("*.json")) if pasta_json.is_dir() else []:
        try:
            j = json.loads(arq.read_text(encoding="utf-8"))
            k = int(j["numero"])
        except (ValueError, KeyError, TypeError):
            continue
        f = "caixa_json"
        _put(fin, k, "data", _data(j.get("dataApuracao")), f, fontes)
        _put(fin, k, "arrecadado", _num(j.get("valorArrecadado")), f, fontes)
        _put(fin, k, "estimativa_proximo", _num(j.get("valorEstimadoProximoConcurso")), f, fontes)
        _put(fin, k, "valor_acumulado", _num(j.get("valorAcumuladoProximoConcurso")), f, fontes)
        _put(fin, k, "acumulado_virada", _num(j.get("valorAcumuladoConcursoEspecial")), f, fontes)
        _put(fin, k, "acumulou", _simnao(j.get("acumulado")), f, fontes)
        for faixa in j.get("listaRateioPremio") or []:
            n = {1: 6, 2: 5, 3: 4}.get(faixa.get("faixa"))
            if n:
                _put(fin, k, f"ganhadores_{n}", _num(faixa.get("numeroDeGanhadores")), f, fontes)
                _put(fin, k, f"premio_{n}", _num(faixa.get("valorPremio")), f, fontes)
        cidades = [(g.get("municipio") or "", g.get("uf") or "") for g in j.get("listaMunicipioUFGanhadores") or []]
        if cidades:
            _put(fin, k, "cidade_ganhador", "|".join(c for c, _ in cidades), f, fontes)
            _put(fin, k, "uf_ganhador", "|".join(u for _, u in cidades), f, fontes)
        _put(fin, k, "local_sorteio", j.get("localSorteio"), f, fontes)
        _put(fin, k, "cidade_sorteio", j.get("nomeMunicipioUFSorteio"), f, fontes)
        ordem = j.get("dezenasSorteadasOrdemSorteio") or []
        if len(ordem) == 6:
            _put(fin, k, "ordem_saida", " ".join(f"{int(x):02d}" for x in ordem), f, fontes)
        prox = _data(j.get("dataProximoConcurso"))
        if prox and j.get("numeroConcursoProximo"):
            _put(fin, int(j["numeroConcursoProximo"]), "data", prox, "caixa_json.proximo", fontes)

    # 2) CSV oficial antigo (1..2615) — inclui a ORDEM DE SAÍDA e a cidade do ganhador
    arq = base / "pre_processados/dados_externos/mega_sena_caixa_oficial.csv"
    if arq.is_file():
        f = "mega_sena_caixa_oficial.csv"
        for r in csv.DictReader(arq.read_text(encoding="utf-8-sig").splitlines()):
            try:
                k = int(r["Concurso"])
            except (KeyError, ValueError):
                continue
            ordem = [r.get(f"Dezena_{i}") for i in range(1, 7)]
            try:
                ordem = [int(x) for x in ordem]
            except (TypeError, ValueError):
                ordem = None
            # só aceita a ordem se forem exatamente as dezenas do sorteio oficial do MRC
            if ordem and k in sorteios and sorted(ordem) == sorted(int(sorteios[k][f"d{i}"]) for i in range(1, 7)):
                _put(fin, k, "ordem_saida", " ".join(f"{x:02d}" for x in ordem), f, fontes)
            _put(fin, k, "data", _data(r.get("Data Sorteio")), f, fontes)
            arrec = _num(r.get("Arrecadacao Total"))
            _put(fin, k, "arrecadado", arrec if arrec else None, f, fontes)   # 0,0 no CSV = não informado
            _put(fin, k, "ganhadores_6", _num(r.get("Ganhadores Sena")), f, fontes)
            _put(fin, k, "premio_6", _num(r.get("Rateio Sena")), f, fontes)
            _put(fin, k, "ganhadores_5", _num(r.get("Ganhadores Quina")), f, fontes)
            _put(fin, k, "premio_5", _num(r.get("Rateio Quina")), f, fontes)
            _put(fin, k, "ganhadores_4", _num(r.get("Ganhadores Quadra")), f, fontes)
            _put(fin, k, "premio_4", _num(r.get("Rateio Quadra")), f, fontes)
            _put(fin, k, "acumulou", _simnao(r.get("Acumulado")), f, fontes)
            _put(fin, k, "valor_acumulado", _num(r.get("Valor_Acumulado")), f, fontes)
            est = _num(r.get("Estimativa de Prêmio"))
            _put(fin, k, "estimativa_proximo", est if est else None, f, fontes)
            vir = _num(r.get("Acumulado Mega da Virada"))
            _put(fin, k, "acumulado_virada", vir if vir else None, f, fontes)
            _put(fin, k, "cidade_ganhador", (r.get("Cidade") or "").strip() or None, f, fontes)
            _put(fin, k, "uf_ganhador", (r.get("UF") or "").strip() or None, f, fontes)
            _put(fin, k, "local_sorteio", (r.get("Local do Sorteio") or "").strip() or None, f, fontes)
            _put(fin, k, "cidade_sorteio", (r.get("Cidade UF Sorteio") or "").strip() or None, f, fontes)
        log(f"financeiro: CSV oficial antigo lido ({arq.name})")

    # 3) saida_tratada_COMPLETO.xlsx
    arq = base / "dados_sena/saida_tratada_COMPLETO.xlsx"
    if arq.is_file():
        f = "saida_tratada_COMPLETO.xlsx"
        for r in _xlsx(arq, "MegasenaEpreCal1"):
            k = _num(r.get("Concurso"))
            if k is None:
                continue
            k = int(k)
            _put(fin, k, "data", _data(r.get("Data Sorteio")), f, fontes)
            for n in (6, 5, 4):
                _put(fin, k, f"ganhadores_{n}", _num(r.get(f"Ganhadores {n} acertos")), f, fontes)
                _put(fin, k, f"premio_{n}", _num(r.get(f"Premio {n} acertos (R$)")), f, fontes)
            _put(fin, k, "acumulou", _simnao(r.get("Acumulou?")), f, fontes)
        for r in _xlsx(arq, "Visual"):
            k = _num(r.get("Concurso"))
            if k is None:
                continue
            k = int(k)
            arrec = _num(r.get("Valor_Arrecadado"))
            _put(fin, k, "arrecadado", arrec if arrec else None, f, fontes)
            _put(fin, k, "valor_acumulado", _num(r.get("Valor_Acumulado")), f, fontes)
        log("financeiro: saida_tratada_COMPLETO lida")

    # 4) VARIAVEIS_POR_CONCURSO.xlsx (até 3033)
    arq = base / "VARIAVEIS_POR_CONCURSO.xlsx"
    if arq.is_file():
        f = "VARIAVEIS_POR_CONCURSO.xlsx"
        for r in _xlsx(arq, "VARIAVEIS"):
            k = _num(r.get("concurso"))
            if k is None:
                continue
            k = int(k)
            _put(fin, k, "data", _data(r.get("data")), f, fontes)
            _put(fin, k, "ganhadores_6", _num(r.get("ganhadores")), f, fontes)
            _put(fin, k, "premio_6", _num(r.get("premio")), f, fontes)
            _put(fin, k, "acumulou", _simnao(r.get("acumulou")), f, fontes)
            _put(fin, k, "acumulados_seguidos", _num(r.get("streak_acum")), f, fontes)
        log("financeiro: VARIAVEIS_POR_CONCURSO lida")

    # 5) datas que faltarem: tabela astral do MRC
    tab = mega_data.parent.parent / "pesquisas/ASTRAL_X_MEGA/entrada_astral/astral_mega_tabela.csv"
    if tab.is_file():
        for r in csv.DictReader(tab.read_text(encoding="utf-8-sig").splitlines(), delimiter=";"):
            _put(fin, int(r["concurso"]), "data", _data(r.get("data")), "astral_mega_tabela.csv", fontes)

    def gravar(nome, campos, linhas):
        with (saida / nome).open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter=";")
            w.writerow(("concurso",) + tuple(campos))
            for k, linha in linhas:
                w.writerow([k] + ["" if linha.get(c) is None else linha.get(c) for c in campos])

    gravar("financeiro_completo.csv", CAMPOS_FIN + ("fonte",),
           [(k, {**fin.get(k, {}), "fonte": ",".join(sorted(set(fontes.get(k, {}).values())))}) for k in ids])
    gravar("datas_concursos.csv", ("data", "fonte_data"),
           [(k, {"data": fin.get(k, {}).get("data"), "fonte_data": fontes.get(k, {}).get("data")}) for k in ids])
    datas = {k: fin.get(k, {}).get("data") for k in ids}

    # 6) Lua às 20h em São Paulo (tabela diária do Doug), casada pela data do concurso
    lua = {}
    arq = base / "dados_lua/lua_sp_completa_1996-2030.xlsx"
    if arq.is_file():
        for r in _xlsx(arq, "Sheet1"):
            d = _data(r.get("Data"))
            if d and str(r.get("Hora", "")).startswith("20:00"):
                lua[d] = r
        log(f"lua: {len(lua)} dias às 20:00")
    gravar("lua_sp_20h.csv", ("data",) + tuple(n for _, n in LUA),
           [(k, {"data": datas[k], **({n: lua[datas[k]].get(o) for o, n in LUA} if datas[k] in lua else {})}) for k in ids])

    # 7) calendário do Doug (mesmas funções do coletor antigo, copiadas sem mudança)
    try:
        from .legado_mega import calendario_doug as cal
    except ImportError:
        from legado_mega import calendario_doug as cal
    nomes = ("ParidadeDaSemana", "É5DiaDoMes", "É10DiaDoMes", "É20DiaDoMes", "É5DiaUtil", "ÉUltimoDiaUtil",
             "ÉBlackFriday", "ÉCyberMonday", "ÉSemanaBlackFriday", "ÉPeriodo13Salario", "ÉFeriasEscolares")
    linhas = []
    for k in ids:
        d = datas[k]
        if not d:
            linhas.append((k, {}))
            continue
        dd = dt.date.fromisoformat(d)
        feats = cal.calcular_features_data_full(dd)
        linha = {"data": d, "dia_semana": dd.isoweekday(), "semana_iso": dd.isocalendar()[1],
                 "dia_do_ano": dd.timetuple().tm_yday, "feriado_nacional": int(dd in cal.FERIADOS_BR),
                 "dia_especial": cal.DIAS_ESPECIAIS_DICT.get(cal.normalize_key(dd), "")}
        for n in nomes:
            v = feats[n]
            linha[n] = int(v) if isinstance(v, bool) else v
        linhas.append((k, linha))
    gravar("calendario_doug.csv", ("data", "dia_semana", "semana_iso", "dia_do_ano", "feriado_nacional", "dia_especial") + nomes,
           linhas)

    # 8) geradores reais GER_* (histórico fixo do DATASET1)
    ger = []
    arq = base / "Resultado/EXCEL/CHUTES_POR_TECNICA.xlsx"
    if arq.is_file():
        import openpyxl
        wb = openpyxl.load_workbook(arq, read_only=True, data_only=True)
        for aba in wb.sheetnames:
            if not aba.startswith("GER_"):
                continue
            for r in wb[aba].iter_rows(min_row=2, values_only=True):
                if r and isinstance(r[0], (int, float)) and all(isinstance(x, (int, float)) for x in r[1:7]):
                    ger.append((int(r[0]), aba, [int(x) for x in r[1:7]]))
        wb.close()
    with (saida / "geradores_ger.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(("concurso", "tecnica", "n1", "n2", "n3", "n4", "n5", "n6"))
        for k, aba, ns in sorted(ger):
            w.writerow([k, aba] + ns)

    cobertura = {"concursos_no_mrc": len(ids), "primeiro": ids[0], "ultimo": ids[-1], "campos": {}}
    for campo in CAMPOS_FIN:
        tem = [k for k in ids if fin.get(k, {}).get(campo) not in (None, "")]
        cobertura["campos"][campo] = {"com_valor": len(tem), "faltam": len(ids) - len(tem),
                                      "ultimo_com_valor": tem[-1] if tem else None}
    cobertura["campos"]["lua_20h"] = {"com_valor": sum(1 for k in ids if datas[k] in lua)}
    cobertura["campos"]["calendario"] = {"com_valor": sum(1 for k in ids if datas[k])}
    cobertura["geradores_ger_linhas"] = len(ger)
    (saida / "cobertura.json").write_text(json.dumps(cobertura, ensure_ascii=False, indent=1), encoding="utf-8")
    log(json.dumps(cobertura["campos"], ensure_ascii=False))
    return cobertura


# ---- 0.1.18: séries históricas de chutes gravadas pela Machine_Learning_3 em CHUTES_MEGA_SENA.xlsx ----
ABAS_CHUTES = {
    # aba: (coluna do nome da técnica ou None, prefixo, colunas n1..n6 (índices), coluna do concurso, filtro de tipo)
    "Backtest_Escolta_PorJogo": (1, "ESCOLTA_", (2, 8), 0, None),
    "MEGA_ANALISE_Massas_PorJogo": (None, "MASSAS", (1, 7), 0, None),
    "MEGA_ANALISE_Caos_PorJogo": (None, "CAOS", (1, 7), 0, None),
    "LAB_Dinamica_Backtest": (None, "LAB_DINAMICA", (1, 7), 0, None),
    "LAB_Extras_Backtest": (None, "LAB_EXTRAS", (1, 7), 0, None),
    "Pendulo_Triplo_Backtest": (None, "PENDULO_TRIPLO", (1, 7), 0, None),
    "MegaFormula_VetoresMovimento": (None, "VETORES_CONVERGENCIA", (2, 8), 1, "BACKTEST"),
}


def importar_chutes_planilha(antiga, mega_data, log=print):
    """Copia como DADO (histórico fixo, até 2955) as séries de chutes por concurso da planilha antiga."""
    import openpyxl
    arq = Path(antiga) / ML2 / "Resultado/EXCEL/CHUTES_MEGA_SENA.xlsx"
    saida = Path(mega_data) / "entradas/real/legado/chutes_planilha_ml3.csv"
    if not arq.is_file():
        log(f"planilha não encontrada: {arq}")
        return 0
    wb = openpyxl.load_workbook(arq, read_only=True, data_only=True)
    linhas = set()

    def ok(ns):
        try:
            ns = [int(x) for x in ns]
        except (TypeError, ValueError):
            return None
        return sorted(ns) if len(set(ns)) == 6 and all(1 <= n <= 60 for n in ns) else None

    for aba, (col_t, pref, (a, b), col_c, tipo) in ABAS_CHUTES.items():
        if aba not in wb.sheetnames:
            continue
        for r in wb[aba].iter_rows(values_only=True):
            if not r or (tipo and r[0] != tipo) or not isinstance(r[col_c], (int, float)):
                continue
            ns = ok(r[a:b])
            if ns:
                nome = pref + str(r[col_t]) if col_t is not None else pref
                linhas.add((int(r[col_c]), nome, tuple(ns)))
    if "META_3IAS_Backtest" in wb.sheetnames:
        for r in wb["META_3IAS_Backtest"].iter_rows(min_row=2, values_only=True):
            if r and isinstance(r[0], (int, float)):
                for nome, (a, b) in (("META3IAS_L1", (2, 8)), ("META3IAS_L2", (8, 14))):
                    ns = ok(r[a:b])
                    if ns:
                        linhas.add((int(r[0]), nome, tuple(ns)))
    if "DATASET2" in wb.sheetnames:
        for r in wb["DATASET2"].iter_rows(min_row=2, values_only=True):
            if r and isinstance(r[0], (int, float)):
                for j, a in enumerate((1, 9, 17)):
                    ns = ok(r[a:a + 6])
                    if ns:
                        linhas.add((int(r[0]), f"DATASET2_{j + 1}", tuple(ns)))
    if "DATASET1" in wb.sheetnames:
        vistos = {}
        for r in wb["DATASET1"].iter_rows(min_row=2, values_only=True):
            if r and isinstance(r[0], (int, float)) and r[9]:
                ns = ok(r[2:8])
                if ns:
                    k = (int(r[0]), str(r[9]))
                    vistos[k] = vistos.get(k, 0) + 1
                    linhas.add((int(r[0]), f"DATASET1_{r[9]}_{vistos[k]}", tuple(ns)))
    wb.close()
    with saida.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(("concurso", "tecnica", "n1", "n2", "n3", "n4", "n5", "n6"))
        for c, t, ns in sorted(linhas):
            w.writerow((c, t) + ns)
    log(f"chutes da planilha antiga: {len(linhas)} linhas")
    return len(linhas)


import contextlib as _ctx


@_ctx.contextmanager
def trava(pasta, nome):
    """Evita que o servidor e o Cruzar gravem o mesmo CSV ao mesmo tempo. Trava velha (>3 h) é descartada."""
    import time as _t
    p = Path(pasta) / f".{nome}.trava"
    Path(pasta).mkdir(parents=True, exist_ok=True)
    try:
        if p.exists() and _t.time() - p.stat().st_mtime > 3 * 3600:
            p.unlink()
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        yield False
        return
    try:
        os.close(fd)
        yield True
    finally:
        with _ctx.suppress(OSError):
            p.unlink()


def garantir(mega_data, raiz_programa):
    """Instalação nova (espaço local): copia os CSVs do legado que vêm no pacote (seed/legado) se ainda não existem."""
    import shutil
    destino = Path(mega_data) / "entradas/real/legado"
    origem = Path(raiz_programa) / "seed/legado"
    if not origem.is_dir():
        return 0
    destino.mkdir(parents=True, exist_ok=True)
    n = 0
    for arq in origem.iterdir():
        if arq.is_file() and not (destino / arq.name).exists():
            shutil.copy2(arq, destino / arq.name)
            n += 1
    return n


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    raiz = Path(__file__).resolve().parents[1]
    md = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(os.environ.get("MRC_MEGA_DATA", raiz / "pesquisas/MEGA_REAL"))
    importar(sys.argv[1], md)
    importar_chutes_planilha(sys.argv[1], md)
