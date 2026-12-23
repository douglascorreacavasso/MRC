"""As 110 ideias: nada olha o futuro, os fechamentos garantem o que dizem, e a fila continua de onde parou (0.1.26)."""
import json
import shutil
import tempfile
import types
import unittest
from itertools import combinations
from pathlib import Path
from unittest import mock

import numpy as np

from ferramentas import calculos_json as e
from ferramentas import fechamentos as fe
from ferramentas import ideias_110 as I
from ferramentas import ideias_aprendizado as ia
from ferramentas import ideias_ceu as ic
from ferramentas import ideias_nucleo as nu
from ferramentas import ideias_prova as ip


def pasta(teste, ate=None):
    d = Path(tempfile.mkdtemp())
    teste.addCleanup(shutil.rmtree, d, True)
    shutil.copytree(e.MEGA_DATA / "entradas", d / "entradas")
    if ate:
        p = d / "entradas/real/sorteios.csv"
        L = p.read_text(encoding="utf-8-sig").splitlines()
        p.write_text("\n".join(L[:1] + [x for x in L[1:] if int(x.split(";")[0]) <= ate]) + "\n", encoding="utf-8")
    return types.SimpleNamespace(MEGA_DATA=d, ROOT=e.ROOT, HOME=d, jobs=lambda p=None: [])


class PassadoTest(unittest.TestCase):
    def test_nenhuma_nota_usa_o_futuro(self):
        """Com menos concursos, as notas dos concursos em comum têm de sair iguais."""
        ate = 2400
        A, B = nu.carregar(pasta(self)), nu.carregar(pasta(self, ate))
        F = I.modulos()
        k = B["ids"].index(ate) + 1
        olhou = 0
        # 79 e 83 escolhem a fórmula no trecho de descoberta e por isso só valem no placar gravado antes
        for n in (46, 47, 48, 53, 75, 76, 77, 78):
            x, y = F[n](A).get("proximo") or {}, F[n](B).get("proximo") or {}
            self.assertEqual(set(x), set(y), n)
            for nome in x:
                olhou += 1
                self.assertTrue(np.allclose(np.asarray(x[nome], float)[:k], np.asarray(y[nome], float)[:k], atol=1e-4), (n, nome))
        self.assertGreater(olhou, 5)
        self.assertEqual(ip.ESCOLHIDAS, {"FORMULA_EVOLUIDA", "MOTORES_DIFERENTES"})

    def test_acha_o_plantado_e_nao_inventa(self):
        C = nu.carregar(pasta(self))
        self.assertGreater(ia.achar_plantado(C, .1, 7)[1], 5)
        self.assertLess(abs(ia.achar_plantado(C, 0, 8)[1]), 3.5)


class FechamentoTest(unittest.TestCase):
    def test_garantia(self):
        for v, g in ((10, 4), (12, 4), (10, 5)):
            J = fe.construir(v, g, 0)
            self.assertEqual(fe.conferir(J, v, g), 0)
            for c in list(combinations(range(v), 6))[::7]:
                self.assertTrue(any(len(set(c) & set(j)) >= g for j in J))
        self.assertGreater(fe.conferir(J[1:], v, g), 0)


class FilaTest(unittest.TestCase):
    def test_continua_e_repete_so_o_que_falta(self):
        f = pasta(self)
        feitas = []

        def fn(n):
            def g(C):
                feitas.append(n)
                if n == 3:
                    raise ValueError("quebrou")
                if n == 4:
                    raise ic.SemDado("sem internet")
                return {"veredito": "confirmada", "resumo": f"{nu.mil(1234567)} e 2.5", "numeros": {"x": np.float64(1)}, "proximo": {"T": np.tile(np.arange(60.), (C["n"] + 1, 1))}}
            return g
        with mock.patch.object(I, "TITULOS", {n: f"t{n}" for n in range(1, 6)}), mock.patch.object(I, "INTERNET", ()), mock.patch.object(I, "modulos", lambda: {n: fn(n) for n in range(1, 6)}):
            I.ordenar(f, [5, 1])
            r = I.calcular(f, log=lambda m: None)
            self.assertEqual((feitas, r["erros"]), ([5, 1, 2, 3, 4], 1))
            R = I.estado(f)["ideias"]
            self.assertEqual(R["1"]["resumo"], "1.234.567 e 2,5")
            self.assertEqual((R["3"]["veredito"], R["4"]["veredito"]), ("erro", "esperando dado"))
            self.assertEqual(I.pendentes(f), [])
            st = I.estado(f)
            del st["ideias"]["2"]                              # como se tivesse fechado no meio
            I._gravar(I._arq(f), st)
            I.calcular(f, log=lambda m: None)
            self.assertEqual(feitas[5:], [2])
            self.assertRaises(ValueError, I.ordenar, f, [1, 1])
            self.assertEqual(I.resumo(f)["ideias"][0]["n"], 5)
        P = json.loads((Path(f.MEGA_DATA) / "entradas/real/legado/i110_proximo.json").read_text(encoding="utf-8"))
        self.assertEqual(P["pools"]["T:6"], list(range(55, 61)))

    def test_todas_tem_conta_e_titulo(self):
        self.assertEqual(sorted(I.modulos()), list(range(1, 111)))
        self.assertEqual(sorted(I.TITULOS), list(range(1, 111)))


