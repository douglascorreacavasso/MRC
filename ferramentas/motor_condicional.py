"""Motor universal de frequência condicional, com avaliação temporal prequential."""
import math


def validar(t):
    allowed = {'operacao', 'nome', 'serie', 'corte', 'janela', 'ordem', 'regularizacao'}
    if set(t) - allowed:
        raise ValueError('campos desconhecidos no motor condicional')
    y = t.get('serie')
    if not isinstance(y, list) or not 60 <= len(y) <= 100000 or any(type(v) is not int or v not in (0, 1) for v in y):
        raise ValueError('serie deve conter 60 a 100000 valores binários inteiros')
    for key, lo, hi in [('corte', 30, len(y)-30), ('janela', 10, len(y)), ('ordem', 1, 8), ('regularizacao', 1, 10000)]:
        v = t.get(key)
        if type(v) is not int or not lo <= v <= hi:
            raise ValueError(f'{key}: inteiro entre {lo} e {hi}')
    if t['janela'] <= t['ordem']:
        raise ValueError('janela deve ser maior que ordem')
    return t


def previsoes(t):
    """A previsão de t é construída estritamente com observações anteriores a t."""
    validar(t)
    y = t['serie']; w = t['janela']; k = t['ordem']; r = t['regularizacao']
    counts = [0]*(1 << k); hits = [0]*(1 << k)
    contexts = [-1]*len(y)
    mask = (1 << k)-1; state = 0; total = 0; successes = 0
    for i, event in enumerate(y):
        if i >= k:
            contexts[i] = state
        # Exclui resultados fora da janela antes de estimar o próximo caso.
        old = i-w-1
        if old >= 0:
            total -= 1; successes -= y[old]
            ctx = contexts[old]
            if ctx >= 0:
                counts[ctx] -= 1; hits[ctx] -= y[old]
        base = (successes+1)/(total+2)
        ctx = contexts[i]
        n = counts[ctx] if ctx >= 0 else 0
        h = hits[ctx] if ctx >= 0 else 0
        yield (h+r*base)/(n+r), base, n
        total += 1; successes += event
        if ctx >= 0:
            counts[ctx] += 1; hits[ctx] += event
        state = ((state << 1) | event) & mask


def avaliar(t):
    validar(t)
    y = t['serie']; c = t['corte']
    blocks = {'exploracao': [0.,0.,0.,0.,0,0], 'teste': [0.,0.,0.,0.,0,0]}
    # A ordem e os hiperparâmetros são fixos; a janela usa apenas o passado de cada evento.
    for i,(p,b,n) in enumerate(previsoes(t)):
        if i < max(t['ordem'],10):
            continue
        q = blocks['exploracao' if i<c else 'teste']; v = y[i]
        q[0] += (v-p)**2; q[1] += (v-b)**2
        q[2] -= math.log(p if v else 1-p); q[3] -= math.log(b if v else 1-b)
        q[4] += 1; q[5] += int(n == 0)
    out = {}
    for name,(bp,bb,lp,lb,n,empty) in blocks.items():
        out[name] = {'n':n,'brier_candidato':bp/n,'brier_controle':bb/n,
                     'ganho_brier':(bb-bp)/n,'log_loss_candidato':lp/n,'log_loss_controle':lb/n,
                     'contextos_sem_amostra':empty}
    out['veredito'] = 'candidato_exploratorio' if all(out[x]['ganho_brier']>0 and out[x]['log_loss_candidato']<out[x]['log_loss_controle'] for x in blocks) else 'sem_ganho_consistente'
    out['status_cientifico'] = 'retrospectivo; requer validação independente e correção por seleção'
    out['metodo'] = 'frequencia_condicional_regularizada_v1'
    return out
