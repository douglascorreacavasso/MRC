import hashlib,json,sqlite3,sys,tempfile,unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"programa/ferramentas/cain_r24_auditoria_civil"))
import calibracao as C

class TestCivilAudit(unittest.TestCase):
    def test_manifest(self):
        m=json.loads((C.ENGINE/"MANIFEST.json").read_text())
        self.assertEqual(len(m),33)
        for k,v in m.items():self.assertEqual(hashlib.sha256((C.ENGINE/k).read_bytes()).hexdigest(),v)
        self.assertEqual(set(C.plans()),set(C.KINDS))
    def test_reference_and_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            self.assertEqual(C.calibrate(p,"null",37)["status"],"reference_matches_fixture")
            self.assertEqual(list(p.iterdir()),[])
            seed=next(s for s in range(100) if C.test_pair(C.fixture("null",s),"naive")[1] and not C.test_pair(C.fixture("null",s),"mean")[1])
            a=C.calibrate(p,"null",seed)
            self.assertEqual(a["status"],"civil_calibration_only")
            self.assertEqual(a["baseline"][1],1);self.assertTrue(any(x["label"]==1 for x in a["candidates"]))
            self.assertFalse(a["prediction_enabled"])
            b=C.calibrate(p,"null",seed)
            self.assertEqual(b["new_receipts"],0);self.assertEqual(a["graph"],b["graph"])
            self.assertTrue(b["ranking_previous"]["null"])
    def test_profile_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);host=p/"host.sqlite";host.write_bytes(b"preserve host")
            a=C.calibrate(p/"A","null",37,True);b=C.calibrate(p/"B","offset",38,True)
            self.assertEqual(a["graph"]["eventos"],3);self.assertEqual(b["graph"]["eventos"],3)
            self.assertEqual(host.read_bytes(),b"preserve host")
            dbpath=next((p/"A").glob("*.sqlite"))
            with closing(sqlite3.connect(dbpath)) as db,db:
                row=db.execute("SELECT receipt,record FROM receipts LIMIT 1").fetchone()
                r=json.loads(row[1]);r["label"]=1-r["label"]
                db.execute("UPDATE receipts SET record=? WHERE receipt=?",(json.dumps(r),row[0]))
            with self.assertRaises(ValueError):C.calibrate(p/"A","offset",38,True)
    def test_invalid_unavailable(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            with self.assertRaises(ValueError):C.calibrate(p,"user-data.csv",1,True)
            with self.assertRaises(ValueError):C.calibrate(p,"null",True,True)
            with patch.object(C,"plans",side_effect=RuntimeError("absent")):
                self.assertEqual(C.calibrate(p,"null",37,True)["status"],"unavailable")
            self.assertEqual(list(p.iterdir()),[])
    def test_holdout(self):
        # Fixed independently seeded null and offset controls; never written to any graph.
        methods=["naive"]+C.plans();counts={k:{"false_alarm":0,"offset_detected":0} for k in methods}
        for seed in range(1000,1200):
            for case,key in (("null","false_alarm"),("offset","offset_detected")):
                lots=C.fixture(case,seed)
                for method in methods:counts[method][key]+=C.test_pair(lots,method)[1]
        print("SYNTHETIC-CIVIL-HOLDOUT",json.dumps({"N_per_case":200,"counts":counts},separators=(",",":")))
        self.assertLess(counts["mean"]["false_alarm"],counts["naive"]["false_alarm"])
        self.assertGreaterEqual(counts["mean"]["offset_detected"],180)
if __name__=="__main__":unittest.main(verbosity=2)

