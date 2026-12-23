"""Rastreador automático (0.1.27): nada olha o futuro, acha o que foi plantado e não inventa onde não há nada."""
import shutil
import tempfile
import types
import unittest
from pathlib import Path

import numpy as np

from ferramentas import calculos_json as e
from ferramentas import rastreador as R


def pasta(teste):
    d = Path(tempfile.mkdtemp())
    teste.addCleanup(shutil.rmtree, d, True)
    shutil.copytree(e.MEGA_DATA / "entradas", d / "entradas")
    return types.SimpleNamespace(MEGA_DATA=d, ROOT=e.ROOT, HOME=d, jobs=lambda p=None: [])


class RastreadorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.C = R.carregar(types.SimpleNamespace(MEGA_DATA=Path(e.MEGA_DATA), ROOT=e.ROOT))

    def plantar(self, regra, semente=5):
        D = R.inventar(self.C["n"], np.random.default_rng(semente))
        rng = np.random.default_rng(semente + 1)
        for t in range(400, len(D)):
            y = regra(D, t, rng)
            if y is not None and not D[t, y]:
                D[t, rng.choice(np.flatnonzero(D[t]))] = 0
                D[t, y] = 1
        return R.Mesa(self.C, D, externos=False)

    def test_acha_eco_plantado(self):
        def regra(D, t, rng):
            return (7 * rng.choice(np.flatnonzero(D[t - 37])) + 12) % 60 if rng.random() < .2 else None
        T = self.plantar(regra)
        m = R._ecos_e_pares(T)["eco"]
        r = m.L[0][1]
        self.assertEqual((r["k"], r["t"], r["direcao"]), (37, [60, 7, 12], 1))
        z = T.medir(r)
        self.assertGreater(min(z["validacao"], z["reserva"]), 3)
        self.assertAlmostEqual(m.L[0][0], z["descoberta"], places=2)

    def test_acha_situacao_plantada(self):
        E = R.situacoes(self.C, 2019)["final_do_concurso"]
        T = self.plantar(lambda D, t, rng: 16 if E[t] == 4 and rng.random() < .35 else None)
        r = R._condicionais(T)["dezena"].L[0][1]
        self.assertEqual((r["y"], r["direcao"]), (17, 1))
        self.assertIn(["final_do_concurso", 4], r["se"])

    def test_contas_rapidas_iguais_as_da_receita(self):
        """O z da busca em bloco tem de ser o mesmo da receita medida sozinha, em todos os tipos."""
        T = R.Mesa(self.C)
        rng = np.random.default_rng(1)
        B = {**R._ecos_e_pares(T), "trio": R._trios(T, (1, 2), ((5, 9),)), "relogio": R._relogios(T, range(5, 30)), "conta": R._contas(T, [(1, 2), (3, 3), (9, 4)]),
             **R._condicionais(T, rng, 2000), "formula": R._formulas(T, rng, 40, 2)}
        B["refinado"] = R._refinar(T, [r for m in B.values() for _, r in m.L[:6]])
        for tipo, m in B.items():
            for z, r in m.L[:8] + m.L[-4:]:
                self.assertAlmostEqual(z, T.medir(r)["descoberta"], delta=.02, msg=(tipo, r))
                self.assertTrue(R.descrever(r))

    def test_nenhuma_nota_usa_o_futuro(self):
        T = R.Mesa(self.C)
        D = self.C["D"].copy()
        D[2600:] = R.inventar(len(D) - 2600, np.random.default_rng(3))
        X = R.Mesa(self.C, D)
        for k in T.E:
            self.assertTrue((T.E[k][:2601] == X.E[k][:2601]).all(), k)
        for k in T.G:
            self.assertTrue(np.allclose(T.G[k][:2601], X.G[k][:2601], atol=1e-3), k)
        for r in ({"tipo": "eco", "k": 3, "t": [61, 60, 0]}, {"tipo": "conta", "i": 1, "j": 4, "op": "-", "s": 7}, {"tipo": "trio", "x": 5, "x2": 9, "k": 2, "k2": 3, "y": 8}):
            r["direcao"] = 1
            self.assertTrue(np.allclose(T.nota(r)[:2601], X.nota(r)[:2601]), r)

    def test_texto_da_receita_diz_a_dezena_certa(self):
        """eco e conta: a dezena que o texto descreve é a que a nota aponta."""
        D = np.zeros((3, 60), np.float32)
        D[0, 9] = D[1, 24] = 1                               # saiu a 10, depois a 25
        h = np.roll(R._juntar(D[1:2], D[0:1], "+"), 5, 1)    # 25 + 10 + (5 − 1) = 39
        self.assertEqual(int(h[0].argmax()) + 1, 39)
        self.assertIn("mais 4,", R.descrever({"tipo": "conta", "i": 1, "j": 2, "op": "+", "s": 5, "direcao": 1}))
        h = np.roll(R._juntar(D[1:2], D[0:1], "-"), 5, 1)    # 25 − 10 + (5 + 1) = 21
        self.assertEqual(int(h[0].argmax()) + 1, 21)
        self.assertIn("mais 6,", R.descrever({"tipo": "conta", "i": 1, "j": 2, "op": "-", "s": 5, "direcao": 1}))
        m = R.MAPA_T[R.QUAL_T[(60, 7, 12)]]                  # 10 × 7 + 6 = 76, volta 16
        self.assertEqual(int(m[9]) + 1, 16)
        self.assertIn("× 7 + 6", R.descrever({"tipo": "eco", "k": 1, "t": [60, 7, 12], "direcao": 1}))

    def test_rodada_grava_e_nao_repete(self):
        d = pasta(self)
        a = R.rodada(d, log=lambda m: None)
        b = R.rodada(d, log=lambda m: None)
        st = R.estado(d)
        self.assertEqual((a["rodada"], b["rodada"], st["rodadas"]), (1, 2, 2))
        self.assertEqual(st["tentativas"], a["tentativas"] + b["tentativas"])
        self.assertLess(st["por_tipo"]["refinado"]["melhor_z"], 8)
        self.assertEqual(len({R.chave(x["receita"]) for x in st["cofre"]}), len(st["cofre"]))
        p = __import__("json").loads((d.MEGA_DATA / "entradas/real/legado/rastreio_proximo.json").read_text(encoding="utf-8"))
        self.assertEqual({k: len(v) for k, v in p["pools"].items()}, {"comite:6": 6, "comite:12": 12, "comite:16": 16, "comite:20": 20})
        self.assertTrue(R.resumo(d)["resumo"])


if __name__ == "__main__":
    unittest.main()