class PainelTest(unittest.TestCase):
    def test_jogos(self):
        f = pasta(self)
        self.assertGreater(I.jogos(f, {"tipo": "nota", "dezenas": [1, 3, 5, 7, 10, 12]})["popularidade_0_a_100"], I.jogos(f, {"tipo": "nota", "dezenas": [38, 41, 49, 52, 55, 60]})["popularidade_0_a_100"])
        self.assertRaises(ValueError, I.jogos, f, {"tipo": "nota", "dezenas": [1, 1, 2, 3, 4, 5]})
        J = I.jogos(f, {"tipo": "gerar", "quantos": 8})["jogos"]
        self.assertEqual(len(J), 8)
        self.assertTrue(all(len(set(a) & set(b)) <= 2 for a, b in combinations(J, 2)))

    def test_buscador_acha_o_real_e_nao_o_ruido(self):
        g = np.random.default_rng(1)
        n = 1500
        a = g.normal(0, .01, n)
        b = .6 * np.r_[np.zeros(2), a[:-2]] + g.normal(0, .01, n)
        T = "\n".join(["a;b;ruido"] + [f"{100 * np.exp(x):.4f};{50 * np.exp(y):.4f};{z:.4f}" for x, y, z in zip(np.cumsum(a), np.cumsum(b), g.normal(0, 1, n))])
        r = I.buscar_em_tabela(T)
        self.assertEqual([x["padrao"] for x in r["achados"] if x["confirmou"]], ["variação de a, 2 linha(s) antes → variação de b"])
        self.assertRaises(ValueError, I.buscar_em_tabela, "a;b\n1;2")

    def test_reconhece_e_le_ideia(self):
        self.assertEqual(I.reconhecer("x.json", '{"calculos": []}')["origem"], "MRC")
        self.assertEqual(I.reconhecer("PETR4.csv", "Date,Open,Close\n" + "2026-01-02,1,2\n" * 9)["acao"], "buscador")
        self.assertEqual(I.reconhecer("tsuru.txt", "vinco do tsuru")["origem"], "ORIGAMI")
        f = pasta(self)
        self.assertEqual(I.ler_ideia(f, "Se a dezena está atrasada e a Lua cheia, então sai mais")["situacao"], "dá para calcular")
        self.assertEqual(I.ler_ideia(f, "bom dia pessoal")["situacao"], "ainda não dá para calcular")

    def test_diz_por_que_parou(self):
        f = pasta(self)
        self.assertIn("Tudo calculado", I.situacao(f)["texto"])
        self.assertIn("memória", I.situacao(f, {"aviso": "memória livre baixa"})["texto"])
        f.jobs = lambda p=None: [{"id": "a", "state": "pausado", "pause": "1", "finished": 1, "total": 2, "updated": 0}]
        self.assertIn("em pausa", I.situacao(f)["texto"])


class LoteriaTest(unittest.TestCase):
    def test_baixa_aos_poucos_e_mede(self):
        g = np.random.default_rng(2)
        D = {i: sorted(int(x) + 1 for x in g.choice(80, 5, replace=False)) for i in range(1, 1001)}
        C = {"md": Path(tempfile.mkdtemp())}
        self.addCleanup(shutil.rmtree, C["md"], True)
        (C["md"] / "entradas/real/legado").mkdir(parents=True)

        def buscar(jogo, n=None):
            n = n or 1000
            return {"numero": n, "listaDezenas": [f"{x:02d}" for x in D[n]]}
        d, u = ip.outra_loteria(C, "quina", buscar, por_rodada=600, pausa=0)
        self.assertEqual((len(d), u), (600, 1000))
        d, _ = ip.outra_loteria(C, "quina", buscar, por_rodada=600, pausa=0)
        self.assertEqual(d, D)
        r = ip.buscar_padroes(d, 80, 5)
        self.assertFalse(any(x["confirmou"] for x in r["variantes"]))
        self.assertLess(abs(r["bolas"]["z_da_desigualdade"]), 3.5)


class AstralTest(unittest.TestCase):
    def test_base_passa_do_fim_da_tabela(self):
        from ferramentas import base_concursos as bc
        f = pasta(self)
        com_data = max(int(x.split(";")[0]) for x in (f.MEGA_DATA / "entradas/real/legado/datas_concursos.csv").read_text(encoding="utf-8-sig").splitlines()[1:] if x.split(";")[1])
        bc.construir(f, log=lambda m: None)
        self.assertEqual(int(bc.carregar(f)[-1]["concurso"]), min(com_data, I._ultimo_concurso(f)))


if __name__ == "__main__":
    unittest.main()
