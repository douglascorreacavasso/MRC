"""MRC 0.1.21 — cobertura grava no banco em blocos de ~2 s (antes: 1 transação por perfil).
Levas sem astral (ex.: LEVA_8/9 convertidas, 5–18 milhões de perfis de ~8 ms) ficavam presas no disco.
Checkpoint continua consistente: inserções e 'finished' vão no mesmo commit; erro faz rollback do bloco aberto.

Uso: python patch_0121_cobertura_commit.py --status | --dry-run | --apply | --rollback
"""
import argparse, ast, pathlib, shutil, sys, time

SENT = "# MRC-PATCH-0121-COMMIT-BLOCO"
RAIZ = pathlib.Path(__file__).resolve().parent.parent / "programa" / "ferramentas"

EDICOES = {"cobertura_mega.py": [(
'''                ctx = mp.get_context("spawn")''',
'''                ultimo_commit = time.monotonic()   # MRC-PATCH-0121-COMMIT-BLOCO
                ctx = mp.get_context("spawn")'''), (
'''                        with db:
                            linhas = []''',
'''                        if True:                          # MRC-PATCH-0121-COMMIT-BLOCO-B: commit em bloco logo abaixo
                            linhas = []'''), (
'''                                  fase=f"perfil {pi + 1}/{P} · alvos cobertos {cobertos}/{len(alvo)}")
''',
'''                                  fase=f"perfil {pi + 1}/{P} · alvos cobertos {cobertos}/{len(alvo)}")
                        if time.monotonic() - ultimo_commit >= 2 or pi + 1 == P:   # MRC-PATCH-0121-COMMIT-BLOCO-C
                            db.commit()
                            ultimo_commit = time.monotonic()
'''), (
'''            except Exception as exc:
                with db:
                    e.put(db, state="erro"''',
'''            except Exception as exc:
                db.rollback()                     # MRC-PATCH-0121-COMMIT-BLOCO-D: descarta só o bloco incompleto
                with db:
                    e.put(db, state="erro"''')
,
('                                  fase=f"perfil {pi + 1}/{P} · alvos cobertos {cobertos}/{len(alvo)}")\n                        if time.monotonic() - ultimo_commit >= 2 or pi + 1 == P:   # MRC-PATCH-0121-COMMIT-BLOCO-C\n                            db.commit()\n                            ultimo_commit = time.monotonic()\n',
'                                  fase=f"perfil {pi + 1}/{P} · alvos cobertos {cobertos}/{len(alvo)}")   # MRC-PATCH-0121-COMMIT-BRECHA\n                        if time.monotonic() - ultimo_commit >= 2 or pi + 1 == P:   # MRC-PATCH-0121-COMMIT-BLOCO-C\n                            db.commit()\n                            time.sleep(0.2)    # MRC-PATCH-0121-COMMIT-BRECHA: deixa servidor/vigia gravarem a pausa\n                            ultimo_commit = time.monotonic()\n')]}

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
