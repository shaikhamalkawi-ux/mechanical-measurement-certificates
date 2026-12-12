from artifact_tool import Workbook, SpreadsheetFile
from pathlib import Path
import csv,io,json
p=Path(__file__).resolve().parent
cases={
'Motion': 'sample,value,radius\n0,0,0\n1,3,0\n2,3,0\n3,6,0',
'Work': 'sample,x_low,x_high,f_low,f_high\n0,0,0,2,2\n1,1,1,-1,5\n2,2,2,2,2',
'Identifiability': 'sample,x,force\n0,0,2\n1,1,\n2,0,3',
'ForceWitness': (p/'examples/synthetic_input.csv').read_text().strip(),
'RecordedGrid': 'sample,x,force\n0,0,1\n1,1,\n2,2,3\n3,1,\n4,0,2',
'Gain': 'sample,value,radius\n0,0,0\n1,4,0\n2,,\n3,0,0',
'Thermal': 'window,indication_um,temperature_C\nfirst,0,10\nfirst,1,10\nfirst,2,10\nlater,2,10\nlater,3,10\nlater,4,10'
}
wb=Workbook.create();s=wb.worksheets.add('ReadMe');rows=[['Measurement Explorer','Version 1.2 | Synthetic examples'],['How to use','Choose a calculator, select this XLSX file, and choose the matching sheet. Edit the data only; keep the header names.'],['Input format','Use finite decimal numbers. Blank cells represent missing samples only where the selected task permits. No formulas, dates or merged input cells.'],['Motion','Choose drift mode, step allowance 1, R threshold 3.5 and T threshold 4.5, request R OR T.'],['Work','Open path; force-displacement units must match the input.'],['Identifiability','Incomplete force channel; open path.'],['ForceWitness','Use kN and threshold 1.2; one interior paired gap.'],['RecordedGrid','Dense displacement and matched force only; indices refer to the same native grid.'],['Gain','Nominal gain 2.9 and alternative gain 2.425 mm/V; example requirement a=10 mm.'],['Thermal','First and later user-selected windows; nominal gap 25 mm, alpha 0.5 um/(m K).'],['Scope','Synthetic illustrative inputs only, not measured data or a calibration certificate.']]
s.get_range(f'A1:B{len(rows)}').values=rows;s.get_range('A1:B1').format={'fill':'#183B46','font':{'bold':True,'color':'#FFFFFF'},'row_height':30};s.get_range('A:A').format.column_width=29;s.get_range('B:B').format.column_width=75;s.get_range(f'A2:B{len(rows)}').format.wrap_text=True;s.get_range(f'A2:B{len(rows)}').format.row_height=32;s.freeze_panes.freeze_rows(1)
for name,txt in cases.items():
    s=wb.worksheets.add(name);rr=list(csv.reader(io.StringIO(txt))); data=[rr[0]]+[[None if v=='' else (float(v) if '.' in v else int(v)) if v.replace('-','',1).replace('.','',1).isdigit() else v for v in row] for row in rr[1:]]
    n=len(rr[0]);s.get_range_by_indexes(0,0,len(data),n).values=data;s.get_range_by_indexes(0,0,1,n).format={'fill':'#183B46','font':{'bold':True,'color':'#FFFFFF'},'row_height':26};s.get_range_by_indexes(0,0,len(data),n).format.column_width=22;s.freeze_panes.freeze_rows(1);(p/'examples'/f'{name.lower()}_v12.csv').write_text(txt+'\n')
print(wb.inspect({'kind':'table','range':'ForceWitness!A1:C5','include':'values,formulas','table_max_rows':5,'table_max_cols':3}).ndjson)
print(wb.inspect({'kind':'match','search_term':'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A','options':{'use_regex':True,'max_results':30},'summary':'formula error scan'}).ndjson)
wb.render({'sheet_name':'ReadMe','range':'A1:B11','scale':1}).save(str(p/'workbook_preview.png'))
SpreadsheetFile.export_xlsx(wb).save(str(p/'examples/Measurement_Examples_v1_2.xlsx'))
(p/'examples/examples.json').write_text(json.dumps(cases,indent=2)+'\n')
