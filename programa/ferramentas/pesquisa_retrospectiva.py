"""Typed aggregate-only retrospective research protocols. No candidate numbers, ranking, or forecasts."""
from __future__ import annotations
import csv, hashlib, json, math, re, functools
from pathlib import Path
import numpy as np

REVISION="035-aggregate-r1"
DISC=(1,2019)
VAL=(2020,2559)
FEATURES=("soma","amplitude","pares","consecutivos","desvio","dispersao_lacunas","maior_lacuna")
PHASES=("proveniencia","descoberta","validacao")
FAMILY=60
# Protocol: type, feature indexes, parameters, null, label, caveat.
# All descriptors are registered in code, never inferred from prose or executable user text.
SPECS={}
def spec(key,method,features,param,null,title,limit="Associação descritiva, sem causalidade ou previsão."):
    SPECS[key]=dict(method=method,features=tuple(features),param=param,null=null,title=title,limit=limit)
physical="Substituto estatístico; não existem medições físicas confirmadas nem inferência sobre equipamento."
synthetic="Calibração exclusivamente sintética; não representa máquina, sorteio real ou desempenho preditivo."
formula="Substituto agregado; não avalia fórmulas históricas sem catálogo executável integral."
spec("00a","corr",(0,2),0,"columns","Associação entre soma e paridade",formula)
spec("00b","serial",(0,),12,"rows","Dependência temporal agregada a 12 eventos",formula)
spec("01a","block_mean",(0,),60,"rows","Heterogeneidade temporal das somas",physical)
spec("01b","block_mean",(2,),120,"rows","Heterogeneidade temporal da paridade",physical)
spec("02a","sim_mean",(),0.35,"synthetic","Sensibilidade a deslocamento agregado de média",synthetic)
spec("02b","sim_variance",(),1.5,"synthetic","Sensibilidade a mudança de dispersão",synthetic)
spec("03a","intersection",(),1,"rows","Interseção adjacente de conjuntos sem ordem", "A ordem original da extração não está comprovada.")
spec("03b","mean",(5,),0,"uniform","Dispersão de lacunas de conjuntos ordenados", "Usa a ordenação matemática do conjunto, não a ordem física de extração.")
spec("04a","mmd",(0,1,2,3),0,"uniform","Distância MMD ao modelo uniforme",physical)
spec("04b","energy",(0,4,6),0,"uniform","Distância de energia multivariada ao modelo uniforme",physical)
spec("05a","cusum",(0,),0,"rows","Ruptura por CUSUM de somas",physical)
spec("05b","block_var",(2,),60,"rows","Ruptura de dispersão da paridade",physical)
spec("07a","spectrum",(0,),120,"rows","Concentração espectral multiescala (soma)")
spec("07b","haar",(2,),32,"rows","Energia Haar da paridade")
spec("08a","transition",(2,),3,"rows","Dependência de transições de estados observáveis", "Proxy observável; não infere estados latentes.")
spec("08b","mixture",(0,),0,"uniform","Comparação BIC de mistura latente marginal", "Mistura de dois componentes sem estados temporais ocultos.")
spec("09a","nearest",(0,1,2,3),1,"columns","Analogia agregada por distância L1")
spec("09b","nearest",(0,4,5,6),2,"columns","Analogia agregada por distância euclidiana")
spec("10a","recurrence",(0,1,2),24,"rows","Recorrência de assinaturas de ruptura em janelas de 24")
spec("10b","recurrence",(0,3,4,5),48,"rows","Recorrência de assinaturas de ruptura em janelas de 48")
spec("11a","corr",(1,5),0,"columns","Arestas de associação entre amplitude e lacunas",formula)
spec("11b","ablation",(0,2,4),0,"columns","Ablação descritiva de controle de dispersão",formula)
spec("12a","sim_poly",(),2,"synthetic","Recuperação de família polinomial conhecida",synthetic)
spec("12b","sim_trig",(),3,"synthetic","Recuperação de família trigonométrica conhecida",synthetic)
spec("13a","pca",(0,1,2,3,4,5,6),1,"columns","Compressibilidade por um componente agregado")
spec("13b","pca",(0,2,3,4,5,6),2,"columns","Compressibilidade por dois componentes agregados")
spec("14a","partial",(0,2,4),0,"columns","Correlação parcial sob controle de dispersão",formula)
spec("14b","ablation",(1,3,5),0,"columns","Ablação de variável agregada de lacunas",formula)
spec("15a","consensus",(0,1,2),24,"columns","Concordância de três detectores temporais")
spec("15b","consensus",(3,4,5,6),48,"columns","Concordância de quatro detectores de geometria e dispersão")
spec("17a","corr_stability",(0,2),120,"rows","Estabilidade da associação soma-paridade entre épocas")
spec("17b","block_mean",(4,),90,"rows","Invariância de dispersão dos conjuntos entre épocas")
spec("19a","collision",(1,2,3),0,"uniform","Colisões de assinaturas agregadas de forma")
spec("19b","entropy",(1,2,3),0,"uniform","Entropia de assinaturas agregadas de forma")
spec("20a","sim_mean",(),0.2,"synthetic","Protocolo de avaliação independente de efeito mínimo",synthetic)
spec("20b","sim_poly",(),3,"synthetic","Protocolo cego de recuperação de modelo sintético",synthetic)
spec("21a","sim_poly",(),1,"synthetic","Identificação de equação linear conhecida",synthetic)
spec("21b","sim_trig",(),1,"synthetic","Identificação de equação periódica conhecida",synthetic)
spec("22a","cusum",(1,),0,"rows","Mudança de regime por CUSUM da amplitude")
spec("22b","hierarchical",(4,),60,"rows","Mudanças hierárquicas de dispersão em três escalas")
spec("23a","partial",(1,3,4),0,"columns","Controle negativo por associação parcial",formula)
spec("23b","sim_false_positive",(),8,"synthetic","Controle negativo múltiplo com Bonferroni",synthetic)
spec("24a","mmd",(0,2,4,5),0,"uniform","Mundos uniformes versus distribuição observada por MMD")
spec("24b","energy",(1,2,3,6),0,"uniform","Mundos uniformes versus distribuição observada por distância de energia")
spec("25a","sim_variance",(),1.25,"synthetic","Gêmeo hipotético de variância aumentada",synthetic)
spec("25b","sim_mean",(),0.5,"synthetic","Gêmeo hipotético de média deslocada",synthetic)
spec("26a","graph_dispersion",(),0,"uniform","Dispersão global das arestas de coocorrência")
spec("26b","graph_shift",(),0,"rows","Mudança global de arestas entre épocas")
spec("27a","sim_ode",(),0.2,"synthetic","Recuperação de dinâmica diferencial conhecida",synthetic)
spec("27b","sim_ode",(),0.5,"synthetic","Sensibilidade a dinâmica diferencial mais intensa",synthetic)
spec("28a","corr_stability",(1,4),90,"rows","Estabilidade da associação entre amplitude e dispersão",formula)
spec("28b","partial",(0,3,2),0,"columns","Contraprova de associação condicional agregada",formula)
spec("29a","partial_stability",(1,3,4),90,"rows","Estabilidade de correlação parcial por período")
spec("29b","corr_stability",(2,5),60,"rows","Estabilidade de relação paridade-lacunas por período")
spec("30a","intersection",(),4,"rows","Contraprova de interseção em defasagem de quatro")
spec("30b","serial",(5,),8,"rows","Contraprova de autocorrelação de lacunas")
spec("31a","sim_wilson",(),0.2,"synthetic","Cobertura Wilson sob parâmetro conhecido",synthetic)
spec("31b","sim_false_positive",(),16,"synthetic","Controle de avaliações repetidas em dezesseis testes",synthetic)
spec("32a","sim_equiv",(),1,"synthetic","Contraprova de implementação de médias", "Teste de equivalência interna; não comprova adaptadores BIM/MRCF/HEUREKA.")
spec("32b","sim_equiv",(),2,"synthetic","Contraprova de implementação de variâncias", "Teste de equivalência interna; não comprova adaptadores BIM/MRCF/HEUREKA.")
assert len(SPECS)==60

