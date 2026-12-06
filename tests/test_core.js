const assert=require('node:assert/strict'),C=require('../core.js'),q=C.decimal;
let tests=0;const eq=(a,b)=>{assert.equal(a.str(),String(b));tests++};const ck=(v)=>{assert.ok(v);tests++};
const z=[0,3,3,6].map(q),r=[0,0,0,0].map(q),d=[1,1,1].map(q);let m=C.minima(z,r,d);eq(m.R,3);eq(m.T,4);eq(m.E,0);
for(let [a,b,w]of [['3.5','4.5','universal'],['3.6','4.6','counterexample'],['3.4','4.4','universal']]){let v=C.decide(z,r,d,{R:q(a),T:q(b)},['R','T'],'or');ck(v.status===w);}
ck(C.decide(z,r,d,{R:q('3.5'),T:q('4.5')},['R','T'],'and').status==='counterexample-exists');
let gap=C.motionInput('sample,value,radius\n0,0,0.1\n1,1,0.1\n2,,\n3,4,0.1\n4,,\n5,-1,0.1\n6,0,0.1','interval','0');ck(gap.missing===2);m=C.minima(gap.z,gap.r,gap.d);eq(m.R,'24/5');eq(m.T,'47/5');eq(m.E,'19/5');
let b=C.boxesInput('sample,x_low,x_high,f_low,f_high\n0,0,0,2,2\n1,1,1,-1,5\n2,2,2,2,2');let w=C.integral(b,false);eq(w.lower,1);eq(w.upper,7);w=C.integral(b,true);eq(w.lower,-3);eq(w.upper,3);
let t=C.identify('sample,x,force\n0,0,2\n1,1,\n2,0,3','force',false);ck(t.identifiable);eq(t.work,'-1/2');eq(t.unknown[0].coefficient,0);
t=C.identify('sample,x,force\n0,0,2\n1,1,\n2,2,3','force',false);ck(!t.identifiable);eq(t.unknown[0].coefficient,1);ck(t.work===null);
t=C.identify('sample,x,force\n0,0,2\n1,,3\n2,4,2','x',false);ck(t.identifiable);eq(t.work,10);eq(t.force_peak,3);
for(let f of [()=>q('NaN'),()=>q('Infinity'),()=>C.motionInput('sample,value,radius\n0,,\n1,1,0','interval','0'),()=>C.motionInput('sample,value,radius\n0,0,\n1,1,0','interval','0'),()=>C.motionInput('sample,value,radius\n0,0,-1\n1,1,0','interval','0'),()=>C.boxesInput('sample,x_low,x_high,f_low,f_high\n0,1,0,0,0\n1,0,0,0,0'),()=>C.boxesInput('sample,x_low,x_high,f_low,f_high\n0,0,0,0,0\n2,0,0,0,0'),()=>C.identify('sample,x,force\n0,0,1\n1,,\n2,1,1','force',false)]){assert.throws(f);tests++;}
// Exact corner enumeration, independent of dynamic-programming recurrence.
let rng=123456789;function rnd(n){rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng%n;}
let count=0;for(let j=0;j<80;j++){let n=2+rnd(4),boxes=[];for(let i=0;i<n;i++){let xl=rnd(7)-3,xh=xl+rnd(3),fl=rnd(7)-3,fh=fl+rnd(3);boxes.push([[xl,fl],[xl,fh],[xh,fl],[xh,fh]].map(v=>v.map(q)));}for(let closed of [false,true]){let lo=null,hi=null;function visit(path){if(path.length===n){let w=0;for(let i=1;i<n;i++)w+=C.edge(path[i-1],path[i]).num();if(closed)w+=C.edge(path.at(-1),path[0]).num();lo=lo===null?w:Math.min(lo,w);hi=hi===null?w:Math.max(hi,w);return;}for(let v of boxes[path.length])visit([...path,v]);}visit([]);let w=C.integral(boxes,closed);ck(w.lower.num()===lo&&w.upper.num()===hi);count++;}}
console.log(JSON.stringify({assertions:tests,corner_enumeration_cases:count,pass:true}));
