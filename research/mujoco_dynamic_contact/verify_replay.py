from pathlib import Path
import hashlib,json,sys
a,b=map(Path,sys.argv[1:3])
files=sorted(p.relative_to(a).as_posix() for p in a.iterdir() if p.is_file())
assert files==sorted(p.relative_to(b).as_posix() for p in b.iterdir() if p.is_file())
for p in files: assert (a/p).read_bytes()==(b/p).read_bytes(),p
qa=json.loads((a/'QA.json').read_text())
assert qa['engine']=='MuJoCo' and qa['grid_runs']==18
out=dict(status='REPLAY_PASS',identical_files=files,sha256={p:hashlib.sha256((a/p).read_bytes()).hexdigest() for p in files},admitted_cases=qa['admitted_cases'])
print(json.dumps(out,indent=2))
