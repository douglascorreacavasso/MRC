"""Actual candidate engine HTTP and real browser UI. No production profile and no orchestrator."""
import sys,os,copy,json,pathlib,threading,time,urllib.request,urllib.error,uuid,shutil
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parent.parent
qa=root/('qa-catalog-'+uuid.uuid4().hex[:8]);qa.mkdir()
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
try:
    def recipe(i, manual=False, two=False):
        r=copy.deepcopy(rr.DEFAULT)
        r['id']=f'fixture-{i:02d}';r['name']=f'QA Receita {i:02d}'
        r['combinations']=[{'id':'one','title':'Controle','description':'Sintético'}]
        if two:r['combinations'].append({'id':'two','title':'Segundo controle','description':'Sintético'})
        r['stages']=[{'id':'measure','title':'Medida nativa','description':'Controle sintético','operator':'calculo_declarativo','calculations':{k['id']:[{'operacao':'binomial','nome':'controle','n':10,'minimo':3,'p':.2}] for k in r['combinations']}}]
        if manual:r['stages'].append({'id':'missing','title':'Etapa sem operador','operator':'manual','description':'Bloqueio esperado'})
        return r
    for i in range(1,33):call('/save',{'project':'mega','recipe':recipe(i,manual=i==2,two=i==4)})
    def run(i,combos=['one'],state='complete'):
        r=call('/start',{'project':'mega','recipe_id':f'fixture-{i:02d}','combination_ids':combos})['run']
        return await_state(r['id'],state)
    r1=run(1);r2=run(2,state='blocked');run(3);call('/save',{'project':'mega','recipe':recipe(3)});r4=run(4)
    data0=call('?project=mega');ck('33 unique registered recipes',len(data0['recipes'])==33 and len({x['id'] for x in data0['recipes']})==33)
    ck('native exact completed and blocked receipts',r1['declarative_calculations']['completed']==1 and r2['completed_stages']==1 and r2['total_stages']==2)
    ck('old snapshot plus current partial run present',len(data0['runs'])==4 and r4['state']=='complete')
    ck('isolated tutorial acknowledged',request('/api/tutorial',{})[0]==200)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True,args=['--disable-background-networking','--no-first-run','--disable-gpu','--renderer-process-limit=2'])
        ctx=browser.new_context(viewport={'width':1366,'height':850},reduced_motion='reduce')
        ctx.route('**/*',lambda route:route.continue_() if route.request.url.startswith(srv.ORIGIN+'/') else route.abort())
        page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.goto(srv.ORIGIN)
        page.locator('#inicio').wait_for(state='visible',timeout=20000)
        page.locator('[data-modo="projetos"]').click();page.locator('#pj-mega').click();page.locator('#abas [data-tela="varredura"]').click()
        cards=page.locator('.rr-catalog-list .rr-catalog-item')
        page.wait_for_function("document.querySelectorAll('.rr-catalog-list .rr-catalog-item').length===33",timeout=20000)
        ck('33 unique visible catalog rows',cards.count()==33)
        ck('1 of 33 correctly displayed',page.locator('.rr-catalog-title').inner_text().startswith('1 / 33 receitas concluídas'))
        ck('aggregate is 3%, not 100%',page.locator('.rr-catalog-pct').inner_text()=='3%')
        item=lambda i:page.locator(f'.rr-catalog-list [data-recipe-id="fixture-{i:02d}"]')
        ck('current complete card 100%',item(1).get_attribute('data-state')=='complete' and '100%' in item(1).inner_text())
        ck('blocked card 50%',item(2).get_attribute('data-state')=='blocked' and '50%' in item(2).inner_text())
        ck('old completion excluded from current version',item(3).get_attribute('data-state')=='not_started' and 'versão anterior' in item(3).inner_text())
        ck('partial combinations not complete',item(4).get_attribute('data-state')=='partial' and '1 / 2' in item(4).inner_text())
        ck('blocked status and reasons visible',item(2).locator('.rr-catalog-reason').count()==1)
        shot(page,'01-catalogo-33.png')
        item(2).click()
        page.wait_for_function("document.querySelector('.rr-selected-title')?.textContent.includes('QA Receita 02')",timeout=12000)
        ck('selected execution labeled by name',page.locator('.rr-selected-title').inner_text().startswith('Execução: QA Receita 02'))
        ck('history separate and collapsed',not page.locator('details.rr-legacy').first.get_attribute('open'))
        page.locator('details.rr-legacy').first.locator('summary').click()
        ck('historical runs distinct from recipes',page.locator('details.rr-legacy .rr-item').count()==4)
        page.locator('#rr-ir-config').click()
        page.wait_for_function("document.querySelector('#conteudo .rr-catalog-item.active')?.dataset.recipeId==='fixture-02'",timeout=15000)
        ck('config selected same recipe',page.locator('#conteudo .rr-catalog-item.active').get_attribute('data-recipe-id')=='fixture-02')
        ck('config has global panorama',page.locator('.rr-catalog-title').inner_text().startswith('1 / 33'))
        shot(page,'02-configuracao-receita.png')
        page.locator('#rr-config-scan').click()
        page.wait_for_function("document.querySelector('#rr-hipotese-run')?.value==='fixture-02'",timeout=15000)
        ck('scan returns same recipe',page.locator('#rr-hipotese-run').input_value()=='fixture-02')
        # Start current full combination run through native engine externally; live catalog updates.
        r5=run(4,['one','two']);ck('full combination run genuinely complete',r5['declarative_calculations']['completed']==2)
        page.wait_for_function("document.querySelector('.rr-catalog-title')?.textContent.includes('2 / 33')",timeout=20000)
        ck('live external completion changes numerator',page.locator('.rr-catalog-title').inner_text().startswith('2 / 33'))
        ck('global aggregate now 6.1%',page.locator('.rr-catalog-pct').inner_text()=='6,1%')
        ck('still 33 recipes, historical runs not double counted',cards.count()==33)
        page.set_viewport_size({'width':880,'height':700});page.wait_for_timeout(250)
        ck('compact catalog count visible',page.locator('.rr-catalog-title').is_visible())
        shot(page,'03-catalogo-880.png')
        ck('no JS errors',not errors);ctx.close();browser.close()
finally:
    http.shutdown();http.server_close()
    (qa/'proof.json').write_text(json.dumps({'checks':checks,'passed':sum(checks.values()),'total':len(checks),'errors':errors,'screenshots':shots,'scope':'actual candidate handler + native exact engine + Edge UI, 33 isolated synthetic recipes, production untouched'},ensure_ascii=False,indent=2),encoding='utf8')
    print('QA:'+str(qa),flush=True);print(json.dumps(checks,ensure_ascii=False),flush=True)
