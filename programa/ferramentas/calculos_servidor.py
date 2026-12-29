"""Servidor exclusivo do computador local. Fecha a interface sem fechar o trabalhador."""
import contextlib
import gzip
import json
import os
import secrets
import sqlite3
import subprocess
import sys
import threading
import tempfile
import shutil
import hashlib
import time
import webbrowser
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlsplit, parse_qs
from pathlib import Path

try:
    from . import calculos_json as engine, catalogos_mrc as catalogos, projetos_locais as projetos
except ImportError:
    import calculos_json as engine
    import catalogos_mrc as catalogos
    import projetos_locais as projetos
try:
    from . import fila_cruzamento
except ImportError:
    import fila_cruzamento

APP = Path(os.environ.get("MRC_INTERFACE_DIR",str(engine.ROOT/"interface"))).resolve()
PORT = int(os.environ.get("MRC_PORT","8765"))
ORIGIN = f"http://127.0.0.1:{PORT}"
TOKEN = secrets.token_hex(32)
START_LOCK = threading.Lock()
TICKETS = {}
TICKET_LOCK = threading.Lock()

# 0.1.21: presenca da JANELA. O servidor nao se auto-declara aberto para sempre: quem prova
# que o programa esta aberto sao as requisicoes /api/ da interface (incl. /api/ping a cada 8 s).
# Sem janela por UI_TOLERANCIA_S o servidor encerra a si mesmo; os trabalhadores, ao ver o
# batimento parado, gravam a pausa com checkpoint e encerram sozinhos (fechar = fecha tudo).
UI_TOLERANCIA_S = int(os.environ.get("MRC_UI_TOLERANCIA_S", "150"))
_ULTIMA_PRESENCA = [time.time()]
_PRESENCA_LOCK = threading.Lock()

def _presenca():
    with _PRESENCA_LOCK:
        _ULTIMA_PRESENCA[0] = time.time()

def tour_seen():
    return (engine.HOME/"preferencias"/"tutorial-iniciado.v1").is_file()

def mark_tour_seen():
    folder=engine.HOME/"preferencias"
    folder.mkdir(parents=True,exist_ok=True)
    # Idempotent durable marker, independent of the ephemeral WebView2 port.
    with (folder/"tutorial-iniciado.v1").open("a",encoding="utf8") as f:
        f.flush();os.fsync(f.fileno())
    return {"seen":True}

def result_filename(job,status,compressed=False):
    label=f"leva{status['leva']}-{status['total']}" if status.get("kind") in ("perfis","cobertura") else job[:12]
    return "MRC-resultados-"+label+".jsonl"+(".gz" if compressed else "")

def record_filename(job,name):
    if not isinstance(name,str) or not name.strip(): return
    name=Path(name.replace("\\","/")).name[:240]
    with contextlib.closing(engine.connect(engine.job_path(job)/"job.sqlite")) as db,db:
        if not engine.meta(db).get("filename"): engine.put(db,filename=name)

