from pathlib import Path
import hashlib
p=Path(__file__).resolve().parent
lines=(p/'SHA256SUMS.txt').read_text().splitlines()
for l in lines:
    h,n=l.split('  ',1)
    assert hashlib.sha256((p/n).read_bytes()).hexdigest()==h,n
print(f'{len(lines)}/{len(lines)} checksums verified')
