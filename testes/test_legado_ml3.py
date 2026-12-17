import csv
import datetime as dt
import shutil
import tempfile
import unittest
from pathlib import Path

from ferramentas import calculos_json as e
from ferramentas import cruzamento_total as ct
from ferramentas import seis_periodos as sp
from ferramentas import tecnicas_fechamento as tf
from ferramentas import tecnicas_legado as tl
from ferramentas.legado_mega import calendario_doug as cal

REAL = e.MEGA_DATA / "entradas/real/sorteios.csv"


class TecnicasLegadoTest(unittest.TestCase):
    def mega(self, n):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        (d / "entradas/real").mkdir(parents=True)
        linhas = REAL.read_text(encoding="utf-8-sig").splitlines()[: n + 1]
        (d / "entradas/real/sorteios.csv").write_text("\n".join(linhas) + "\n", encoding="utf-8")
        return d

    def test_incremental_igual_ao_completo(self):
        d = self.mega(260)
        tl.calcular(d, log=lambda *_: None)
        arq = d / "entradas/real/legado/tecnicas_chutes.csv"
        completo = arq.read_bytes()
        cn = (d / "entradas/real/legado/tecnicas_cn.csv").read_bytes()
        corte = [l for l in completo.decode().splitlines() if not l[:1].isdigit() or int(l.split(";")[0]) < 230]
        arq.write_text("\n".join(corte) + "\n", encoding="utf-8")
        info = tl.calcular(d, log=lambda *_: None)
        self.assertEqual(info["concursos_novos"], 31)
        self.assertIn("TEC_IA_COMBINADA_SO_PASSADO", tl.nomes_tecnicas())
        self.assertEqual(arq.read_bytes(), completo)
        self.assertEqual((d / "entradas/real/legado/tecnicas_cn.csv").read_bytes(), cn)

    def test_so_passado(self):
        # mudar o sorteio de um concurso não pode mudar o chute dele nem dos anteriores
        d = self.mega(120)
        tl.calcular(d, log=lambda *_: None)
        antes = (d / "entradas/real/legado/tecnicas_chutes.csv").read_text().splitlines()
        f = d / "entradas/real/sorteios.csv"
        ls = f.read_text().splitlines()
        ls[-1] = ls[-1].split(";")[0] + ";1;2;3;4;5;6"
        f.write_text("\n".join(ls) + "\n")
        shutil.rmtree(d / "entradas/real/legado")
        tl.calcular(d, log=lambda *_: None)
        depois = (d / "entradas/real/legado/tecnicas_chutes.csv").read_text().splitlines()
        # TEC_IA_COMBINADA do original usa o acerto do próprio concurso (documentado); a _SO_PASSADO não
        chute = lambda L: [";".join(x.split(";")[:8]) for x in L if ";TEC_IA_COMBINADA;" not in x]
        self.assertEqual(chute(antes), chute(depois))

    def test_vet_completa_com_1_2(self):
        self.assertEqual(tl._top6_vet({9: 1, 20: 1, 26: 1, 48: 1}), [9, 20, 26, 48, 1, 2])
        self.assertEqual(tl._top6_vet({}), [1, 2, 3, 4, 5, 6])


class GruposMinimosTest(unittest.TestCase):
    def test_grupo_de_duas(self):
        s = frozenset({1, 2, 3, 4, 5, 6})
        ch = {"A": frozenset({1, 2, 3, 40, 41, 42}), "B": frozenset({4, 5, 6, 50, 51, 52}),
              "C": frozenset({1, 10, 11, 12, 13, 14})}
        k, total, grupos = tf.grupos_minimos(ch, s)
        self.assertEqual((k, total), (2, 1))
        self.assertEqual(grupos[0]["tecnicas"], ["A", "B"])
        self.assertEqual(grupos[0]["dezenas_no_grupo"], 12)

    def test_respeita_limite_de_dezenas(self):
        s = frozenset({1, 2, 3, 4, 5, 6})
        ch = {"A": frozenset({1, 31, 32, 33, 34, 35}), "B": frozenset({2, 41, 42, 43, 44, 45}),
              "C": frozenset({3, 46, 47, 48, 49, 50}), "D": frozenset({4, 5, 6, 51, 52, 53})}
        self.assertEqual(tf.grupos_minimos(ch, s, limite=20)[0], None)   # 24 dezenas
        self.assertEqual(tf.grupos_minimos(ch, s, limite=24)[0], 4)


class CalendarioTest(unittest.TestCase):
    def test_igual_planilha_antiga(self):
        d = dt.date(2025, 10, 23)  # concurso 2931 na aba Visual: Ímpar, Dia do Aviador
        f = cal.calcular_features_data_full(d)
        self.assertEqual(f["ParidadeDaSemana"], "Ímpar")
        self.assertEqual(cal.DIAS_ESPECIAIS_DICT.get(cal.normalize_key(d)), "Dia do Aviador")
        self.assertTrue(cal.calcular_features_data_full(dt.date(2025, 12, 5))["ÉPeriodo13Salario"])


@unittest.skipUnless((e.MEGA_DATA / "entradas/real/legado/financeiro_completo.csv").is_file(), "sem dados do legado")
class DadosLegadoTest(unittest.TestCase):
    def test_contexto_tem_financeiro_lua_calendario(self):
        _, _, _, _, ctx = sp.contexto(e)
        c = ctx[3090]
        for chave in ("fin_ganhadores_6", "lua20h_estado_orbital", "cal_dia_especial", "ordem_subidas",
                      "ascendente_signo", "regente_dia"):
            self.assertIn(chave, c)
        com_fin = sum("fin_ganhadores_6" in v for v in ctx.values())
        self.assertGreater(com_fin, 2700)

    def test_bases_do_cruzamento_tem_legado(self):
        cols, origem = ct._load_columns(e)
        self.assertTrue(any(c.startswith("legado.financeiro_completo.") for c in cols))
        self.assertTrue(any(c.startswith("legado.lua_sp_20h.") for c in cols))
        self.assertTrue(any(c.startswith("legado.tecnicas_cn.c_") for c in cols))

    def test_ordem_de_saida_bate_com_sorteio(self):
        sort = {int(r["concurso"]): sorted(int(r[f"d{i}"]) for i in range(1, 7)) for r in
                csv.DictReader(REAL.read_text(encoding="utf-8-sig").splitlines(), delimiter=";")}
        fin = e.MEGA_DATA / "entradas/real/legado/financeiro_completo.csv"
        n = 0
        for r in csv.DictReader(fin.read_text(encoding="utf-8").splitlines(), delimiter=";"):
            if r["ordem_saida"]:
                self.assertEqual(sorted(int(x) for x in r["ordem_saida"].split()), sort[int(r["concurso"])])
                n += 1
        self.assertGreater(n, 2700)


if __name__ == "__main__":
    unittest.main()
