from observed_witness import evaluate
from itertools import product
from fractions import Fraction as Q
import json
n=0
# Five native vertices, two arbitrary missing paired samples, three visible.
for a,b,c in product(range(-2,3),repeat=3):
    rows=[['0','0',str(a)],['1','1',str(b)],['2','',''],['3','',''],['4','4',str(c)]]
    for T in range(6):
        r=evaluate(rows,'native_force',str(T));lo=Q(r['sampled_peak_lower_bound_exact']);assert lo==max(abs(a),abs(b),abs(c))
        for h1,h2 in product(range(-3,4),repeat=2):
            true=max(abs(a),abs(b),abs(c),abs(h1),abs(h2));assert lo<=true
            assert r['threshold_reach']!='REACHED_IN_VISIBLE_SAMPLES' or true>=T
            n+=1
invalid=0
for rows,unit,t in [([['0','0','1'],['1','',''],['2','2','2']],'','1'),([['0','0','1'],['1','','2'],['2','2','2']],'kN','1'),([['0','0','1'],['1','',''],['3','2','2']],'kN','1'),([['0','0','1'],['1','',''],['2','2','2']],'kN','-1'),([['0','0','nan'],['1','',''],['2','2','2']],'kN','1'),([['0','',''],['1','1','1'],['2','2','2']],'kN','1'),([['0','0','1'],['1','1','1'],['2','2','2']],'kN','1'),([['0','0','1'],['1','',''],['2','2','2'],['3','',''],['4','4','4']],'kN','1')]:
    try:evaluate(rows,unit,t)
    except (ValueError,ArithmeticError):invalid+=1
    else:raise AssertionError('invalid input accepted')
assert evaluate([['0','0','-1.25'],['1','',''],['2','2','0.7']],'kN','1.25')['sampled_peak_lower_bound_exact']=='5/4'
print(json.dumps({'exhaustive_completion_threshold_checks':n,'invalid_input_guards':invalid,'exact_decimal_check':'PASS','status':'PASS'},indent=2))
