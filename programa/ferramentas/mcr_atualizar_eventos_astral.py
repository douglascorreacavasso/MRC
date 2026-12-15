#!/usr/bin/env python3
"""Sincroniza datas oficiais da Mega no calendário local do ASTRAL."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path


def iso(data_br: str) -> str:
    return datetime.strptime(data_br, "%d/%m/%Y").date().isoformat()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--caixa", type=Path, required=True)
    ap.add_argument("--eventos", type=Path, required=True)
    args = ap.parse_args()

    doc = json.loads(args.eventos.read_text(encoding="utf-8-sig"))
    datas = {int(n): str(d) for n, d in doc.get("sorteios", [])}
    lidos = 0
    proximo = None
    for arq in sorted(args.caixa.glob("*.json"), key=lambda p: int(p.stem)):
        raw = json.loads(arq.read_text(encoding="utf-8-sig"))
        numero = int(raw["numero"])
        datas[numero] = iso(raw["dataApuracao"])
        lidos += 1
        if raw.get("numeroConcursoProximo") and raw.get("dataProximoConcurso"):
            cand = (int(raw["numeroConcursoProximo"]), iso(raw["dataProximoConcurso"]))
            if proximo is None or cand[0] > proximo[0]:
                proximo = cand
    if proximo:
        datas[proximo[0]] = proximo[1]

    backup = args.eventos.with_suffix(args.eventos.suffix + ".antes_mcr_continuo_03dez")
    if not backup.exists():
        shutil.copy2(args.eventos, backup)
    nota = "sincronizado com JSONs oficiais locais da Caixa pelo MCR contínuo em 03/12/2026"
    fonte = str(doc.get("fonte", ""))
    doc["fonte"] = fonte if nota in fonte else fonte + "; " + nota
    doc["sorteios"] = [[n, datas[n]] for n in sorted(datas)]
    args.eventos.parent.mkdir(parents=True, exist_ok=True)
    fd, nome = tempfile.mkstemp(prefix="eventos_mega_", suffix=".json", dir=args.eventos.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, separators=(",", ":"))
        os.replace(nome, args.eventos)
    finally:
        if os.path.exists(nome):
            os.unlink(nome)
    print(json.dumps({"eventos": len(datas), "jsons_oficiais": lidos,
                      "ultimo": max(datas), "proximo_incluido": proximo}, ensure_ascii=False))
    print("TERMINOU eventos astral")


if __name__ == "__main__":
    main()
