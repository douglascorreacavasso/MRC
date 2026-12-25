"""Optional admission sidecar. Native repeat path has no dependency on this module."""
import candidate as C
import json,sys
class Admission:
 def __init__(self,profile):
  self.a=C.Candidate(profile)
  self.a.db.execute('CREATE TABLE IF NOT EXISTS admission(id TEXT PRIMARY KEY, payload TEXT, digest TEXT)')
  self.a.db.commit()
 def context(self,case,goal):
  C.verify_pins()
  if goal!='statistical_audit':raise ValueError('unsupported goal')
  C.admitted(case)
  return C.digest([C.initial_case(case),goal,C.REV,C.ADAPTER_CODE_SHA,C.PINFILE_SHA])
 def admit(self,case,goal='statistical_audit'):
  k=self.context(case,goal)
  old=self.a.db.execute('SELECT payload,digest FROM admission WHERE id=?',(k,)).fetchone()
  if old:raise ValueError('already admitted: retain native job, use ordinary /api/run')
  r=self.a.run(case)
  if not r['approved']:raise ValueError('not admitted')
  token={'id':k,'goal':goal,'case_digest':C.digest(case),'nativeJob':r['nativeJob'],'resultDigest':r['resultDigest'],'revision':C.REV,'adapter_code_sha':C.ADAPTER_CODE_SHA,'source_manifest_sha':C.PINFILE_SHA,'proofId':r['proofId'],'scope':'new admission only; repeat is native /api/run existing completed job'}
  with self.a.db:self.a.db.execute('INSERT INTO admission VALUES(?,?,?)',(k,C.canonical(token),C.digest(token)))
  return {'ticket':token,'result':r}
 def revalidate(self,case,ticket,goal='statistical_audit'):
  k=self.context(case,goal)
  row=self.a.db.execute('SELECT payload,digest FROM admission WHERE id=?',(k,)).fetchone()
  if not row or C.digest(ticket)!=row['digest'] or not C.same(json.loads(row['payload']),ticket) or ticket['id']!=k:raise ValueError('stale admission ticket')
  return True
if __name__=='__main__':
 a=Admission(sys.argv[1]);case=json.loads(sys.argv[2]);print(json.dumps(a.admit(case),ensure_ascii=False));a.a.close()
