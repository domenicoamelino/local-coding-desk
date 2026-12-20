from unittest.mock import patch,Mock
import team,escalation as es,smart_bridge as b,conversation as c,json,guard
assert b.parse('team adaptive unittest: test')[1]['profile']=='adaptive'
assert es.unsafe('sudo apt install')
assert es.contradiction('All tests passed',False)
assert not es.verdict_ok('PASS',False)
assert not es.valid_cases('[]',{'args':['x']})
assert not es.plan_ok('renamed(x)',['exact(x)'])
assert es.valid_cases('[{"args":[0],"value":0},{"args":[1],"value":1},{"args":[2],"value":2}]',{'args':['x']})
def fixture(name='Architect'):
 n={'model':es.Q,'name':name}
 return dict(steps=[n],profile='adaptive'),n
def reject(fn):
 try:fn()
 except (ValueError,RuntimeError):return
 raise AssertionError('unsafe path accepted')
h=guard.snapshot()
with patch.object(es.guard,'snapshot',return_value=dict(h,free=55000,models=[],load=0)):
 for role in es.routes:
  j,n=fixture(role)
  if role in ('Reviewer','Developer'):n['model']=es.G
  call=Mock(return_value='ok')
  go=lambda:es.escalate(j,n,'fixture','prompt',lambda x:None,lambda x:x=='ok',call)
  assert go()=='ok' and n['escalation']['target']!=n['model']
  reject(go);assert call.call_count==1
 j,n=fixture();j['steps']+=[dict(escalation={})]*4
 reject(go);assert call.call_count==1
 j,n=fixture();j['profile']='gemma';reject(go)
 j,n=fixture();call.return_value='invalid';reject(go);assert n['escalation']['state']=='failed'
 for props in [dict(free=1000),dict(ingestion='active'),dict(worker=False),dict(mode='protection'),dict(used=96)]:
  with patch.object(es.guard,'snapshot',return_value=dict(h,**props)):
   j,n=fixture();call.reset_mock();reject(go);call.assert_not_called()
print('PASS six routes, repeat/run caps, malformed fallback, profile isolation, five guard denials')
with patch.object(c,'audit'):
 r=c.propose(c.active(),dict(tool='team',args={'prompt':'Implement f(x) in a.py','profile':'adaptive'}))
 assert 'Pending' in r
 assert 'Adaptive:' in list(c.requests.values())[-1]['detail']
print('PASS proposal remains pending, adaptive scope disclosed')

