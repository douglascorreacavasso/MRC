"""Native HTTP Handler only. No sidecar import or cognitive call; no automatic scheduler."""
from pathlib import Path
import sys,os,json,hashlib
from http.server import ThreadingHTTPServer
root=Path(__file__).resolve().parent
p=Path(sys.argv[1]).resolve()
if (root/'profiles').resolve() not in p.parents:raise ValueError('disposable profile required')
pinbytes=(root/'source-pins.json').read_bytes()
assert hashlib.sha256(pinbytes).hexdigest()=='da2c309b57de46669f01ee83b277b75332e16379b13c681c85f5cf1c1dcad840'
for s in json.loads(pinbytes)['sources']:
 if s['name'].startswith('native/'):
  assert hashlib.sha256((root/s['name']).read_bytes()).hexdigest()==s['sha256']
sys.path.insert(0,str(root/'native'))
os.environ['MRC_PROGRAM_ROOT']=str(root/'native');os.environ['MRC_MEGA_DATA']=str(root/'NO-SOURCE-DATA')
import calculos_json as engine,calculos_servidor as server
engine.HOME=p/'native-job-store'
http=ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
server.PORT=http.server_port;server.ORIGIN=f'http://127.0.0.1:{server.PORT}'
# Only emit port and absence of sidecar import. Ephemeral session token never logged.
print(json.dumps({'port':server.PORT,'native_module':engine.__name__,'candidate_loaded':'candidate' in sys.modules,'admission_loaded':'admission' in sys.modules}),flush=True)
http.serve_forever()
