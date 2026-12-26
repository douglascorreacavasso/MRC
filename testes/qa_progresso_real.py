"""Actual candidate engine HTTP and real browser UI. No production profile and no orchestrator."""
import sys,os,copy,json,pathlib,threading,time,urllib.request,urllib.error,uuid,shutil
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parent.parent
qa=root/('qa-progress-'+uuid.uuid4().hex[:8]);qa.mkdir()
src=root/'programa/ferramentas';sys.path.insert(0,str(src))
data=qa/'synthetic-data';(data/'entradas/real/legado').mkdir(parents=True)
(data/'entradas/real/sorteios.csv').write_text('concurso;d1;d2;d3;d4;d5;d6\n1;1;2;3;4;5;6\n2;7;8;9;10;11;12\n3;1;2;3;4;5;6\n4;7;8;9;10;11;12\n',encoding='utf8')
ui=qa/'ui';shutil.copytree(root/'programa/interface',ui)
logo=pathlib.Path(os.environ.get('MRC_QA_ICON',str(root/'programa/interface/mrc-logo.png')))
if logo.is_file():shutil.copy2(logo,ui/'mrc-logo.png')
(ui/'dados_projetos.js').write_text('// fixture: private prototype inventory omitted',encoding='utf8')
os.environ.update(LOCALAPPDATA=str(qa/'isolated-profile'),MRC_PROGRAM_ROOT=str(root/'programa'),MRC_MEGA_DATA=str(data),MRC_INTERFACE_DIR=str(ui))
import calculos_servidor as srv
import receitas_rastreio as rr
http=ThreadingHTTPServer(('127.0.0.1',0),srv.Handler);srv.PORT=http.server_port;srv.ORIGIN=f'http://127.0.0.1:{http.server_port}'
threading.Thread(target=http.serve_forever,daemon=True).start()
checks={};errors=[];shots=[]
def ck(k,v):
    checks[k]=bool(v);assert v,k
