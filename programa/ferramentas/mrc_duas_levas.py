"""Processa as levas locais em sequência, com retomada e sem paradas.

A primeira leva são as receitas do executor legado (universo finito, lido do
resumo que ele grava). A segunda e a terceira são catálogos determinísticos de
1.000.000 e 5.000.000 de receitas. Cada resultado é persistido na hora; se o
processo cair, a próxima execução continua exatamente de onde parou.
"""
import csv
from contextlib import closing
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import time
if os.name == "nt":
    import msvcrt
from itertools import product
from pathlib import Path

import numpy as np

ROOT = Path(os.environ.get("MRC_PROGRAM_ROOT",str(Path(__file__).resolve().parents[1]))).resolve()
sys.path.insert(0, str(ROOT/"motores"))
from MCR_V4.perfis_recorrentes import auditar_recorrencia  # noqa: E402

DATA = Path(os.environ.get("MRC_MEGA_DATA",str(ROOT/"pesquisas"/"MEGA_REAL"))).resolve()
FIRST = DATA / "fila_ideias.sqlite"
SECOND = DATA / "fila_ideias_leva2.sqlite"
THIRD = DATA / "fila_ideias_leva3.sqlite"
HIST = ROOT / "pesquisas/SIGNO_SORTE_HOLDOUT10_06DEZ/FUSAO_HISTORICA_20_36/CONCURSO_A_CONCURSO.json"
DRAWS = DATA / "entradas/real/sorteios.csv"
REPORT = DATA / "RELATORIO_DUAS_LEVAS.md"
STATUS = DATA / "duas_levas_status.json"
LOG = DATA / "duas_levas.log"
AXES = (range(2, 12), range(24, 64, 4), range(120, 320, 20),
        range(5, 55, 5), range(1, 11), (6, 12, 16, 20, 24, 28, 32, 36, 40, 44))
TOTAL = 1_000_000
CHAVES_POR_PAGINA = 200
SEGUNDOS_ENTRE_RELATORIOS = 20

BASE_PROGRESSO = 0
PROGRESSO = {"primeira": (0, 0), "segunda": (0, 0), "terceira": (0, 0)}


def registrar(mensagem):
    carimbo = time.strftime("%Y-%m-%d %H:%M:%S")
    with LOG.open("a", encoding="utf-8") as arquivo:
        arquivo.write(f"{carimbo} {mensagem}\n")


def escrever_atomico(caminho, texto):
    temporario = caminho.with_suffix(caminho.suffix + ".tmp")
    temporario.write_text(texto, encoding="utf-8")
    temporario.replace(caminho)


def escrever_status(leva, feitas, total, iniciado, concluido=False):
    decorrido = max(time.time() - iniciado, 1e-9)
    ritmo = max(0,feitas - BASE_PROGRESSO) / decorrido
    escrever_atomico(STATUS, json.dumps({
        "leva": leva,
        "feitas": feitas,
        "total": total,
        "por_segundo": round(ritmo, 4),
        "faltam_segundos": int((total - feitas) / ritmo) if ritmo > 0 else None,
        "atualizado_em": time.strftime("%Y-%m-%d %H:%M:%S"),
        "pid": os.getpid(),
        "concluido": concluido,
    }, ensure_ascii=False, indent=2))


def escrever_relatorio(estado, ritmo="", detalhes=""):
    linhas = [
        "# MRC — Relatório das levas",
        "",
        f"- Primeira leva (receitas do executor): {PROGRESSO['primeira'][0]:,} "
        f"de {PROGRESSO['primeira'][1]:,} com resultado.",
        f"- Segunda leva (perfis por ausência): {PROGRESSO['segunda'][0]:,} "
        f"de {TOTAL:,} com resultado.",
        f"- Terceira leva (perfis mistos): {PROGRESSO['terceira'][0]:,} "
        f"de {5 * TOTAL:,} com resultado.",
        f"- Estado: {estado}",
    ]
    if ritmo:
        linhas.append(f"- Ritmo: {ritmo}")
    linhas.append(
        "- Catálogo da segunda leva: incidência após sequências de ausência por dezena, "
        "contrastada com frequência de longo prazo, com IDs fixos por produto cartesiano."
    )
    if detalhes:
        linhas.append(detalhes)
    linhas.append(f"- Atualizado em {time.strftime('%Y-%m-%d %H:%M:%S')}.")
    escrever_atomico(REPORT, "\n".join(linhas) + "\n")


def formato_duracao(segundos):
    if segundos is None:
        return "—"
    segundos = int(segundos)
    horas, resto = divmod(segundos, 3600)
    minutos, segundos = divmod(resto, 60)
    if horas:
        return f"{horas} h {minutos} min"
    if minutos:
        return f"{minutos} min"
    return f"{segundos} s"