def descriptor(obj):
    if not isinstance(obj,dict) or set(obj)!={"revision","protocol","phase"} or obj["revision"]!=REVISION or obj["protocol"] not in SPECS or obj["phase"] not in PHASES:
        raise ValueError("Descritor de pesquisa retrospectiva inválido")
    return dict(obj)
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def seed(key,phase,stream):return int.from_bytes(hashlib.sha256(f"{REVISION}:{key}:{phase}:{stream}".encode()).digest()[:8],"little")
def config_check(cfg):
    h=cfg.get("holdout",{})
    if h.get("discovery")!=list(DISC) or h.get("validation")!=list(VAL) or h.get("reserve",[0])[0]!=2560 or h.get("future",0)<3100 or h.get("locked") is not True:
        raise ValueError("Pesquisa exige descoberta 1–2019, validação 2020–2559 e reserva lacrada")
@functools.lru_cache(maxsize=4)
def _partition(path,mtime,size,lo,hi):
    # Stop at the first identifier past the authorized upper bound. Values from that row are never parsed or used.
    rows=[]; ids=[]
    with open(path,encoding="utf-8-sig",newline="") as stream:
        reader=csv.DictReader(stream,delimiter=";")
        if not {"concurso",*(f"d{i}" for i in range(1,7))}<=set(reader.fieldnames or ()):raise ValueError("Cabeçalho histórico ausente")
        previous=0
        for line in reader:
            idx=int(line["concurso"])
            if idx>hi:break
            if idx<=previous:raise ValueError("Histórico fora da ordem estrita")
            previous=idx
            if idx<lo:continue
            v=sorted(int(line[f"d{i}"]) for i in range(1,7))
            if len(set(v))!=6 or v[0]<1 or v[-1]>60:raise ValueError("Observação histórica inválida")
            ids.append(idx);rows.append(v)
    if ids!=list(range(lo,hi+1)):raise ValueError("Partição histórica contém lacunas")
    a=np.asarray(rows,dtype=np.int16);a.setflags(write=False)
    proof={"first":lo,"last":hi,"count":len(a),"allowed_rows_sha256":digest([ids,rows]),"reserved_values_parsed":0}
    return a,proof
