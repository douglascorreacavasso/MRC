"""Catálogo compacto de 10 milhões de testes retrospectivos, não previsões comprovadas."""
import base64
import contextlib
import csv
import hashlib
import json
import math
import os
import shutil
import sqlite3
import time
import zlib
import numpy as np
MANIFEST=json.loads("{\"versao\":2,\"tipo\":\"catalogo_periodos_astrais\",\"leva\":4,\"inicio\":6500001,\"total\":10000000,\"recursos\":\"cpu\",\"perfis_base\":[16709,95908,9511,74617,727,69233,35955,36409,7919,12648,17377,22106,26835,31564,36293,41022,45751,50480,55209,59938,64667,69396,74125,78854,83583,88312,93041,97770,2499,7228,11957,16686,21415,26144,30873,35602,40331,45060,49789,54518,59247,63976,68705,73434,78163,82892,87621,92350,97079,1808,6537,11266,15995,20724,25453,30182,34911,39640,44369,49098,53827,58556,63285,68014,72743,77472,82201,86930,91659,96388,1117,5846,10575,15304,20033,24762,29491,34220,38949,43678,48407,53136,57865,62594,67323,72052,76781,81510,86239,90968,95697,426,5155,9884,14613,19342,24071,28800,33529,38258],\"receitas_prioritarias\":[667091,1459084,595115,1246176,507277,1192338,859559,864100],\"eixos\":{\"astro\":[\"sol\",\"lua\",\"mer\",\"ven\",\"mar\",\"jup\",\"sat\",\"ura\",\"net\",\"plu\"],\"periodo\":[60,80,100,120,140,160,180,200,240,300],\"microperiodo\":[4,6,8,10,12,16,20,24,30,40],\"intensidade\":[1,2,3,4,5,6,7,8,9,10],\"grupo\":[6,12,16,20,24,28,32,36,40,44]},\"metodo\":\"astro_setor_30_regime_atraso_v1\"}")
HYPOTHESES=json.loads("[{\"id\":\"mega:periodos:seis_evento\",\"dominio\":\"mega\",\"hipotese\":\"Receitas de seis dezenas que fecharam algum concurso compartilham contextos recorrentes\",\"teste\":\"Mapear concursos exatos, sucessos e fracassos; comparar com controle\",\"nula\":\"Sem recorrência além do acaso\",\"contrapontos\":[\"geral:comparacoes\",\"mega:ganho\"],\"estado\":\"proposta\",\"origem\":\"hipótese do usuário e análise retrospectiva da leva 2\",\"capacidade\":\"Catálogo de períodos; controles deslocados e validação prospectiva pendentes\"},{\"id\":\"mega:periodos:macro_micro\",\"dominio\":\"mega\",\"hipotese\":\"Períodos e microperíodos melhoram a receita de referência\",\"teste\":\"Comparar mesmas cardinalidades e parâmetros em reserva cronológica\",\"nula\":\"Sem ganho replicado\",\"contrapontos\":[\"mega:regime\",\"geral:baseline\"],\"estado\":\"proposta\",\"origem\":\"hipótese do usuário e análise retrospectiva da leva 2\",\"capacidade\":\"Catálogo de períodos; controles deslocados e validação prospectiva pendentes\"},{\"id\":\"mega:periodos:astro_incremental\",\"dominio\":\"mega\",\"hipotese\":\"Contexto astronômico anterior ao sorteio acrescenta informação ao perfil de ausência\",\"teste\":\"Comparar receita sem contexto, calendário deslocado e nulo integral\",\"nula\":\"Sem ganho incremental\",\"contrapontos\":[\"mega:astral\",\"geral:confundimento\"],\"estado\":\"proposta\",\"origem\":\"hipótese do usuário e análise retrospectiva da leva 2\",\"capacidade\":\"Catálogo de períodos; controles deslocados e validação prospectiva pendentes\"},{\"id\":\"mega:periodos:familias\",\"dominio\":\"mega\",\"hipotese\":\"Receitas vizinhas que fecham no mesmo evento ou em eventos consecutivos compartilham estrutura\",\"teste\":\"Comparar parâmetros, coocorrência e erros em outros eventos\",\"nula\":\"Sem complementaridade além do acaso\",\"contrapontos\":[\"geral:robustez\",\"mega:cobertura\"],\"estado\":\"proposta\",\"origem\":\"hipótese do usuário e análise retrospectiva da leva 2\",\"capacidade\":\"Catálogo de períodos; controles deslocados e validação prospectiva pendentes\"},{\"id\":\"mega:periodos:dif_astro\",\"dominio\":\"mega\",\"hipotese\":\"Receitas similares com datas distintas têm contextos astronômicos distinguíveis\",\"teste\":\"Comparar ângulos circulares, época e casos negativos\",\"nula\":\"Diferença explicada por calendário ou seleção\",\"contrapontos\":[\"mega:astral\",\"geral:comparacoes\"],\"estado\":\"proposta\",\"origem\":\"hipótese do usuário e análise retrospectiva da leva 2\",\"capacidade\":\"Catálogo de períodos; controles deslocados e validação prospectiva pendentes\"},{\"id\":\"mega:periodos:periodo_futuro\",\"dominio\":\"mega\",\"hipotese\":\"Estados definidos antes do alvo reaparecem posteriormente\",\"teste\":\"Congelar estados e validar em concursos futuros\",\"nula\":\"Sem ganho prospectivo\",\"contrapontos\":[\"mega:futuro\",\"geral:vazamento\"],\"estado\":\"proposta\",\"origem\":\"hipótese do usuário e análise retrospectiva da leva 2\",\"capacidade\":\"Catálogo de períodos; controles deslocados e validação prospectiva pendentes\"},{\"id\":\"mega:periodos:metrica_conflito\",\"dominio\":\"mega\",\"hipotese\":\"Aumentar acertos pode piorar fechamentos\",\"teste\":\"Medir saldos de acertos e fechamentos separadamente\",\"nula\":\"Sem ganho na métrica principal\",\"contrapontos\":[\"geral:baseline\",\"mega:cobertura\"],\"estado\":\"proposta\",\"origem\":\"hipótese do usuário e análise retrospectiva da leva 2\",\"capacidade\":\"Catálogo de períodos; controles deslocados e validação prospectiva pendentes\"},{\"id\":\"mega:periodos:quantico\",\"dominio\":\"mega\",\"hipotese\":\"Uma associação astronômica teria mecanismo físico mensurável além de proxies temporais\",\"teste\":\"Exigir mecanismo quantitativo e teste independente falsificável\",\"nula\":\"Nenhum mecanismo demonstrado\",\"contrapontos\":[\"geral:confundimento\",\"mega:astral\"],\"estado\":\"proposta\",\"origem\":\"hipótese do usuário e análise retrospectiva da leva 2\",\"capacidade\":\"Catálogo de períodos; controles deslocados e validação prospectiva pendentes\"},{\"id\":\"mega:periodos:redundancia\",\"dominio\":\"mega\",\"hipotese\":\"Receitas distintas podem gerar os mesmos fechamentos\",\"teste\":\"Comparar máscaras e depois conjuntos por concurso\",\"nula\":\"Duplicidade explica parte dos resultados extremos\",\"contrapontos\":[\"geral:integridade\",\"geral:comparacoes\"],\"estado\":\"proposta\",\"origem\":\"hipótese do usuário e análise retrospectiva da leva 2\",\"capacidade\":\"Catálogo de períodos; controles deslocados e validação prospectiva pendentes\"},{\"id\":\"mega:periodos:mapa_negativos\",\"dominio\":\"mega\",\"hipotese\":\"Mapear somente fechamentos introduz viés de seleção\",\"teste\":\"Registrar todos os concursos avaliados e denominadores\",\"nula\":\"Contexto dos acertos não difere do controle\",\"contrapontos\":[\"mega:futuro\",\"geral:comparacoes\"],\"estado\":\"proposta\",\"origem\":\"hipótese do usuário e análise retrospectiva da leva 2\",\"capacidade\":\"Catálogo de períodos; controles deslocados e validação prospectiva pendentes\"}]")
START=MANIFEST["inicio"]
TOTAL=MANIFEST["total"]
AXES=MANIFEST["eixos"]
KEYS=("astro","periodo","microperiodo","intensidade","grupo")
WARMUP=300

