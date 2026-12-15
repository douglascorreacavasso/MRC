"""Auditoria universal de resultados pareados, cronológicos e por blocos.
Não aprende com o holdout, nem afirma que os dados de entrada foram gerados sem vazamento.
"""
import hashlib
import json
import math

def validar(t):
    keys={"operacao","nome","candidato","controle","corte","bloco","hipoteses"}
    if set(t)-keys:
        raise ValueError("campos de auditoria desconhecidos")
    a,b=t.get("candidato"),t.get("controle")
    if not isinstance(a,list) or not isinstance(b,list) or len(a)!=len(b) or not 40<=len(a)<=100000:
        raise ValueError("duas séries binárias pareadas, de 40 a 100000 casos")
    if any(type(x) is not int or x not in (0,1) for x in a+b):
        raise ValueError("placares devem ser inteiros 0 ou 1")
    corte,bloco,m=t.get("corte"),t.get("bloco"),t.get("hipoteses")
    if type(corte) is not int or not 20<=corte<=len(a)-20:
        raise ValueError("corte deve deixar pelo menos 20 casos de cada lado")
    if type(bloco) is not int or not 1<=bloco<=(len(a)-corte)//10:
        raise ValueError("teste exige pelo menos 10 blocos completos")
    if (len(a)-corte)//bloco>1000:
        raise ValueError("use blocos maiores: máximo de 1000 blocos")
    if type(m) is not int or not 1<=m<=1000000000:
        raise ValueError("declare o número de hipóteses pesquisadas")
    return t

def placar(a,b):
    g=sum(x>y for x,y in zip(a,b))
    p=sum(x<y for x,y in zip(a,b))
    return {"n":len(a),"ganhos":g,"perdas":p,"saldo":g-p,
            "taxa_candidato":sum(a)/len(a),"taxa_controle":sum(b)/len(b)}

def avaliar(t):
    validar(t)
    a,b=t["candidato"],t["controle"]
    c,w,m=t["corte"],t["bloco"],t["hipoteses"]
    s=placar(a[:c],b[:c]); test=placar(a[c:],b[c:])
    deltas=[sum(a[i:i+w])-sum(b[i:i+w]) for i in range(c,len(a)-w+1,w)]
    pos=sum(x>0 for x in deltas); neg=sum(x<0 for x in deltas); n=pos+neg
    p=sum(math.comb(n,k) for k in range(pos,n+1))/(2**n) if n else 1.
    adj=min(1.,p*m)
    # Uma avaliação retrospectiva nunca é promovida a prova prospectiva.
    verdict="candidato_para_validacao_independente" if s["saldo"]>0 and test["saldo"]>0 and n>=10 and adj<=.05 else "sem_evidencia_suficiente"
    return {"tipo":"auditoria_temporal_pareada_v1","exploracao":s,"teste":test,
            "blocos_positivos":pos,"blocos_negativos":neg,"blocos_neutros":len(deltas)-n,
            "casos_fora_dos_blocos":(len(a)-c)%w,
            "p_sinal_unilateral":p,"p_bonferroni":adj,"hipoteses_declaradas":m,
            "veredito":verdict,"status_cientifico":"retrospectivo",
            "sha256_entrada":hashlib.sha256(json.dumps(t,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
            "limitacao":"Teste de sinal pressupõe blocos aproximadamente independentes e simetria sob o nulo. Corte, blocos e hipóteses devem ser fixados antes do teste; não verifica a proveniência das previsões."}
