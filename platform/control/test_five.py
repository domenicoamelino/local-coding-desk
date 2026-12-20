import arch_fixture
import team as t,traffic,conversation as c,smart_bridge as b
from unittest.mock import patch,Mock
import tempfile,json
from pathlib import Path
assert t.clean('month_key = foo')=='month_key = foo'
assert 'abcd' not in t.clean('token=abcd')
assert b.parse('team mixed node: test')[1]['suite']=='node'
assert all(b.parse(x)[0]==None for x in ('approve','team root: install','team mixed shell: command'))
with patch.object(c,'audit'):
 for args in [dict(suite='bash',prompt='test'),dict(profile='root',prompt='test'),dict(prompt='')]:
  try:c.propose(c.active(),dict(tool='team',args=args))
  except ValueError:pass
  else:raise AssertionError
with tempfile.TemporaryDirectory() as d:
 w=Path(d);(w/'x.py').symlink_to('/etc/passwd')
 with patch.object(t.p,'task',return_value=w):
  try:t.evidence('test',['x.py'])
  except OSError:pass
  else:raise AssertionError
  assert t.evidence('test',['../foo.py','.key.py'])==''
with patch.object(t,'save'),patch.object(t.p,'audit'),patch.object(t.p,'active',return_value='demo'),patch.object(t.p,'admit',return_value={'free':50000,'reserve':12000}),patch.object(t.p,'fingerprint',return_value='digest'),arch_fixture.fake(),patch.object(t,'api',return_value={}),patch.object(t,'model',return_value='PASS'),patch.object(t,'developer',return_value=(['sample.py'],'done')) as dev,patch.object(t,'evidence',return_value='sample.py'),patch.object(t.sp,'run',return_value=Mock(returncode=1,stdout=b'FAIL',stderr=b'')):
 def run(digest):
  j=dict(project='demo',id='demo',profile='mixed',suite='unittest')
  j['architecture']=arch_fixture.a.route(j['profile'])
  j['steps']=[{} for _ in range(0)]+[dict(state='done')]+[t.node(j,i) for i in range(5)]
  assert t.lock.acquire(False)
  t.work(j,'test',digest,'MEMORY_FIXTURE\n')
  return j
 assert run('wrong')['state']=='failed' and not dev.called
 j=run('digest')
 calls=t.model.call_args_list
 assert all(x.args[2].startswith('MEMORY_FIXTURE\n') for x in calls)
 print('Context verified for',sorted({x.args[1] for x in calls}))
 assert len({x.args[1] for x in calls})>=4
 assert dev.call_count==2 and j['state']=='failed' and len(j['steps'])==9
print('PASS scope, role inputs, symlink rejection, stale approval, bounded retry, failed tests override model PASS')
import portal
for host,port,expected in [(portal.host+':8445',4105,403),('127.0.0.1:14105',4105,401)]:
 h=Mock();h.path='/agents/data';h.server.server_address=('',port);h.client_address=('',9);h.headers={'Host':host}
 with patch.object(portal,'operator',return_value=False):portal.H.serve(h,False)
 assert h.reply.call_args.args[0]==expected
print('PASS dashboard rejects unverified proxy and missing SSH credentials')

names=t.contract('Implement monthly(rows) and sum','unittest')
assert names==['monthly(rows)']
assert t.check_api(names,{'source.py':'def group_monthly(rows): pass'})
assert not t.check_api(names,{'source.py':'def monthly(rows): pass'})
print('PASS explicit Python signature gate')
assert t.check_api(names,{'source.py':'"""\ndef monthly(rows): pass\n"""'})
assert t.check_api(names,{'source.py':'def monthly(wrong): pass'})
print('PASS reject signatures in strings and wrong argument names')
