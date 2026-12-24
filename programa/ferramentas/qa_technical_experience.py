"""Reproduce the transaction checks using supplied original archives; never execute benchmarks."""
import argparse,pathlib,hashlib,sqlite3,shutil,json
from technical_experience import *
def main():
 a=argparse.ArgumentParser();a.add_argument('--scratch',required=True);a.add_argument('--archive',action='append',required=True);args=a.parse_args()
 p=pathlib.Path(args.scratch);p.mkdir(exist_ok=False,parents=True);db=p/'technical-r14-r16.sqlite3'
 connect_new(db).close();backup=p/'empty.sqlite3';shutil.copyfile(db,backup);before=sha(db.read_bytes())
 try:import_bundles(db,args.archive,inject_failure=200)
 except RuntimeError:pass
 else:raise AssertionError('rollback not exercised')
 with contextlib.closing(sqlite3.connect(db)) as c:assert c.execute('SELECT count(*) FROM observations').fetchone()==(0,)
 r=import_bundles(db,args.archive);assert r['added']==15200 and verify_payloads(db,args.archive)
 h=sha(db.read_bytes());r2=import_bundles(db,args.archive);assert r2['duplicates']==15200 and sha(db.read_bytes())==h
 clone=p/'clone';clone.mkdir();q=clone/db.name;shutil.copyfile(db,q)
 with contextlib.closing(sqlite3.connect(q)) as c,c:c.execute("UPDATE observations SET digest=? WHERE id=(SELECT min(id) FROM observations)",("a"*64,))
 prior=sha(q.read_bytes())
 try:import_bundles(q,args.archive)
 except ValueError:pass
 else:raise AssertionError('conflict not exercised')
 assert sha(q.read_bytes())==prior
 shutil.copyfile(backup,q);assert sha(q.read_bytes())==before
 assert import_bundles(q,args.archive)['added']==15200
 assert read_summary(q)==read_summary(db) and verify_payloads(q,args.archive)
 print(json.dumps({'ok':True,'summary':read_summary(db),'sha':h},indent=2))
if __name__=='__main__':main()
