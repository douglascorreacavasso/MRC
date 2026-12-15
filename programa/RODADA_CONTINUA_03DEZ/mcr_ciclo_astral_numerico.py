#!/usr/bin/env python3
"""Ciclo contínuo: Caixa -> calendário astral -> mapa -> 10 mil ataques."""
from __future__ import annotations

import json
import csv
import hashlib
import subprocess
import sys
from datetime import datetime
from pathlib import Path

BASE = Path(r"E:\PROJETOS\MCR - padro de dados massivos\RODADA_CONTINUA_03DEZ")
MCR = Path(r"E:\PROJETOS\MCR - padro de dados massivos")
ASTRAL = Path(r"E:\PROJETOS\ASTRAL\PROGRAMA_V1")
PY = Path(sys.executable)


def congelar_resultado(dados: dict, origem: Path) -> tuple[str, str]:
    """Guarda a versão completa que produziu cada previsão; nunca sobrescreve."""
    bruto = origem.read_bytes()
    digest = hashlib.sha256(bruto).hexdigest().upper()
    pasta = BASE / "SNAPSHOTS_IMUTAVEIS"
    pasta.mkdir(parents=True, exist_ok=True)
    nome = f"ATE_{int(dados['ultimo_concurso'])}_PARA_{int(dados['proximo_concurso'])}_{digest[:12]}.json"
    destino = pasta / nome
    if destino.exists() and destino.read_bytes() != bruto:
        raise RuntimeError(f"colisao de snapshot imutavel: {destino}")
    if not destino.exists():
        destino.write_bytes(bruto)
    return str(destino), digest


def executar(*args: object) -> None:
    comando = [str(x) for x in args]
    print("EXECUTANDO", json.dumps(comando, ensure_ascii=False), flush=True)
    subprocess.run(comando, check=True, cwd=BASE)


def ultimo_concurso_csv(caminho: Path) -> int | None:
    if not caminho.exists():
        return None
    ultimo = None
    with caminho.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh, delimiter=";"):
            ultimo = int(row["concurso"])
    return ultimo


def ultimo_evento() -> int:
    doc = json.loads((ASTRAL / "astral/eventos_mega.json").read_text(encoding="utf-8-sig"))
    return max(int(x[0]) for x in doc["sorteios"])


def registrar_placar_anterior(anterior: dict | None, sorteios: Path) -> None:
    if not anterior:
        return
    alvo = int(anterior.get("proximo_concurso", -1))
    verdade = None
    with sorteios.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh, delimiter=";"):
            if int(row["concurso"]) == alvo:
                verdade = {int(row[f"d{i}"]) for i in range(1, 7)}
                break
    if verdade is None:
        return
    placar = BASE / "PLACAR_PROSPECTIVO.jsonl"
    existentes = set()
    if placar.exists():
        for linha in placar.read_text(encoding="utf-8").splitlines():
            if linha.strip():
                existentes.add(int(json.loads(linha)["concurso"]))
    if alvo in existentes:
        return
    chute = anterior["chute_experimental"]
    seis = set(map(int, chute["6_numeros"])); vinte = set(map(int, chute["grupo_20"]))
    registro = {"concurso": alvo, "resultado": sorted(verdade),
                "palpite_congelado": sorted(seis), "grupo_20_congelado": sorted(vinte),
                "acertos_6": len(seis & verdade), "acertos_grupo_20": len(vinte & verdade)}
    with placar.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(registro, ensure_ascii=False) + "\n")
    print("PLACAR prospectivo", json.dumps(registro, ensure_ascii=False), flush=True)


def main() -> None:
    BASE.mkdir(parents=True, exist_ok=True)
    resultado = BASE / "RESULTADO_ATUAL.json"
    anterior = json.loads(resultado.read_text(encoding="utf-8")) if resultado.exists() else None
    if anterior:
        congelar_resultado(anterior, resultado)
    # O baixador existente é incremental: não repete concursos já presentes.
    executar(PY, "-X", "utf8", "-u", MCR / "MEGA_REAL/ferramentas/baixar_caixa.py")
    executar(PY, "-X", "utf8", "-u", BASE / "mcr_atualizar_eventos_astral.py",
             "--caixa", MCR / "MEGA_REAL/caixa_json",
             "--eventos", ASTRAL / "astral/eventos_mega.json")
    sorteios = MCR / "MEGA_REAL/entradas/real/sorteios.csv"
    registrar_placar_anterior(anterior, sorteios)
    mapa = BASE / "astral_mega_detalhado.csv"
    if ultimo_concurso_csv(mapa) != ultimo_evento():
        executar(PY, "-X", "utf8", "-u", ASTRAL / "ferramentas/mega_detalhado.py", mapa)
    else:
        print(f"CACHE mapa astral completo ate {ultimo_evento()}", flush=True)
    executar(PY, "-X", "utf8", "-u", BASE / "mcr_mega_10mil_ataques_03dez.py",
             sorteios, "--astral", mapa,
             "--ataques", "10000", "--saida", resultado)
    dados = json.loads(resultado.read_text(encoding="utf-8"))
    snapshot, snapshot_hash = congelar_resultado(dados, resultado)
    estado = {"ultima_execucao": datetime.now().astimezone().isoformat(), "resultado": dados}
    (BASE / "ESTADO_ATUAL.json").write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")
    with (BASE / "HISTORICO_RODADAS.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"quando": estado["ultima_execucao"],
                             "ultimo": dados["ultimo_concurso"],
                             "proximo": dados["proximo_concurso"],
                             "snapshot": snapshot,
                             "sha256": snapshot_hash,
                             "desempenho": dados["desempenho_regra_final"],
                             "chute": dados["chute_experimental"]}, ensure_ascii=False) + "\n")
    print("TERMINOU ciclo MCR astral numerico", flush=True)


if __name__ == "__main__":
    main()
