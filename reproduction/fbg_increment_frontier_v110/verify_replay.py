"""Compare replay outputs against the exact archived CSVs and scoped QA fields."""
from pathlib import Path
import json, math, sys
root=Path(__file__).resolve().parent
assert len(sys.argv)==4, 'Usage: python verify_replay.py replay109 replay110 replay_stored'
count=0
for observed,expected,names in [(Path(sys.argv[1]),root/'parent_v109/results',['mask_results.csv','summary.csv','qa.json']),(Path(sys.argv[2]),root/'results',['frontier.csv','legacy_exact.csv','frontier_qa.json']),(Path(sys.argv[3]),root/'stored_decimal_sensitivity',['frontier.csv','legacy_exact.csv','frontier_qa.json'])]:
    for name in names:
        a,b=observed/name,expected/name
        if name.endswith('.csv'):
            assert a.read_bytes()==b.read_bytes(), name
        else:
            x,y=json.loads(a.read_text()),json.loads(b.read_text())
            assert x.keys()==y.keys(),name
            for k in y:
                if isinstance(y[k],float):
                    assert math.isclose(x[k],y[k],rel_tol=1e-8,abs_tol=1e-12),(name,k,x[k],y[k])
                else: assert x[k]==y[k],(name,k,x[k],y[k])
        count+=1
print(f'{count}/{count} replay output comparisons PASS')
