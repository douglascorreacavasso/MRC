"""Auditoria histórica e controle sintético dos seletores de cobertura."""
import argparse
import hashlib
import json
from math import comb
from pathlib import Path

import numpy as np


def hits(grupos, resultados):
    return np.take_along_axis(grupos, resultados[:, None, :], axis=2).sum(axis=2)


def selecionar(grupos, acertos):
    # Cada decisão usa os 60 concursos anteriores. Os pesos somam evidência
    # de fechamento e usam acertos parciais para desempatar.
    recompensa = 6 * (acertos == 6) + acertos
    soma = np.vstack((np.zeros(grupos.shape[1]), recompensa.cumsum(axis=0)))
    recente = soma[60:-1] - soma[:-61]
    consenso = (grupos * grupos.sum(axis=1, keepdims=True)).sum(axis=2)
    return {
        "fixo": np.zeros(len(grupos) - 60, dtype=int),
        "recente": recente.argmax(axis=1),
        "concordancia": consenso[60:].argmax(axis=1),
    }


def medir(grupos, resultados, tamanho):
    acertos = hits(grupos, resultados)
    base = acertos[60:, 0]
    resumo = {}
    for nome, escolha in selecionar(grupos, acertos).items():
        serie = acertos[np.arange(60, len(grupos)), escolha]
        resumo[nome] = {
            "media": float(serie.mean()),
            "fechamentos": int((serie == 6).sum()),
            "conversoes_5_para_6": int(((base == 5) & (serie == 6)).sum()),
            "fechamentos_perdidos": int(((base == 6) & (serie < 6)).sum()),
            "acertos_expulsos": int((grupos[60:, 0] & ~grupos[np.arange(60, len(grupos)), escolha] &
                np.eye(60, dtype=bool)[resultados[60:]].any(axis=1)).sum()),
        }
    resumo["referencia"] = {
        "media": tamanho / 10,
        "fechamentos_esperados": len(base) * comb(tamanho, 6) / comb(60, 6),
        "n": len(base),
    }
    return resumo


def controles(grupos):
    rng = np.random.default_rng(3096)
    universo = np.arange(60)
    # Controle de grupo fixo: em 40% dos sorteios sintéticos, seis dezenas
    # vêm da variante ativa. A variante alterna a cada 200 concursos.
    def rodada(plantado):
        resultados = np.empty((len(grupos), 6), dtype=int)
        regime = np.arange(len(grupos)) // 200 % grupos.shape[1]
        for i, variante in enumerate(regime):
            fonte = np.flatnonzero(grupos[i, variante]) if plantado and rng.random() < .4 else universo
            resultados[i] = rng.choice(fonte, 6, replace=False)
        acertos = hits(grupos, resultados)
        escolha = selecionar(grupos, acertos)["recente"]
        janela = np.arange(60, len(grupos))
        ganho = int((acertos[janela, escolha] == 6).sum() - (acertos[janela, 0] == 6).sum())
        # Variantes idênticas contam como a mesma escolha no concurso.
        recuperou = (grupos[janela, escolha] == grupos[janela, regime[60:]]).all(axis=1)
        return ganho, float(recuperou.mean())

    calibracao = [rodada(False)[0] for _ in range(60)]
    limiar = sorted(calibracao)[56]
    nulos = [rodada(False)[0] for _ in range(60)]
    plantados = [rodada(True) for _ in range(60)]
    return {
        "semente": 3096, "rodadas_por_etapa": 60,
        "limiar_ganho_fechamentos": limiar,
        "alarmes_falsos": sum(x > limiar for x in nulos),
        "deteccoes": sum(x > limiar for x, _ in plantados),
        "fracao_media_regime_recuperado": float(np.mean([y for _, y in plantados])),
    }


def testar_trocas(matrizes, reais, concursos):
    """Troca uma dezena quando há mais apoio fora do que dentro do grupo."""
    apoio = matrizes[36].sum(axis=1)
    resultado = np.eye(60, dtype=bool)[reais].any(axis=1)
    desempate = (np.arange(60) - np.array(concursos)[:, None]) % 60
    saida = {}
    for tamanho in (20, 36):
        base = matrizes[tamanho][:, 0]
        entrada = np.where(~base, 60 * apoio - desempate, -100).argmax(axis=1)
        retirada = np.where(base, 60 * apoio + desempate, 1000).argmin(axis=1)
        linhas = np.arange(len(base))
        ativa = apoio[linhas, entrada] > apoio[linhas, retirada]
        ganhou = ativa & resultado[linhas, entrada]
        perdeu = ativa & resultado[linhas, retirada]
        anterior = (base & resultado).sum(axis=1)
        posterior = anterior + ganhou.astype(int) - perdeu.astype(int)
        casos = np.array(concursos)
        saida[tamanho] = {}
        for nome, corte in {
            "total": casos > 0,
            "ate_2484": casos <= 2484,
            "2485_a_3084": (casos > 2484) & (casos <= 3084),
            "3085_a_3094": casos > 3084,
        }.items():
            saida[tamanho][nome] = {
                "n": int(corte.sum()),
                "trocas": int((corte & ativa).sum()),
                "acertos_inseridos": int((corte & ganhou).sum()),
                "acertos_expulsos": int((corte & perdeu).sum()),
                "fechamentos_base": int((corte & (anterior == 6)).sum()),
                "fechamentos_com_troca": int((corte & (posterior == 6)).sum()),
                "conversoes_5_para_6": concursos_convertidos(casos, corte, anterior, posterior),
                "fechamentos_perdidos": int((corte & (anterior == 6) & (posterior < 6)).sum()),
            }
    return saida


