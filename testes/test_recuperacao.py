"""Regressões do checkpoint com falhas sintéticas, sem tocar nos bancos reais."""
import contextlib
import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from ferramentas import calculos_json as e

class Recovery(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.old=e.HOME
        e.HOME=Path(self.tmp.name)
    def tearDown(self):
        e.HOME=self.old
        self.tmp.cleanup()

    def make_job(self):
        return e.submit("teste-isolado",{"versao":1,"recursos":"cpu","calculos":[{"operacao":"simular_binomial","n":1,"p":1,"minimo":1,"amostras":25}]})

    def test_falha_retomada_sem_recontagem(self):
        job=self.make_job()
        offsets=[]
        def chunk(t,offset,count):
            offsets.append(offset)
            if offset==10:
                raise RuntimeError("falha injetada")
            return count
        with patch.object(e,"CHUNK",10),patch.object(e.os,"cpu_count",return_value=1),patch.object(e,"cpu_chunk",side_effect=chunk):
            with self.assertRaisesRegex(RuntimeError,"falha injetada"): e.process(job)
        s=e.status(job)
        self.assertEqual((s["state"],s["samples"],s["finished"]),("erro",10,0))
        with patch.object(e,"CHUNK",10),patch.object(e,"cpu_chunk",side_effect=lambda t,o,n:n) as fn:
            e.process(job)
            self.assertEqual([a.args[1] for a in fn.call_args_list],[10,20])
        s=e.status(job)
        self.assertEqual((s["state"],s["samples"],s["finished"]),("concluido",25,1))
        with contextlib.closing(e.connect(e.job_path(job)/"job.sqlite")) as db:
            r=json.loads(db.execute("SELECT result FROM tasks").fetchone()[0])
        self.assertEqual(r["favoraveis"],25)

    def test_pausa_persistida(self):
        job=self.make_job()
        def chunk(t,offset,count):
            with contextlib.closing(e.connect(e.job_path(job)/"job.sqlite")) as db,db:
                e.put(db,pause=1)
            return count
        with patch.object(e,"CHUNK",10),patch.object(e.os,"cpu_count",return_value=1),patch.object(e,"cpu_chunk",side_effect=chunk):
            e.process(job)
        self.assertEqual((e.status(job)["state"],e.status(job)["samples"]),("pausado",10))
        with contextlib.closing(e.connect(e.job_path(job)/"job.sqlite")) as db,db:
            e.put(db,pause=0)
        with patch.object(e,"CHUNK",10),patch.object(e,"cpu_chunk",side_effect=lambda t,o,n:n):
            e.process(job)
        self.assertEqual(e.status(job)["samples"],25)
        self.assertEqual(e.status(job)["state"],"concluido")
if __name__=="__main__": unittest.main()
