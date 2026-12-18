import json
import shutil
import tempfile
import types
import unittest
from pathlib import Path

import numpy as np

from ferramentas import calculos_json as e
from ferramentas import descobertas as dc
from ferramentas import dinamica_mega as dm
from ferramentas import previsao_mega as pm
from ferramentas.legado_mega import arch_modulo41_quantico as Q


def falso():
    d = Path(tempfile.mkdtemp())
    shutil.copytree(e.MEGA_DATA / "entradas", d / "entradas")
    return types.SimpleNamespace(MEGA_DATA=d, ROOT=e.ROOT, jobs=lambda p=None: []), d


class QuanticoTest(unittest.TestCase):
    def test_igual_ao_original(self):
        hist, concs = dm._hist(e.MEGA_DATA)
        i = 2000
        p = dm.quantico(hist, concs, i, 30)
        q = Q.caminhada_quantica(hist[concs[i - 1]], T=30, seed2=hist[concs[i - 2]])
        self.assertTrue(np.allclose(p, q))

    def test_massa_so_passado(self):
        hist, concs = dm._hist(e.MEGA_DATA)
        D = np.zeros((len(concs), 60), np.int8)
        for i, c in enumerate(concs):
            D[i, np.array(hist[c]) - 1] = 1
        a = dm.massa(D, 1500)
        D2 = D.copy()
        D2[1500:] = 0                      # apagar o futuro não muda nada
        self.assertEqual(a, dm.massa(D2, 1500))


class DescobertasTest(unittest.TestCase):
    def test_ciclo_de_vida(self):
        f, d = falso()
        self.addCleanup(shutil.rmtree, d)
        regra = {"se": [{"col": "x", "igual": "1"}], "alvo": "acumulou", "sentido": 1, "base": 0.5}
        dc.registrar(f, [{"tipo": "regra1", "descricao": "teste", "regra": regra, "estado": "candidata"}], 100)
        self.assertEqual(dc.registrar(f, [{"tipo": "regra1", "descricao": "teste", "regra": regra, "estado": "candidata"}], 100), 0)
        dc.reavaliar(f, lambda r, depois: {"n": 40, "acertos": 35, "p": 0.0001, "sentido_ok": True})
        self.assertEqual(dc.listar(f)["descobertas"][0]["estado"], "confirmada_futuro")
        dc.reavaliar(f, lambda r, depois: {"n": 60, "acertos": 20, "p": 0.9, "sentido_ok": False})
        self.assertEqual(dc.listar(f)["descobertas"][0]["estado"], "caiu")


class PrevisaoTest(unittest.TestCase):
    def test_congela_uma_vez_e_encadeia(self):
        f, d = falso()
        self.addCleanup(shutil.rmtree, d)
        from ferramentas import base_concursos as bc
        f.MEGA_DATA = d
        bc.construir(f, log=lambda *_: None)
        r1 = pm.gerar(f, log=lambda *_: None)
        self.assertIsNotNone(r1)
        self.assertIsNone(pm.gerar(f, log=lambda *_: None))       # não troca a previsão congelada
        linhas = (d / "automatico/previsoes.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(linhas), 1)
        reg = json.loads(linhas[0])
        h = reg.pop("hash")
        import hashlib
        self.assertEqual(hashlib.sha256(json.dumps(reg, sort_keys=True, ensure_ascii=False).encode()).hexdigest(), h)
        self.assertEqual(pm.pontuar(f, log=lambda *_: None)["concursos_conferidos"], 0)


if __name__ == "__main__":
    unittest.main()
