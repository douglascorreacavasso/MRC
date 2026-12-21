"""Motor interno: servidor local ou trabalhador independente, sem navegador."""
import argparse
import contextlib
import ctypes
import os
import sys
import traceback
import calculos_json as engine
import calculos_servidor as server
import catalogos_mrc
import mrc_duas_levas

def main():
    ap=argparse.ArgumentParser()
    group=ap.add_mutually_exclusive_group()
    group.add_argument("--worker");group.add_argument("--batch")
    args=ap.parse_args()
    handle=None
    if os.name=="nt":
        create=ctypes.windll.kernel32.CreateMutexW
        create.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_wchar_p]
        create.restype=ctypes.c_void_p
        handle=create(None,False,"MRC.Desktop.Active.v1")
        if not handle: raise OSError("Trava de atualização indisponível")
    try:
        engine.HOME.mkdir(parents=True,exist_ok=True)
        path=engine.job_path(args.worker)/"desktop-worker.log" if args.worker else engine.batch_folder(args.batch)/"desktop-batch.log" if args.batch else engine.HOME/"desktop-server.log"
        with path.open("a",encoding="utf8") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            try:
                if args.worker:
                    engine.vigiar_programa(job=args.worker)      # 0.1.20: só calcula com o programa aberto
                    engine.process(args.worker)
                elif args.batch:
                    engine.vigiar_programa(project=args.batch)
                    engine.process_batch(args.batch)
                else:
                    sys.argv.append("--sem-navegador")
                    server.main()
            except Exception:
                traceback.print_exc(file=f)
                raise
    finally:
        if handle:
            close=ctypes.windll.kernel32.CloseHandle
            close.argtypes=[ctypes.c_void_p]
            close(handle)

if __name__=="__main__":
    # 0.1.20: motor empacotado sem console (--noconsole); stdout/stderr vazios viram nulos para nada quebrar,
    # inclusive nos processos da cobertura (antes cada um abria uma janela "MrcBackend.exe").
    if sys.stdout is None: sys.stdout=open(os.devnull,"w",encoding="utf8")
    if sys.stderr is None: sys.stderr=open(os.devnull,"w",encoding="utf8")
    import multiprocessing
    # MRC-PATCH-0121-FILHO-ORFAO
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
    main()