def create_catalog(db, third=False):
    axes = (*AXES[:4], range(11, 61), AXES[-1]) if third else AXES
    total = 5 * TOTAL if third else TOTAL
    first_id = 1_500_001 if third else 500_001
    db.execute("CREATE TABLE IF NOT EXISTS catalogo (id INTEGER PRIMARY KEY, "
               "ausencia INTEGER, janela_curta INTEGER, janela_longa INTEGER, "
               "regularizacao INTEGER, peso INTEGER, grupo INTEGER, resultado TEXT)")
    if db.execute("SELECT count(*) FROM catalogo").fetchone()[0] != total:
        db.executemany("INSERT OR IGNORE INTO catalogo VALUES (?, ?, ?, ?, ?, ?, ?, NULL)",
                       ((i, *params) for i, params in enumerate(product(*axes), first_id)))
    db.commit()
    db.execute("CREATE INDEX IF NOT EXISTS catalogo_pendentes ON catalogo(id) WHERE resultado IS NULL")
    db.commit()


def cumulative(matrix, window):
    prefix = np.vstack((np.zeros(matrix.shape[1], dtype=np.int32),
                        matrix.cumsum(axis=0, dtype=np.int32)))
    i = np.arange(len(matrix))
    return prefix[i] - prefix[np.maximum(i - window, 0)]


def preparar_perfis(perfis):
    """Segmentos contíguos por perfil, na mesma ordem de auditar_recorrencia."""
    segmentos = []
    inicio = 0
    for i in range(1, len(perfis) + 1):
        if i == len(perfis) or perfis[i] != perfis[inicio]:
            segmentos.append((perfis[inicio], inicio, i))
            inicio = i
    return segmentos


def auditar_rapido(segmentos, sucessos, referencia):
    """Mesmo resultado de auditar_recorrencia, sem varrer a série por receita."""
    resultado = {}
    for perfil, inicio, fim in segmentos:
        fatia = sucessos[inicio:fim]
        controle = referencia[inicio:fim]
        acertos = int(fatia.sum())
        item = resultado.setdefault(str(perfil), {
            "periodos": 0,
            "primeiro_periodo_com_acerto": None,
            "recorrencias_avaliadas": 0,
            "recorrencias_com_acerto": 0,
            "ganhos_posteriores": 0,
            "perdas_posteriores": 0,
        })
        item["periodos"] += 1
        if item["primeiro_periodo_com_acerto"] is None:
            if acertos:
                item["primeiro_periodo_com_acerto"] = inicio
        else:
            item["recorrencias_avaliadas"] += 1
            item["recorrencias_com_acerto"] += int(acertos > 0)
            item["ganhos_posteriores"] += int((fatia & ~controle).sum())
            item["perdas_posteriores"] += int((controle & ~fatia).sum())
    return resultado


def preparar_draws():
    conteudo = DRAWS.read_bytes()
    digest = hashlib.sha256(conteudo).hexdigest()
    linhas = list(csv.DictReader(conteudo.decode("utf-8-sig").splitlines(), delimiter=";"))
    ids = [int(linha["concurso"]) for linha in linhas]
    if len(ids)<=300 or any(b!=a+1 for a,b in zip(ids,ids[1:])):
        raise ValueError("histórico deve ter mais de 300 concursos em ordem consecutiva, sem duplicatas")
    brutos = [[int(linha[f"d{i}"]) for i in range(1,7)] for linha in linhas]
    if any(len(set(row))!=6 or min(row)<1 or max(row)>60 for row in brutos):
        raise ValueError("cada concurso precisa de seis dezenas distintas de 1 a 60")
    numeros = np.array(brutos,dtype=np.int32)-1
    draws = np.eye(60, dtype=bool)[numeros].any(axis=1)
    ages = np.zeros_like(draws, dtype=np.int32)
    for i in range(1, len(draws)):
        ages[i] = np.where(draws[i - 1], 0, ages[i - 1] + 1)
    return digest, draws, ages