def concursos_convertidos(casos, corte, anterior, posterior):
    return casos[corte & (anterior == 5) & (posterior == 6)].tolist()


def testar_grupos_40(matrizes, reais, concursos):
    base = matrizes[36][:, 0]
    apoio = matrizes[36].sum(axis=1)
    voto20 = matrizes[20].sum(axis=1)
    verdade = np.eye(60, dtype=bool)[reais].any(axis=1)
    acumulado = np.vstack((np.zeros(60, dtype=int), verdade.cumsum(axis=0)))
    i = np.arange(len(base))
    recente = acumulado[i] - acumulado[np.maximum(i - 60, 0)]
    anterior = (base & verdade).sum(axis=1)
    empate = (np.arange(60) - np.array(concursos)[:, None]) % 60
    metodos = {
        "apoio_36": (apoio, True),
        "frequencia_60": (recente, True),
        "atraso_60": (-recente, True),
        "ponte_20_36": (6 * voto20 + apoio, True),
        "apoio_e_frequencia": (61 * apoio + recente, True),
        "consenso_livre": (6 * apoio + voto20, False),
    }
    metricas = {}
    grupos = {}
    for nome, (score, preservar) in metodos.items():
        ranking = 60 * score - empate
        if preservar:
            ranking += (int(np.ptp(ranking)) + 1) * base
        indices = np.argsort(-ranking, axis=1)[:, :40]
        selecionado = np.zeros_like(base)
        selecionado[i[:, None], indices] = True
        posterior = (selecionado & verdade).sum(axis=1)
        grupos[nome] = indices
        metricas[nome] = {}
        for faixa, corte in {
            "total": i >= 0,
            "validacao": (np.array(concursos) >= 2485) & (np.array(concursos) <= 3084),
            "janela_final_reutilizada": np.array(concursos) >= 3085,
        }.items():
            faltantes = 6 - anterior[corte]
            metricas[nome][faixa] = {
                "n": int(corte.sum()),
                "media": float(posterior[corte].mean()),
                "fechamentos": int((posterior[corte] == 6).sum()),
                "base36": int((faltantes == 0).sum()),
                "casos_5_base": int((faltantes == 1).sum()),
                "conversoes": int(((faltantes == 1) & (posterior[corte] == 6)).sum()),
                "fechamentos_perdidos": int(((faltantes == 0) & (posterior[corte] < 6)).sum()),
                "referencia_40_uniforme": float(corte.sum() * comb(40, 6) / comb(60, 6)),
                "referencia_extensao_aleatoria": sum(
                    comb(4, int(m)) / comb(24, int(m)) for m in faltantes if m <= 4
                ),
            }
    escolhido = max(metodos, key=lambda nome: metricas[nome]["validacao"]["fechamentos"])
    return {
        "escolhido_na_validacao": escolhido,
        "metodos": metricas,
        "grupo_escolhido_por_concurso": {
            c: sorted((g + 1).tolist()) for c, g in zip(concursos, grupos[escolhido])
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("historico", type=Path)
    parser.add_argument("saida", type=Path)
    args = parser.parse_args()
    bruto = args.historico.read_bytes()
    registros = sorted(json.loads(bruto), key=lambda r: r["concurso"])
    concursos = [r["concurso"] for r in registros]
    assert concursos == list(range(concursos[0], concursos[-1] + 1))
    reais = np.array([r["resultado"] for r in registros]) - 1
    nomes = ("voto_ponderado", "nucleo", "ponte", "contraste", "consenso")
    matrizes = {}
    for tamanho in (20, 36):
        listas = np.array([[r["fusoes"][f"{tamanho}_{nome}"]["numeros"] for nome in nomes]
                           for r in registros]) - 1
        matrizes[tamanho] = np.eye(60, dtype=bool)[listas].any(axis=2)
        assert (matrizes[tamanho].sum(axis=2) == tamanho).all()

    rastreio = {}
    for tamanho, grupos in matrizes.items():
        acertos = hits(grupos, reais)
        casos = []
        for i in np.flatnonzero(acertos[:, 0] == 5):
            faltante = next(d for d in reais[i] if not grupos[i, 0, d])
            alternativas = [nome for j, nome in enumerate(nomes) if grupos[i, j, faltante]]
            casos.append({
                "concurso": concursos[i], "faltante": int(faltante + 1),
                "no_36_base": bool(matrizes[36][i, 0, faltante]),
                "em_algum_36": bool(matrizes[36][i, :, faltante].any()),
                "variantes_com_faltante": alternativas,
                "variantes_que_fecham": [nome for j, nome in enumerate(nomes) if acertos[i, j] == 6],
            })
        rastreio[tamanho] = casos

    relatorio = {
        "afinamento_20_36_40": cruzar_bases(matrizes, reais, concursos),
        "faixa": [concursos[0], concursos[-1]], "sha256_origem": hashlib.sha256(bruto).hexdigest(),
        "rastreio": rastreio,
        "seletores": {t: medir(g, reais, t) for t, g in matrizes.items()},
        "controle_sintetico_36": controles(matrizes[36]),
        "troca_por_apoio_36": testar_trocas(matrizes, reais, concursos),
        "grupos_40": testar_grupos_40(matrizes, reais, concursos),
    }
    args.saida.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "faixa": relatorio["faixa"],
        "rastreio": {t: [len(c), sum(x["no_36_base"] for x in c), sum(x["em_algum_36"] for x in c),
                        sum(bool(x["variantes_que_fecham"]) for x in c)] for t, c in rastreio.items()},
        "afinamento": relatorio["afinamento_20_36_40"],
    }))


