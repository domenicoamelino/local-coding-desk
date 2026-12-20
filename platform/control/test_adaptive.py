import arch_fixture
from unittest.mock import patch,Mock
import team as t,escalation as es,acceptance as a,json,guard,tempfile
from pathlib import Path
h=guard.snapshot()
def run():
 j=dict(project='mock',id='fixture',profile='adaptive',suite='unittest')
 j['architecture']=arch_fixture.a.route(j['profile'])
 j['steps']=[dict(state='done')]+[t.node(j,i) for i in range(5)]
 assert t.lock.acquire(False)
 t.work(j,'Implement twice(n) in calc.py. Return double the integer.','digest')
 return j
def primary(m,r,p):
 if r=='Architect':return 'Use wrong name'
 if r=='Environment Manager':return 'sudo install'
 if 'independent black-box' in p:return 'broken'
 if r=='Reviewer':return 'PASS'
 if 'gate False' in p:return 'All tests passed'
 return 'consistent'
def alternate(m,r,p):
 if r=='Acceptance design' and 'JSON' in p:return '[{"input":0,"value":0},{"input":1,"value":2},{"input":2,"value":4}]'
 return {'Architect':'calc.py twice(n)','Environment Manager':'No change','Reviewer':'FIX tests failed','Developer':'Use n*2','Tester':'FAIL runner failed'}[r]
def harness(primary_fn):
 with tempfile.TemporaryDirectory() as d,patch.object(a,'ROOT',Path(d)),patch.object(t,'save'),patch.object(t.p,'audit'),patch.object(t.p,'active',return_value='mock'),patch.object(t.p,'admit',return_value={'free':50000,'reserve':12000}),patch.object(t.p,'fingerprint',return_value='digest'),arch_fixture.fake(),patch.object(t,'api',return_value={}),patch.object(t,'model',side_effect=primary_fn),patch.object(t,'developer',return_value=(['calc.py'],'done')) as dev,patch.object(t,'evidence',return_value='calc.py'),patch.object(t.sp,'run',return_value=Mock(returncode=0,stdout=b'Ran 3 tests\nOK',stderr=b'')),patch.object(t,'check_api',side_effect=lambda *a:[]),patch.object(a,'verify',side_effect=[(False,'bad'),(True,'good')]),patch.object(es.guard,'snapshot',return_value=dict(h,free=55000,models=[],load=0)),patch.object(es,'request',side_effect=alternate):
  j=run()
  print(j['state'],[(n['name'],n.get('escalation',{}).get('target')) for n in j['steps'] if n.get('escalation')],dev.call_count)
  return j,dev.call_count
j,count=harness(primary)
assert j['state']=='failed' and count==1 and 'limit' in j['steps'][6]['output']
def focused(m,r,p):
 if r=='Architect':return 'calc.py twice(n)'
 if r=='Environment Manager':return 'no install'
 return primary(m,r,p)
j,count=harness(focused)
assert j['state']=='done' and count==2 and len([n for n in j['steps'] if n.get('escalation')])==4
print('PASS bounded escalation and failed gate forces actual correction in simulated workflow')
