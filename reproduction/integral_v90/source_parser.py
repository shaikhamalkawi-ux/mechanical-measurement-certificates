"""Read original archived OOXML cells without altering workbooks or resampling."""
import csv, hashlib, io, re, zipfile, pathlib
import numpy as np
from lxml import etree as E
N='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
def sha(b):return hashlib.sha256(b).hexdigest()
def extract(raw):
 with zipfile.ZipFile(io.BytesIO(raw)) as w:
  assert w.testzip() is None
  ss=[]
  if 'xl/sharedStrings.xml' in w.namelist():
   ss=[''.join(s.itertext()) for s in E.fromstring(w.read('xl/sharedStrings.xml')).findall(N+'si')]
  ws=E.fromstring(w.read('xl/workbook.xml')).find(N+'sheets')
  rel={e.get('Id'):e.get('Target') for e in E.fromstring(w.read('xl/_rels/workbook.xml.rels'))}
  def val(c):
   v=c.findtext(N+'v'); t=c.get('t')
   if t=='s':return ss[int(v)] if v is not None else None
   if t=='inlineStr':return ''.join(c.find(N+'is').itertext())
   if v is None:return None
   if t in ('str','e','b'):return v
   return float(v)
  for sheet in ws:
   target=rel[sheet.get(R+'id')]; target=target.lstrip('/') if target.startswith('/') else 'xl/'+target
   rows=E.fromstring(w.read(target)).find(N+'sheetData')
   if rows is None or len(rows)==0:continue
   head=[]
   for row in rows[:2]:head.append({re.sub(r'\d+','',c.get('r')):val(c) for c in row.findall(N+'c')})
   if not head or not {'Time','F','delta'}<=set(head[0].values()):continue
   cols=[next(k for k,v in head[0].items() if v==v0) for v0 in ('Time','delta','F')]
   assert [head[1][c] for c in cols]==['[s]','[mm]','[kN]'],head
   data=[]; invalid=0; formula_count=0; rid=[]
   for row in rows[2:]:
    cells={re.sub(r'\d+','',c.get('r')):c for c in row.findall(N+'c')}
    vals=[val(cells[c]) if c in cells else None for c in cols]
    if all(v is None for v in vals):continue
    if any(c in cells and cells[c].find(N+'f') is not None for c in cols):formula_count+=1
    if not all(isinstance(v,float) and np.isfinite(v) for v in vals):invalid+=1
    else:data.append(vals);rid.append(int(row.get('r')))
   arr=np.array(data,float); return sheet.get('name'),arr,invalid,formula_count,rid,len(ws)
  raise ValueError('No measurement sheet')

