"""Recorrências de geometria medidas por captura, sem inferir todos os bugs."""
import json
from collections import Counter
from pathlib import Path

def analisar(telas):
    achados=[]; frequencia=Counter(); por_classe=Counter()
    for tela in telas:
        nome=tela['screen']; largura,altura=tela['size']
        vistos=set()
        for w in tela['widgets']:
            if not w['interactive']:continue
            x,y,ww,hh=w['rect']; rw,rh=w['requested']
            problemas=[]
            if x<0 or y<0 or x+ww>largura+1 or y+hh>altura+1:problemas.append('fora_da_area')
            if w['class'] in ('TButton','Button','TCheckbutton','Checkbutton') and (ww+3<rw or hh+3<rh):problemas.append('controle_comprimido')
            for problema in problemas:
                achados.append({'tela':nome,'tipo':problema,'classe':w['class'],'rotulo':w['label'],'retangulo':w['rect'],'solicitado':w['requested'],'perda_largura_px':max(0,rw-ww),'perda_altura_px':max(0,rh-hh)})
                por_classe[(problema,w['class'])]+=1;vistos.add(problema)
        frequencia.update(vistos)
    return {'telas_medidas':len(telas),'achados':achados,'frequencia_por_tela':dict(frequencia),'frequencia_por_classe':[{'tipo':k[0],'classe':k[1],'quantidade':v} for k,v in sorted(por_classe.items())], 'limite':'Somente widgets mapeados e geometria observada; não detecta sobreposição parcial, lógica, contraste ou controles ausentes.'}

def ler(pasta):
    return [s for p in sorted(Path(pasta).glob('*-layout.json')) for s in json.loads(p.read_text(encoding='utf-8'))]

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('pasta',type=Path);a=p.parse_args()
    print(json.dumps(analisar(ler(a.pasta)),ensure_ascii=False,indent=2))
