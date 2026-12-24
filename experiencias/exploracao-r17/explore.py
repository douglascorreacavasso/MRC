"""Bancada exploratória local. Manter reservas e homologação separadas."""
import sys,json,pathlib,hashlib,math
import run_r16 as r
old=r.old
def main():
    if len(sys.argv)!=3: raise ValueError("python explore.py fila.json pasta-experimental-existente")
    qfile=pathlib.Path(sys.argv[1]);d=pathlib.Path(sys.argv[2])
    if qfile.stat().st_size>1048576:raise ValueError('fila grande')
    q=json.loads(qfile.read_text())
    if not isinstance(q,list) or not 1<=len(q)<=64: raise ValueError("1–64 hipóteses por lote")
    seen=set();seeds=set()
    for p in d.glob('receipt-*.json'):
        x=json.loads(p.read_text());seen.add(x['input_sha256']);seeds.add(x['seed'])
    m=old.mod('mrc_native',old.MRC,old.NATIVE['mrc']);c=old.mod('mrcf_native',old.CURV,old.NATIVE['mrcf'])
    results=[]
    for j in q:
        seed=j['seed'];hyp=j['hypothesis'];protocol=j['protocol'];ks=j['k']
        if type(seed) is not int or not 2000000<=seed<=2**31-1 or not isinstance(hyp,str) or not 1<=len(hyp.strip())<=500 or not isinstance(protocol,str) or not 1<=len(protocol.strip())<=200 or not isinstance(ks,list) or not 1<=len(ks)<=8 or any(type(k) not in (int,float) or not math.isfinite(k) or not 0<=k<=20 for k in ks):raise ValueError('contrato inválido')
        if seed in seeds:results.append({'status':'duplicate','seed':seed,'native_calls':0});continue
        if j['class'] not in r.g14.CL or j['family'] not in r.F:raise ValueError('família/classe inválida')
        t,xy=r.gen(seed,j['class'],j['family'],j['noise'],j['rho'],j['subtype'],j['magnitude'])
        h=old.sha(old.enc([t.tolist(),xy]))
        if h in seen:results.append({'status':'duplicate','seed':seed,'native_calls':0});continue
        v=old.measure(t,xy,m,c)
        # Inspect all finite alternatives even if classification would reject. Invalid/missing remains invalid.
        trials=[{'k':k,**r.model(t,xy,k)} for k in ks] if v['raw'] is not None and all(a is not None and b is not None for a,b in xy) else []
        rec={'schema':'mrc-mrcf.exploration/1','status':'exploratory','promotion':'await_owner_no_promotion_available','seed':seed,'hypothesis':hyp,'protocol':protocol,'input_sha256':h,'native':v,'trials':trials,'fixture':j}
        key=old.sha(old.enc(rec))
        with (d/('receipt-'+key+'.json')).open('xb') as f:f.write(old.enc(rec)+b'\n')
        seen.add(h);seeds.add(seed);results.append({'status':'exploratory','seed':seed,'key':key,'native_calls':v['mrc_calls']+v['mrcf_calls'],'alternatives':len(trials)})
    print(json.dumps(results))
if __name__=='__main__':
    if len(sys.argv)!=3:raise ValueError('fila e diretório obrigatórios')
    lock=pathlib.Path(sys.argv[2])/'.queue-lock'
    with lock.open('x'):
        try:main()
        finally:lock.unlink()

