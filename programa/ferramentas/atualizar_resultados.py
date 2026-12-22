"""Resultados novos da Mega-Sena direto da Caixa (MRC 0.1.22), para o placar conferir previsões feitas ANTES do sorteio.

Busca só os concursos que faltam depois do último de sorteios.csv e completa o financeiro/datas que estiverem vazios.
Guarda o JSON oficial em <MEGA_DATA>/caixa_json/, acrescenta a linha em sorteios.csv e no legado. Nunca troca uma dezena
já gravada: se a Caixa disser outra coisa, só avisa. Sem internet, não faz nada e tenta de novo depois.
Nada do usuário é enviado: é um GET simples no endereço público dos resultados.
"""
import csv
import io
import json
import time
import urllib.request
from pathlib import Path

URL = "https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena"
INTERVALO_H = 3
MAX_POR_RODADA = 40


def baixar(numero=None, tempo=20):
    req = urllib.request.Request(URL + (f"/{int(numero)}" if numero else ""),
                                 headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=tempo) as r:
        return json.loads(r.read().decode("utf-8"))


def proximo_oficial(mega_data):
    """(concurso, data) do próximo sorteio informados pela Caixa no último resultado guardado; (None, None) sem isso."""
    try:
        from .dados_legado_mega import _data
    except ImportError:
        from dados_legado_mega import _data
    arqs = sorted((int(p.stem), p) for p in (Path(mega_data) / "caixa_json").glob("*.json") if p.stem.isdigit())
    if arqs:
        try:
            j = json.loads(arqs[-1][1].read_text(encoding="utf-8"))
            d = _data(j.get("dataProximoConcurso"))
            if d:
                return int(j.get("numeroConcursoProximo") or arqs[-1][0] + 1), str(d)[:10]
        except (OSError, ValueError, TypeError):
            pass
    return None, None


def conferir(j):
    """Dezenas válidas (6 distintas de 1 a 60) e o número do concurso, ou erro."""
    n = int(j["numero"])
    ds = sorted(int(x) for x in (j.get("listaDezenas") or j.get("dezenasSorteadasOrdemSorteio") or []))
    if n < 1 or len(ds) != 6 or len(set(ds)) != 6 or ds[0] < 1 or ds[-1] > 60:
        raise ValueError(f"resposta da Caixa sem as 6 dezenas do concurso {n}")
    return n, ds


def linha_financeira(j):
    try:
        from .dados_legado_mega import _data, _num, _simnao
    except ImportError:
        from dados_legado_mega import _data, _num, _simnao
    v = {"data": _data(j.get("dataApuracao")), "arrecadado": _num(j.get("valorArrecadado")),
         "estimativa_proximo": _num(j.get("valorEstimadoProximoConcurso")),
         "valor_acumulado": _num(j.get("valorAcumuladoProximoConcurso")),
         "acumulado_virada": _num(j.get("valorAcumuladoConcursoEspecial")), "acumulou": _simnao(j.get("acumulado")),
         "local_sorteio": j.get("localSorteio"), "cidade_sorteio": j.get("nomeMunicipioUFSorteio"), "fonte": "caixa_json"}
    for f in j.get("listaRateioPremio") or []:
        n = {1: 6, 2: 5, 3: 4}.get(f.get("faixa"))
        if n:
            v[f"ganhadores_{n}"], v[f"premio_{n}"] = _num(f.get("numeroDeGanhadores")), _num(f.get("valorPremio"))
    ordem = j.get("dezenasSorteadasOrdemSorteio") or []
    if len(ordem) == 6:
        v["ordem_saida"] = " ".join(f"{int(x):02d}" for x in ordem)
    return {k: x for k, x in v.items() if x not in (None, "")}


def _ler(p):
    t = p.read_text(encoding="utf-8-sig")
    r = csv.DictReader(io.StringIO(t), delimiter=";")
    return list(r), r.fieldnames


def _gravar(p, rows, campos):
    tmp = p.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=campos, delimiter=";", restval="", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(p)


def _completar(p, novos):
    """Preenche só campos vazios; acrescenta a linha do concurso que não existir."""
    if not p.is_file():
        return
    rows, campos = _ler(p)
    idx = {int(r["concurso"]): r for r in rows}
    mudou = False
    for k, v in novos.items():
        r = idx.get(k)
        if r is None:
            r = {"concurso": k}
            rows.append(r)
            mudou = True
        for c, x in v.items():
            if c in campos and r.get(c) in (None, ""):
                r[c] = x
                mudou = True
    if mudou:
        _gravar(p, sorted(rows, key=lambda r: int(r["concurso"])), campos)


def atualizar(mega_data, log=print, buscar=baixar, forcar=False):
    md = Path(mega_data)
    pasta = md / "caixa_json"
    pasta.mkdir(parents=True, exist_ok=True)
    marca = pasta / ".ultima_consulta"
    if not forcar and marca.is_file() and time.time() - marca.stat().st_mtime < INTERVALO_H * 3600:
        return {"consulta": "recente"}
    arq = md / "entradas/real/sorteios.csv"
    leg = md / "entradas/real/legado"
    rows, campos = _ler(arq)
    dez = {int(r["concurso"]): sorted(int(r[f"d{i}"]) for i in range(1, 7)) for r in rows}
    ultimo = max(dez)
    fin = {int(r["concurso"]): r for r in _ler(leg / "financeiro_completo.csv")[0]} if (leg / "financeiro_completo.csv").is_file() else {}
    j = buscar()
    recente, _ = conferir(j)
    marca.write_text(time.strftime("%Y-%m-%d %H:%M:%S"), encoding="utf-8")
    incompletos = [k for k in range(max(1, ultimo - 15), ultimo + 1) if k <= recente and not fin.get(k, {}).get("premio_4")]
    pedir = (incompletos + list(range(ultimo + 1, recente + 1)))[:MAX_POR_RODADA]
    novos, divergentes, dados = [], [], {}
    for k in pedir:
        x = j if k == recente else buscar(k)
        n, ds = conferir(x)
        if n != k:
            raise ValueError(f"a Caixa devolveu o concurso {n} no lugar do {k}")
        if k in dez and dez[k] != ds:
            divergentes.append({"concurso": k, "no_mrc": dez[k], "na_caixa": ds})
            continue
        if k not in dez:
            if k != ultimo + 1 + len(novos):
                break                                # o histórico não pode ter buraco
            rows.append({"concurso": k, **{f"d{i + 1}": d for i, d in enumerate(ds)}})
            novos.append(k)
        dados[k] = linha_financeira(x)
        (pasta / f"{k}.json").write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8")
    if novos:
        _gravar(arq, rows, campos)
    if dados:
        _completar(leg / "financeiro_completo.csv", dados)
        _completar(leg / "datas_concursos.csv", {k: {"data": v["data"], "fonte_data": "caixa_json"} for k, v in dados.items() if v.get("data")})
    if divergentes:
        log(f"resultados: {len(divergentes)} concurso(s) diferentes da Caixa; nada foi trocado")
    log(f"resultados da Caixa: {len(novos)} concurso(s) novo(s)")
    return {"ultimo_na_caixa": recente, "novos": novos, "completados": [k for k in dados if k not in novos], "divergentes": divergentes}
