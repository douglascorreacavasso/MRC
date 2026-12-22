import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request,build_opener,ProxyHandler
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
import numpy as np
from ferramentas import calculos_servidor as server,projetos_locais as projetos,triagem_replicacao as T

class Replicacao(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.old_home=server.engine.HOME
        server.engine.HOME=Path(self.temp.name)
        self.pid=projetos.create(server.engine,{"name":"Bancada sintética","types":["valores"]})
        r=np.random.default_rng(981);x=r.integers(0,2,(160,6))
        self.data={'project':self.pid,'X':x.tolist(),'y':(x[:,0]^r.binomial(1,.22,len(x))).tolist(),'corte':90}
    def tearDown(self):
        server.engine.HOME=self.old_home;self.temp.cleanup()
    def test_learning_isolated_unguarded_and_evidence_id_stable(self):
        e=server.engine;d={k:v for k,v in self.data.items() if k!='project'}
        policy=T.rank(e,self.pid,**d,policy='learned')
        self.assertEqual(policy['policy'],'replication')
        self.assertFalse((e.HOME/'aprendizado.sqlite').exists())
        r=policy['rules'][0]
        with self.assertRaises(ValueError):
            T.confirm(e,self.pid,r['evidence_id'],r['features'],True,'teste')
        for i in range(T.MIN_SAMPLES):
            self.assertTrue(T.confirm(e,self.pid,r['evidence_id'],r['features'],i%3==0,f'fixture-{i}',in_review=True))
        self.assertFalse(T.confirm(e,self.pid,r['evidence_id'],r['features'],False,'fixture-0',in_review=True))
        after=T.rank(e,self.pid,**d,policy='learned')
        shadow=T.rank(e,self.pid,**d,policy='shadow')
        self.assertEqual(after['policy'],'replication')
        self.assertEqual(shadow['policy'],'shadow')
        self.assertFalse(shadow['promoted'])
        self.assertEqual(r['evidence_id'],after['rules'][0]['evidence_id'])
        self.assertEqual(T.rank(e,'b'*32,**d,policy='shadow')['events'],0)
        learned=projetos.evidence(e,self.pid)
        self.assertTrue(any(a.get('para')=='objetivo:'+T.METRIC and a.get('n')==T.MIN_SAMPLES for a in learned['arestas']))
    def test_authentic_routes_opt_in_and_review_gate(self):
        original=server.PORT,server.ORIGIN
        with ThreadingHTTPServer(('127.0.0.1',0),server.Handler) as http:
            server.PORT=http.server_port;server.ORIGIN=f'http://127.0.0.1:{http.server_port}'
            t=threading.Thread(target=http.serve_forever,daemon=True);t.start()
            try:
                opener=build_opener(ProxyHandler({}))
                def post(path,body,authorized=True):
                    h={'Content-Type':'application/json','Origin':server.ORIGIN,'X-MRC-Token':server.TOKEN if authorized else 'wrong'}
                    with opener.open(Request(server.ORIGIN+path,data=json.dumps(body).encode(),headers=h),timeout=8) as r:
                        return json.load(r)
                with self.assertRaises(HTTPError) as bad:post('/api/triagem-replicacao',self.data,False)
                self.assertEqual(bad.exception.code,403);bad.exception.close()
                hit=post('/api/triagem-replicacao',self.data)
                rule=hit['rules'][0]
                proposal={**self.data,'evidence_id':rule['evidence_id'],'proof_id':'fixture-1','independent_review':True,'positive':True}
                self.assertTrue(post('/api/triagem-confirmar',proposal)['added'])
                self.assertFalse(post('/api/triagem-confirmar',proposal)['added'])
                with self.assertRaises(HTTPError) as forbidden:post('/api/triagem-replicacao',{**self.data,'project':'mega'})
                self.assertEqual(forbidden.exception.code,400);forbidden.exception.close()
            finally:http.shutdown();t.join();server.PORT,server.ORIGIN=original
