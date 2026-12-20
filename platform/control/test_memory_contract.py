from unittest.mock import patch,Mock
from pathlib import Path
import tempfile,json,acceptance as a,escalation as es
req='Implement triple(n) returning n times 3 for integers. Include unittest tests using the saved project convention for the test class name.'
target=a.spec('Create only /task/memory6c.py and /task/test_memory6c.py. '+req,'unittest')
assert 'ValueError' not in es.design_prompt(target,req)
good=[dict(args=[i],value=i*3) for i in [1,0,-5,100]]
bad=good+[dict(args=[x],error='ValueError') for x in ['a',None]]
with tempfile.TemporaryDirectory() as d,patch.object(a,'ROOT',Path(d)):
 model=Mock(return_value=json.dumps(bad))
 try:a.generate(dict(id='blocked'),req,target,model,'mock')
 except ValueError:pass
 else:raise AssertionError
 assert model.call_count==2 and not list(Path(d).iterdir())
 retry=Mock(side_effect=list(map(json.dumps,[bad,good])))
 a.generate(dict(id='retry'),req,target,retry,'mock')
 assert retry.call_count==2
 a.generate(dict(id='explicit'),req+' Raise ValueError on invalid input.',target,model,'mock')
print('PASS unsupported exceptions blocked, regenerated design accepted, explicit errors retained')
