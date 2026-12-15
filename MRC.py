"""Entrada do aplicativo desktop. Nunca abre navegador externo como fallback."""
import argparse
import contextlib
import ctypes
import json
import os
import shutil
import sys
import tempfile
import threading
import traceback
from pathlib import Path

VERSION = "0.1.1"
BUNDLE = Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent))
STATE = Path(os.environ.get("LOCALAPPDATA",str(Path.home()/".local/share")))/"MRC"
CONFIG = STATE/"desktop.json"
MUTEX = "MRC.Desktop.Active.v1"
MUTEX_HANDLE = None


def popup(text,title="MRC",flags=0x10):
    if os.name=="nt":
        return ctypes.windll.user32.MessageBoxW(None,str(text),title,flags)
    print(text,file=sys.stderr)
    return 0


def register_mutex():
    global MUTEX_HANDLE
    if os.name=="nt":
        create=ctypes.windll.kernel32.CreateMutexW
        create.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_wchar_p]
        create.restype=ctypes.c_void_p
        MUTEX_HANDLE=create(None,False,MUTEX)
        if not MUTEX_HANDLE: raise OSError("Não foi possível criar a trava do aplicativo.")
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("DouglasCorrêaCavasso.MRC.Desktop")


def check_runtime():
    import winreg
    key=r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_32KEY,winreg.KEY_WOW64_64KEY):
            try:
                with winreg.OpenKey(hive,key,0,winreg.KEY_READ|view) as reg:
                    v=winreg.QueryValueEx(reg,"pv")[0]
                    if v and v!="0.0.0.0": return True
            except OSError: pass
    return False


def choose_existing():
    from tkinter import Tk, filedialog
    root=Tk(); root.withdraw()
    try:
        value=filedialog.askdirectory(title="Selecione a pasta original do MRC (contém MEGA_REAL)")
    finally: root.destroy()
    if not value: return None
    path=Path(value).resolve()
    if not (path/"MEGA_REAL"/"entradas"/"real"/"sorteios.csv").is_file():
        raise ValueError("A pasta não contém MEGA_REAL/entradas/real/sorteios.csv.")
    return path


def configure(root=None,reselect=False,noninteractive=False):
    STATE.mkdir(parents=True,exist_ok=True)
    if root:
        project=Path(root).resolve()
        if not (project/"MEGA_REAL"/"entradas"/"real"/"sorteios.csv").is_file():
            raise ValueError("Projeto escolhido não contém a base histórica.")
    elif os.environ.get("MRC_PROJECT_ROOT") and not reselect:
        project=Path(os.environ["MRC_PROJECT_ROOT"]).resolve()
    elif CONFIG.exists() and not reselect:
        project=Path(json.loads(CONFIG.read_text(encoding="utf-8"))["project_root"])
        if not (project/"MEGA_REAL"/"entradas"/"real"/"sorteios.csv").is_file():
            raise ValueError("A pasta vinculada está indisponível. Use o atalho Vincular projeto existente.")
    elif not getattr(sys,"frozen",False) and not reselect:
        project=BUNDLE
    else:
        project=None
        if not noninteractive:
            answer=popup("Você já possui resultados e filas do MRC?\nSim: vincular a pasta original sem copiar ou sobrescrever.\nNão: criar uma área local nova.\nCancelar: sair.","MRC — dados do projeto",0x23)
            if answer==2: raise SystemExit(0)
            if answer==6:
                project=choose_existing()
                if project is None: raise SystemExit(0)
        if project is None:
            project=STATE/"workspace"
            target=project/"MEGA_REAL"/"entradas"/"real"/"sorteios.csv"
            target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():
                seed=BUNDLE/"seed"/"sorteios.csv"
                if not seed.exists(): seed=BUNDLE/"MEGA_REAL"/"entradas"/"real"/"sorteios.csv"
                with seed.open("rb") as src,target.open("xb") as dst:
                    shutil.copyfileobj(src,dst)
    if not (project/"MEGA_REAL"/"entradas"/"real"/"sorteios.csv").is_file():
        raise ValueError("Base do projeto indisponível; não será substituída automaticamente.")
    os.environ["MRC_PROJECT_ROOT"]=str(project)
    os.environ["MRC_MEGA_DATA"]=str(project/"MEGA_REAL")
    tmp=CONFIG.with_suffix(".tmp")
    tmp.write_text(json.dumps({"schema":1,"project_root":str(project)},ensure_ascii=False),encoding="utf-8")
    tmp.replace(CONFIG)
    return project


