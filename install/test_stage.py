import tempfile,importlib.util,sys
from pathlib import Path
from setup import check,stage
check()
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp)/'fresh'
 stage(root,'owner@example.invalid')
 assert (root/'control-state/smartini.key').stat().st_size==32
 assert (root/'web/password').read_text()!=(root/'control-state/viewer').read_text()
 try:stage(root,'second')
 except FileExistsError:pass
 else:raise AssertionError
 spec=importlib.util.spec_from_file_location('standalone',root/'platform/control/guard.py')
 g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
 s=dict(mode='dedicated',allowed=True,reserve=12288,free=60000,disk_free=18000,disk_floor=8192,used=40,load=2,cpu=12,ports=['8444','8445','8446'],services=dict(docker='active',tailscaled='active',ollama='active'))
 assert not g.reasons(s,30720,512)
 for k,v in dict(ports=[],services={},free=4000,load=20,used=90,allowed=False).items():assert g.reasons(dict(s,**{k:v}))
 print('PASS fresh staging, overwrite refusal and dedicated resource denials')
 import subprocess
 from setup import src
 code="""import next_profile as nx
from pathlib import Path
import sys
w=Path(sys.argv[1])
p=nx.manifest((w/'package.json').read_bytes())
assert nx.verifylock(p,(w/'package-lock.json').read_bytes())=='14.2.35'
assert 'mdx' in nx.REGISTRY['next-content']['files']
print('PASS staged Next.js profile and bundled lock')
"""
 subprocess.run([sys.executable,'-B','-c',code,str(src/'examples/next-profile-trial')],cwd=root/'platform/control',check=True)
 subprocess.run([sys.executable,'-B','-c','import routing; print(routing.route("mixed")["roles"])'],cwd=root/'platform/control',check=True)