def pontuar(draws, ages, atrasadas, ausencia, curta, longa, shrink, peso, third, bases, cache=None):
    chave=(ausencia,curta)
    if cache is not None and chave in cache:
        condition,contagem,acertos_cond=cache[chave]
    else:
        condition = ages >= ausencia
        contagem = cumulative(condition, curta)
        acertos_cond = cumulative(condition & draws, curta)
        if cache is not None:
            cache.clear()  # uma janela/ausência por vez; memória limitada
            cache[chave]=(condition,contagem,acertos_cond)
    if longa not in bases:
        bases[longa] = cumulative(draws, longa) / longa
    base = bases[longa]
    condicional = (acertos_cond + shrink * base) / (contagem + shrink)
    peso_local = peso / 11
    if third:
        familia, forca = divmod(peso - 11, 10)
        pertenca = np.clip((atrasadas - 14) / 12, 0, 1)
        # Perfis mistos recebem pesos intermediários.
        fatores = (pertenca, 1 - pertenca, 4 * pertenca * (1 - pertenca),
                   pertenca ** 2, (1 - pertenca) ** 2)
        peso_local = ((forca + 1) / 11 * fatores[familia])[:, None]
    return base + peso_local * condition * (condicional - base), base


def rodar_segunda(db, third=False, monitor=None):
    global BASE_PROGRESSO
    rotulo = "Terceira" if third else "Segunda"
    nome = rotulo.lower()
    inicio = time.time()
    digest, draws, ages = preparar_draws()
    db.execute("CREATE TABLE IF NOT EXISTS fonte (sha256 TEXT PRIMARY KEY)")
    origem = db.execute("SELECT sha256 FROM fonte").fetchone()
    if not origem and db.execute("SELECT 1 FROM catalogo WHERE resultado IS NOT NULL LIMIT 1").fetchone():
        raise RuntimeError("resultados anteriores sem hash de origem; preserve o banco e audite antes de retomar")
    if origem and origem[0] != digest:
        raise RuntimeError("A base mudou durante a leva. A retomada exige a base original.")
    db.execute("INSERT OR IGNORE INTO fonte VALUES (?)", (digest,))
    db.commit()
    atrasadas = (ages >= 10).sum(axis=1)
    perfis = [(int(n >= 17), int(n >= 23)) for n in atrasadas[300:]]
    segmentos = preparar_perfis(perfis)
    tamanhos = AXES[-1]
    chaves = (*AXES[:4], range(11, 61)) if third else AXES[:5]
    base_id = 1_500_001 if third else 500_001
    total = 5 * TOTAL if third else TOTAL
    feitas = db.execute("SELECT count(resultado) FROM catalogo").fetchone()[0]
    PROGRESSO[nome] = (feitas, total)
    BASE_PROGRESSO = feitas
    bases = {}
    cache_condicional = {}
    acertos_bases = {}
    desenhos = draws[300:]
    novas = 0
    ultimo_relatorio = 0.0
    pendentes = set()
    registrar(f"{rotulo} leva começando: {feitas:,} de {total:,} já prontos.")
    if monitor is None:
        escrever_relatorio(f"{rotulo} leva em execução.")
    elif not monitor(feitas):
        return feitas
    for indice, chave in enumerate(product(*chaves)):
        if indice % CHAVES_POR_PAGINA == 0:
            baixo = base_id + indice * len(tamanhos)
            alto = base_id + (indice + CHAVES_POR_PAGINA) * len(tamanhos) - 1
            pendentes = {linha[0] for linha in db.execute(
                "SELECT id FROM catalogo WHERE id BETWEEN ? AND ? AND resultado IS NULL",
                (baixo, alto))}
            if not pendentes:
                continue
        ids = [base_id + indice * len(tamanhos) + j for j in range(len(tamanhos))]
        if not any(idea in pendentes for idea in ids):
            continue
        ausencia, curta, longa, shrink, peso = chave
        score, base = pontuar(draws, ages, atrasadas, ausencia, curta, longa,
                              shrink, peso, third, bases, cache_condicional)
        ordem = np.argsort(-score[300:], axis=1, kind="stable")[:, :tamanhos[-1]]
        prefix_acertos = np.cumsum(np.take_along_axis(desenhos, ordem, axis=1),axis=1,dtype=np.int16)
        if longa not in acertos_bases:
            ordem_base = np.argsort(-base[300:], axis=1, kind="stable")[:, :tamanhos[-1]]
            acertos_bases[longa]=np.cumsum(np.take_along_axis(desenhos, ordem_base, axis=1),axis=1,dtype=np.int16)
        saida = []
        for posicao, tamanho in enumerate(tamanhos):
            idea = ids[posicao]
            if idea not in pendentes:
                continue
            acertos = prefix_acertos[:,tamanho-1]
            controle = acertos_bases[longa][:,tamanho-1]
            fechamentos = acertos == 6
            resultado = {
                "n": int(len(acertos)),
                "acertos": int(acertos.sum()),
                "fechamentos": int(fechamentos.sum()),
                "acertos_controle":int(controle.sum()),
                "fechamentos_controle":int((controle==6).sum()),
                "ganhos":int((fechamentos & (controle!=6)).sum()),
                "perdas":int(((~fechamentos) & (controle==6)).sum()),
                "status_cientifico":"retrospectivo",
                "perfis": auditar_rapido(segmentos, fechamentos, controle == 6),
            }
            saida.append((json.dumps(resultado, ensure_ascii=False), idea))
        if saida:
            with db:
                db.executemany("UPDATE catalogo SET resultado = ? WHERE id = ? AND resultado IS NULL", saida)
            feitas += len(saida)
            novas += len(saida)
            if monitor is not None and not monitor(feitas):
                return feitas
        agora = time.time()
        if monitor is None and agora - ultimo_relatorio >= SEGUNDOS_ENTRE_RELATORIOS:
            ritmo = novas / max(agora - inicio, 1e-9)
            faltam = formato_duracao((total - feitas) / ritmo if ritmo > 0 else None)
            PROGRESSO[nome] = (feitas, total)
            escrever_status(f"{nome} leva", feitas, total, inicio)
            escrever_relatorio(
                f"{rotulo} leva em execução: {feitas:,} de {total:,} receitas com resultado.",
                ritmo=f"{ritmo:.2f} receitas/s, faltam cerca de {faltam}")
            ultimo_relatorio = agora
    if feitas != total:
        raise RuntimeError(f"{rotulo} leva parou em {feitas:,} de {total:,} sem nada novo para calcular.")
    PROGRESSO[nome] = (feitas, total)
    registrar(f"{rotulo} leva concluída: {feitas:,} de {total:,}.")
    return feitas


