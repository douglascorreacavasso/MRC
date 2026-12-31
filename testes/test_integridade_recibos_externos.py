import hashlib,json,tempfile,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'programa'/'ferramentas'))
import auditoria_recibos as native
import auditoria_evidencia_externa as external
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def write(p,v): 
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v),encoding='utf8');return hashlib.sha256(p.read_bytes()).hexdigest()
class Integrity(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name);self.project=self.base/'project';self.root=self.base/'external'
        self.rid='archive-x';self.recipe={'id':self.rid,'name':'Fixture','stages':[{'id':'s1','operator':'dummy'},{'id':'s2','operator':'dummy'}]}
        self.recipe['sha256']=digest(self.recipe);self.rp=self.project/'recipes'/f'{self.rid}.json';write(self.rp,self.recipe)
        write(self.project/'archived_recipes.json',{'entries':{self.rid:{}}});self.folder=self.root/self.rid
        self.artifact=self.folder/'stage-01.json';self.proof=self.folder/'proof.json'
        self.v={'recipe_id':self.rid,'recipe_sha256':self.recipe['sha256'],'stage_id':'s1','native_completed':False,'status':'external_evidence_candidate'}
        self.q={'recipe_id':self.rid,'recipe_sha256':self.recipe['sha256'],'native_completed':False,'receipts':[{'stage_id':'s1','artifact':'stage-01.json','artifact_sha256':write(self.artifact,self.v)}]};write(self.proof,self.q)
    def audit(self):return native.audit_project(self.project,self.project)
    def check(self,audit=None):return external.attach_external(self.audit() if audit is None else audit,self.project,self.root,self.base)
    def test_valid(self):
        x=self.check();self.assertEqual(x['records'][0]['externally_verified_candidate_stages'],['s1']);self.assertEqual(x['records'][0]['verified'],0);self.assertEqual(x['external_evidence']['pending_without_external'],1);self.assertFalse(x['external_evidence']['native_completion_claim'])
    def test_changed_recipe(self):
        self.recipe['stages'][0]['operator']='changed';write(self.rp,self.recipe)
        x=self.check();self.assertEqual(x['external_evidence']['verified_candidate_stages'],0);self.assertEqual(x['records'][0]['state'],'invalid_recipe_contract')
    def test_revision_race(self):
        a=self.audit();self.recipe['name']='different';self.recipe['sha256']=digest({k:v for k,v in self.recipe.items() if k!='sha256'});write(self.rp,self.recipe)
        self.v['recipe_sha256']=self.q['recipe_sha256']=self.recipe['sha256'];self.q['receipts'][0]['artifact_sha256']=write(self.artifact,self.v);write(self.proof,self.q)
        self.assertEqual(self.check(a)['external_evidence']['verified_candidate_stages'],0)
    def test_duplicate_key(self):
        self.artifact.write_text(json.dumps(self.v)[:-1]+',"status":"external_evidence_candidate"}',encoding='utf8');self.q['receipts'][0]['artifact_sha256']=hashlib.sha256(self.artifact.read_bytes()).hexdigest();write(self.proof,self.q)
        self.assertEqual(self.check()['external_evidence']['rejected_proofs'],1)
    def test_nonregular(self):
        self.artifact.unlink();self.artifact.mkdir();self.assertEqual(self.check()['external_evidence']['rejected_proofs'],1)
    def test_tampered(self):
        write(self.artifact,{**self.v,'other':'tampered'});self.assertEqual(self.check()['external_evidence']['rejected_proofs'],1)
    def test_symlink(self):
        outside=self.base/'other.json';self.artifact.rename(outside);self.artifact.symlink_to(outside);self.assertEqual(self.check()['external_evidence']['rejected_proofs'],1)
    def test_no_double_count(self):
        a=self.audit();a['records'][0]['stages'][0]['state']='verified';a['records'][0]['verified']=1;self.assertEqual(self.check(a)['external_evidence']['verified_candidate_stages'],0)
    def test_missing_stage_contract(self):
        a=self.audit();a['records'][0]['stages'].pop();self.assertEqual(self.check(a)['external_evidence']['rejected_proofs'],1)
    def test_nonfinite(self):
        self.artifact.write_text(json.dumps({**self.v,'value':float('nan')}));self.q['receipts'][0]['artifact_sha256']=hashlib.sha256(self.artifact.read_bytes()).hexdigest();write(self.proof,self.q);self.assertEqual(self.check()['external_evidence']['rejected_proofs'],1)
if __name__=='__main__':unittest.main()
