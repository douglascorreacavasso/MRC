# -*- coding: utf-8 -*-
"""Núcleo comum: funde grupos de 20 e 36 sem consultar o resultado."""
from collections import Counter

METODOS = ("voto_ponderado", "nucleo", "ponte", "contraste", "consenso")

def _rank(score, tamanho):
    return frozenset(n for n, _ in sorted(score.items(), key=lambda kv: (-kv[1], kv[0]))[:tamanho])

def fundir(grupos20, grupos36, tamanho, metodo):
    """Recebe dict nome→iterável. Retorna grupo determinístico de `tamanho`."""
    g20={k:set(v) for k,v in grupos20.items()}; g36={k:set(v) for k,v in grupos36.items()}
    c20=Counter(n for g in g20.values() for n in g); c36=Counter(n for g in g36.values() for n in g)
    score={n:0.0 for n in range(1,61)}
    if metodo=="voto_ponderado":
        for n in score: score[n]=2.0*c20[n]+c36[n]
    elif metodo=="nucleo":
        for n in score: score[n]=3.0*min(c20[n],c36[n])+c20[n]+.5*c36[n]
    elif metodo=="ponte":
        # Preserva núcleo dos 20 e completa com o anel mais confirmado dos 36.
        for n in score: score[n]=2.5*c20[n]+c36[n]+(1.5 if c20[n] and c36[n] else 0)
    elif metodo=="contraste":
        # Abre espaço para faltantes recorrentes no anel 36\20 sem abandonar o núcleo.
        for n in score: score[n]=1.35*c20[n]+1.15*c36[n]+(.8 if c36[n]>=max(2,len(g36)//2) and not c20[n] else 0)
    elif metodo=="consenso":
        total=max(1,len(g20)+len(g36))
        for n in score: score[n]=(c20[n]+c36[n])/total + .25*(c20[n]>0) + .15*(c36[n]>0)
    else:
        raise ValueError("método de fusão desconhecido: "+str(metodo))
    return _rank(score,tamanho)

def todas_fusoes(grupos20, grupos36):
    return {(tam,met):fundir(grupos20,grupos36,tam,met) for tam in (20,36) for met in METODOS}

def fundir_preservando(base, grupos20, grupos36, trocas=1, margem=1.0):
    """Mantém a família diversa e só troca quando a votação externa supera a interna pela margem."""
    base=set(base); c20=Counter(n for g in grupos20.values() for n in g); c36=Counter(n for g in grupos36.values() for n in g)
    score={n:2.0*c20[n]+c36[n] for n in range(1,61)}
    for _ in range(trocas):
        dentro=min(base,key=lambda n:(score[n],n)); fora=max((n for n in range(1,61) if n not in base),key=lambda n:(score[n],-n))
        if score[fora]-score[dentro] < margem: break
        base.remove(dentro); base.add(fora)
    return frozenset(base)
