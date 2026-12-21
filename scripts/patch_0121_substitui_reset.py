"""MRC 0.1.21 — reimportar um arquivo convertido pela regra antiga (peso trocado por 1–10) refaz o MESMO trabalho
com a regra nova (zera o checkpoint antigo). Recusa se ele estiver calculando naquele momento.
Uso: python patch_0121_substitui_reset.py --status | --dry-run | --apply | --rollback
"""
import argparse, ast, pathlib, shutil, sys, time

SENT = "# MRC-PATCH-0121-SUBSTITUI-RESET"
RAIZ = pathlib.Path(__file__).resolve().parent.parent / "programa" / "ferramentas"

EDICOES = {'cobertura_mega.py': [('                    if int(s.get("finished") or 0) == 0 and s.get("state") != "concluido":\n                        substituir = s["id"]   # conversão antiga ainda não iniciada: atualiza no mesmo trabalho', '                    if s.get("state") != "concluido":   # MRC-PATCH-0121-SUBSTITUI-RESET: conversão antiga → refaz no mesmo trabalho\n                        substituir = s["id"]'), ('    if substituir:\n        with contextlib.closing(e.connect(e.job_path(substituir) / "job.sqlite")) as db, db:\n            if int(e.meta(db).get("finished") or 0) == 0:\n                e.put(db, manifesto=json.dumps(doc), total=doc["total"], leva=doc.get("leva", 6),\n                      state="pronto", updated=time.time())\n                return substituir', '    if substituir:                               # MRC-PATCH-0121-SUBSTITUI-RESET-B\n        pasta = e.job_path(substituir)\n        with e.worker_lock(pasta) as livre:\n            if not livre:\n                raise ValueError("a versão anterior deste arquivo está calculando agora; pause-a e importe de novo")\n            with contextlib.closing(e.connect(pasta / "job.sqlite")) as db, db:\n                for tabela in ("cobertura", "fechos_alvo", "resumo_param"):\n                    db.execute(f"DROP TABLE IF EXISTS {tabela}")\n                e.put(db, manifesto=json.dumps(doc), total=doc["total"], leva=doc.get("leva", 6), finished=0,\n                      pause=0, pausa_motivo="", fase="refeito com a interpretação nova do arquivo", error="",\n                      state="pronto", updated=time.time())\n        return substituir'), ('                    if "documento" in m["origem"]:\n                        return m', '                    if "documento" in m["origem"]:   # MRC-PATCH-0121-EXISTENTE: devolve o trabalho que já tem\n                        return {**m, "_existente": s["id"]}'), ('    substituir = doc.pop("_substituir", None)', '    existente = doc.pop("_existente", None)      # MRC-PATCH-0121-EXISTENTE-B\n    if existente:\n        return existente\n    substituir = doc.pop("_substituir", None)'), ('        pasta = e.job_path(substituir)\n        with e.worker_lock(pasta) as livre:\n            if not livre:\n                raise ValueError("a versão anterior deste arquivo está calculando agora; pause-a e importe de novo")\n            with contextlib.closing(e.connect(pasta / "job.sqlite")) as db, db:', '        pasta = e.job_path(substituir)\n        for _ in range(120):                     # MRC-PATCH-0121-SUBSTITUI-PAUSA: pede pausa e espera o checkpoint\n            with e.worker_lock(pasta) as livre:\n                if livre:\n                    break\n            with contextlib.suppress(sqlite3.Error), contextlib.closing(e.connect(pasta / "job.sqlite")) as db, db:\n                e.put(db, pause=1, pausa_motivo="substituicao")\n            time.sleep(1)\n        with e.worker_lock(pasta) as livre:\n            if not livre:\n                raise ValueError("a versão anterior deste arquivo não pausou em 2 minutos; pause-a e importe de novo")\n            with contextlib.closing(e.connect(pasta / "job.sqlite")) as db, db:')]}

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