def profile(idx):
    out=[]
    for values in reversed((range(2,12),range(24,64,4),range(120,320,20),range(5,55,5),range(1,11))):
        idx,k=divmod(idx,len(values));out.append(values[k])
    if idx:raise ValueError("Perfil inválido")
    return tuple(reversed(out))

def recipe(i):
    idx=i-START
    if not 0<=idx<TOTAL:raise ValueError("ID inválido")
    out={}
    for key in reversed(KEYS):
        idx,k=divmod(idx,len(AXES[key]));out[key]=AXES[key][k]
    base=MANIFEST["perfis_base"][idx]
    return {"operacao":"periodos_astrais_mega","perfil_base":base,**dict(zip(("ausencia","curta","longa","regularizacao","peso"),profile(base))),**out}

def source_path(e,name,relative):
    for path in (e.ROOT/"seed"/name,e.ROOT/relative):
        if path.is_file():return path
    raise ValueError("Fonte astronômica ausente: "+name)

def read_source(e,legacy,datas=None):
    """datas ({concurso: data}) continua a tabela astral depois do fim (0.1.26). Sem isso, as fontes congeladas das filas não mudam."""
    digest,draws,ages=legacy.preparar_draws()
    ids=[int(x["concurso"]) for x in csv.DictReader((e.MEGA_DATA/"entradas/real/sorteios.csv").read_text(encoding="utf-8-sig").splitlines(),delimiter=";")]
    astro=source_path(e,"astral_mega_detalhado.csv","pesquisas/RODADA_CONTINUA_03DEZ/astral_mega_detalhado.csv")
    dates=source_path(e,"astral_mega_tabela.csv","pesquisas/ASTRAL_X_MEGA/entrada_astral/astral_mega_tabela.csv")
    raw=astro.read_bytes();dates_raw=dates.read_bytes();lookup={};date_by_id={}
    for row in csv.DictReader(raw.decode("utf-8-sig").splitlines(),delimiter=";"):
        k=int(row["concurso"])
        if k in lookup:raise ValueError("Concurso astronômico duplicado")
        angles=[float(row[x+"_lon"]) for x in AXES["astro"]]
        if any(not math.isfinite(v) or not 0<=v<=360 for v in angles):raise ValueError("Longitude inválida")
        lookup[k]=([v%360 for v in angles],row)
    for row in csv.DictReader(dates_raw.decode("utf-8-sig").splitlines(),delimiter=";"):
        k=int(row["concurso"])
        if k in date_by_id:raise ValueError("Data duplicada")
        date_by_id[k]=row["data"]
    if datas:
        try:
            from . import astral_continuo
        except ImportError:
            import astral_continuo
        novas=astral_continuo.completar(ids,lookup,datas)
        lookup.update(novas)
        for k in novas:date_by_id.setdefault(k,str(datas[k])[:10])
    common=0
    for k in ids:
        if k not in lookup:break
        common+=1
    if common<=WARMUP+100:raise ValueError("Cobertura astronômica insuficiente")
    missing=len(ids)-common
    ids=ids[:common];draws=draws[:common];ages=ages[:common]
    angles=np.asarray([lookup[k][0] for k in ids])
    atrasadas=(ages>=10).sum(axis=1)
    regimes=(atrasadas>=17).astype(np.int8)+(atrasadas>=23).astype(np.int8)
    sectors=(angles//30).astype(np.int8)
    events=[{"concurso":k,"data":date_by_id.get(k),"avaliavel":i>=WARMUP,"regime_atraso":int(regimes[i]),"longitudes":dict(zip(AXES["astro"],angles[i].tolist())),"setores":dict(zip(AXES["astro"],sectors[i].tolist())),"contexto_astral":lookup[k][1]} for i,k in enumerate(ids)]
    meta={"sorteios_sha256":digest,"astral_sha256":hashlib.sha256(raw).hexdigest(),"datas_sha256":hashlib.sha256(dates_raw).hexdigest(),"primeiro":ids[0],"ultimo":ids[-1],"concursos_mapeados":common,"sem_astronomia":missing,"sem_data_na_tabela":sum(k not in date_by_id for k in ids),"aquecimento":WARMUP,"aviso":"Efemérides de horário convencional; sem prova causal ou quântica. Datas ausentes não inventadas."}
    return ids,draws,ages,atrasadas,regimes,sectors,events,meta

def adjustment(draws,states,windows):
    """Frequência condicional menos marginal, usando apenas concursos anteriores a t."""
    n=len(draws);t=np.arange(n)
    prefix=np.vstack([np.zeros((1,60),dtype=np.int32),np.cumsum(draws,axis=0,dtype=np.int32)])
    out={w:np.zeros((n,60),dtype=np.float32) for w in windows}
    for value in np.unique(states):
        mask=states==value;ii=t[mask]
        cp=np.r_[0,np.cumsum(mask,dtype=np.int32)]
        dp=np.vstack([np.zeros((1,60),dtype=np.int32),np.cumsum(draws&mask[:,None],axis=0,dtype=np.int32)])
        for w in windows:
            lo=np.maximum(ii-w,0);support=cp[ii]-cp[lo]
            baseline=(prefix[ii]-prefix[lo])/np.maximum(ii-lo,1)[:,None]
            conditional=(dp[ii]-dp[lo]+20*baseline)/(support[:,None]+20)
            out[w][ii]=(conditional-baseline).astype(np.float32)
    return out

def encode_mask(mask):
    return base64.b64encode(zlib.compress(np.packbits(mask,bitorder="little").tobytes(),1)).decode("ascii")

def metrics(hits,control,ids,group):
    closed=hits==6;ref=control==6;n=len(hits);cut=7*n//10
    def seg(a,b):
        return {"n":b-a,"acertos":int(hits[a:b].sum()),"acertos_controle":int(control[a:b].sum()),"fechamentos":int(closed[a:b].sum()),"fechamentos_controle":int(ref[a:b].sum())}
    return {"n":n,"acertos":int(hits.sum()),"acertos_controle":int(control.sum()),"fechamentos":int(closed.sum()),"fechamentos_controle":int(ref.sum()),"ganhos":int((closed&~ref).sum()),"perdas":int((ref&~closed).sum()),"inicio_concurso":ids[0],"fim_concurso":ids[-1],"fechamentos_bits":encode_mask(closed),"controle_bits":encode_mask(ref),"casos_seis":[int(ids[i]) for i in np.flatnonzero(closed)] if group==6 else [],"descoberta":seg(0,cut),"reserva_historica":seg(cut,n),"status_cientifico":"retrospectivo; reserva histórica não prospectiva"}

def submit(e,project,doc):
    if project!="mega" or doc!=MANIFEST:raise ValueError("Catálogo de períodos inválido ou projeto diferente de Mega")
    try:
        from . import catalogos_mrc as c
    except ImportError:
        import catalogos_mrc as c
    return c.init_job(e,project,doc,TOTAL,"periodos_astrais",{"leva":4})

def path(e,job):
    return e.job_path(job)/"job.sqlite"

def process(e,job):
    try:
        from . import mrc_duas_levas as legacy
    except ImportError:
        import mrc_duas_levas as legacy
    folder=e.job_path(job)
    with e.worker_lock(folder) as own:
        if not own:return
        with contextlib.closing(e.connect(path(e,job))) as db:
            if e.meta(db)["state"]=="concluido":return
            try:
                ids,draws,ages,atrasadas,regimes,sectors,events,source=read_source(e,legacy)
                frozen=json.dumps(source,sort_keys=True,ensure_ascii=False)
                old=e.meta(db).get("fonte_periodos")
                if old and old!=frozen:raise ValueError("Fontes mudaram; restaure a base congelada")
                with db:
                    db.execute("CREATE TABLE IF NOT EXISTS period_results(id INTEGER PRIMARY KEY,resultado TEXT NOT NULL)")
                    db.execute("CREATE TABLE IF NOT EXISTS period_summary(astro TEXT,periodo INTEGER,micro INTEGER,grupo INTEGER,n INTEGER,ganho_acertos INTEGER,ganho_fechamentos INTEGER,PRIMARY KEY(astro,periodo,micro,grupo))")
                    db.execute("CREATE TABLE IF NOT EXISTS seis_cases(concurso INTEGER,id INTEGER,PRIMARY KEY(concurso,id))")
                    done=int(e.meta(db)["finished"])
                    if done%10:raise ValueError("Checkpoint incompatível")
                    if tuple(db.execute("SELECT COALESCE(MAX(id),?),COUNT(*) FROM period_results",(START-1,)).fetchone())!=(START+done-1,done):raise ValueError("Checkpoint e banco não correspondem")
                    e.put(db,fonte_periodos=frozen,backend="CPU NumPy",state="executando",fase="mapeando períodos",pid=os.getpid(),updated=time.time(),error="")
                mappath=folder/"mapa_periodos.json";tmp=mappath.with_suffix(".tmp")
                tmp.write_text(json.dumps({"fonte":source,"eventos":events,"decodificacao":"base64 -> zlib -> unpackbits little; cortar a n; bit i = inicio_concurso+i"},ensure_ascii=False),encoding="utf8");tmp.replace(mappath)
                micros=adjustment(draws,regimes,AXES["microperiodo"])
                macros=[adjustment(draws,sectors[:,f],AXES["periodo"]) for f in range(10)]
                bases={};cache={};groups=AXES["grupo"];draw_test=draws[WARMUP:];eval_ids=ids[WARMUP:]
                batch=[];summary=[];cases=[];computed=done
                def flush():
                    nonlocal batch,summary,cases
                    if not batch:return
                    with db:
                        db.executemany("INSERT INTO period_results VALUES (?,?)",batch)
                        db.executemany("INSERT INTO period_summary VALUES (?,?,?,?,?,?,?) ON CONFLICT(astro,periodo,micro,grupo) DO UPDATE SET n=n+excluded.n,ganho_acertos=ganho_acertos+excluded.ganho_acertos,ganho_fechamentos=ganho_fechamentos+excluded.ganho_fechamentos",summary)
                        db.executemany("INSERT INTO seis_cases VALUES (?,?)",cases)
                        e.put(db,finished=computed,fase="calculando",updated=time.time())
                    batch=[];summary=[];cases=[]
                for base_no,base in enumerate(MANIFEST["perfis_base"]):
                    if (base_no+1)*100000<=done:continue
                    a,c,ll,reg,p=profile(base)
                    score,_=legacy.pontuar(draws,ages,atrasadas,a,c,ll,reg,p,False,bases,cache)
                    score=score[WARMUP:]
                    ctrl=np.argsort(-score,axis=1,kind="stable")[:,:44]
                    ctrl_hits=np.cumsum(np.take_along_axis(draw_test,ctrl,axis=1),axis=1,dtype=np.int16)
                    for f,astro in enumerate(AXES["astro"]):
                        if base_no*100000+(f+1)*10000<=done:continue
                        for pi,macro in enumerate(AXES["periodo"]):
                            for mi,micro in enumerate(AXES["microperiodo"]):
                                delta=(macros[f][macro][WARMUP:]+micros[micro][WARMUP:])*.5
                                for wi,w in enumerate(AXES["intensidade"]):
                                    offset=base_no*100000+f*10000+pi*1000+mi*100+wi*10
                                    if offset+10<=done:continue
                                    if e.meta(db)["pause"]=="1":
                                        flush()
                                        with db:e.put(db,state="pausado",fase="pausado",updated=time.time())
                                        return
                                    if offset%1000==0 and shutil.disk_usage(folder).free<max(e.RESERVE_BYTES,512*1024**2):
                                        flush();raise ValueError("Espaço insuficiente; checkpoint preservado")
                                    rank=np.argsort(-(score+(w/20)*delta),axis=1,kind="stable")[:,:44]
                                    hits=np.cumsum(np.take_along_axis(draw_test,rank,axis=1),axis=1,dtype=np.int16)
                                    for gi,g in enumerate(groups):
                                        result=metrics(hits[:,g-1],ctrl_hits[:,g-1],eval_ids,g)
                                        i=START+offset+gi
                                        batch.append((i,json.dumps(result,separators=(",",":"),ensure_ascii=False)))
                                        summary.append((astro,macro,micro,g,1,result["acertos"]-result["acertos_controle"],result["fechamentos"]-result["fechamentos_controle"]))
                                        cases.extend((k,i) for k in result["casos_seis"])
                                    computed+=10
                                    if len(batch)>=200:flush()
                flush()
                if computed!=TOTAL:raise ValueError("Catálogo incompleto")
                with db:e.put(db,state="concluido",fase="concluído",updated=time.time())
            except Exception as exc:
                with db:e.put(db,state="erro",error=str(exc),updated=time.time())
                raise

def results(e,job):
    with contextlib.closing(sqlite3.connect(path(e,job).as_uri()+"?mode=ro",uri=True,timeout=30)) as db:
        for i,raw in db.execute("SELECT id,resultado FROM period_results ORDER BY id"):
            yield {"id":i,"calculo":recipe(i),"resultado":json.loads(raw)}

def sample(e,j,last,limit):
    with contextlib.closing(sqlite3.connect(path(e,j["id"]).as_uri()+"?mode=ro",uri=True,timeout=3)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='period_results'").fetchone():return []
        rows=db.execute("SELECT id,resultado FROM period_results WHERE id>? AND id<=? AND (id%100=((id/100)*37+17)%100 OR (id%10=1 AND json_extract(resultado,'$.fechamentos')>0)) ORDER BY id LIMIT ?",(max(last,START-1),START+j["finished"]-1,limit)).fetchall()
        return [(i,recipe(i),json.loads(raw)) for i,raw in rows]

def summary(e,job):
    j=e.status(job)
    with contextlib.closing(e.connect(path(e,job))) as db:
        groups=[dict(row) for row in db.execute("SELECT * FROM period_summary ORDER BY astro,periodo,micro,grupo")]
        by_event=[{"concurso":k,"receitas":n} for k,n in db.execute("SELECT concurso,COUNT(*) FROM seis_cases GROUP BY concurso ORDER BY concurso")]
        cases=db.execute("SELECT COUNT(DISTINCT id) FROM seis_cases").fetchone()[0]
        return {"concluidas":j["finished"],"total":j["total"],"receitas_seis_com_fechamento":cases,"eventos_com_fechamento":by_event,"cruzamentos_agregados":groups,"fonte":json.loads(j["fonte_periodos"]),"escopo":"Agregação dos resultados persistidos; receitas não são independentes. Não comprova previsão futura."}
