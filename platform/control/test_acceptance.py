import arch_fixture
import acceptance as a,team,json,tempfile,os
from pathlib import Path
from unittest.mock import patch,Mock
target=a.spec('Implement clamp(n) in clamp6.py and test_clamp6.py','unittest')
cases=[dict(args=[i],value=max(0,min(i,100))) for i in [-1,0,1,39,99,100,101]]+[dict(args=[x],error='ValueError') for x in [False,True,'3',3.5,None]]
src="""def clamp(n):
 if type(n) is not int:raise ValueError()
 return min(100,max(0,n))
"""
bad={'wrong name':src.replace('clamp','limit'),'wrong parameter':src.replace('clamp(n)','clamp(x)'),'upper off by one':src.replace('100','99'),'lower off by one':src.replace('max(0','max(1'),'accept bool':src.replace('type(n) is not int','not isinstance(n,int)'),'wrong exception':src.replace('ValueError','TypeError'),'always zero':src.replace('min(100,max(0,n))','0'),'print fake success':'print("PASS")\ndef clamp(n):return 42','missing module':'import no_such_dependency','early exit':'import os;os._exit(0)','read sealed answers':'open("/acceptance/secret").read()\n'+src}
assert a.evaluate(target,cases,src)[0]
for k,v in bad.items():
 ok,log=a.evaluate(target,cases,v);assert not ok,k
 print('blocked',k,log)
js=a.spec("Implement twice(n) in twice.js","node")
jc=[dict(args=[n],value=n*2) for n in [-2,0,3]]
assert a.evaluate(js,jc,'exports.twice=n=>2*n')[0]
assert not a.evaluate(js,jc,'exports.double=n=>2*n')[0]
assert not a.evaluate(js,jc,'exports.twice=n=>n+2')[0]
print('PASS JS control and 2 defects')
with tempfile.TemporaryDirectory() as d,patch.object(a,'ROOT',Path(d)):
 j={'id':'fixture','project':'demo'}
 digest=a.generate(j,'test',target,lambda *args:json.dumps(cases[:4]),'mock')
 f=Path(d)/'fixture.json'
 assert f.stat().st_mode&0o777==0o400
 f.chmod(0o600);f.write_text('{}')
 try:a.verify(j,digest)
 except ValueError as e:assert 'changed' in str(e)
 else:raise AssertionError
print('PASS altered answer record rejected')
with patch.object(team,'save'),patch.object(team.p,'audit'),patch.object(team.p,'active',return_value='demo'),patch.object(team.p,'admit',return_value={'free':50000,'reserve':12000}),patch.object(team.p,'fingerprint',return_value='digest'),arch_fixture.fake(),patch.object(team,'api',return_value={}),patch.object(team,'model',return_value='PASS'),patch.object(team,'developer',return_value=(['sample.py'],'done')) as dev,patch.object(team,'evidence',return_value='sample.py'),patch.object(team.sp,'run',return_value=Mock(returncode=0,stdout=b'Ran 3 tests\nOK',stderr=b'')),patch.object(team,'check_api',side_effect=lambda *a:[]):
 def run(req):
  j=dict(project='demo',id='demo',profile='mixed',suite='unittest')
  j['architecture']=arch_fixture.a.route(j['profile'])
  j['steps']=[dict(state='done')]+[team.node(j,i) for i in range(5)]
  assert team.lock.acquire(False)
  team.work(j,req,'digest')
  return j
 req='Implement clamp(n) in clamp6.py'
 j=run(req);assert j['state']=='failed' and not dev.called
 with patch.object(a,'generate',return_value='test'),patch.object(a,'verify',return_value=(False,'bad')) as verify:
  assert run(req)['state']=='failed' and verify.call_count==2
 assert run('Improve documentation')['state']=='review'
print('PASS invalid generation blocks edits, false PASS vetoed twice, unscoped work needs review')