def melhores(db):
    linhas = ["## Melhor resultado por tamanho de grupo", ""]
    for tamanho in AXES[-1]:
        achado = db.execute(
            "SELECT id, resultado FROM catalogo WHERE grupo = ? "
            "ORDER BY json_extract(resultado, '$.fechamentos') DESC, id LIMIT 1", (tamanho,)
        ).fetchone()
        if achado:
            linhas.append(f"- Grupo {tamanho}: ideia {achado[0]}, "
                          f"{json.loads(achado[1])['fechamentos']} fechamentos retrospectivos.")
    return "\n".join(linhas)


def executar_primeira():
    subprocess.run([sys.executable, str(Path(__file__).with_name("executar_ideias_mrc.py")),
                    str(HIST), str(DATA / "EXECUCAO_IDEIAS_LOCAL.json"), "--fila", str(FIRST)],
                   cwd=ROOT,check=True)
    universo = 0
    try:
        documento = json.loads((DATA / "EXECUCAO_IDEIAS_LOCAL.json").read_text(encoding="utf-8"))
        universo = int(documento.get("universo") or 0)
    except (OSError, ValueError):
        registrar("Resumo da primeira leva ilegível; uso a contagem da fila como universo.")
    with closing(sqlite3.connect(FIRST)) as fila:
        executadas = fila.execute("SELECT count(resultado) FROM ideias").fetchone()[0]
    return (universo or max(executadas, 540)), executadas


def processar():
    inicio = time.time()
    registrar(f"Trabalhador iniciado (pid {os.getpid()}).")
    escrever_status("primeira leva", 0, 1, inicio)
    universo, executadas = 0, 0
    for tentativa in range(1, 3):
        universo, executadas = executar_primeira()
        PROGRESSO["primeira"] = (executadas, universo)
        if executadas >= universo:
            break
        registrar(f"Primeira leva em {executadas}/{universo}; nova tentativa ({tentativa} de 2).")
    if executadas < universo:
        registrar(f"Primeira leva parou em {executadas}/{universo}; sigo para a segunda leva.")
    else:
        registrar(f"Primeira leva concluída: {executadas}/{universo}.")
    escrever_relatorio("Primeira leva concluída. Preparando a segunda leva.")

    with closing(sqlite3.connect(SECOND)) as segunda:
        create_catalog(segunda)
        total_segunda = rodar_segunda(segunda)
    with closing(sqlite3.connect(THIRD)) as terceira:
        create_catalog(terceira, third=True)
        total_terceira = rodar_segunda(terceira, third=True)
        detalhes = melhores(terceira)

    PROGRESSO["segunda"] = (total_segunda, TOTAL)
    PROGRESSO["terceira"] = (total_terceira, 5 * TOTAL)
    escrever_relatorio("Todas as levas concluídas.", detalhes=detalhes)
    escrever_status("levas", total_terceira, 5 * TOTAL, inicio, concluido=True)
    registrar("Pipeline concluído.")


def main():
    with (DATA / "duas_levas.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            if os.name=="nt":
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            print("O trabalhador da fila já está em execução.")
            return 3
        processar()


if __name__ == "__main__":
    raise SystemExit(main())
