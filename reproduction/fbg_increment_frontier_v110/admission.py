'''Audit candidate workbook structure; no physical-unit mapping is inferred.
Usage: python admission.py indentation.zip angle.xlsx output.json
'''
import hashlib,sys,zipfile,io,json
from pathlib import Path
import pandas as pd
p,q,out=map(Path,sys.argv[1:]);a=p.read_bytes();b=q.read_bytes()
assert hashlib.sha256(a).hexdigest()=='a12fd6c1ef9e7c710420011e9558b0c6fdd67cd67e3e8d8c737d938d6d351f55'
assert hashlib.sha256(b).hexdigest()=='ff93046da0392cf0ddc3c277b9aeaccbd9f404111adc53c2062f5aefacc51a54'
with zipfile.ZipFile(io.BytesIO(a)) as z:
 assert z.testzip() is None
 d=pd.read_excel(io.BytesIO(z.read('DataTable_all_together.xlsx')))
angle=pd.read_excel(io.BytesIO(b)); g=angle.groupby(['th','phi'],dropna=False).size(); equal=int((angle.z==angle.Load).sum());err=float(abs(angle.z-angle.Load).max())
r={'indentation_rows':len(d),'indentation_columns':list(d.columns),'indentation_decision':'HOLD: height and optical features, no paired force column; separate calibration','angle_rows':len(angle),'angle_columns':list(angle.columns),'angle_groups':len(g),'rows_per_angle_group':sorted(set(map(int,g))),'z_equals_Load_rows':equal,'max_abs_difference_z_Load_native_numeric':err,'angle_decision':'HOLD: duplicated numerical values do not establish independent measurement channels; units/geometry/reference uncertainty not admitted','scope':'Structure and numeric equality only. No inference about true units or provider instrument performance.'}
assert len(d)==21 and len(angle)==357 and equal==357 and len(g)==17
out.write_text(json.dumps(r,indent=2)+'\n')
