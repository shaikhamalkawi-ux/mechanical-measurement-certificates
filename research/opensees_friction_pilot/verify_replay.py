"""Read-only verification of two actual native engine runs."""
from pathlib import Path
from fractions import Fraction as F
import hashlib,json,csv,sys
a,b=map(Path,sys.argv[1:3])
names=['PROTOCOL.json','QA.json','native_solver_traces.csv','conditional_bounds.csv','solver_grid_audit.csv']
for n in names:assert (a/n).read_bytes()==(b/n).read_bytes(),n
q=json.loads((a/'QA.json').read_text())
assert q['engine']=='OPENSEES' and q['grid_runs']==12 and q['scenario_rows']==168
rows=list(csv.DictReader((a/'conditional_bounds.csv').open()))
assert len(rows)==168
for r in rows:
    for k in ('R','T','E'):assert 0<=F(r[f'box_{k}_N'])<=F(r[f'drift_{k}_N'])<=F(r[f'full_{k}_N'])
    assert F(r['work_lower_Nmm'])<=F(r['full_work_Nmm'])<=F(r['work_upper_Nmm'])
out={'status':'NATIVE_ENGINE_REPLAY_PASS','identical_output_files':names,'qa':q}
(a/'REPLAY_QA.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
