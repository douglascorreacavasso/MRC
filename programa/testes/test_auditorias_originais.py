import json, hashlib, pathlib, sys, tempfile, unittest
import numpy as np
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'ferramentas'))
import auditor_confianca_sequencial as ac
import universo_paralelo_mmd_auditoria as up
import invariancia_epocas_auditoria as ie
import ondas_multiescala_auditoria as om
import rupturas_recorrencias_auditoria as rr
import grafos_temporais_auditoria as gt
import estados_latentes_auditoria as el
from auditoria_evidencia_externa import attach_external
class OriginalAuditTests(unittest.TestCase):
    def setUp(self):
        self.x=up.features(up.uniform(np.random.default_rng(33),256))
    def test_uniform_features(self):
        a=up.uniform(np.random.default_rng(31),256)
        self.assertTrue(np.all(np.diff(a,axis=1)>0))
        self.assertEqual(self.x.shape,(256,3))
        self.assertTrue(np.isfinite(self.x).all())
    def test_mmd_identical(self): self.assertAlmostEqual(up.mmd(self.x,self.x),0.)
    def test_sequential_deterministic(self): self.assertEqual(ac.trial(.1,0.,1,1,0,20),ac.trial(.1,0.,1,1,0,20))
    def test_abstain_under_dependence(self):
        x=ac.trial(.1,.7,1,2,0,20)
        self.assertEqual(x['abstained'],20);self.assertEqual(x['reported_valid_rejections'],0)
    def test_corr(self):self.assertAlmostEqual(ie.r(np.arange(20,dtype=float),np.arange(20,dtype=float)),1.)
    def test_multiscale_shape(self):self.assertEqual(len(om.metrics(self.x)[0]),24)
    def test_scan(self):self.assertGreaterEqual(rr.maxrecord(rr.scan(self.x))['max'],0)
    def test_graph(self):self.assertEqual(gt.metrics(self.x)[0].shape,(10,))
    def test_frozen_density(self):
        m,ll,g,_=el.fit(self.x);self.assertTrue(np.isfinite(ll));self.assertTrue(np.allclose(g.sum(axis=1),1));self.assertTrue(np.isfinite(el.forward(self.x,m)))
    def test_external_evidence_not_native(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=pathlib.Path(tmp);pr=t/'project';(pr/'recipes').mkdir(parents=True);e=t/'evidence'/'r';e.mkdir(parents=True)
            sha='a'*64;(pr/'recipes'/'r.json').write_text(json.dumps({'id':'r','sha256':sha,'stages':[{'id':'s'}]}))
            a=e/'stage-01.json';a.write_text(json.dumps({'recipe_id':'r','recipe_sha256':sha,'stage_id':'s','native_completed':False,'status':'external_evidence_candidate'}))
            (e/'proof.json').write_text(json.dumps({'recipe_id':'r','recipe_sha256':sha,'native_completed':False,'receipts':[{'stage_id':'s','artifact':a.name,'artifact_sha256':hashlib.sha256(a.read_bytes()).hexdigest()}]}))
            original={'records':[{'recipe_id':'r','archived':True,'total':1,'verified':0,'stages':[{'id':'s','state':'blocked_or_skipped'}]}]}
            v=attach_external(original,pr,t/'evidence',t);self.assertEqual(v['external_evidence']['verified_candidate_stages'],1);self.assertEqual(original['records'][0]['verified'],0)
            a.write_text('{}');v=attach_external(original,pr,t/'evidence',t);self.assertEqual(v['external_evidence']['verified_candidate_stages'],0);self.assertEqual(v['external_evidence']['rejected_proofs'],1)
if __name__=='__main__':unittest.main()
