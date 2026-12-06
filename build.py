from pathlib import Path
p=Path(__file__).resolve().parent
s=(p/'ui.html.in').read_text(encoding='utf-8')
s=s.replace('/*CORE*/',(p/'core.js').read_text(encoding='utf-8')).replace('/*UI*/',(p/'ui.js').read_text(encoding='utf-8'))
(p/'index.html').write_text(s,encoding='utf-8')

# Keep the configured GitHub Pages document root synchronized.
(p/'docs').mkdir(exist_ok=True)
(p/'docs'/'index.html').write_bytes((p/'index.html').read_bytes())
