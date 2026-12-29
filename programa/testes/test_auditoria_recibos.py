import hashlib,json,pathlib,tempfile,unittest
import sys
candidate=pathlib.Path(__file__).resolve().parents[1]/'ferramentas'
if candidate.is_dir():sys.path.insert(0,str(candidate))
from auditoria_recibos import audit_run,audit_project
class AuditTest(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.root=pathlib.Path(self.tmp.name); self.project=self.root/'fixture'; self.run=self.project/'runs'/'run-a'; self.run.mkdir(parents=True); (self.project/'recipes').mkdir();self.recipe={'id':'original','sha256':'a'*64,'stages':[{'id':'a','operator':'sum'},{'id':'b','operator':'count'}]};self.write(self.project/'recipes'/'original.json',self.recipe);self.write(self.run/'run.json',{'id':'run-a','recipe_id':'original','recipe_sha256':'a'*64,'state':'complete','updated':'2026-01-01'});self.art=self.run/'out.json';self.art.write_text('{}');self.sha=hashlib.sha256(self.art.read_bytes()).hexdigest()
 def tearDown(self):self.tmp.cleanup()
 def write(self,p,v):p.write_text(json.dumps(v),encoding='utf-8')
 def receipt(self,i,sid,op,status='done',name='out.json',sha=None,rec='a'*64):self.write(self.run/f'receipt-{i:02}.json',{'stage':sid,'operator':op,'status':status,'recipe_sha256':rec,'file':name,'file_sha256':self.sha if sha is None else sha})
 def full(self):self.receipt(1,'a','sum');self.receipt(2,'b','count')
 def audit(self):return audit_run(self.run,self.root,self.recipe)
 def test_complete(self):self.full();self.assertEqual(self.audit()['verified'],2);self.assertFalse(self.audit()['scientific_validation_claim'])
 def test_nonterminal_run_not_complete(self):
  self.full();self.write(self.run/'run.json',{'id':'run-a','recipe_id':'original','recipe_sha256':'a'*64,'state':'running','updated':'2026-01-01'});self.assertEqual(self.audit()['state'],'original_incomplete')
 def test_missing_receipt(self):self.receipt(1,'a','sum');self.assertEqual(self.audit()['counts']['missing_receipt'],1);self.assertEqual(self.audit()['stages'][1]['recovery_action'],'seek_existing_verifiable_evidence')
 def test_missing_output(self):self.full();self.art.unlink();self.assertEqual(self.audit()['counts']['missing_artifact'],2)
 def test_hash_tamper(self):self.full();self.art.write_text('changed');self.assertEqual(self.audit()['counts']['checksum_mismatch'],2)
 def test_contract_mismatch(self):self.receipt(1,'a','wrong-op');self.assertEqual(self.audit()['counts']['receipt_contract_mismatch'],1)
 def test_latest_blocked(self):self.full();self.receipt(3,'b','count','skipped');self.assertEqual(self.audit()['verified'],1)
 def test_outside(self):self.receipt(1,'a','sum',name='../../../../outside.json');self.assertEqual(self.audit()['counts']['unsafe_artifact_path'],1)
 def test_sibling_artifact(self):
  sibling=self.run.parent/'sibling.json';sibling.write_text('{}');self.receipt(1,'a','sum',name='../sibling.json');self.assertEqual(self.audit()['counts']['unsafe_artifact_path'],1)
 def test_unknown_stage(self):self.full();self.receipt(3,'unknown','sum');self.assertEqual(self.audit()['state'],'original_incomplete')
 def test_archive_not_replacement(self):self.receipt(1,'a','sum');self.write(self.project/'archived_recipes.json',{'entries':{'original':{'alternatives':['different']}}});a=audit_project(self.project,self.root);self.assertEqual(a['archived_count'],1);self.assertEqual(a['archived_states'],{'original_incomplete':1});self.assertTrue(a['records'][0]['alternatives_do_not_replace_original'])
 def test_no_current_run(self):self.write(self.project/'recipes'/'new.json',{'id':'new','sha256':'b'*64,'stages':[{'id':'z','operator':'sum'}]});a=audit_project(self.project,self.root);self.assertEqual(a['active_states'].get('no_current_run'),1)
if __name__=='__main__':unittest.main()
