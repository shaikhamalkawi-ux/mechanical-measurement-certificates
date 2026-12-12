"""Offline-content browser tests for the V108 guided application. No provider raw data."""
from pathlib import Path
import csv, hashlib, json, os, zipfile, re
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
HTML=ROOT/'index.html'; BOOK=ROOT/'examples/Measurement_Examples_v1_2.xlsx'
html=HTML.read_text(); keys=['Motion','Work','Identifiability','ForceWitness','RecordedGrid','Gain','Thermal']
qa={'mode':'Chromium content rendering with HTTP/HTTPS blocked; direct file URI navigation is blocked by the host policy in this test environment','workbook_sheet_imports':{},'checks':{},'browser_errors':[],'network_requests':[]}
assert not re.search(r'[\u0600-\u06ff]',html)
assert not re.search(r'<(?:script|img|link)\b[^>]*(?:src|href)=["\']https?://',html)
assert hashlib.sha256((ROOT/'core.js').read_bytes()).hexdigest()=='e46fc3c8d0c97fad39d0094b93fab6f1526ee144984286beecfb8cccd67c53f3'
assert HTML.read_bytes()==(ROOT/'docs/index.html').read_bytes()
with zipfile.ZipFile(BOOK) as z:assert z.testzip() is None
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
 ctx=b.new_context(viewport={'width':1366,'height':1000},accept_downloads=True,offline=True)
 ctx.on('request',lambda r:qa['network_requests'].append(r.url) if r.url.startswith(('http:','https:')) else None)
 page=ctx.new_page();page.on('pageerror',lambda e:qa['browser_errors'].append(str(e)));page.set_content(html)
 def result():
  assert not page.locator('#inputError').inner_text(),page.locator('#inputError').inner_text()
  obj=json.loads(page.evaluate('JSON.stringify(AppV12.getReport())'));assert obj;return obj['result']
 def choose(k): page.locator(f'button[data-task={k}]').click();return result()
 def field(id,value):page.locator('#'+id).fill(str(value))
 def calc():page.locator('#calculate').click();return result()
 for k in keys:
  base=choose(k);page.locator('#fileInput').set_input_files(str(BOOK));expect(page.locator('#importStatus')).to_have_text(re.compile(r'^Imported'),timeout=5000);actual=calc();assert base==actual,(k,base,actual);qa['workbook_sheet_imports'][k]='PASS — identical result'
 # workbook download identity; Excel is not merely a CSV renamed as xlsx
 with page.expect_download() as d:page.locator('#excelExample').click()
 assert Path(d.value.path()).read_bytes()==BOOK.read_bytes();qa['checks']['xlsx_download_byte_identity']='PASS'
 # CSV download and import, clipboard-style tab-separated input.
 base=choose('Motion')
 with page.expect_download() as d:page.locator('#csvExample').click()
 raw=Path(d.value.path()).read_text();page.locator('#fileInput').set_input_files({'name':'example.csv','mimeType':'text/csv','buffer':raw.encode()});expect(page.locator('#importStatus')).to_have_text(re.compile(r'^Imported'),timeout=5000);assert calc()==base
 field('inputData',raw.strip().replace(',','\t'));assert calc()==base;qa['checks']['csv_and_excel_clipboard_round_trip']='PASS'
 assert base['sharp_minima']['R']=='3' and base['sharp_minima']['T']=='4' and base['sharp_minima']['E']=='0' and base['decision']['status']=='universal'
 page.locator('#logic').select_option('00000011');assert calc()['decision']['status']=='not-universal'
 page.locator('#logic').select_option('00010111');r=calc();assert r['decision']['branchesBound']==5
 qa['checks']['drift_counterexample_and_majority']='PASS'
 # Representative zero/nonzero coefficient and signed integral tests.
 choose('Identifiability');field('inputData','sample,x,force\n0,0,2\n1,1,\n2,2,3');assert calc()['identifiable'] is False
 choose('Work');page.locator('#closed').select_option('closed');r=calc();assert r['sharp']['lower']=='-3' and r['sharp']['upper']=='3',(r['sharp']);qa['checks']['P2_nonidentified_P4_closed']='PASS'
 r=choose('ForceWitness');assert r['sampled_peak_lower_bound_exact']=='5/4' and r['witness_index']==0 and r['threshold_reach']=='REACHED_IN_VISIBLE_SAMPLES';field('forceThreshold',1.3);assert calc()['threshold_reach']=='HOLD';field('inputData','index,displacement,force\n0,0,1\n1,,5\n2,1,2');page.locator('#calculate').click();assert page.locator('#inputError').inner_text() and page.locator('#reportJSON').is_disabled();qa['checks']['force_witness_and_invalid_pairing']='PASS'
 r=choose('Gain');assert r['decisions'][0]['conversion_sensitive'] is True
 r=choose('Thermal');assert r['first_radius_um']=='1' and r['common_center_min_radius_um']=='2' and r['extra_symmetric_allowance_um']=='1';field('extra',1);assert calc()['common_center_compatible'] is True;qa['checks']['V106_V101_diagnostic_examples']='PASS'
 r=choose('RecordedGrid');assert r['dense_integral_identifiable'] is False and r['common_grid_open_integral']=='-1';qa['checks']['V103_common_grid_example']='PASS'
 # Export/report invalidation.
 with page.expect_download() as d:page.locator('#reportJSON').click()
 exported=json.loads(Path(d.value.path()).read_text());assert exported['result']==r
 with page.expect_download() as d:page.locator('#reportCSV').click()
 assert Path(d.value.path()).read_text().startswith('quantity,value,unit')
 field('inputData','sample,x,force\n0,0,1\n1,1,2');assert page.locator('#reportJSON').is_disabled();qa['checks']['export_and_stale_result_guard']='PASS'
 # Exhaustive small integer-interval verification of constructive P3 witness + all 20 P6 clauses.
 p6=list(csv.DictReader((ROOT/'examples/P6_monotone_truth_tables.csv').open()))
 qa['checks']['finite_interval_oracle']=page.evaluate('''(P6)=>{const C=window.MeasurementBounds,Q=C.Q,z=new Q(),I=[[0,0],[0,1],[0,2],[1,1],[1,2],[2,2]],app=window.AppV12;let ncases=0,paths=0,logicChecks=0;function cart(a){if(!a.length)return [[]];return a[0].flatMap(v=>cart(a.slice(1)).map(w=>[v,...w]));}function met(a){let R=Math.max(...a)-Math.min(...a),T=0,E=0;for(let i=1;i<a.length;i++)T+=Math.abs(a[i]-a[i-1]);for(let i=0;i<a.length;i++)for(let j=i+1;j<a.length;j++)for(let k=j+1;k<a.length;k++)E=Math.max(E,Math.min(a[j]-a[i],a[j]-a[k]),Math.min(a[i]-a[j],a[k]-a[j]));return [R,T,E];}for(let n=2;n<=4;n++)for(let boxes of cart(Array(n).fill(I))){let obs=cart(boxes.map(([a,b])=>Array.from({length:b-a+1},(_,i)=>a+i))).map(met),mins=[0,1,2].map(i=>Math.min(...obs.map(v=>v[i])));let p={z:boxes.map(([a,b])=>new Q(a+b,2)),r:boxes.map(([a,b])=>new Q(b-a,2)),d:Array(n-1).fill(z)};let wit=app.jointIntervalCompletion(p).map(x=>x.num());if(met(wit).some((x,i)=>x!==mins[i]))throw Error('P3 mismatch');ncases++;paths+=obs.length;let th={R:new Q(1),T:new Q(2),E:new Q(1)};for(let f of P6){let expected=obs.every(m=>f.truth_table[(m[0]>=1?4:0)+(m[1]>=2?2:0)+(m[2]>=1?1:0)]==='1');let result=app.decideCNF(p,th,f).status;if((result==='universal')!==expected||result==='hold')throw Error('P6 mismatch');logicChecks++;}}return {interval_cases:ncases,integer_completions:paths,monotone_request_checks:logicChecks,status:'PASS'};}''',p6)
 # P4 exact DP with independent exhaustive corner enumeration, both open and closed.
 qa['checks']['P4_corner_oracle']=page.evaluate('''()=>{const C=window.MeasurementBounds,Q=C.Q,app=window.AppV12;let state=1307,rnd=()=>{state=(state*48271)%2147483647;return state%7-3},cases=0;function edge(a,b){return (a[1]+b[1])*(b[0]-a[0]);}function cart(a){if(!a.length)return [[]];return a[0].flatMap(v=>cart(a.slice(1)).map(w=>[v,...w]));}for(let k=0;k<100;k++){let n=2+k%4,b=Array.from({length:n},()=>{let x=[rnd(),rnd()].sort((a,b)=>a-b),f=[rnd(),rnd()].sort((a,b)=>a-b);return x.flatMap(a=>f.map(b=>[a,b]));}),qb=b.map(row=>row.map(v=>v.map(x=>new Q(x))));for(let closed of [false,true]){let vals=cart(b).map(p=>p.slice(1).reduce((s,v,i)=>s+edge(p[i],v),0)+(closed?edge(p.at(-1),p[0]):0));let l=app.extremalPath(qb,closed,false),h=app.extremalPath(qb,closed,true);if(l.value.num()!==Math.min(...vals)/2||h.value.num()!==Math.max(...vals)/2)throw Error('P4 mismatch');cases++;}}return {cases,status:'PASS'};}''')
 # Browser layout and all English UI, no network dependency.
 choose('Motion');page.screenshot(path=str(ROOT/'screenshot_desktop.png'),full_page=True)
 page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(ROOT/'screenshot_mobile.png'),full_page=True)
 assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1');qa['checks']['mobile_no_page_horizontal_overflow']='PASS'
 assert not qa['browser_errors'],qa['browser_errors'];assert not qa['network_requests'],qa['network_requests'];qa['checks']['offline_network_and_browser_errors']='PASS'
 b.close()
qa['html_sha256']=hashlib.sha256(HTML.read_bytes()).hexdigest();qa['workbook_sha256']=hashlib.sha256(BOOK.read_bytes()).hexdigest();qa['result']='PASS';(ROOT/'results/APP_V12_QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