def partition(e,bounds):
    p=(e.MEGA_DATA/"entradas"/"real"/"sorteios.csv").resolve()
    st=p.stat();return _partition(str(p),st.st_mtime_ns,st.st_size,*bounds)

def features(a):
    a=np.sort(a,axis=1);g=np.diff(a,axis=1)
    return np.column_stack((a.sum(axis=1),a[:,-1]-a[:,0],(a%2==0).sum(axis=1),(g==1).sum(axis=1),a.std(axis=1),g.std(axis=1),g.max(axis=1))).astype(float)
def zscore(x):
    s=x.std(axis=0);return (x-x.mean(axis=0))/np.where(s>1e-12,s,1.0)
def corr(x,y):
    if x.std()<1e-12 or y.std()<1e-12:return 0.0
    return float(np.corrcoef(x,y)[0,1])
def partial(x):
    a,b,c=x.T;r1=corr(a,c);r2=corr(b,c)
    return (corr(a,b)-r1*r2)/math.sqrt(max(1e-12,(1-r1*r1)*(1-r2*r2)))
def blocks(x,w):return x[:(len(x)//w)*w].reshape((-1,w)+x.shape[1:])
def uniform(rng,n):return np.sort(np.argpartition(rng.random((n,60)),5,axis=1)[:,:6]+1,axis=1).astype(np.int16)
def pairdist(a,b):return np.sqrt(np.maximum(0,((a*a).sum(1)[:,None]+(b*b).sum(1)[None,:]-2*a@b.T)))
def coedges(a):
    matrix=np.zeros((60,60),dtype=float)
    for i in range(6):
        for j in range(i+1,6):np.add.at(matrix,(a[:,i]-1,a[:,j]-1),1)
    return matrix[np.triu_indices(60,1)]/len(a)
def stat(a,x,s,reference=None):
    method=s["method"]; p=s["param"]; f=s["features"]; y=x[:,f] if f else x; u=y[:,0]
    if method=="mean":return float(u.mean())
    if method=="block_mean":
        z=blocks(u,p).mean(axis=1);return float(np.ptp(z)/max(u.std(),1e-12))
    if method=="block_var":
        z=blocks(u,p).var(axis=1);return float(np.ptp(z)/max(u.var(),1e-12))
    if method=="serial":return abs(corr(u[:-p],u[p:]))
    if method=="corr":return abs(corr(y[:,0],y[:,1]))
    if method=="partial":return abs(partial(y))
    if method=="ablation":return abs(partial(y)-corr(y[:,0],y[:,1]))
    if method=="corr_stability" or method=="partial_stability":
        v=[partial(b) if method=="partial_stability" else corr(b[:,0],b[:,1]) for b in blocks(y,p)]
        return float(np.std(v))
    if method=="cusum":
        z=zscore(u);return float(np.max(np.abs(np.cumsum(z)))/math.sqrt(len(z)))
    if method=="hierarchical":
        vals=[np.ptp(blocks(u,w).mean(1))/max(u.std(),1e-12) for w in (p//2,p,p*2)]
        return float(max(vals))
    if method=="spectrum":
        amp=np.abs(np.fft.rfft(u-u.mean()))**2; freq=np.fft.rfftfreq(len(u));mask=(freq>=1/p)&(freq<=.5)
        return float(np.max(amp[mask])/max(1e-12,amp[1:].sum()))
    if method=="haar":
        vals=[]
        for w in (4,8,16,p):
            z=blocks(u,w);vals.append(float(np.mean((z[:,:w//2].mean(1)-z[:,w//2:].mean(1))**2)/max(u.var(),1e-12)))
        return max(vals)
    if method=="transition":
        q=(u>=p).astype(int);m=np.bincount(q[:-1]*2+q[1:],minlength=4).reshape(2,2)/max(1,len(q)-1);ind=np.outer(m.sum(1),m.sum(0));mask=(m>0)&(ind>0)
        return float(np.sum(m[mask]*np.log(m[mask]/ind[mask])))
    if method=="mixture":
        u=zscore(u); eps=1e-8
        def logpdf(v,mean,var):return -.5*(np.log(2*np.pi*var)+(v-mean)**2/var)
        base=logpdf(u,0,1).sum();means=np.array([-.7,.7]);vs=np.ones(2);weights=np.array([.5,.5])
        for _ in range(12):
            l=logpdf(u[:,None],means,vs)+np.log(weights);mx=l.max(1,keepdims=True); r=np.exp(l-mx);r/=r.sum(1,keepdims=True);n=r.sum(0);weights=np.maximum(n/len(u),eps);weights/=weights.sum();means=(r*u[:,None]).sum(0)/np.maximum(n,eps);vs=np.maximum((r*(u[:,None]-means)**2).sum(0)/np.maximum(n,eps),.05)
        l=logpdf(u[:,None],means,vs)+np.log(weights);mix=np.logaddexp(l[:,0],l[:,1]).sum()
        return float(2*(mix-base)-3*np.log(len(u)))
    if method=="pca":
        yy=zscore(y);ev=np.linalg.eigvalsh(np.cov(yy,rowvar=False));return float(ev[-p:].sum()/max(1e-12,ev.sum()))
    if method=="nearest":
        z=zscore(y);left=z[:len(z)//2:4];right=z[len(z)//2::4]
        d=np.abs(right[:,None,:]-left[None,:,:]);m=d.sum(2) if p==1 else np.sqrt((d*d).sum(2));return float(m.min(1).mean())
    if method=="recurrence":
        v=np.diff(blocks(zscore(y),p).mean(1),axis=0);d=pairdist(v,v);np.fill_diagonal(d,np.inf);return float(np.min(d,axis=1).mean())
    if method=="consensus":
        v=np.sign(np.diff(blocks(zscore(y),p).mean(1),axis=0));return float(np.mean([np.mean(v[:,i]==v[:,j]) for i in range(v.shape[1]) for j in range(i+1,v.shape[1])]))
    if method=="collision" or method=="entropy":
        shape=np.column_stack((y[:,0]//5,y[:,1],y[:,2]));_,c=np.unique(shape,axis=0,return_counts=True);pr=c/len(shape)
        return float((c*(c-1)).sum()/(len(shape)*(len(shape)-1))) if method=="collision" else float(-(pr*np.log(pr)).sum())
    if method=="intersection":
        v=(a[:-p,:,None]==a[p:,None,:]).sum((1,2));return float(v.mean())
    if method=="graph_dispersion":
        edges=coedges(a);return float(np.std(edges))
    if method=="graph_shift":
        h=len(a)//2;return float(np.linalg.norm(coedges(a[:h])-coedges(a[h:])))
    if method in ("mmd","energy"):
        # Fixed reference generated independently for each phase; sample budget fixed ex ante.
        n=min(128,len(y)); b=features(reference)[:,f]
        # Fixed physical scale, not validation-selected.
        scale=np.array([60,20,1.5,1,10,6,8])[list(f)]
        aa=y[:n]/scale;bb=b[:n]/scale;dxy=pairdist(aa,bb);dxx=pairdist(aa,aa);dyy=pairdist(bb,bb)
        if method=="energy":return float(2*dxy.mean()-dxx.mean()-dyy.mean())
        return float(np.exp(-dxx*dxx/2).mean()+np.exp(-dyy*dyy/2).mean()-2*np.exp(-dxy*dxy/2).mean())
    raise ValueError("Método não implementado")

def empirical(s,key,phase,a):
    reps=99;rng=np.random.default_rng(seed(key,phase,"null"));rref=np.random.default_rng(seed(key,phase,"reference"));ref=uniform(rref,128) if s["method"] in ("mmd","energy") else None
    # Uniform-control budget uses at most 540 contiguous observations equally across phases.
    if s["null"]=="uniform":a=a[:540]
    x=features(a);obs=stat(a,x,s,ref);null=[]
    for _ in range(reps):
        if s["null"]=="rows":
            perm=rng.permutation(len(a));aa=a[perm];xx=x[perm]
        elif s["null"]=="columns":
            aa=a;xx=np.column_stack([rng.permutation(x[:,j]) for j in range(x.shape[1])])
        elif s["null"]=="uniform":aa=uniform(rng,len(a));xx=features(aa)
        else:raise ValueError("Controle desconhecido")
        null.append(stat(aa,xx,s,ref))
    n=np.asarray(null);center=float(np.median(n));pval=(1+int(np.count_nonzero(np.abs(n-center)>=abs(obs-center))))/(reps+1)
    # Conservative family correction across all 60 alternatives. This budget cannot establish corrected significance at 5%.
    return {"observations":len(a),"statistic":obs,"null_median":center,"null_mean":float(n.mean()),"null_std":float(n.std()),"null_interval_95":[float(v) for v in np.quantile(n,[.025,.975])],"null_replicates":reps,"p_monte_carlo_two_sided":pval,"p_family_bonferroni":min(1.,pval*FAMILY),"family_size":FAMILY,"resolution":1/(reps+1),"control_seed":seed(key,phase,"null"),"control_sha256":digest(null),"conclusion":"Resultado descritivo; resolução de Monte Carlo insuficiente para declarar significância familiar de 5%."}

def synthetic_test(s,key,phase):
    import statistics
    from math import erf
    rng=np.random.default_rng(seed(key,phase,"synthetic"));n=128;m=192;param=s["param"];method=s["method"]
    base=rng.normal(size=(m,n));shift=rng.normal(size=(m,n))
    if method=="sim_mean":
        ctrl=np.abs(base.mean(1))*math.sqrt(n);signal=np.abs((shift+param).mean(1))*math.sqrt(n);threshold=1.95996398454
        result={"null_rejection":float((ctrl>threshold).mean()),"shift_rejection":float((signal>threshold).mean()),"known_shift":param,"threshold":threshold}
    elif method=="sim_variance":
        from scipy.stats import chi2
        lower,upper=chi2.ppf([.025,.975],n-1)/(n-1);ctrl=base.var(1,ddof=1);signal=(shift*math.sqrt(param)).var(1,ddof=1)
        result={"null_rejection":float(((ctrl<lower)|(ctrl>upper)).mean()),"shift_rejection":float(((signal<lower)|(signal>upper)).mean()),"known_variance":param,"thresholds":[float(lower),float(upper)]}
    elif method in ("sim_poly","sim_trig"):
        t=np.linspace(-1,1,n);design=np.column_stack([t**j for j in range(param+1)]) if method=="sim_poly" else np.column_stack([np.ones(n),np.sin(np.pi*param*t),np.cos(np.pi*param*t)])
        b=np.arange(1,design.shape[1]+1)/3;obs=design@b+base*.15;fit=np.linalg.lstsq(design,obs.T,rcond=None)[0].T;nullfit=np.linalg.lstsq(design,shift.T,rcond=None)[0].T
        result={"known_coefficients":b.tolist(),"rmse_estimation":float(np.sqrt(((fit-b)**2).mean())),"rmse_null_against_true_coefficients":float(np.sqrt(((nullfit-b)**2).mean())),"mean_residual_mse":float(((obs-fit@design.T)**2).mean())}
    elif method=="sim_ode":
        dt=.05;t=np.arange(n)*dt;curve=np.exp(-param*t);noise=base*.002;obs=curve+noise;y=np.diff(obs,axis=1)/dt;x=(obs[:,1:]+obs[:,:-1])/2;fit=-(x*y).sum(1)/(x*x).sum(1);null=np.diff(shift*.002+1,axis=1)/dt
        result={"known_rate":param,"mean_estimated_rate":float(fit.mean()),"rmse_rate":float(np.sqrt(((fit-param)**2).mean())),"null_derivative_rms":float(np.sqrt((null*null).mean()))}
    elif method=="sim_wilson":
        hits=rng.binomial(n,param,m);z=1.95996398454;p=hits/n;den=1+z*z/n;mid=(p+z*z/(2*n))/den;r=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
        result={"known_probability":param,"coverage":float(((mid-r<=param)&(param<=mid+r)).mean()),"target_coverage":.95,"mean_width":float((2*r).mean())}
    elif method=="sim_false_positive":
        from scipy.stats import norm
        trial=rng.normal(size=(m,param));p=2*norm.sf(np.abs(trial));result={"tests_per_trial":param,"uncorrected_family_false_positive":float((p.min(1)<.05).mean()),"bonferroni_family_false_positive":float((p.min(1)<.05/param).mean()),"target_family_error":.05}
    elif method=="sim_equiv":
        fast=base.mean(1) if param==1 else base.var(1,ddof=1);slow=np.array([statistics.mean(v.tolist()) if param==1 else statistics.variance(v.tolist()) for v in base]);delta=np.max(np.abs(fast-slow));result={"max_abs_error":float(delta),"agreement":bool(delta<1e-10),"tolerance":1e-10}
    else:raise ValueError("Calibração desconhecida")
    return {"synthetic_only":True,"replicates":m,"n_per_replicate":n,"seed":seed(key,phase,"synthetic"),"result":result,"conclusion":"Calibração de fenômeno conhecido; não inferir efeito observado no mundo físico."}

def execute(e,cfg,stage,selected,out,index):
    import receitas_rastreio as rr
    config_check(cfg);d=descriptor(stage.get("research"));key=d["protocol"];phase=d["phase"];s=SPECS[key]
    if selected!=["retrospectiva"]:raise ValueError("Combinação retrospectiva única obrigatória")
    synthetic=s["null"]=="synthetic"
    proof={"descriptor":d,"protocol_definition":s,"scope":"synthetic_only" if synthetic else "aggregate_retrospective","reserve_locked":True,"forecast":False,"source":None}
    if phase=="proveniencia":
        if synthetic:proof["output"]={"plan":"simulacao parametrizada previamente","discovery_seed":seed(key,"descoberta","synthetic"),"validation_seed":seed(key,"validacao","synthetic")}
        else:
            _,source=partition(e,DISC);proof["source"]=source;proof["output"]={"discovery_partition":list(DISC),"validation_partition":list(VAL),"features":[FEATURES[i] for i in s["features"]],"validation_not_read":True}
    else:
        prior=out/"retrospective-01.json"
        if not prior.is_file():raise ValueError("Proveniência do protocolo ausente")
        p=rr.read(prior)
        if p.get("descriptor",{}).get("protocol")!=key or p.get("descriptor",{}).get("phase")!="proveniencia" or p.get("protocol_definition")!=json.loads(canonical(s)):raise ValueError("Protocolo não coincide com a proveniência")
        proof["provenance_sha256"]=rr.sha(prior)
        if phase=="validacao":
            prev=out/"retrospective-02.json"
            if not prev.is_file() or rr.read(prev).get("descriptor",{}).get("protocol")!=key:raise ValueError("Descoberta congelada ausente")
            proof["discovery_sha256"]=rr.sha(prev)
        if synthetic:proof["output"]=synthetic_test(s,key,phase)
        else:
            a,source=partition(e,DISC if phase=="descoberta" else VAL);proof["source"]=source
            proof["output"]=empirical(s,key,phase,a)
    proof=json.loads(canonical(proof));path=out/f"retrospective-{index+1:02d}.json";rr.atomic(path,proof)
    return {"status":"complete","count":1,"result_file":path.name,"result_sha256":rr.sha(path),"research":proof,"scope":"aggregate_only" if not synthetic else "synthetic_only"}

