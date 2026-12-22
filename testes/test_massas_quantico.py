import json
import shutil
import tempfile
import types
import unittest
from pathlib import Path

import numpy as np

from ferramentas import atualizar_resultados as ar
from ferramentas import calculos_json as e
from ferramentas import cobertura_mega as cm
from ferramentas import massas_quantico as mq


def pasta_temporaria(teste):
    d = Path(tempfile.mkdtemp())
    teste.addCleanup(shutil.rmtree, d, True)
    shutil.copytree(e.MEGA_DATA / "entradas", d / "entradas")
    return d


def doc_pequeno():
    d = {"versao": 1, "tipo": mq.TIPO, "leva": 30, "inicio": 1000, "ultimo_concurso": 3090, "processos": 1,
         "eixos": {"fonte": ["massa", "antipovo"], "janela": [12], "astro": ["nenhum", "lua"], "forca": [2, 5],
                   "acumulo": [0, 8], "passos": [3, 12]},
         "grupo": [12, 20], "faixa_ranking": [0, 20, 40], "alvo": [500, 804, 1049]}
    d["total"] = mq.total_de(d)
    return d


class ContaTest(unittest.TestCase):
    def test_so_usa_o_passado(self):
        """Apagar o concurso t e tudo depois não muda a linha t de nenhuma fonte, moeda ou fase."""
        a = mq.contexto(e.MEGA_DATA, 1500)
        b = mq.contexto(e.MEGA_DATA, 1700)
        i = a["n"]                                          # em a é o próximo concurso; em b já saiu
        for k in ("pressao", "sequencia", "volume_ant", "popular_ant", "mov_micro", "mov_mini", "mov_periodo", "movimento"):
            np.testing.assert_allclose(a[k][i], b[k][i], err_msg=k)
        for cfg in mq.SERIES.values():
            pa = mq.caminhada(a, *cfg[:5], [cfg[5]])[cfg[5]][i]
            pb = mq.caminhada(b, *cfg[:5], [cfg[5]])[cfg[5]][i]
            np.testing.assert_allclose(pa, pb, atol=1e-5)

    def test_caminhada_conserva_probabilidade(self):
        C = mq.contexto(e.MEGA_DATA, 900)
        for T, p in mq.caminhada(C, "povo", 12, "todos", 5, 8, [5, 60]).items():
            np.testing.assert_allclose(p.sum(axis=1), 1, atol=1e-3, err_msg=str(T))

    def test_ids_e_execucoes_sem_repetir(self):
        d = mq.validar(doc_pequeno())
        ex, _ = mq.execucoes(d)
        self.assertEqual(len(ex), 2 * 2 * (1 + 2))          # "nenhum" conta uma vez, não uma por força
        self.assertEqual(d["total"], 12 * 2 * 3 * 2)
        r = [json.dumps(mq.receita(d, d["inicio"] + k)) for k in range(d["total"])]
        self.assertEqual(len(set(r)), d["total"])
        with self.assertRaises(ValueError):
            mq.validar({**d, "total": 1})


class LevaTest(unittest.TestCase):
    def test_roda_pausa_retoma_e_confere(self):
        casa, antigo = Path(tempfile.mkdtemp()), e.HOME
        self.addCleanup(shutil.rmtree, casa, True)
        self.addCleanup(setattr, e, "HOME", antigo)
        e.HOME = casa
        d = doc_pequeno()
        job = e.submit("mega", d)
        self.assertEqual(e.submit("mega", d), job)
        e.process(job)
        s = cm.summary(e, job)
        self.assertEqual((s["estado"], s["concluidas"]), ("concluido", d["total"]))
        self.assertEqual(s["massas_quantico"]["rankings"], 24)
        self.assertGreaterEqual(24, s["massas_quantico"]["rankings_distintos"])
        # cada fechamento guardado é conferido de novo, direto da receita
        C = mq.contexto(e.MEGA_DATA, d["ultimo_concurso"])
        pos = {k: i for i, k in enumerate(C["ids"])}
        n = 0
        for r in cm.results(e, job):
            c = r["calculo"]
            o = mq.ordem(mq.caminhada(C, *[c[k] for k in mq.EIXOS[:-1]], [c["passos"]])[c["passos"]])
            for k in r["resultado"]["casos_seis"]:
                g = o[pos[k], c["inicio_ranking"]:c["inicio_ranking"] + c["grupo"]]
                self.assertEqual(C["D"][pos[k], g].sum(), 6)
                n += 1
        total = sum(v["fechamentos"] for v in s["por_grupo"].values())
        self.assertGreater(total, 0)
        self.assertGreaterEqual(total, n)


