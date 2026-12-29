import pathlib, tempfile, json, sys, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'ferramentas'))
import contraprovas_metodologicas as m
class SyntheticChunkTests(unittest.TestCase):
    def test_resume_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'state.json'
            a=m.run(p,1); key=m.SCENARIOS[0]['id']; first=a['scenarios'][key]['chunks'][0]
            b=m.run(p,1); chunks=b['scenarios'][key]['chunks']
            self.assertEqual(len(chunks),2); self.assertEqual(chunks[0],first); self.assertEqual(chunks[1]['offset'],m.CHUNK)
            self.assertEqual(m.simulate(m.SCENARIOS[0],0,m.CHUNK),first['result'])
            chunks[0]['result']['nominal_pairs_total']+=1; p.write_text(json.dumps(b))
            with self.assertRaises(AssertionError):m.run(p,1)
if __name__=='__main__':unittest.main()
