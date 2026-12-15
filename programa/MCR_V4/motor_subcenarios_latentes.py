# -*- coding: utf-8 -*-
"""Motor genérico de busca de subcenários latentes.

Entrada: matriz numérica (casos x atributos) e máscaras de alvos possíveis.
Não conhece Mega-Sena, astrologia, imagens ou áudio. Adaptadores de projeto
convertem seus dados para este contrato.
"""
from __future__ import annotations
import heapq
import numpy as np

COEFS=np.array([-7,-5,-3,-2,-1,1,2,3,5,7],dtype=np.int16)

def _predizer(Z, spec):
    if spec[0]==2:
        _,i,j,a,b,o=spec; return np.mod(a*Z[:,i]+b*Z[:,j]+o,60).astype(np.int16)
    _,i,j,k,a,b,c,o=spec; return np.mod(a*Z[:,i]+b*Z[:,j]+c*Z[:,k]+o,60).astype(np.int16)

def buscar_subcenarios(matriz, alvos, treino, validacao, teste, ciclos=1_000_000, semente=20261207, manter=800, progresso=None):
    X=np.asarray(matriz,float); med=np.nanmedian(X,axis=0,keepdims=True); X=np.where(np.isfinite(X),X,med)
    Z=np.mod(np.rint(X),60).astype(np.int16); n,p=Z.shape; rng=np.random.default_rng(semente)
    heaps={nome:[] for nome in alvos}; serial=0
    lote=2000
    for inicio in range(0,ciclos,lote):
        specs=[]
        for _ in range(min(lote,ciclos-inicio)):
            serial+=1
            if serial%3:
                i,j=rng.integers(0,p,2);a,b=rng.choice(COEFS,2);o=int(rng.integers(0,60));specs.append((2,int(i),int(j),int(a),int(b),o))
            else:
                i,j,k=rng.integers(0,p,3);a,b,c=rng.choice(COEFS,3);o=int(rng.integers(0,60));specs.append((3,int(i),int(j),int(k),int(a),int(b),int(c),o))
        preds=np.stack([_predizer(Z,s) for s in specs])
        for nome,mask in alvos.items():
            hit=mask[np.arange(n)[None,:],preds]
            ht=hit[:,treino].sum(1); hv=hit[:,validacao].sum(1)
            # Preserva os melhores do treino por lote; validação só desempata depois.
            take=np.argpartition(ht,-min(manter,len(ht)))[-min(manter,len(ht)):]
            h=heaps[nome]
            for q in take:
                item=((int(ht[q]),int(hv[q]),-specs[q][0]),inicio+int(q),specs[q])
                if len(h)<manter:heapq.heappush(h,item)
                elif item[0]>h[0][0]:heapq.heapreplace(h,item)
        if progresso and (inicio+lote)%100000==0:progresso(min(inicio+lote,ciclos),ciclos)
    saida={}
    for nome,h in heaps.items():
        # Entre sobreviventes do treino, validação decide; teste é aberto só depois.
        elite=sorted(h,key=lambda z:(z[0][1],z[0][0],z[0][2]),reverse=True)[:50]; itens=[]
        for chave,ordem,spec in elite:
            pred=_predizer(Z,spec); hit=alvos[nome][np.arange(n),pred]
            itens.append({"ordem":ordem,"spec":list(spec),"treino":int(hit[treino].sum()),"validacao":int(hit[validacao].sum()),
                          "teste":int(hit[teste].sum()),"predicoes_teste":(pred[teste]+1).tolist(),"acertos_teste":hit[teste].astype(int).tolist()})
        saida[nome]=itens
    return saida

