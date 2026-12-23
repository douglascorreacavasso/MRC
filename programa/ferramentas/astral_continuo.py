"""Ideia 56: a tabela astral continua sozinha depois do último concurso da tabela embutida (MRC 0.1.26).

Mesmas colunas e convenções da tabela original, que foram conferidas coluna a coluna nos concursos em que ela existe
(ver testes). Colunas que não deu para reproduzir com certeza ficam vazias, em vez de inventadas.
Efemérides: astronomy-engine, às 20:00 de São Paulo.
"""
from datetime import date

import numpy as np

ASTROS = ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu", "nod")
ORBES = ((0, 8, 1), (60, 5, 2), (90, 7, 3), (120, 7, 4), (180, 8, 5))
DIGNIDADE = {"sol": {0: 1, 4: 2, 6: -2, 10: -1}, "lua": {1: 1, 3: 2, 7: -2, 9: -1}, "mer": {2: 2, 5: 2, 8: -1, 11: -1},
             "ven": {0: -1, 1: 2, 5: -2, 6: 2, 7: -1, 11: 1}, "mar": {0: 2, 1: -1, 3: -2, 6: -1, 7: 2, 9: 1},
             "jup": {2: -1, 3: 1, 5: -1, 8: 2, 9: -2, 11: 2}, "sat": {0: -2, 3: -1, 4: -1, 6: 1, 9: 2, 10: 2}}


def _am():
    try:
        from . import astro_mapas as am
    except ImportError:
        import astro_mapas as am
    return am


def nodo_verdadeiro(t):
    """Nodo norte pela órbita da Lua naquele instante (a tabela original usa o verdadeiro, não o médio)."""
    ae = _am().ae
    e = ae.GeoMoonState(t)
    g = ae.Rotation_EQJ_ECT(t)
    r, v = (np.array([x.x, x.y, x.z]) for x in (ae.RotateVector(g, ae.Vector(e.x, e.y, e.z, t)), ae.RotateVector(g, ae.Vector(e.vx, e.vy, e.vz, t))))
    h = np.cross(r, v)
    return float(np.degrees(np.arctan2(h[0], -h[1]))) % 360


def longitudes(t):
    L = [float(x) for x in _am().longitudes(t)][:10]
    return L + [nodo_verdadeiro(t)]


def _raiz(n, mestres=()):
    while n > 9 and n not in mestres:
        n = sum(int(x) for x in str(n))
    return n


def aspecto(a, b):
    d = abs((a - b + 180) % 360 - 180)
    for alvo, orbe, cod in ORBES:
        if abs(d - alvo) <= orbe:
            return cod
    return 0


def linha(concurso, dia: date):
    am = _am()
    L = longitudes(am._tempo(dia, 20))
    antes, depois = (longitudes(am._tempo(dia, h)) for h in (14, 26))
    r = {"concurso": str(concurso)}
    for i, a in enumerate(ASTROS):
        v = float((depois[i] - antes[i] + 180) % 360 - 180) * 2
        s = int(L[i] // 30)
        r.update({f"{a}_lon": f"{L[i]:.3f}", f"{a}_vel": f"{v:.4f}", f"{a}_signo": str(s), f"{a}_grau": f"{L[i] % 30:.2f}",
                  f"{a}_retro": str(int(v < 0)), f"{a}_dign": str(DIGNIDADE.get(a, {}).get(s, 0))})
    for i in range(11):
        for j in range(i + 1, 11):
            r[f"asp_{ASTROS[i]}_{ASTROS[j]}"] = str(aspecto(L[i], L[j]))
    fase = (L[1] - L[0]) % 360
    o = dia.toordinal()
    r.update(lua_fase=f"{fase:.1f}", tithi=str(int(fase // 12) + 1), dia_tronco=str((o + 4) % 10 + 1), dia_ramo=str((o + 2) % 12 + 1),
             tzolkin_tom=str((o + 9) % 13 + 1), tzolkin_selo=str((o + 1) % 20 + 1))
    ano = dia.year - (dia.month <= 2 and L[0] < 315 and L[0] > 270)
    mes = int(((L[0] - 315) % 360) // 30)
    r.update(ano_tronco=str((ano - 4) % 10 + 1), ano_ramo=str((ano - 4) % 12 + 1), mes_ramo=str((mes + 2) % 12 + 1),
             mes_tronco=str((((ano - 4) % 10) * 2 + 2 + mes) % 10 + 1))
    pessoal = _raiz(11 + 3 + dia.year)
    r.update(dia_universal=str(_raiz(sum(int(x) for x in dia.isoformat() if x.isdigit()), (11, 22, 33))), ano_pessoal_mega=str(pessoal),
             dia_pessoal_mega=str(_raiz(pessoal + dia.month + dia.day)))
    return r


def completar(ids, lookup, datas):
    """Linhas novas {concurso: (longitudes, linha)} para os concursos com data que a tabela não tem."""
    novas = {}
    for k in ids:
        if k in lookup:
            continue
        d = datas.get(k)
        if not d:
            break                                            # sem data não há céu; e a sequência não pode ter buraco
        r = linha(k, d if isinstance(d, date) else date.fromisoformat(str(d)[:10]))
        novas[k] = ([float(r[a + "_lon"]) % 360 for a in ASTROS[:10]], r)
    return novas