def cruzar_bases(matrizes, reais, concursos):
    grupos = matrizes[36]
    verdade = np.eye(60, dtype=bool)[reais].any(axis=1)
    linhas = np.arange(len(grupos))
    prefixo = np.vstack((np.zeros(60, dtype=int), verdade.cumsum(axis=0)))
    frequencia = prefixo[linhas] - prefixo[np.maximum(linhas - 60, 0)]
    apoio = grupos.sum(axis=1)
    empate = (np.arange(60) - np.array(concursos)[:, None]) % 60
    acertos = hits(grupos, reais)
    escolhas = {
        "fixo": np.zeros(len(grupos), dtype=int),
        "nucleo": np.ones(len(grupos), dtype=int),
        "ponte": np.full(len(grupos), 2),
        "contraste": np.full(len(grupos), 3),
        "consenso": np.full(len(grupos), 4),
    }
    escolhas.update({nome: np.r_[np.zeros(60, dtype=int), escolha]
                     for nome, escolha in selecionar(grupos, acertos).items() if nome != "fixo"})
    cortes = {"total": linhas >= 60, "validacao": (np.array(concursos) >= 2485) &
              (np.array(concursos) <= 3084), "final_reutilizado": np.array(concursos) >= 3085}
    base20 = matrizes[20][:, 0]
    saida = {}
    for nome, escolha in escolhas.items():
        base36 = grupos[linhas, escolha]
        h36 = (base36 & verdade).sum(axis=1)
        for regra, score in {"frequencia": frequencia, "apoio": 61 * apoio + frequencia}.items():
            ranking = 60 * score - empate
            idx40 = np.argsort(-(ranking + (int(np.ptp(ranking)) + 1) * base36), axis=1)[:, :40]
            # Dentro dos 36, preservar prioridade das dezenas do grupo de 20
            # e preencher as vagas restantes com o mesmo ranking.
            prioridade20 = ranking + (int(np.ptp(ranking)) + 1) * base20
            idx20 = np.argsort(-np.where(base36, prioridade20, -np.inf), axis=1)[:, :20]
            h20 = verdade[linhas[:, None], idx20].sum(axis=1)
            h40 = verdade[linhas[:, None], idx40].sum(axis=1)
            saida[f"{nome}/{regra}"] = {
                faixa: {
                    "n": int(corte.sum()),
                    "6_de_6_em_20_36_40": [int((corte & (h == 6)).sum()) for h in (h20, h36, h40)],
                    "5_ou_mais_em_20": int((corte & (h20 >= 5)).sum()),
                    "recuperados_36_para_40": int((corte & (h36 == 5) & (h40 == 6)).sum()),
                }
                for faixa, corte in cortes.items()
            }
    saida["20_original"] = {
        faixa: {"fechamentos": int((corte & ((base20 & verdade).sum(axis=1) == 6)).sum()),
                "5_ou_mais": int((corte & ((base20 & verdade).sum(axis=1) >= 5)).sum())}
        for faixa, corte in cortes.items()
    }
    return saida


if __name__ == "__main__":
    main()
