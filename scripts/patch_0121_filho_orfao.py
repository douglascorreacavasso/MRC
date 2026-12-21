"""MRC 0.1.21 — corrige 'Unhandled exception in script mrc_backend: [WinError 5] Acesso negado'.

Causa: o trabalhador (MrcBackend.exe --worker/--batch) abre um Pool "spawn". Quando o programa
fecha, a vigia chama os._exit(0) (ou a leva faz pool.terminate()) enquanto um processo-filho
ainda está nascendo. O filho tenta copiar o cano do pai (DuplicateHandle) com o pai já morto
-> PermissionError WinError 5 -> como o exe é --noconsole, o PyInstaller mostra a janela de erro.

Correção (duas camadas):
 1) mrc_backend.py: filho de multiprocessing cujo pai sumiu sai quieto (sem janela).
 2) calculos_json.py: antes do os._exit da vigia, encerra os filhos do Pool (nada órfão).

Uso: python patch_0121_filho_orfao.py --status | --dry-run | --apply | --rollback
"""
import argparse, ast, pathlib, shutil, sys, time

SENT = "# MRC-PATCH-0121-FILHO-ORFAO"
RAIZ = pathlib.Path(__file__).resolve().parent.parent / "programa" / "ferramentas"

EDICOES = {
    "mrc_backend.py": [(
'''    import multiprocessing
    multiprocessing.freeze_support()   # 0.1.18: a leva de cobertura usa processos (PyInstaller exige isto primeiro)
    main()''',
'''    import multiprocessing
    ''' + SENT + '''
    # Filho do Pool cujo pai já fechou (programa fechado / pausa) não consegue copiar o cano do pai
    # (PermissionError WinError 5 em reduction.duplicate). Antes virava a janela "Unhandled exception";
    # agora o filho órfão só sai, em silêncio.
    _filho_mp = "--multiprocessing-fork" in sys.argv or (len(sys.argv) >= 2 and sys.argv[-2] == "-c"
                                                        and sys.argv[-1].startswith("from multiprocessing"))
    try:
        multiprocessing.freeze_support()   # 0.1.18: a leva de cobertura usa processos (PyInstaller exige isto primeiro)
    except (OSError, EOFError, ValueError):
        if _filho_mp:
            os._exit(0)
        raise
    if _filho_mp:
        os._exit(0)   # filho de multiprocessing nunca segue para main() (não abre servidor/trava)
    main()'''
    )],
    "calculos_json.py": [(
'''                except Exception as exc:          # nunca derruba o cálculo por causa da vigia
                    print("vigia: pausa não registrada:", exc, flush=True)
                os._exit(0)''',
'''                except Exception as exc:          # nunca derruba o cálculo por causa da vigia
                    print("vigia: pausa não registrada:", exc, flush=True)
                ''' + SENT + '''
                try:                              # encerra os filhos do Pool antes de sair (nenhum fica órfão)
                    import multiprocessing as _mp
                    for _p in _mp.active_children():
                        try:
                            _p.terminate()
                        except Exception:
                            pass
                    for _p in _mp.active_children():
                        _p.join(2)
                except Exception:
                    pass
                os._exit(0)'''
    ), (
'''            with contextlib.closing(connect(job_path(s["id"]) / "job.sqlite")) as db, db:
                put(db, pause="0", pausa_motivo="", updated=time.time())
            n += 1
''',
'''            with contextlib.closing(connect(job_path(s["id"]) / "job.sqlite")) as db, db:
                put(db, pause="0", pausa_motivo="", updated=time.time())
            n += 1
    # MRC-PATCH-0121-RETOMAR-LOTES: lotes pausados pelo fechamento voltam a andar (a função tinha perdido isto e o return)
    lotes = HOME / ".lotes"
    if lotes.is_dir():
        for marca in lotes.glob("*/pausado_por_fechamento"):
            (marca.parent / "pause.request").unlink(missing_ok=True)
            marca.unlink(missing_ok=True)
            n += 1
    return n
'''
    )],
    "calculos_servidor.py": [(
'''            time.sleep(15)
            while True:
                if time.time() - _ULTIMA_PRESENCA[0] > UI_TOLERANCIA_S:
                    print("Nenhuma janela do programa ha %d s — encerrando servidor; execucoes pausam e fecham sozinhas." % UI_TOLERANCIA_S, flush=True)
                    os._exit(0)
                time.sleep(10)''',
'''            # MRC-PATCH-0121-BATIMENTO: a janela viva renova o sinal de programa aberto que os
            # trabalhadores vigiam. Sem isto o sinal parava 90 s depois de abrir, a vigia achava que o
            # programa fechou, pausava e derrubava o Pool (era a janela WinError 5 e a leva que nunca andava).
            while True:
                if time.time() - _ULTIMA_PRESENCA[0] > UI_TOLERANCIA_S:
                    print("Nenhuma janela do programa ha %d s — encerrando servidor; execucoes pausam e fecham sozinhas." % UI_TOLERANCIA_S, flush=True)
                    os._exit(0)
                with contextlib.suppress(OSError):
                    engine.marcar_aberto()
                time.sleep(min(10, engine.BATIMENTO_S))'''
    ), (
'''def _vigia_retomada():
    while True:
        time.sleep(60)
        try:
            _vigia_retomada_uma_vez()''',
'''def _vigia_retomada():
    while True:
        time.sleep(60)
        try:
            # MRC-PATCH-0121-RETOMA-PAUSA: pausa gravada por vigia atrasada (corrida na reabertura) também volta
            if engine.programa_aberto():
                engine.retomar_fechados()
            _vigia_retomada_uma_vez()'''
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
