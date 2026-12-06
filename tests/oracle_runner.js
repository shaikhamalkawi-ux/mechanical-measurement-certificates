const C=require('../core.js'), fs=require('node:fs');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const out=input.map(a=>{let z=a.z.map(C.decimal),r=a.r.map(C.decimal),d=a.d.map(C.decimal),th=Object.fromEntries(Object.entries(a.th).map(([k,v])=>[k,C.decimal(v)]));return {minima:C.minima(z,r,d),decisions:a.subsets.map(s=>C.decide(z,r,d,th,s,'or'))};});
console.log(JSON.stringify(out));
