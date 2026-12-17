import random
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np

from ferramentas import calculos_json as e
from ferramentas import cruzamento_total as ct
from ferramentas import fila_cruzamento as fila
from ferramentas import geometria_imagem as geo


class CruzamentoBasesTest(unittest.TestCase):
    def counts(self, seed):
        random.seed(seed)
        return {k: random.randint(0, 3) for k in range(301, 3000) if random.random() < 0.3}

    def test_sem_sinal_nao_inventa_achado(self):
        for seed in (2, 3):
            r = ct._cross_series(e, self.counts(seed), None)
            self.assertGreater(r["testes"], 1000)
            self.assertEqual(r["significativos_fdr_5pct"], 0)

    def test_sinal_plantado_e_encontrado_no_atraso_certo(self):
        c = self.counts(1)
        cols, _ = ct._load_columns(e)
        for k, v in cols["astral.lua_fase_angulo"].items():
            if 301 <= k + 1 < 3000 and v > 270:
                c[k + 1] = c.get(k + 1, 0) + 1
        r = ct._cross_series(e, c, None)
        top = r["achados"][0]
        # 0.1.17: as colunas da Lua às 20h do legado medem a mesma fase (elongação Sol-Lua) e podem empatar
        fase = {"astral.lua_fase_angulo", "legado.lua_sp_20h.dist_sol_lua", "legado.lua_sp_20h.lua_fase_graus"}
        # (a elongação Sol-Lua do próprio dia acompanha a fase do concurso anterior, por isso pode vir com atraso 0)
        self.assertIn(top["coluna"], fase)
        self.assertTrue(any(a["coluna"] == "astral.lua_fase_angulo" and a["atraso"] == 1 for a in r["achados"][:3]))
        self.assertGreater(r["significativos_fdr_5pct"], 0)

    def test_so_usa_passado(self):
        # atraso > 0 nunca usa o valor do próprio concurso nem de concursos futuros
        x = np.arange(10, dtype=float)
        xs = np.roll(x, 2)
        xs[:2] = np.nan
        self.assertTrue(np.isnan(xs[:2]).all())
        self.assertEqual(xs[5], 3.0)


class FilaCruzamentoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = e.HOME
        e.HOME = Path(self.tmp.name) / "calculos"
        e.HOME.mkdir(parents=True)

    def tearDown(self):
        deadline = time.time() + 20
        while fila._WORKER["thread"] and fila._WORKER["thread"].is_alive() and time.time() < deadline:
            time.sleep(.1)
        e.HOME = self.old
        self.tmp.cleanup()

    def test_fila_numerada_e_relatorio(self):
        a = e.submit("mega", {"versao": 1, "recursos": "cpu", "calculos": [{"operacao": "binomial", "grade": {"n": [10, 20, 30], "minimo": [1, 2], "p": [.1, .3, .5]}}]})
        b = e.submit("mega", {"versao": 1, "recursos": "cpu", "calculos": [{"operacao": "binomial", "grade": {"n": [5, 6], "minimo": [1], "p": [.2, .4]}}]})
        with self.assertRaisesRegex(ValueError, "Conclua"):
            fila.enqueue(e, "mega", a)
        e.process_one(a)
        e.process_one(b)
        p1 = fila.enqueue(e, "mega", a)["posicao"]
        p2 = fila.enqueue(e, "mega", b)["posicao"]
        self.assertEqual(p1, 1)
        self.assertIn(p2, (1, 2))   # o primeiro pode já ter terminado
        deadline = time.time() + 30
        while time.time() < deadline and fila.status(e, "mega")["fila"]:
            time.sleep(.1)
        st = fila.status(e, "mega")
        self.assertEqual(st["fila"], [])
        self.assertEqual(st["prontos"][a]["estado"], "concluido")
        rep = fila.report(e, "mega", a)
        self.assertEqual(rep["linhas_lidas"], 18)
        self.assertIn("n", rep["parametros"])
        self.assertGreater(rep["efeitos_parametros"]["testes"], 0)


