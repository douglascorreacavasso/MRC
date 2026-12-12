"""Estratégia reutilizável de descoberta e validação por períodos recorrentes."""
from collections import defaultdict
from itertools import groupby

import numpy as np


def auditar_recorrencia(perfis, sucessos, referencia):
    """Recebe perfis observáveis antes do alvo e sucessos binários em ordem temporal."""
    if not (len(perfis) == len(sucessos) == len(referencia)):
        raise ValueError("Perfis e placares devem compartilhar a mesma série temporal.")
    by_profile = defaultdict(list)
    for perfil, indices in groupby(range(len(perfis)), key=perfis.__getitem__):
        start = stop = next(indices)
        for stop in indices:
            pass
        outcomes = np.asarray(sucessos[start:stop + 1], dtype=bool)
        controls = np.asarray(referencia[start:stop + 1], dtype=bool)
        by_profile[str(perfil)].append((
            start, stop - start + 1, int(outcomes.sum()),
            int((outcomes & ~controls).sum()), int((controls & ~outcomes).sum()),
        ))
    result = {}
    for perfil, periods in by_profile.items():
        found = next((i for i, period in enumerate(periods) if period[2]), None)
        later = periods[found + 1:] if found is not None else []
        result[perfil] = {
            "periodos": len(periods),
            "primeiro_periodo_com_acerto": periods[found][0] if found is not None else None,
            "recorrencias_avaliadas": len(later),
            "recorrencias_com_acerto": sum(p[2] > 0 for p in later),
            "ganhos_posteriores": sum(p[3] for p in later),
            "perdas_posteriores": sum(p[4] for p in later),
        }
    return result


def combinar_perfis(pontuacoes, distancias):
    """Mistura pontuações de perfis conhecidos conforme distância pré-observada."""
    distancias = np.asarray(distancias, dtype=float)
    if distancias.ndim != 1 or np.any(~np.isfinite(distancias)) or np.any(distancias < 0):
        raise ValueError("Distâncias devem ser finitas e não negativas.")
    if not len(distancias) or len(pontuacoes) != len(distancias):
        raise ValueError("Forneça uma distância por perfil candidato.")
    iguais = distancias == 0
    pesos = iguais.astype(float) if iguais.any() else distancias.min() / distancias
    return np.average(pontuacoes, axis=0, weights=pesos)
