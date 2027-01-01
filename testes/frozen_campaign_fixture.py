"""Windows hosted CI only: launch the actual packaged server, isolated fixtures."""
import hashlib, json, os, pathlib, socket, subprocess, tempfile, time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import numpy as np
BASE=pathlib.Path(__file__).resolve().parents[1]
if os.environ.get("GITHUB_ACTIONS")!="true" or os.environ.get("RUNNER_ENVIRONMENT")!="github-hosted" or os.name!="nt":
    raise SystemExit("Hosted Windows CI only")
EXE=BASE/"dist/publish/motor/MrcBackend.exe"
assert EXE.is_file()
def snap(root):
    return {str(x.relative_to(root)):(hashlib.sha256(x.read_bytes()).hexdigest(),x.stat().st_mtime_ns) for x in root.rglob("*") if x.is_file()}
def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        return s.getsockname()[1]
def call(p,path,token=None):
    h={"X-MRC-Token":token} if token else {}
    try:
        with urlopen(Request(f"http://127.0.0.1:{p}"+path,headers=h),timeout=4) as res:
            return res.status,json.loads(res.read())
    except HTTPError as exc:
        return exc.code,json.loads(exc.read())
with tempfile.TemporaryDirectory(prefix="mrc-frozen-fixture-",dir=os.environ["RUNNER_TEMP"]) as temp:
    root=pathlib.Path(temp); campaign=root/"campaign"; (campaign/"MRC").mkdir(parents=True)
    manifest=campaign/"fontes.csv";manifest.write_text("source,sha\nfixture,0\n",encoding="utf8")
    file=campaign/"MRC"/"0000.npy";np.save(file,np.zeros((2,4),dtype="<u2"))
    descriptor=root/"descriptor.json"
    descriptor.write_text(json.dumps({"schema":"campanha-observada/1","campaigns":[{"id":"FrozenFixture","directory":str(campaign),"manifest_sha256":hashlib.sha256(manifest.read_bytes()).hexdigest(),"engines":{"MRC":{"lots":2,"evaluations_per_lot":2,"shape":[2,4],"descr":"<u2","file_size":file.stat().st_size}}}]}),encoding="utf8")
    scan=lambda:{"campaign":snap(campaign),"descriptor":snap(root)["descriptor.json"]}
    before=scan()
    env={**os.environ,"LOCALAPPDATA":str(root/"appdata"),"MRC_DISABLE_AUTOMATIC":"1","MRC_INTERFACE_DIR":str(BASE/"dist/publish/painel"),"MRC_PROGRAM_ROOT":str(root/"program"),"MRC_MEGA_DATA":str(root/"empty-data"),"MRC_INSTANCE":"synthetic-frozen-fixture","MRC_CAMPAIGN_DESCRIPTOR":str(descriptor)}
    # Isolated home and data: no actual user jobs exist or may be resumed.
    pathlib.Path(env["MRC_PROGRAM_ROOT"]).mkdir()
    pathlib.Path(env["MRC_MEGA_DATA"]).mkdir()
    def run(configured):
        e=dict(env);p=port();e["MRC_PORT"]=str(p)
        if not configured:e.pop("MRC_CAMPAIGN_DESCRIPTOR",None)
        proc=subprocess.Popen([str(EXE)],env=e,cwd=str(root))
        try:
            for _ in range(120):
                if proc.poll() is not None:raise AssertionError("Packaged server exited "+str(proc.returncode))
                try:
                    status,session=call(p,"/api/session")
                    if status==200:break
                except (URLError,OSError,TimeoutError):pass
                time.sleep(.5)
            else:raise AssertionError("Packaged server startup timed out")
            token=session["token"]
            route="/api/campaign-observation?project=mega"
            assert call(p,route)[0]==403
            for _ in range(3):
                status,result=call(p,route,token)
                assert status==200 and result["configured"]==configured and not result["control_available"]
                if configured:
                    assert result["rows"][0]["accepted_lots"]==1
                    assert result["rows"][0]["accepted_evaluations"]==2
                else:assert not result["rows"]
            assert scan()==before,"Observation altered checkpoint/descriptor bytes or mtime"
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=10)
    run(True);run(False);run(True)
    print("PASS frozen real motor: configured, disabled, restored; token; repeated reads; no checkpoint/descriptor writes.")