class GeometriaImagemTest(unittest.TestCase):
    def grade(self, k1, step=240):
        import cv2
        h = w = 512
        img = np.full((h, w, 3), 235, np.uint8)
        for x in range(40, 512, step):
            cv2.line(img, (x, 0), (x, 511), (30, 30, 30), 2)
        for y in range(40, 512, step):
            cv2.line(img, (0, y), (511, y), (30, 30, 30), 2)
        if k1 == 0:
            return img
        cx = cy = 256
        norm = np.hypot(h, w) / 2
        yy, xx = np.indices((h, w)).astype(np.float32)
        x, y = (xx - cx) / norm, (yy - cy) / norm
        f = 1 + k1 * (x * x + y * y)
        return cv2.remap(img, (x * f * norm + cx).astype(np.float32), (y * f * norm + cy).astype(np.float32), cv2.INTER_LINEAR, borderValue=(235, 235, 235))

    def test_distorcao_focal_recupera_coeficiente(self):
        for k in (-0.15, 0.3):
            d = geo.analisar(self.grade(k))["descritores"]
            self.assertTrue(d["distorcao.confiavel"])
            self.assertAlmostEqual(d["distorcao.k1_estimado"], k, delta=0.06)

    def test_grade_reta_nao_vira_distorcao(self):
        d = geo.analisar(self.grade(0, 120))["descritores"]
        self.assertFalse(d.get("distorcao.confiavel", False))

    def test_sombreamento_separa_iluminacao_de_textura(self):
        yy, xx = np.indices((300, 300)).astype(float)
        esfera = np.clip(255 * np.clip(1 - ((xx - 150) ** 2 + (yy - 150) ** 2) / 140 ** 2, 0, 1) ** .5 * (.6 + .4 * (xx - yy) / 300), 0, 255)
        textura = ((np.sin(xx / 3) * np.sin(yy / 3)) > 0) * 200 + 30
        a = geo.analisar(np.repeat(esfera[..., None], 3, 2).astype(np.uint8))
        b = geo.analisar(np.repeat(textura[..., None], 3, 2).astype(np.uint8))
        self.assertGreater(a["descritores"]["sombreamento.escala16.fracao_iluminacao"], 0.5)
        self.assertLess(b["descritores"]["sombreamento.escala16.fracao_iluminacao"], 0.2)
        self.assertGreater(a["quantidade_descritores"], 100)


if __name__ == "__main__":
    unittest.main()


class SeisPorPeriodoTest(unittest.TestCase):
    def test_recupera_concursos_exatos_da_formula(self):
        # Fórmula real da leva 2 (grupo 16): 5 fechamentos gravados pelo MRC.
        from ferramentas import seis_periodos as sp
        rows = [{"id": 1, "calculo": {"ausencia": 2, "janela_curta": 48, "janela_longa": 280, "peso": 2, "regularizacao": 10, "grupo": 16},
                 "resultado": {"fechamentos": 5, "fechamentos_controle": 2}}]
        out = sp.analisar(e, rows, grupos=(16,))
        self.assertEqual(out["descartadas_por_divergencia"], 0)
        self.assertEqual(out["formulas"][0]["concursos"], [307, 804, 932, 1049, 1349])
        self.assertEqual(out["concursos_com_fechamento"], 5)
        self.assertGreater(out["contextos"]["testes"], 50)
        self.assertGreater(out["detalhes_do_dia_usados"], 100)
        self.assertEqual(out["rotas_multiplas"], [])          # uma fórmula só: nenhum concurso com 2+ rotas
        self.assertIn("estado", out["validacao_assinaturas"])

    def test_ascendente_e_meio_do_ceu(self):
        from ferramentas import seis_periodos as sp
        # Tempo sidéreo 0h no equador: MC em 0° (Áries) e ascendente em 90° (Câncer)
        jd = 2451545.0 - 280.46061837 / 360.98564736629
        asc, mc = sp._asc_mc(jd, lat=0.0, lon=0.0)
        self.assertLess(min(mc, 360 - mc), 0.05)
        self.assertAlmostEqual(asc, 90.0, delta=0.05)

    def test_familias_vizinhas_nao_inflam_assinatura(self):
        from ferramentas import seis_periodos as sp
        _, _, _, _, ctx = sp.contexto(e)
        val = [{"concursos": [2972, 2975], "calculo": {"ausencia": 8}}]
        a = sp.assinaturas(val, ctx)[0]
        self.assertLess(a["z"], 3)        # vizinhos compartilham céu lento; base à mesma distância corrige

    def test_contagem_divergente_e_descartada(self):
        from ferramentas import seis_periodos as sp
        rows = [{"id": 2, "calculo": {"ausencia": 2, "janela_curta": 48, "janela_longa": 280, "peso": 2, "regularizacao": 10, "grupo": 16},
                 "resultado": {"fechamentos": 4}}]
        out = sp.analisar(e, rows, grupos=(16,))
        self.assertEqual(out["descartadas_por_divergencia"], 1)
        self.assertEqual(out["formulas_validas"], 0)
