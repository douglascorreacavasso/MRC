"""Treino isolado do MRC em qualidade óptica sintética do ORIGAMI.
Recebe JSON produzido por experiments/origami_optics_20261215.py no VOTRA.
Não altera banco local, pesos de produção ou fórmulas.
Uso: python programa/ferramentas/experimento_origami_optica.py dados.json
"""
import math, random, json, sys
from pathlib import Path
from aprendizado_local import fresh, update

def features(r):return [r['dark_fraction'],r['bright_fraction'],r['contrast_p05_p95']/255,math.log1p(r['laplacian_variance'])/10,0.,0.]
def target(r):return 1. if r['condition']!='clear' else -1.
def predict(m,x):return math.tanh(sum(v*math.tanh(sum(w*f for w,f in zip(row,x))+b) for v,row,b in zip(m['v'],m['w'],m['b']))+m['c'])
def score(m,data):
    return {'mse':sum((predict(m,features(r))-target(r))**2 for r in data)/len(data),'correct':sum((predict(m,features(r))>=0)==(target(r)>0) for r in data),'n':len(data)}
def run(rows):
    train=[r for r in rows if r['shape'].endswith('5')];hold=[r for r in rows if r['shape'].endswith('7')]
    if len(train)!=72 or len(hold)!=72:raise ValueError('Conjunto sintético inesperado')
    m=fresh('origami:synthetic_optical_degradation');before=score(m,hold)
    for epoch in range(100):
        random.Random(epoch).shuffle(train)
        for r in train:update(m,features(r),target(r),False)
    after=score(m,hold);heuristic=sum((r['laplacian_variance']<20)==(target(r)>0) for r in hold)
    return {'before':before,'after':after,'heuristic_correct':heuristic,'train_unique':len(train),'updates':m['n'],'weights':m,'promoted':False}
if __name__=='__main__':
    print(json.dumps(run(json.loads(Path(sys.argv[1]).read_text())['rows']),indent=2))
