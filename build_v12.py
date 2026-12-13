from pathlib import Path
import base64,json,csv
p=Path(__file__).resolve().parent
s=(p/'app_v12.html.in').read_text(encoding='utf-8')
a=(p/'app_v12.js.in').read_text(encoding='utf-8').replace('/*EXAMPLES*/',(p/'examples/examples.json').read_text().strip()).replace('/*XLSX*/',base64.b64encode((p/'examples/Measurement_Examples_v1_2.xlsx').read_bytes()).decode()).replace('/*P6*/',json.dumps(list(csv.DictReader((p/'examples/P6_monotone_truth_tables.csv').open())),ensure_ascii=True))
s=s.replace('/*CORE*/',(p/'core.js').read_text(encoding='utf-8')).replace('/*APP*/',a)
(p/'index.html').write_text(s,encoding='utf-8');(p/'docs/index.html').write_bytes((p/'index.html').read_bytes())
(p/'docs/Ghassan_Malkawi.html').write_bytes((p/'index.html').read_bytes())