class CaixaTest(unittest.TestCase):
    def resposta(self, n, dez):
        return {"numero": n, "listaDezenas": [f"{x:02d}" for x in dez], "dataApuracao": "10/12/2026", "acumulado": True,
                "valorArrecadado": 1e7, "valorAcumuladoProximoConcurso": 5e6,
                "listaRateioPremio": [{"faixa": 3, "numeroDeGanhadores": 1000, "valorPremio": 900.5}]}

    def test_acrescenta_e_nunca_troca(self):
        d = pasta_temporaria(self)
        arq = d / "entradas/real/sorteios.csv"
        antes = arq.read_text(encoding="utf-8-sig").splitlines()
        ult = int(antes[-1].split(";")[0])
        r = {ult + 1: self.resposta(ult + 1, [6, 5, 4, 3, 2, 1]), ult + 2: self.resposta(ult + 2, [10, 20, 30, 40, 50, 60])}
        busca = lambda k=None: r[ult + 2] if k is None else r.get(k) or self.resposta(k, [1, 2, 3, 4, 5, 7])  # noqa: E731
        s = ar.atualizar(d, log=lambda m: None, buscar=busca)
        self.assertEqual(s["novos"], [ult + 1, ult + 2])
        self.assertTrue(s["divergentes"])                   # a Caixa falsa discorda dos antigos: só avisa
        depois = arq.read_text(encoding="utf-8").splitlines()
        self.assertEqual(depois[:len(antes)], antes)
        self.assertEqual(depois[len(antes)], f"{ult + 1};1;2;3;4;5;6")
        fin = ar._ler(d / "entradas/real/legado/financeiro_completo.csv")[0]
        self.assertEqual(fin[-1]["premio_4"], "900.5")
        self.assertEqual(ar.atualizar(d, buscar=busca), {"consulta": "recente"})


class PrazoTest(unittest.TestCase):
    def test_so_vale_previsao_antes_do_sorteio(self):
        from ferramentas import previsao_mega as pm
        r = lambda c, d: {"concurso": c, "gerado_em": d + " 10:00:00"}  # noqa: E731
        regs = [r(1, "2026-12-18"), r(2, "2026-12-20"), r(2, "2026-12-22"), r(2, "2027-01-01"), r(3, "2026-12-22")]
        ok, fora = pm._validas(regs, {1: "2026-12-13", 2: "2027-01-01"})
        self.assertEqual({k: v["gerado_em"][:10] for k, v in ok.items()}, {2: "2026-12-22", 3: "2026-12-22"})
        self.assertEqual([x["concurso"] for x in fora], [1, 2])

    def test_data_oficial_do_proximo(self):
        d = pasta_temporaria(self)
        ult = int((d / "entradas/real/sorteios.csv").read_text(encoding="utf-8-sig").split()[-1].split(";")[0])
        (d / "caixa_json").mkdir()
        (d / f"caixa_json/{ult}.json").write_text(json.dumps({"dataProximoConcurso": "01/01/2027", "numeroConcursoProximo": ult + 1}))
        self.assertEqual(ar.proximo_oficial(d), (ult + 1, "2027-01-01"))
        self.assertEqual(mq.contexto(d)["datas"][-1].isoformat(), "2027-01-01")


class HipotesesTest(unittest.TestCase):
    def test_grava_series_e_hipoteses(self):
        d = pasta_temporaria(self)
        f = types.SimpleNamespace(MEGA_DATA=d, ROOT=e.ROOT, jobs=lambda p=None: [])
        r = mq.hipoteses(f, log=lambda m: None)
        self.assertEqual(r["hipoteses"], 15)
        px = json.loads((d / "entradas/real/legado/massas_quantico_proximo.json").read_text(encoding="utf-8"))
        self.assertTrue(all(len(p[g]) == int(g) for p in px["pools"].values() for g in p))
        cab = (d / "entradas/real/legado/massas_quantico_por_concurso.csv").read_text(encoding="utf-8").splitlines()[0]
        self.assertTrue(all(c.startswith(("concurso", "pre_mq_", "pos_mq_")) for c in cab.split(";")))


if __name__ == "__main__":
    unittest.main()
