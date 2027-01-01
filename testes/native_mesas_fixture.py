"""Uses only synthetic local fixtures; no local user data, no workers, no production."""
import subprocess, ast, contextlib, hashlib, importlib.util, json, os, pathlib, shutil, sqlite3, sys, tempfile, threading, time, types
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.request import urlopen,Request
from urllib.error import HTTPError
import numpy as np
from playwright.sync_api import sync_playwright
BASE=pathlib.Path(__file__).resolve().parents[1]
CHECKS=[]
def ck(name,cond):
 assert cond,name
 CHECKS.append(name)
def load(name,p):
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def sh(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def req(port,path,data=None,headers=None):
 h={'Content-Type':'application/json',**(headers or {})}
 try:
  with urlopen(Request(f'http://127.0.0.1:{port}'+path,data=None if data is None else json.dumps(data).encode(),headers=h),timeout=12) as x:return x.status,json.loads(x.read())
 except HTTPError as e:return e.code,json.loads(e.read())
@contextlib.contextmanager
def serve(handler):
 server=ThreadingHTTPServer(('127.0.0.1',0),handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
 try:yield server.server_port
 finally:server.shutdown();server.server_close();thread.join()
def stub(name,**attrs):
 m=types.ModuleType(name);m.__dict__.update(attrs);sys.modules[name]=m;return m
def manifest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix='mrc-native-fixture-',dir=BASE/'testes') as tmp:
 p=pathlib.Path(tmp);r=p/'camp-a';r.mkdir();mf=r/'fontes.csv';mf.write_text('source,sha\nfixture,0\n')
 for n in ('MRC','MRCF'):(r/n).mkdir()
 def write(engine,i,shape=(2,4),dtype='<u2'):
  f=r/engine/f'{i:04d}.npy';np.save(f,np.zeros(shape,dtype=dtype));return f
 f=write('MRC',0);write('MRCF',0)
 cfg={"schema":"campanha-observada/1","campaigns":[{"id":"Fixture-A","directory":str(r),"manifest_sha256":manifest(mf),"engines":{n:{"lots":3,"evaluations_per_lot":2,"shape":[2,4],"descr":"<u2","file_size":f.stat().st_size} for n in ("MRC","MRCF")}}]}
 d=p/'descriptor.json';d.write_text(json.dumps(cfg));o=load('campaign_observer',BASE/'programa/ferramentas/campaign_observer.py')
 clock=[time.time()];ob=o.Observer(d,ttl=0,clock=lambda:clock[0]);row=lambda e='MRC':ob.status(e)['rows'][0]
 ck('disabled-by-default',o.Observer(None).status('MRC')['configured'] is False)
 ck('per-engine count and schema',row()['accepted_lots']==1 and row('MRCF')['accepted_lots']==1)
 ck('snapshot no inferred process',row()['status']=='recent_checkpoint' and not ob.status('MRC')['control_available'])
 before=row()['fingerprint']; ck('refresh-idempotent',row()['fingerprint']==before and row()['accepted_evaluations']==2)
 # Temp files are ignored: only atomically published canonical .npy files count.
 (r/'MRC'/'0001.tmp').write_bytes(b'partial'); ck('temp-not-counted',row()['accepted_lots']==1)
 write('MRC',1);ck('real-forward-change',row()['progress_observed']);ck('same-count-not-new-progress',not row()['progress_observed'])
 # Independent status of the other engine.
 ck('engine-isolation',row('MRCF')['accepted_lots']==1)
 (r/'PAUSA').write_bytes(b'');ck('pause-is-request-not-proof',row()['status']=='pause_requested')
 (r/'PAUSA').unlink();clock[0]+=500;ck('stale-progress',row()['status']=='no_recent_progress')
 # Bad ids, wrong dtype, truncation, symlink and wrong shape all rejected.
 (r/'MRC'/'0003.npy').write_bytes(f.read_bytes());ck('out-of-range-hold',row()['status']=='checkpoint_conflict');(r/'MRC'/'0003.npy').unlink()
 write('MRC',2,dtype='<i2');ck('wrong-dtype',row()['rejected_files']==1);(r/'MRC'/'0002.npy').unlink()
 write('MRC',2,shape=(4,2));ck('wrong-shape',row()['rejected_files']==1);(r/'MRC'/'0002.npy').unlink()
 (r/'MRC'/'0002.npy').write_bytes(b'x');ck('truncated',row()['rejected_files']==1);(r/'MRC'/'0002.npy').unlink()
 
 try:
  (r/'MRC'/'0002.npy').symlink_to(f);ck('symlink',row()['rejected_files']==1);(r/'MRC'/'0002.npy').unlink()
 except OSError:
  if os.name!='nt':raise
  print('Windows runner did not grant symlink creation; this case is not claimed.')
 (r/'MRC'/'00000.npy').write_bytes(f.read_bytes());ck('duplicate-alias',row()['rejected_files']==1);(r/'MRC'/'00000.npy').unlink()
 write('MRC',2);ck('full-lot-only',row()['status']=='checkpoints_complete' and row()['accepted_lots']==3 and not ob.status('MRC')['training_claim'])
 (r/'MRC'/'0002.npy').unlink();ck('regression-raised',row()['status']=='checkpoint_conflict');write('MRC',2)
 # Replacing an existing checkpoint, even with the same count, is a conflict.
 fresh=o.Observer(d,ttl=0);fresh.status('MRC')
 replacement=r/'MRC'/'0001.npy';os.utime(replacement,ns=(replacement.stat().st_atime_ns,replacement.stat().st_mtime_ns+1000000000));ck('same-count-replacement-conflict',fresh.status('MRC')['rows'][0]['status']=='checkpoint_conflict');ck('replacement-hold-persists',fresh.status('MRC')['rows'][0]['status']=='checkpoint_conflict')
 old=mf.read_bytes();mf.write_text('different');ck('manifest-changed-hold',row()['accepted_lots'] is None);mf.write_bytes(old)
 bad=p/'bad.json';bad.write_text('{"schema":"campanha-observada/1","schema":"campanha-observada/1","campaigns":[]}');ck('duplicate-fields',not o.Observer(bad).status('MRC')['configured'])
 # Native MRC Handler, with only unrelated libraries stubbed on isolated fixture.
 web=p/'mrc-web';web.mkdir()
 for n in ['calculos.js','receitas_rastreio.js','app.css','receitas_rastreio.css']:shutil.copyfile(BASE/'programa/interface'/n,web/n)
 native=(BASE/'programa/interface/index.html').read_text(encoding='utf8')
 header=native.split('<header id="topo"',1)[1].split('</header>',1)[0]
 fixture='<!doctype html><html lang="pt-BR"><meta charset="utf-8"><link rel="stylesheet" href="app.css"><link rel="stylesheet" href="receitas_rastreio.css"><body><div id="app"><header id="topo"'+header+'</header><nav id="abas"><button class="bt" onclick="view(\'scan\')">Varredura</button><button class="bt" onclick="view(\'calc\')">Cálculos</button></nav><main id="conteudo"></main><footer id="estado">Fixture sintética de CI · nenhum cálculo real</footer></div><script src="calculos.js"></script><script src="receitas_rastreio.js"></script><script>window.view=(v,p="mega")=>{const h=document.getElementById("conteudo");h.replaceChildren();h.scrollTop=0;if(v==="scan")MRC_RECEITAS.scan(h,{id:p,name:p},()=>{});else MRC_CALCULOS(h,p)};view("scan")</script></body></html>'
 (web/'index.html').write_text(fixture,encoding='utf8')
 os.environ['MRC_INTERFACE_DIR']=str(web);os.environ['MRC_CAMPAIGN_DESCRIPTOR']=str(d)
 stub('calculos_json',ROOT=p,HOME=p,jobs=lambda *a:[],queue_rows=lambda *a:[],engine_status=lambda:{})
 stub('catalogos_mrc');stub('projetos_locais',list_projects=lambda *a:[],require=lambda *a:None);stub('fila_cruzamento',status=lambda *a:{},report=lambda *a:{})
 stub('receitas_rastreio',list_all=lambda *a:{"recipes":[],"runs":[]},queue_status=lambda *a:{"state":"idle"},progress=lambda *a:[])
 m=load('calculos_servidor_candidate',BASE/'programa/ferramentas/calculos_servidor.py')
 with serve(m.Handler) as port:
  m.PORT=port;m.ORIGIN=f'http://127.0.0.1:{port}'
  token=req(port,'/api/session')[1]['token']; head={'X-MRC-Token':token}
  ck('MRC-native-get-authorized',req(port,'/api/campaign-observation?project=mega',headers=head)[1]['rows'][0]['accepted_lots']==3)
  ck('MRC-native-denies-tokenless',req(port,'/api/campaign-observation?project=mega')[0]==403)
  ck('MRC-native-denies-foreign-project',req(port,'/api/campaign-observation?project=other',headers=head)[0]==403)
  ck('MRC-native-denies-host',req(port,'/api/campaign-observation?project=mega',headers={**head,'Host':'evil'})[0]==403)
  ck('MRC-old-jobs-preserved',req(port,'/api/jobs?project=mega',headers=head)==(200,[]))
  if os.environ.get('RUN_REAL_BROWSER')=='1':
   with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-sandbox']); page=b.new_page(viewport={'width':1280,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('console',lambda m:print('BROWSER_CONSOLE',m.type,m.text) if m.type=='error' else None)
    page.on('response',lambda r:print('CAMPAIGN_HTTP',r.status,r.json()) if 'campaign-observation' in r.url else None)
    # Unrelated statistical/legacy dashboards get inert fixture payloads, while the native observer and queue use the actual HTTP Handler.
    def response_for(data):return lambda route:route.fulfill(json=data)
    for endpoint,payload in {'automatico':{'rodando_agora':False,'etapas':{}},'previsao':{},'massas-quantico':{},'juncao-total':{},'ideias-500mil':{},'ideias-110':{'calculadas':0,'vereditos':{},'ideias':[]},'rastreador':{'rodadas':0}}.items():
     page.route('**/api/'+endpoint,response_for(payload))
    page.goto(f'http://127.0.0.1:{port}/index.html')
    panel=page.locator('[data-native-campaign-view]')
    try:panel.get_by_text('Fixture-A · MRC').wait_for(timeout=10000)
    except Exception:
     print('PANEL_HTML',panel.all_text_contents(),'ERRORS',errors);page.screenshot(path=str(BASE/'testes'/'mrc-varredura-fixture.png'));raise
    ck('MRC-native-scan-shows-state',panel.get_by_text('Todos os checkpoints presentes',exact=False).count()==1)
    ck('MRC-native-scan-no-controls',panel.locator('button').count()==1)
    ck('MRC-native-scan-existing-controls',page.locator('#rr-iniciar').count()==1)
    ck('MRC-native-scan-calcular-tudo-preserved',page.locator('#rr-calcular-tudo').count()==1)
    page.screenshot(path=str(BASE/'testes'/'mrc-varredura-fixture.png'))
    page.evaluate('view("calc")')
    try:panel.get_by_text('Fixture-A · MRC').wait_for(timeout=10000)
    except Exception:
     print('CALC_PANEL',panel.all_text_contents(),'ERRORS',errors);page.screenshot(path=str(BASE/'testes'/'mrc-calculos-fixture.png'));raise
    ck('MRC-native-calculos-shows-checkpoints',panel.locator('progress').get_attribute('value')=='3')
    ck('MRC-native-calculos-existing-controls',page.locator('#pj-importar-padroes').count()==1)
    page.screenshot(path=str(BASE/'testes'/'mrc-calculos-fixture.png'))
    page.evaluate('view("calc","civil")');ck('MRC-native-other-project-no-campaign',panel.count()==0)
    ck('MRC-browser-no-page-errors',not errors);b.close()

 print(json.dumps({'checks':len(CHECKS),'tests':CHECKS,'browser':os.environ.get('RUN_REAL_BROWSER')=='1','fixtures_only':True},ensure_ascii=False))
