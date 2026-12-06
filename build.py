from pathlib import Path
p=Path(__file__).resolve().parent
s=(p/'ui.html.in').read_text(encoding='utf-8')
u=(p/'ui.js').read_text(encoding='utf-8').replace('/*ENHANCE*/',(p/'enhance.js').read_text(encoding='utf-8'))
s=s.replace('/*CORE*/',(p/'core.js').read_text(encoding='utf-8')).replace('/*DIAGNOSTICS*/',(p/'diagnostics.js').read_text(encoding='utf-8')).replace('/*UI*/',u)
(p/'index.html').write_text(s,encoding='utf-8')
(p/'docs').mkdir(exist_ok=True)
(p/'docs'/'index.html').write_bytes((p/'index.html').read_bytes())
