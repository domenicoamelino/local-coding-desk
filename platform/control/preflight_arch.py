"""Read-only, synthetic two-model trial. Never submits work or opens an editor."""
import architect as a,json,tempfile
from pathlib import Path
from unittest.mock import patch
from bench_plan_gate import ready
ready()
assert a.NEW=='qwen3.5:35b'
req='Create only /task/triple.py and /task/test_triple.py. Implement triple(x) returning x times 3 for integer inputs. Include unittest tests for zero, positive and negative integers. No Git or installs.'
target=dict(path='triple.py',name='triple',args=['x'])
with tempfile.TemporaryDirectory() as temp,patch.object(a.rt,'task',return_value=Path(temp)):
 n={};j=dict(project='synthetic',steps=[{},n],profile='mixed',architecture=dict(model=a.NEW,validator=a.es.G,thinking=False))
 try:
  answer=a.run(j,n,req,'',target,['triple(x)'],lambda j:None,str)
  a.assert_valid(j,answer)
  assert not list(Path(temp).iterdir())
 finally:
  print([(r['state'],r.get('reason')) for r in n['reviews']])
  from bench_arch import OUT
  (OUT/'preflight.json').write_text(json.dumps(n))
print('PASS independent planning preflight')