def launch(job):
    folder = engine.job_path(job)
    s = engine.status(job)
    if s.get("kind") == "ideias":
        raise ValueError("formalize as hipóteses em JSON executável antes de iniciar")
    if s["state"] == "concluido":
        return
    if s["state"] == "iniciando" and time.time()-float(s["updated"]) < 10:
        return
    lockdir=engine.HOME/".executor"
    lockdir.mkdir(parents=True,exist_ok=True)
    with engine.worker_lock(lockdir) as free:
        if not free:
            raise ValueError("Já há uma fila pesada ativa; pause ou aguarde a conclusão antes de iniciar outra.")
    with engine.worker_lock(folder) as owned:
        if not owned:
            return
        with contextlib.closing(engine.connect(folder/"job.sqlite")) as db, db:
            engine.put(db,pause="0",state="iniciando",updated=time.time())
    # Release the check lock BEFORE spawning: otherwise the child can lose the race.
    options = {"cwd": str(engine.ROOT), "stdin": subprocess.DEVNULL, "close_fds": True}
    if os.name == "nt":
        options["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        options["start_new_session"] = True
    try:
        with (folder/"worker.log").open("ab") as log:
            cmd = [sys.executable,"--worker",job] if getattr(sys,"frozen",False) else [sys.executable,"-u",str(Path(engine.__file__)),"--worker",job]
            subprocess.Popen(cmd,
                             stdout=log, stderr=log, **options)
    except OSError as e:
        with contextlib.closing(engine.connect(folder/"job.sqlite")) as db, db:
            engine.put(db,state="erro",error=str(e),updated=time.time())
        raise


def pause(job):
    folder = engine.job_path(job)
    s = engine.status(job)
    if s["state"] == "concluido":
        return
    with contextlib.closing(engine.connect(folder/"job.sqlite")) as db, db:
        engine.put(db,pause="1")

def observed(job):
    s = engine.status(job)
    if s["state"] in ("executando","iniciando") and time.time()-float(s["updated"]) > 10:
        # A trava é mais confiável que um PID reaproveitado pelo sistema.
        with engine.worker_lock(engine.job_path(job)) as owned:
            if owned:
                s["state"] = "interrompido"
    return s

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kw):
        super().__init__(*args,directory=str(APP),**kw)

    def translate_path(self,path):
        # O inventário privado é lido da pasta escolhida, nunca incluído no kit público.
        if urlsplit(path).path=="/dados_projetos.js" and os.environ.get("MRC_PROJECT_ROOT"):
            root=Path(os.environ["MRC_PROJECT_ROOT"])
            for relative in ("programa/interface/dados_projetos.js","APP_V3/dados_projetos.js","interface/dados_projetos.js"):
                f=root/relative
                if f.is_file(): return str(f)
        return super().translate_path(path)

    def reply(self,obj,code=200):
        data = json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def safe_host(self):
        return self.headers.get("Host") == f"127.0.0.1:{PORT}"

    def do_GET(self):
        if not self.safe_host():
            self.reply({"erro":"Host inválido"},403); return
        u = urlsplit(self.path)
        q = parse_qs(u.query)
        if not u.path.startswith("/api/"):
            return super().do_GET()
        if u.path == "/api/ping":      # 0.1.21: presenca da janela, sem token
            _presenca()
            self.reply({"ok": True})
            return
        _presenca()                    # qualquer uso da interface prova que o programa esta aberto
        try:
            if u.path == "/api/session":
                self.reply({"token":TOKEN,"instance":os.environ.get("MRC_INSTANCE","")}); return
            authorized = self.headers.get("X-MRC-Token")==TOKEN
            if u.path=="/api/results" and not authorized:
                with TICKET_LOCK:
                    ticket=TICKETS.pop(q.get("ticket",[""])[0],None)
                authorized=bool(ticket and ticket[0]==q.get("id",[""])[0] and ticket[1]>=time.monotonic())
            if not authorized:
                self.reply({"erro":"Sessão inválida"},403); return
            if u.path == "/api/cain-explore":
                import explorar_continuo
                c=explorar_continuo.visible(engine,q["project"][0]);lane=c["lane"]
                if not c["manual_allowed"]:lane.update(enabled=False,can_pause=False,can_resume=False,reason=c["reason"])
                self.reply({**lane,"continuous":{k:v for k,v in c.items() if k!="lane"}});return
            if u.path == "/api/cain-continuous":
                import explorar_continuo
                self.reply(explorar_continuo.visible(engine,q["project"][0]));return
            if u.path == "/api/receitas-rastreio":
                import receitas_rastreio as receitas
                self.reply(receitas.list_all(engine,q["project"][0])); return
            if u.path == "/api/receitas-rastreio/receipt-audit":
                import receitas_rastreio as receitas
                import auditoria_recibos
                # Mesmo controle de sessão da API; consulta explícita, sem executar operadores.
                project_root=receitas.root(engine,q["project"][0])
                if not project_root.is_dir():
                    self.reply({"erro":"Projeto sem catálogo de recibos"},404);return
                import auditoria_evidencia_externa
                native=auditoria_recibos.audit_project(project_root,project_root)
                report=auditoria_evidencia_externa.attach_external(native,project_root,engine.HOME/".auditoria"/"originais",engine.HOME)
                self.reply(report);return
            if u.path == "/api/receitas-rastreio/queue-status":
                import receitas_rastreio as receitas
                self.reply(receitas.queue_status(engine,q["project"][0]));return
            if u.path == "/api/receitas-rastreio/progresso":
                import receitas_rastreio as receitas
                project=q.get("project",["mega"])[0]
                self.reply({"runs":receitas.progress(engine,project)}); return
            if u.path == "/api/progresso-global":
                import receitas_rastreio as receitas
                projects=projetos.list_projects(engine)
                ids=[x["id"] for x in projects]
                runs=[];history_count=0;queues=[]
                for pid in ids:
                    archived=receitas.archive_entries(engine,pid);current={}
                    def current_sha(rid):
                        if rid not in current:
                            f=receitas.root(engine,pid)/"recipes"/(receitas.ident(rid)+".json")
                            current[rid]=receitas.read(f).get("sha256") if f.is_file() and rid not in archived else None
                        return current[rid]
                    for v in receitas.progress(engine,pid):
                        if current_sha(v["recipe_id"])==v.get("recipe_sha256"):runs.append(v)
                        else:history_count+=1
                    queue=receitas.queue_status(engine,pid)
                    if queue.get("state")!="idle":queues.append({**{k:queue.get(k) for k in ("state","total_recipes","finished_recipes","planned_stages","eligible_stages","completed_stages","skipped_stages","percent","scope_percent")},"project":pid})
                jobs=[observed(x["id"]) for x in engine.jobs()]
                self.reply({"runs":runs,"history_count":history_count,"queues":queues,"jobs":[{k:j.get(k) for k in ("id","filename","project","kind","state","total","finished","current_id","samples","updated")} for j in jobs]}); return
            if u.path == "/api/receitas-rastreio/status":
                import receitas_rastreio as receitas
                self.reply(receitas.status(engine,q["project"][0],q["id"][0])); return
            if u.path == "/api/tutorial":
                self.reply({"seen":tour_seen()})
            elif u.path == "/api/jobs":
                self.reply([observed(x["id"]) for x in engine.jobs(q.get("project",[None])[0])])
            elif u.path == "/api/queue":
                project=q["project"][0];projetos.require(engine,project)
                self.reply([observed(x["id"]) for x in engine.queue_rows(project)])
            elif u.path == "/api/audit-duplicates":
                project=q["project"][0]
                projetos.require(engine,project)
                self.reply(engine.audit_duplicates(project))
            elif u.path == "/api/batch-status":
                self.reply(engine.batch_status(q["project"][0]))
            elif u.path == "/api/engine-status":
                self.reply(engine.engine_status())
            elif u.path == "/api/projects":
                self.reply(projetos.list_projects(engine))
            elif u.path == "/api/sources":
                self.reply(projetos.sources(engine,q["project"][0]))
            elif u.path == "/api/research-plan":
                self.reply(engine.autoquest.report(engine,q["project"][0]))
            elif u.path == "/api/cross-all-status":
                project=q["project"][0];projetos.require(engine,project)
                self.reply(fila_cruzamento.status(engine,project))
            elif u.path == "/api/cross-all-report":
                project=q["project"][0];projetos.require(engine,project)
                self.reply(fila_cruzamento.report(engine,project,q["id"][0]))
            elif u.path == "/api/learning":
                project=q["project"][0];projetos.require(engine,project)
                self.reply(engine.aprendizado.summary(engine,project))
            elif u.path == "/api/cognicao":
                import cognicao_mrc as cog, receitas_rastreio as rr
                from auditoria_externa import registered
                project=q["project"][0]
                from calibracao_auditoria import registered as calibration_registered
                self.reply({**cog.summary(rr.root(engine,project)),"external_audits":registered(engine,project),"scientific_calibration":calibration_registered(engine,project)})
            elif u.path == "/api/scientific-calibration":
                import calibracao_auditoria
                project=q["project"][0];projetos.require(engine,project)
                self.reply(calibracao_auditoria.registered(engine,project))
            elif u.path == "/api/external-audits":
                import auditoria_externa as audit
                project=q["project"][0];projetos.require(engine,project)
                if q.get("repeat_key"):self.reply(audit.advisory(engine,project,q["repeat_key"][0]))
                else:self.reply(audit.registered(engine,project))
            elif u.path == "/api/knowledge-recipes":
                import grafo_receitas
                self.reply(grafo_receitas.project_graph(engine,q["project"][0]))
            elif u.path == "/api/knowledge":
                self.reply(projetos.evidence(engine,q["project"][0]))
            elif u.path == "/api/ideas":
                self.reply(catalogos.list_ideas(engine,q["project"][0]))
            elif u.path == "/api/idea-diagnostics":
                job=q["id"][0];self.reply(catalogos.diagnostico_textual(engine,job))
            elif u.path == "/api/library-count":
                project=q["project"][0];projetos.require(engine,project)
                self.reply(catalogos.library_count(engine,project))
            elif u.path == "/api/pesquisar":
                self.reply(catalogos.pesquisar(engine,q["project"][0],q.get("q",[""])[0],int(q.get("cursor",["0"])[0])))
            elif u.path == "/api/evidencias":
                self.reply(catalogos.evidencias(engine,q["project"][0],q["chave"][0]))
            elif u.path == "/api/period-map":
                job=q["id"][0]
                if engine.status(job).get("kind")!="periodos_astrais":raise ValueError("Fila incompatível")
                target=engine.job_path(job)/"mapa_periodos.json"
                self.reply(json.loads(target.read_text(encoding="utf8")))
            elif u.path == "/api/period-summary":
                job=q["id"][0]
                if engine.status(job).get("kind")!="periodos_astrais":raise ValueError("Fila incompatível")
                try:
                    from . import periodos_mega as periodos
                except ImportError:
                    import periodos_mega as periodos
                self.reply(periodos.summary(engine,job))
            elif u.path in ("/api/automatico", "/api/descobertas", "/api/previsao"):
                try:
                    from . import orquestrador, descobertas, previsao_mega
                except ImportError:
                    import orquestrador, descobertas, previsao_mega
                pasta = engine.MEGA_DATA / "automatico"
                def ler(n):
                    p = pasta / n
                    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None
                if u.path == "/api/automatico":
                    self.reply({**orquestrador.status(engine), "padroes": ler("padroes_ultimo.json")})
                elif u.path == "/api/descobertas":
                    if q.get("formato", [""])[0] == "padroes-v1":   # PLANO-MELHORIAS-2026-12-21 (opcional; padrão inalterado)
                        self.reply(descobertas.saida_padrao(engine, int(q.get("limite", ["500"])[0])))
                    else:
                        self.reply(descobertas.listar(engine, int(q.get("limite", ["500"])[0])))
                else:
                    prev = None
                    arq = pasta / "previsoes.jsonl"
                    if arq.is_file():
                        linhas = [l for l in arq.read_text(encoding="utf-8").splitlines() if l.strip()]
                        prev = json.loads(linhas[-1]) if linhas else None
                    self.reply({"ultima_previsao": prev, "placar": ler("placar.json"), "placar_retroativo": ler("placar_retroativo.json"),
                                "portfolio": ler("portfolio.json")})
            elif u.path == "/api/massas-quantico":     # 0.1.22
                p = engine.MEGA_DATA / "automatico/massas_quantico.json"
                self.reply(json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {"hipoteses": {}})
            elif u.path == "/api/ideias-500mil":     # 0.1.25
                try:
                    from . import ideias_500mil as ideias
                except ImportError:
                    import ideias_500mil as ideias
                p = engine.MEGA_DATA / "automatico/ideias_500mil.json"
                if q.get("id"):
                    self.reply(ideias.consultar(engine.MEGA_DATA, q["id"][0]))
                else:
                    self.reply(json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {"resumo": None})
            elif u.path in ("/api/ideias-110", "/api/ideias-110-completo", "/api/inicio-mega", "/api/relatorio-semanal"):     # 0.1.26
                try:
                    from . import ideias_110, orquestrador
                except ImportError:
                    import ideias_110, orquestrador
                if u.path == "/api/ideias-110":
                    n = q.get("n", [""])[0]
                    self.reply(ideias_110.estado(engine)["ideias"].get(n, {}) if n else ideias_110.resumo(engine))
                elif u.path == "/api/ideias-110-completo":
                    self.reply(ideias_110.estado(engine))
                elif u.path == "/api/inicio-mega":
                    self.reply(ideias_110.inicio(engine, orquestrador.status(engine)))
                else:
                    self.reply({"texto": ideias_110.relatorio(engine, forcar=True)})
            elif u.path in ("/api/rastreador", "/api/rastreador-completo"):     # 0.1.27
                try:
                    from . import rastreador
                except ImportError:
                    import rastreador
                self.reply(rastreador.resumo(engine) if u.path == "/api/rastreador" else rastreador.estado(engine))
            elif u.path == "/api/juncao-total":     # 0.1.24
                p = engine.MEGA_DATA / "automatico/juncao_total.json"
                self.reply(json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {"dezenas": {}})
            elif u.path == "/api/coverage-summary":
                job=q["id"][0]
                if engine.status(job).get("kind")!="cobertura":raise ValueError("Fila incompatível")
                try:
                    from . import cobertura_mega as cobertura
                except ImportError:
                    import cobertura_mega as cobertura
                self.reply(cobertura.summary(engine,job))
            elif u.path == "/api/results":
                job = q["id"][0]
                folder = engine.job_path(job)
                s = engine.status(job)
                if not s["finished"]:
                    self.reply({"erro":"Nenhum resultado concluído"},400); return
                compressed=q.get("gzip",["0"])[0]=="1"
                # Exportação em fluxo, sem reexecutar cálculos ou carregar o catálogo na RAM.
                self.send_response(200)
                self.send_header("Content-Type","application/gzip" if compressed else "application/x-ndjson; charset=utf-8")
                self.send_header("Content-Disposition",f'attachment; filename="{result_filename(job,s,compressed)}"')
                self.end_headers()
                def rows():
                    if s.get("kind")=="periodos_astrais":
                        try:
                            from . import periodos_mega as periodos
                        except ImportError:
                            import periodos_mega as periodos
                        yield from periodos.results(engine,job)
                    elif s.get("kind")=="perfis":
                        yield from catalogos.results(engine,int(s["leva"]))
                    elif s.get("kind")=="cobertura":
                        try:
                            from . import cobertura_mega as cobertura
                        except ImportError:
                            import cobertura_mega as cobertura
                        yield from cobertura.results(engine,job)
                        yield cobertura.linha_resumo(engine,job)   # 0.1.27: nunca baixa arquivo vazio
                    else:
                        with contextlib.closing(engine.connect(folder/"job.sqlite")) as db:
                            for row in db.execute("SELECT id,spec,result FROM tasks WHERE result IS NOT NULL ORDER BY id"):
                                yield {"id":row["id"],"calculo":json.loads(row["spec"]),"resultado":json.loads(row["result"])}
                try:
                    with (gzip.GzipFile(fileobj=self.wfile,mode="wb",compresslevel=3,mtime=0) if compressed else contextlib.nullcontext(self.wfile)) as out:
                        for result in rows():out.write((engine.canonical(result)+"\n").encode())
                except (BrokenPipeError,ConnectionResetError):
                    return

            else:
                self.reply({"erro":"Rota inexistente"},404)
        except (ValueError, KeyError, TypeError, OSError, sqlite3.Error) as e:
            print("MRC erro 400 em", self.path.split("?")[0], "->", repr(e), flush=True)   # 0.1.20: motivo no log
            self.reply({"erro":str(e)},400)

    def do_POST(self):
        _presenca()   # 0.1.21: uso da interface = programa aberto
        if not self.safe_host() or self.headers.get("Origin") != ORIGIN or self.headers.get("X-MRC-Token") != TOKEN:
            self.reply({"erro":"Origem ou sessão inválida"},403); return
        try:
            n = int(self.headers.get("Content-Length","0"))
            u = urlsplit(self.path)
            if u.path == "/api/source":
                if not 0<n<=projetos.MAX_FILE: raise ValueError("Fonte vazia ou acima de 64 MiB")
                q=parse_qs(u.query); pid=q["project"][0]; name=q["name"][0]
                projetos.require(engine,pid)
                engine.HOME.mkdir(parents=True,exist_ok=True)
                if shutil.disk_usage(engine.HOME).free<n+engine.RESERVE_BYTES: raise ValueError("Pouco espaço livre")
                fd,temp=tempfile.mkstemp(dir=engine.HOME)
                try:
                    with os.fdopen(fd,"wb") as out:
                        remaining=n
                        while remaining:
                            block=self.rfile.read(min(remaining,1024*1024))
                            if not block: raise ValueError("Envio interrompido")
                            out.write(block); remaining-=len(block)
                    self.reply({"digest":projetos.add_source(engine,pid,name,Path(temp))}); return
                finally: Path(temp).unlink(missing_ok=True)
            if u.path == "/api/import-text":
                if not 0 < n <= catalogos.MAX_TEXT: raise ValueError("TXT vazio ou acima de 3 GiB")
                project = parse_qs(u.query)["project"][0]
                engine.HOME.mkdir(parents=True,exist_ok=True)
                if shutil.disk_usage(engine.HOME).free < n*2 + 256*1024**2:
                    raise ValueError("espaço livre insuficiente para importar e indexar o TXT")
                fd, name = tempfile.mkstemp(dir=engine.HOME,suffix=".upload")
                try:
                    with os.fdopen(fd,"wb") as out:
                        remaining=n
                        while remaining:
                            part=self.rfile.read(min(remaining,1024*1024))
                            if not part: raise ValueError("envio interrompido")
                            out.write(part); remaining-=len(part)
                    job=catalogos.submit_text(engine,project,Path(name))
                    record_filename(job,parse_qs(u.query).get("filename",[""])[0])
                    engine.queue_add(project,job)
                    self.reply({"id":job}); return
                finally:
                    Path(name).unlink(missing_ok=True)
            if not 0 < n <= engine.MAX_BYTES:
                raise ValueError("arquivo acima do limite de 32 MiB ou vazio")
            obj = json.loads(self.rfile.read(n))
            if not isinstance(obj,dict): raise ValueError("corpo JSON deve ser objeto")
            if u.path.startswith("/api/cain-explore/"):
                import explorar_cain
                if set(obj)!={"project"} or n>4096:raise ValueError("Contrato Explorar inválido")
                action=u.path.rsplit("/",1)[-1]
                actions={"start":explorar_cain.start,"pause":explorar_cain.pause,"resume":explorar_cain.resume}
                if action not in actions:raise ValueError("Ação Explorar não suportada")
                import explorar_continuo
                explorar_continuo.manual_permitted(engine,obj["project"])
                self.reply(actions[action](engine,obj["project"]));return
            if u.path.startswith("/api/cain-continuous/"):
                import explorar_continuo
                action=u.path.rsplit("/",1)[-1]
                if n>4096:raise ValueError("Contrato contínuo acima do limite")
                if action=="start":
                    if set(obj)!={"project","cycles"}:raise ValueError("Contrato contínuo inválido")
                    self.reply(explorar_continuo.start(engine,obj["project"],obj["cycles"]));return
                actions={"pause":explorar_continuo.pause,"resume":explorar_continuo.resume,"stop":explorar_continuo.stop}
                if set(obj)!={"project"} or action not in actions:raise ValueError("Ação contínua inválida")
                self.reply(actions[action](engine,obj["project"]));return
            if self.path.startswith("/api/receitas-rastreio/"):
                import receitas_rastreio as receitas
                action=self.path.rsplit("/",1)[-1]
                project=obj.get("project")
                if action=="review-alternatives":
                    import revisao_receitas_035 as review
                    if obj.get("confirm_revision")!="035-aggregate-r1":raise ValueError("Confirme a revisão explícita")
                    self.reply(review.install(engine,project));return
                if action=="queue-start":self.reply(receitas.queue_start(engine,project));return
                if action=="queue-pause":self.reply(receitas.queue_pause(engine,project));return
                if action=="queue-resume":self.reply(receitas.queue_resume(engine,project));return
                if action=="save":self.reply({"recipe":receitas.save(engine,project,obj.get("recipe"))}); return
                if action=="start":self.reply({"run":receitas.start(engine,project,obj.get("recipe_id"),obj.get("combination_ids"))}); return
                if action=="pause":self.reply({"run":receitas.pause(engine,project,obj.get("id"))}); return
                if action=="resume":self.reply({"run":receitas.resume(engine,project,obj.get("id"))}); return
                self.reply({"erro":"Operação de receita desconhecida"},404); return
            if self.path == "/api/cognicao/reconciliar":
                import cognicao_mrc as cog, receitas_rastreio as rr
                project=obj.get("project");directory=rr.root(engine,project)
                if any(x.get("state") in ("running","queued") for x in rr.progress(engine,project)):raise ValueError("Aguarde a varredura ativa")
                self.reply(cog.reconcile(engine,directory));return
            if self.path == "/api/tutorial":
                self.reply(mark_tour_seen())
            elif self.path == "/api/create-project":
                self.reply({"id":projetos.create(engine,obj)})
            elif self.path == "/api/cross-entities":
                job=projetos.prepare_paired(engine,obj["project"],obj["manifesto"],obj["lado_a"],obj["lado_b"]);engine.queue_add(obj["project"],job);self.reply({"id":job})
            elif self.path == "/api/cross-media":
                job=projetos.prepare_media_cross(engine,obj["project"],obj["audio"],obj["video"],obj["offset_s"]);engine.queue_add(obj["project"],job);self.reply({"id":job})
            elif self.path == "/api/cross-project":
                job=projetos.prepare_cross(engine,obj["project"],obj["key"]);engine.queue_add(obj["project"],job);self.reply({"id":job})
            elif self.path == "/api/analyze-project":
                job=projetos.prepare(engine,obj["project"]);engine.queue_add(obj["project"],job);self.reply({"id":job})
            elif self.path == "/api/import":
                job = engine.submit(obj["project"],obj["document"])
                record_filename(job,obj.get("filename"))
                engine.queue_add(obj["project"],job)
                self.reply({"id":job})
            elif self.path == "/api/export-ticket":
                s=engine.status(obj["id"])
                if not s["finished"]: raise ValueError("nenhum resultado concluído")
                ticket=secrets.token_urlsafe(32)
                with TICKET_LOCK:
                    for key in list(TICKETS):
                        if TICKETS[key][1]<time.monotonic(): del TICKETS[key]
                    if len(TICKETS)>=100: raise ValueError("muitos downloads pendentes")
                    TICKETS[ticket]=(s["id"],time.monotonic()+60)
                self.reply({"ticket":ticket})
            elif self.path == "/api/formalizar-lote":
                project=obj["project"];projetos.require(engine,project)
                self.reply(catalogos.formalizar_lote(engine,project,obj.get("cursor",0),obj.get("aplicar",False)))
            elif self.path == "/api/formalizar":
                job=catalogos.formalizar(engine,obj["project"],obj["chave"],obj["document"]);engine.queue_add(obj["project"],job);self.reply({"id":job})
            elif self.path == "/api/research-protocols":
                self.reply(engine.protocolos.prepare(engine,obj["project"],obj.get("independencia_declarada"),obj.get("familia")))
            elif self.path == "/api/research-refresh":
                project=obj["project"];projetos.require(engine,project)
                domains=obj.get("domains")
                if domains is not None and (not isinstance(domains,list) or any(not isinstance(x,str) for x in domains)):raise ValueError("Modalidades inválidas")
                self.reply(engine.autoquest.refresh(engine,project,domains))
            elif self.path == "/api/cross-all":
                project=obj["project"];projetos.require(engine,project)
                self.reply(fila_cruzamento.enqueue(engine,project,obj["id"]))
            elif self.path == "/api/cross-all-cancel":
                project=obj["project"];projetos.require(engine,project)
                self.reply(fila_cruzamento.cancel(engine,project,obj["id"]))
            elif self.path == "/api/learning-refresh":
                project=obj["project"];projetos.require(engine,project)
                count=engine.aprendizado.refresh_project(engine,project)
                self.reply({"amostras_lidas":count,**engine.aprendizado.summary(engine,project)})
            elif self.path == "/api/queue-clear":
                if obj.get("confirmado") is not True: raise ValueError("Confirme os downloads antes de limpar")
                project=obj["project"];projetos.require(engine,project)
                with START_LOCK: count=engine.queue_clear(project)
                self.reply({"cleared":count})
            elif self.path == "/api/pause-batch":
                project=obj["project"]
                projetos.require(engine,project)
                with START_LOCK: requested=engine.pause_batch(project)
                self.reply({"requested":requested})
            elif self.path == "/api/run-batch":
                with START_LOCK:
                    project=obj["project"]
                    projetos.require(engine,project)
                    batch=engine.prepare_batch(project)
                    folder=engine.batch_folder(project)
                    options={"cwd":str(engine.ROOT),"stdin":subprocess.DEVNULL,"close_fds":True}
                    if os.name=="nt": options["creationflags"]=subprocess.DETACHED_PROCESS|subprocess.CREATE_NEW_PROCESS_GROUP
                    else: options["start_new_session"]=True
                    cmd=[sys.executable,"--batch",project] if getattr(sys,"frozen",False) else [sys.executable,"-u",str(Path(engine.__file__)),"--batch",project]
                    try:
                        with (folder/"batch.log").open("ab") as log: subprocess.Popen(cmd,stdout=log,stderr=log,**options)
                    except OSError as exc:
                        engine.write_batch(project,{**batch,"state":"erro","error":str(exc)});raise
                self.reply({"count":len(batch["jobs"])})
            elif self.path == "/api/run":
                with START_LOCK:
                    launch(obj["id"])
                self.reply({"ok":True})
            elif self.path in ("/api/ideias-110-jogos", "/api/ideias-110-ordem", "/api/ideia-escrita", "/api/reconhecer", "/api/buscar-em-tabela"):     # 0.1.26
                try:
                    from . import ideias_110
                except ImportError:
                    import ideias_110
                if self.path == "/api/ideias-110-jogos":
                    self.reply(ideias_110.jogos(engine, obj))
                elif self.path == "/api/ideias-110-ordem":
                    self.reply(ideias_110.ordenar(engine, obj["ordem"]))
                elif self.path == "/api/ideia-escrita":
                    self.reply(ideias_110.ler_ideia(engine, obj["texto"]))
                elif self.path == "/api/reconhecer":
                    self.reply(ideias_110.reconhecer(obj["nome"], obj.get("inicio", "")))
                else:
                    self.reply(ideias_110.buscar_em_tabela(obj["texto"]))
            elif self.path == "/api/automatico-rodar":
                try:
                    from . import orquestrador
                except ImportError:
                    import orquestrador
                self.reply(orquestrador.rodar_agora(engine))
            elif self.path == "/api/pause":
                pause(obj["id"]); self.reply({"ok":True})
            else:
                self.reply({"erro":"Rota inexistente"},404)
        except (ValueError, KeyError, TypeError, OSError, sqlite3.Error) as e:
            print("MRC erro 400 em", self.path.split("?")[0], "->", repr(e), flush=True)   # 0.1.20: motivo no log
            self.reply({"erro":str(e)},400)

