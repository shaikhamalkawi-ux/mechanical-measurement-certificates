"""Execute the exact frozen notebook's numerical panel on native OpenSeesPy.
Research-only; no substitute engine. GitHub Actions transport adaptation only.
Original notebook SHA-256 80a755ad0acf62acb8680b7ff5623ae34f31b7071c90a85e02fd60397dc3a873
"""
import hashlib, json, platform, sys, importlib.metadata as md
from pathlib import Path
HERE=Path(__file__).resolve().parent
OUT=Path(sys.argv[1])
OUT.mkdir(parents=True,exist_ok=True)
def checked(name,h):
    b=(HERE/name).read_bytes()
    assert hashlib.sha256(b).hexdigest()==h,name
    return b.decode('utf-8')
PROTOCOL_TEXT=checked('PROTOCOL.json','e03f9966a7029e454358029daa64723ed774db7e75f3154d752b185def1d1d6c')
KERNEL_SOURCE=checked('locked_kernels.py','90d1fc14334052ded88b62b5a61b5be57fe0f8dbb0f8820f2c040f600b6b4aaa')
ANALYSIS_SOURCE=checked('locked_analysis.py','3390821cb8ff2371b061a311ba9dcc740d5c4598e4e26cd93d6107a48f17483f')
assert md.version('openseespy')=='3.7.1.2'
assert md.version('openseespylinux')=='3.7.1.2'
import openseespy.opensees as ops
(OUT/'ENVIRONMENT.json').write_text(json.dumps({'python':sys.version,'platform':platform.platform(),'opensees':ops.version(),'openseespy':md.version('openseespy'),'openseespylinux':md.version('openseespylinux')},indent=2))
exec(KERNEL_SOURCE,globals())
exec(ANALYSIS_SOURCE,globals())
qa,cases=run_panel(OUT,'OPENSEES',ops)
assert qa['engine']=='OPENSEES'
print(json.dumps(qa,indent=2))