def request(path,body=None,token=True):
    h={'Origin':srv.ORIGIN}
    if token:h['X-MRC-Token']=srv.TOKEN
    if body is not None:h['Content-Type']='application/json'
    req=urllib.request.Request(srv.ORIGIN+path,headers=h,data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(req,timeout=8) as f:return f.status,json.load(f)
    except urllib.error.HTTPError as ex:return ex.code,json.load(ex)
base='/api/receitas-rastreio'
def call(s,b=None):
    code,result=request(base+s,b)
    assert code==200,(code,result)
    return result
def summary(runid):
    return next(x for x in call('/progresso?project=mega')['runs'] if x['id']==runid)
def await_state(runid,state):
    end=time.monotonic()+12
    while time.monotonic()<end:
        x=summary(runid)
        if x['state']==state:return x
        time.sleep(.05)
    raise RuntimeError(f'state {state} not seen')
def shot(page,name):
    page.screenshot(path=qa/name,animations='disabled');shots.append(name)
# Gate only the isolated test fixture. Every recorded calculation executes the native exact engine.
native_exact=srv.engine.exact
gates=[threading.Event() for _ in range(4)];entered=[threading.Event() for _ in gates];counts=[]
def gated(t):
    n=len(counts);counts.append(t['nome'])
    if n<len(gates):
        entered[n].set()
        if not gates[n].wait(35):raise TimeoutError('fixture gate timeout')
    return native_exact(t)
srv.engine.exact=gated
try:
    ck('progress endpoint requires token',request(base+'/progresso?project=mega',token=False)[0]==403)
    ck('global endpoint requires token',request('/api/progresso-global',token=False)[0]==403)
    r=copy.deepcopy(rr.DEFAULT);r['id']='fixture-meter';r['name']='QA contadores reais';r['combinations']=[{'id':'one','title':'Controle','description':'Teste sintético'}]
    task=lambda label:{'operacao':'binomial','nome':label,'n':10,'minimo':3,'p':.2}
    r['stages']=[{'id':'alpha','title':'Etapa alfa nativa','description':'Dois cálculos sintéticos','operator':'calculo_declarativo','calculations':{'one':[task('A1'),task('A2')]}},
                 {'id':'beta','title':'Etapa beta nativa','description':'Dois cálculos sintéticos','operator':'calculo_declarativo','calculations':{'one':[task('B1'),task('B2')]}}]
    call('/save',{'project':'mega','recipe':r})
    b=copy.deepcopy(r);b['id']='fixture-blocked';b['name']='QA bloqueio honesto';b['stages']=[{'id':'missing','title':'Etapa sem operador','operator':'manual','description':'Bloqueio esperado'}]
    call('/save',{'project':'mega','recipe':b})
    ck('isolated tutorial acknowledged',request('/api/tutorial',{})[0]==200)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True,args=['--disable-background-networking','--no-first-run','--disable-gpu','--renderer-process-limit=2'])
        ctx=browser.new_context(viewport={'width':1366,'height':850},reduced_motion='reduce')
        ctx.route('**/*',lambda route:route.continue_() if route.request.url.startswith(srv.ORIGIN+'/') else route.abort())
        page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.goto(srv.ORIGIN)
        page.locator('#inicio').wait_for(state='visible',timeout=20000)
        page.wait_for_function("document.querySelector('.inicio-topo .rr-global-label')?.textContent.includes('Nenhum cálculo ativo')",timeout=15000)
        ck('home real idle',page.locator('.inicio-topo .rr-global-progress progress').is_hidden())
        shot(page,'01-inicio-ocioso.png')
        page.locator('[data-modo="projetos"]').click();page.locator('#pj-mega').click();page.locator('#abas [data-tela="varredura"]').click()
        page.locator('#rr-hipotese-run').wait_for(state='visible')
        # External (API) start, not initiated by scan UI; should be adopted automatically.
        run=call('/start',{'project':'mega','recipe_id':'fixture-meter','combination_ids':['one']})['run'];runid=run['id']
        ck('actual dispatch and gate',entered[0].wait(5))
        z=summary(runid);ck('zero completed stage and actual calculations',z['stage_percent']==0 and z['current_calculations']=={'completed':0,'total':2,'percent':0.})
        page.wait_for_function("document.querySelector('#conteudo')?.innerText.includes('Cálculos da etapa: 0 / 2 (0%)')",timeout=15000)
        ck('external active adopted by scan','Etapa alfa nativa' in page.locator('#conteudo').inner_text())
        page.wait_for_function("document.querySelector('#topo .rr-global-label')?.textContent.includes('Cálculos da etapa 0/2 (0%)')",timeout=12000)
        shot(page,'02-progresso-zero.png')
        gates[0].set();ck('first native finished then second entered',entered[1].wait(5))
        x=summary(runid);ck('exact intermediate task count',x['current_calculations']['completed']==1 and x['current_calculations']['percent']==50 and x['stage_percent']==0)
        page.wait_for_function("document.querySelector('#conteudo')?.innerText.includes('Cálculos da etapa: 1 / 2 (50%)')",timeout=12000)
        page.wait_for_function("document.querySelector('#topo .rr-global-label')?.textContent.includes('Cálculos da etapa 1/2 (50%)')",timeout=12000)
        shot(page,'03-progresso-real-50.png')
        page.set_viewport_size({'width':1024,'height':768});page.wait_for_timeout(250)
        ck('visible header percentage text at compact size','50%' in page.locator('#topo .rr-global-label').inner_text() and page.locator('#topo .rr-global-progress').is_visible());shot(page,'04-progresso-1024.png')
        page.set_viewport_size({'width':880,'height':700});page.wait_for_timeout(250);ck('compact 880 header percentage visible',page.locator('#topo .rr-global-progress').is_visible() and '50%' in page.locator('#topo .rr-global-label').inner_text());shot(page,'04b-progresso-880.png')
        page.set_viewport_size({'width':1366,'height':850})
        call('/pause',{'project':'mega','id':runid});gates[1].set()
        paused=await_state(runid,'paused');ck('pause after confirmed stage',paused['completed_stages']==1 and paused['stage_percent']==50 and paused['declarative_calculations']['completed']==2)
        page.wait_for_function("document.querySelector('#conteudo')?.innerText.includes('Pausado') && document.querySelector('#rr-retomar')?.disabled===false",timeout=12000);shot(page,'05-pausado.png')
        call('/resume',{'project':'mega','id':runid});ck('resume starts second native stage',entered[2].wait(5))
        ck('second stage starts zero at 50 stage pct',summary(runid)['current_calculations']['completed']==0 and summary(runid)['stage_percent']==50)
        gates[2].set();ck('third native finished',entered[3].wait(5));gates[3].set()
        final=await_state(runid,'complete');ck('complete certified 100%',final['stage_percent']==100 and final['declarative_calculations']['completed']==4 and final['declarative_calculations']['total']==4)
        detail=call('/status?project=mega&id='+runid);ck('actual four calculations with two hashed receipts',len(counts)==4 and sum(x['count'] for x in detail['receipts'])==4 and all(x['receipt_sha256'] for x in detail['receipts']))
        page.wait_for_function("document.querySelector('#conteudo')?.innerText.includes('Etapas 2 / 2 (100%)')",timeout=12000);shot(page,'06-concluido-100.png')
        run2=call('/start',{'project':'mega','recipe_id':'fixture-blocked','combination_ids':['one']})['run'];rid2=run2['id']
        blocked=await_state(rid2,'blocked');ck('manual blocked no fabricated work',blocked['stage_percent']==0 and blocked['declarative_calculations']['completed']==0 and blocked['current_calculations'] is None)
        page.get_by_role('button',name='QA bloqueio honesto · Bloqueado',exact=False).wait_for(timeout=12000)
        page.get_by_role('button',name='QA bloqueio honesto · Bloqueado',exact=False).click()
        page.wait_for_function("document.querySelector('#conteudo')?.innerText.includes('Etapas 0 / 1 (0%)')",timeout=12000)
        page.wait_for_function("document.querySelector('#topo .rr-global-label')?.textContent.includes('Nenhum cálculo ativo')",timeout=12000)
        ck('blocked visible and global no false animation',page.locator('#topo .rr-global-progress progress').is_hidden() and page.locator('#rr-retomar').is_disabled())
        shot(page,'07-bloqueado.png')
        ck('light summaries exclude heavy snapshots',all('recipe_snapshot' not in x and 'receipts' not in x for x in call('/progresso?project=mega')['runs']))
        ck('no JS errors',not errors);ctx.close();browser.close()
finally:
    for g in gates:g.set()
    http.shutdown();http.server_close()
    (qa/'proof.json').write_text(json.dumps({'checks':checks,'passed':sum(checks.values()),'total':len(checks),'errors':errors,'screenshots':shots,'scope':'actual candidate handler + native exact engine + real Edge UI in isolated synthetic profile; event gates QA only; no orchestrator; no production changes'},ensure_ascii=False,indent=2),encoding='utf8')
    print('QA:'+str(qa),flush=True);print(json.dumps(checks,ensure_ascii=False),flush=True)
