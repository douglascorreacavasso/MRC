import unittest
import contextlib
import tempfile
import hashlib
import json
from pathlib import Path
from ferramentas import calculos_json as e, protocolos_cientificos as p
class Protocolos(unittest.TestCase):
    def result(self):
        return {"medidas":[{"id":str(i),"a":i,"b":i} for i in range(40)],"entidades_descoberta":[str(i) for i in range(20)],"entidades_reserva":[str(i) for i in range(20,40)]}
    def test_signal_reproducible_and_bounded(self):
        r=p.calculate(self.result(),999,15,3,True)
        self.assertEqual(r,p.calculate(self.result(),999,15,3,True))
        self.assertEqual(r["estado"],"sinal_exploratorio")
        self.assertAlmostEqual(r["p_ajustado"],3*r["p_permutacao"])
        self.assertGreaterEqual(r["p_permutacao"],.001)
    def test_undeclared_and_overlap(self):
        r=p.calculate(self.result(),999,15,1,False)
        self.assertEqual(r["estado"],"bloqueado_pressuposto")
        self.assertIsNone(r["p_permutacao"])
        a=self.result();a["entidades_reserva"][0]="0"
        with self.assertRaises(ValueError):p.calculate(a,999,15,1,True)
    def test_constant_and_large_values(self):
        a=self.result()
        for x in a["medidas"]:x["a"]=0
        self.assertEqual(p.calculate(a,999,15,1,True)["estado"],"inconclusivo")
        a=self.result()
        for x in a["medidas"]:x["a"]*=1e300
        self.assertEqual(p.calculate(a,999,15,1,True)["estado"],"sinal_exploratorio")
    def test_source_integrity_and_queue(self):
        with tempfile.TemporaryDirectory() as tmp:
            old=e.HOME;e.HOME=Path(tmp)
            try:
                t={"operacao":"cruzar_entidades","projeto":"mega","manifesto":"a"*64,"lado_a":{"tipo":"imagem","metrica":"contraste"},"lado_b":{"tipo":"texto","metrica":"linhas"}}
                j=e.submit("mega",{"versao":1,"recursos":"cpu","calculos":[t]})
                # Fixture of a completed source, no false assertion that real media was decoded.
                raw=json.dumps(self.result())
                with contextlib.closing(e.connect(e.job_path(j)/"job.sqlite")) as db,db:
                    db.execute("UPDATE tasks SET result=? WHERE id=1",(raw,));e.put(db,finished=1,state="concluido")
                r=p.prepare(e,"mega",True,1);self.assertEqual(r,p.prepare(e,"mega",True,1))
                e.process(r["id"])
                self.assertEqual(e.status(r["id"])["state"],"concluido")
                with contextlib.closing(e.connect(e.job_path(j)/"job.sqlite")) as db,db:db.execute("UPDATE tasks SET result=? WHERE id=1",(raw+" ",))
                with self.assertRaisesRegex(ValueError,"alterada"):p.run(e,{"operacao":"protocolo_permutacao","projeto":"mega","origem":j,"tarefa":1,"sha256":hashlib.sha256(raw.encode()).hexdigest(),"permutacoes":999,"semente":1,"familia":1,"independencia_declarada":True})
            finally:e.HOME=old
if __name__=="__main__":unittest.main()
