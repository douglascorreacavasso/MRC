import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from ferramentas import calculos_json as e

class BatchTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=e.HOME; e.HOME=Path(self.tmp.name)
    def tearDown(self):
        e.HOME=self.old; self.tmp.cleanup()
    def job(self,n,project="mega"):
        return e.submit(project,{"versao":1,"recursos":"cpu","calculos":[{"operacao":"binomial","n":i+1,"p":.5,"minimo":1} for i in range(n)]})
    def test_order_and_resume(self):
        a,b,c=self.job(3),self.job(1),self.job(2)
        other=self.job(4,"other")
        self.assertEqual(e.prepare_batch("mega")["jobs"],[b,c,a])
        original=e.process_one
        visited=[]
        def stop(job):
            visited.append(job)
            if job==c: raise RuntimeError("falha simulada")
            return original(job)
        with patch.object(e,"process_one",side_effect=stop):
            with self.assertRaisesRegex(RuntimeError,"falha simulada"):e.process_batch("mega")
        self.assertEqual(visited,[b,c])
        self.assertEqual(e.status(b)["state"],"concluido")
        self.assertEqual(e.batch_status("mega")["state"],"erro")
        self.assertEqual(e.prepare_batch("mega")["jobs"],[c,a])
        e.process_batch("mega")
        self.assertEqual(e.batch_status("mega")["state"],"concluido")
        self.assertEqual(e.status(other)["finished"],0)
        with self.assertRaises(ValueError):e.prepare_batch("mega")

    def test_startup_clears_current_list(self):
        from ferramentas import catalogos_mrc as c
        j=self.job(1)
        f=e.HOME/"ideas.txt";f.write_text("Hipótese sem fórmula",encoding="utf8")
        ideas=c.submit_text(e,"mega",f);e.queue_add("mega",ideas)
        e.prepare_batch("mega");e.process_batch("mega")
        pending=self.job(2);e.queue_add("mega",pending)
        other=self.job(2,"other")
        self.assertEqual(e.archive_settled_queues(),4)
        self.assertEqual(e.queue_rows("mega"),[])
        self.assertEqual(e.queue_rows("other"),[])
        self.assertIsNone(e.batch_status("mega"))
        self.assertEqual(e.status(j)["finished"],1)
        self.assertEqual(e.status(ideas)["kind"],"ideias")
        self.assertEqual(e.status(pending)["finished"],0)
        self.assertEqual(len(e.jobs("mega")),3)
        self.assertEqual(e.archive_settled_queues(),0)
        # reimportar o mesmo arquivo devolve a mesma fila, com o progresso salvo
        self.assertEqual(self.job(1),j);e.queue_add("mega",j)
        self.assertEqual([x["id"] for x in e.queue_rows("mega")],[j])
        self.assertEqual(e.queue_rows("mega")[0]["state"],"concluido")
        self.assertEqual(e.status(other)["finished"],0)
    def test_startup_keeps_list_of_active_batch(self):
        a=self.job(1);b=self.job(1,"other")
        e.prepare_batch("mega")
        self.assertEqual(e.archive_settled_queues(),1)
        self.assertEqual([x["id"] for x in e.queue_rows("mega")],[a])
        self.assertEqual(e.queue_rows("other"),[])
    def test_pause_before_start(self):
        j=self.job(1); e.prepare_batch("mega")
        self.assertTrue(e.pause_batch("mega"))
        e.process_batch("mega")
        self.assertEqual(e.status(j)["finished"],0)
        self.assertEqual(e.batch_status("mega")["state"],"pausado")
        e.prepare_batch("mega");e.process_batch("mega")
        self.assertEqual(e.status(j)["finished"],1)
    def test_pause_between_files(self):
        first=self.job(1); second=self.job(2)
        e.prepare_batch("mega"); original=e.process_one
        def execute(job):
            original(job)
            self.assertTrue(e.pause_batch("mega"))
        with patch.object(e,"process_one",side_effect=execute):e.process_batch("mega")
        self.assertEqual(e.status(first)["finished"],1)
        self.assertEqual(e.status(second)["finished"],0)
        self.assertEqual(e.batch_status("mega")["state"],"pausado")
        e.prepare_batch("mega");e.process_batch("mega")
        self.assertEqual(e.status(second)["finished"],2)

if __name__=="__main__":unittest.main()


class BatchWaitsForRunningJobTest(unittest.TestCase):
    """0.1.15: "Calcular todos" com um cálculo individual em andamento espera e depois roda todos."""
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=e.HOME; e.HOME=Path(self.tmp.name)
    def tearDown(self):
        e.HOME=self.old; self.tmp.cleanup()
    def test_espera_e_continua(self):
        import threading, time
        jobs=[e.submit("mega",{"versao":1,"recursos":"cpu","calculos":[{"operacao":"binomial","n":i+1,"p":.5,"minimo":1} for i in range(n)]}) for n in (3,1,2)]
        g=e.HOME/".executor";g.mkdir(parents=True,exist_ok=True)
        hold=threading.Event();release=threading.Event()
        def ocupado():
            with e.worker_lock(g) as own:
                assert own;hold.set();release.wait(10)
        t=threading.Thread(target=ocupado);t.start();hold.wait(5)
        batch=e.prepare_batch("mega")
        self.assertEqual(batch["state"],"aguardando")
        w=threading.Thread(target=e.process_batch,args=("mega",));w.start()
        time.sleep(1.5)
        self.assertEqual(e.batch_status("mega")["state"],"aguardando")
        release.set();t.join();w.join(30)
        self.assertEqual(e.batch_status("mega")["state"],"concluido")
        self.assertTrue(all(e.status(j)["state"]=="concluido" for j in jobs))