def _relancar_trabalhador(project):
    folder = engine.batch_folder(project)
    options = {"cwd": str(engine.ROOT), "stdin": subprocess.DEVNULL, "close_fds": True}
    if os.name == "nt":
        options["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        options["start_new_session"] = True
    cmd = [sys.executable, "--batch", project] if getattr(sys, "frozen", False) else [sys.executable, "-u", str(Path(engine.__file__)), "--batch", project]
    with (folder / "batch.log").open("ab") as log:
        subprocess.Popen(cmd, stdout=log, stderr=log, **options)


_ULTIMA_RETOMADA = {}

def _vigia_retomada_uma_vez():
    """0.1.21: calculo que morreu (executando sem atualizar, motor livre) volta sozinho.

    O teste de vida e a trava: motor livre + job 'executando' sem atualizar = o processo
    morreu sem checkpoint de pausa. O lote em 'aguardando' cujo trabalhador sumiu tambem e
    relancado — ele reavalia a fila e espera ou comeca sozinho. No maximo uma retomada por
    job a cada 10 min para nunca gerar tempestade de processos.
    """
    if not engine.programa_aberto():
        return          # 0.1.21: programa fechado — nada relanca sozinho ("fechei uma e abriu outra")
    lockdir = engine.HOME / ".executor"
    lockdir.mkdir(parents=True, exist_ok=True)
    with engine.worker_lock(lockdir) as livre:
        if not livre:
            return          # o motor esta ocupado de verdade; nada esta preso
    agora = time.time()
    for s in engine.jobs():
        if s["state"] not in ("executando", "iniciando"):
            continue
        if str(s.get("pause")) == "1":
            continue
        if agora - float(s["updated"]) < 90:
            continue
        with engine.worker_lock(engine.job_path(s["id"])) as propria:
            if not propria:
                continue    # trabalhador vivo, so entre checkpoints
        if agora - _ULTIMA_RETOMADA.get(s["id"], 0) < 600:
            continue
        _ULTIMA_RETOMADA[s["id"]] = agora
        try:
            launch(s["id"])
            print("Retomado sozinho:", (s.get("filename") or s["id"][:12]), flush=True)
        except (ValueError, OSError) as exc:
            print("Retomada automatica falhou para", s["id"][:12], "->", repr(exc), flush=True)
    lotes = engine.HOME / ".lotes"
    if not lotes.is_dir():
        return
    for pasta in lotes.iterdir():
        alvo = pasta / "batch.json"
        if not alvo.is_file():
            continue
        try:
            dados = json.loads(alvo.read_text(encoding="utf8"))
        except (OSError, ValueError):
            continue
        if dados.get("state") not in ("iniciando", "aguardando"):
            continue
        if agora - float(dados.get("updated", 0)) < 20:
            continue
        project = dados.get("project")
        if not project:
            continue
        with engine.worker_lock(pasta) as propria:
            if not propria:
                continue
        if agora - _ULTIMA_RETOMADA.get("lote:" + project, 0) < 600:
            continue
        _ULTIMA_RETOMADA["lote:" + project] = agora
        try:
            _relancar_trabalhador(project)
            print("Trabalhador do lote relancado:", project, flush=True)
        except OSError as exc:
            print("Relancamento do lote falhou:", project, "->", repr(exc), flush=True)

def _vigia_retomada():
    while True:
        time.sleep(60)
        try:
            # MRC-PATCH-0121-RETOMA-PAUSA: pausa gravada por vigia atrasada (corrida na reabertura) também volta
            if engine.programa_aberto():
                engine.retomar_fechados()
            _vigia_retomada_uma_vez()
        except Exception as exc:
            print("Vigia de retomada:", repr(exc), flush=True)

def main():
    server = ThreadingHTTPServer(("127.0.0.1",PORT),Handler)
    # Bind before maintenance; another application cannot archive the current list.
    try:
        print("Lista atual limpa na abertura (itens):",engine.archive_settled_queues(),flush=True)
    except (ValueError,OSError,sqlite3.Error) as exc:
        print("Lista preservada; manutenção não concluída:",exc,flush=True)
    # 0.1.20: presença do programa (os cálculos param sozinhos quando ele fecha) e retomada do que parou por isso
    try:
        engine.marcar_aberto()
        print("Retomados após fechamento:", engine.retomar_fechados(), flush=True)
        def _batimento():
            # 0.1.21: vigia de presenca — a janela precisa falar (/api/*, /api/ping) para o
            # servidor continuar. Fechou o programa: servidor encerra, trabalhadores pausam
            # com checkpoint e encerram sozinhos ao ver o batimento parado.
            # MRC-PATCH-0121-BATIMENTO: a janela viva renova o sinal de programa aberto que os
            # trabalhadores vigiam. Sem isto o sinal parava 90 s depois de abrir, a vigia achava que o
            # programa fechou, pausava e derrubava o Pool (era a janela WinError 5 e a leva que nunca andava).
            while True:
                if time.time() - _ULTIMA_PRESENCA[0] > UI_TOLERANCIA_S:
                    print("Nenhuma janela do programa ha %d s — encerrando servidor; execucoes pausam e fecham sozinhas." % UI_TOLERANCIA_S, flush=True)
                    os._exit(0)
                with contextlib.suppress(OSError):
                    engine.marcar_aberto()
                time.sleep(min(10, engine.BATIMENTO_S))
        threading.Thread(target=_batimento, name="mrc-batimento", daemon=True).start()
    except (ValueError, OSError, sqlite3.Error) as exc:
        print("Batimento do programa não iniciado:", exc, flush=True)
    threading.Thread(target=_vigia_retomada, name="mrc-vigia-retomada", daemon=True).start()
    try:
        fila_cruzamento.resume(engine)
    except (ValueError,OSError) as exc:
        print("Fila de cruzamento não retomada:",exc,flush=True)
    # MRC 0.1.19: cruzamento automático em segundo plano (séries do legado, base única, descobertas, previsão, busca)
    try:
        try:
            from . import dados_legado_mega, orquestrador
        except ImportError:
            import dados_legado_mega, orquestrador
        if os.environ.get("MRC_DISABLE_AUTOMATIC") != "1":
            dados_legado_mega.garantir(engine.MEGA_DATA, engine.ROOT)
            orquestrador.iniciar(engine, log=lambda m: print(m, flush=True))
    except Exception as exc:  # não impede o programa de abrir
        print("Cruzamento automático não iniciado:", exc, flush=True)
    print(f"MRC local: {ORIGIN}/index.html | dados: {engine.HOME}",flush=True)
    if "--sem-navegador" not in sys.argv:
        webbrowser.open(ORIGIN+"/index.html")
    server.serve_forever()

if __name__ == "__main__":
    main()