def self_test(out):
    from ferramentas import calculos_json as e
    # Teste isolado sem usar os bancos do usuário.
    with tempfile.TemporaryDirectory() as td:
        e.HOME=Path(td)
        job=e.submit("smoke",{"versao":1,"recursos":"cpu","calculos":[{"operacao":"binomial","n":2,"p":.5,"minimo":1}]})
        e.process(job)
        assert e.status(job)["state"]=="concluido"
        assert abs(e.exact({"operacao":"binomial","n":2,"p":.5,"minimo":1})["probabilidade_teorica"]-.75)<1e-10
        from ferramentas import catalogos_mrc as c, mrc_duas_levas as l
        assert c.manifest(3)["total"]==5000000
        assert l.TOTAL==1000000
        test=e.exact({"operacao":"padrao_condicional","serie":[0,1]*60,"corte":60,"janela":30,"ordem":2,"regularizacao":3})
        assert test["teste"]["ganho_brier"]>0
        assert (BUNDLE/"seed"/"sorteios.csv").is_file() or (BUNDLE/"MEGA_REAL"/"entradas"/"real"/"sorteios.csv").is_file()
        assert (BUNDLE/"APP_V3"/"index.html").is_file()
        assert (BUNDLE/"APP_V3"/"calculos.js").is_file()
    Path(out).write_text(json.dumps({"version":VERSION,"status":"ok","scope":"CPU, imports, assets; no GUI"}),encoding="utf-8")


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--worker")
    ap.add_argument("--self-test")
    ap.add_argument("--workspace")
    ap.add_argument("--selecionar-projeto",action="store_true")
    args=ap.parse_args()
    if args.self_test:
        self_test(args.self_test); return
    if args.worker:
        register_mutex()
        # O trabalhador recebe a pasta escolhida pelo processo pai.
        from ferramentas import calculos_json as e
        log=e.job_path(args.worker)/"desktop-worker.log"
        with log.open("a",encoding="utf-8") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            try: e.process(args.worker)
            except Exception:
                traceback.print_exc(file=f); raise
        return
    register_mutex()
    project=configure(args.workspace,args.selecionar_projeto)
    if os.name=="nt" and not check_runtime():
        raise RuntimeError("Microsoft Edge WebView2 Runtime não encontrado. Instale o runtime oficial Microsoft e reabra o MRC.")
    from ferramentas import calculos_servidor as server
    import webview
    # Não inicia uma segunda API se já houver uma usando a porta.
    http=server.ThreadingHTTPServer(("127.0.0.1",server.PORT),server.Handler)
    t=threading.Thread(target=http.serve_forever,daemon=True); t.start()
    try:
        if "ALLOW_DOWNLOADS" in webview.settings: webview.settings["ALLOW_DOWNLOADS"]=True
        webview.create_window(f"MRC — Laboratório de Padrões | {VERSION}",server.ORIGIN+"/index.html",width=1250,height=850,min_size=(840,600))
        webview.start(gui="edgechromium",private_mode=False,storage_path=str(STATE/"webview"))
    finally:
        http.shutdown(); http.server_close(); t.join(timeout=5)


if __name__=="__main__":
    try: main()
    except Exception as exc:
        STATE.mkdir(parents=True,exist_ok=True)
        with (STATE/"desktop-error.log").open("a",encoding="utf-8") as log: traceback.print_exc(file=log)
        if "--worker" not in sys.argv and "--self-test" not in sys.argv:
            popup(f"{exc}\n\nDiagnóstico: {STATE/'desktop-error.log'}")
        raise SystemExit(1)
