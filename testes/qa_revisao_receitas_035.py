"""Scientific contract smoke tests. Run with: python testes/qa_revisao_receitas_035.py"""
from pathlib import Path
import sys,tempfile,types,json
from collections import Counter
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/"programa/ferramentas"),str(root/"programa/motores")]
import pesquisa_retrospectiva as p
import numpy as np
checks={}
def check(name,test):
    checks[name]=bool(test);assert test,name
check("60 distinct protocols", len(p.SPECS)==60 and len({p.canonical(v) for v in p.SPECS.values()})==60)
r=np.random.default_rng(450);a=p.uniform(r,600)
check("uniform without replacement",a.shape==(600,6) and np.all(np.diff(a,axis=1)>0) and np.all((a>=1)&(a<=60)))
x=p.features(a);check("features shape",x.shape==(600,7) and np.all(np.isfinite(x)))
for key,s in p.SPECS.items():
    result=(p.synthetic_test(s,key,"descoberta") if s["null"]=="synthetic" else p.empirical(s,key,"descoberta",a))
    check("finite "+key,bool(p.canonical(result)))
    check("deterministic "+key,result==(p.synthetic_test(s,key,"descoberta") if s["null"]=="synthetic" else p.empirical(s,key,"descoberta",a)))
for key in ("02a","02b","12a","12b","27a","27b","31a","31b","32a","32b"):
    o=p.synthetic_test(p.SPECS[key],key,"validacao")["result"]
    if "known_shift" in o or "known_variance" in o:check("effect sensitivity "+key,o["shift_rejection"]>o["null_rejection"])
    elif "known_coefficients" in o:check("known coefficients "+key,o["rmse_estimation"]<o["rmse_null_against_true_coefficients"])
    elif "known_rate" in o:check("known rate "+key,o["rmse_rate"]<0.01)
    elif "coverage" in o:check("coverage "+key,.85<o["coverage"]<.99)
    elif "bonferroni_family_false_positive" in o:check("family error "+key,o["bonferroni_family_false_positive"]<o["uncorrected_family_false_positive"])
    elif "agreement" in o:check("independent implementation "+key,o["agreement"])
# Inject unreadable reserved values: no numeric conversion of prohibited values.
with tempfile.TemporaryDirectory() as tmp:
    q=Path(tmp)/"entradas/real";q.mkdir(parents=True);f=q/"sorteios.csv"
    with f.open("w",encoding="utf8") as out:
        out.write("concurso;d1;d2;d3;d4;d5;d6\n")
        for i in range(1,2560):out.write(f"{i};1;2;3;4;5;6\n")
        out.write("2560;RESERVA;NAO;LER;NEM;USAR;X\n")
    e=types.SimpleNamespace(MEGA_DATA=Path(tmp))
    d,ds=p.partition(e,p.DISC);v,vs=p.partition(e,p.VAL)
    check("strict discovery",len(d)==2019 and ds["last"]==2019)
    check("strict validation",len(v)==540 and vs["first"]==2020 and vs["last"]==2559)
    check("reserved values not parsed",ds["reserved_values_parsed"]==vs["reserved_values_parsed"]==0)
print(json.dumps({"checks":checks,"passed":all(checks.values()),"count":len(checks)},ensure_ascii=False))

