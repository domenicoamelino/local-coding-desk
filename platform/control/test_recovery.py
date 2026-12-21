import arch_fixture
import team as t,recovery as r,tempfile,json,smart_bridge as b
from unittest.mock import patch,Mock
from pathlib import Path
def deny(f):
 try:f()
 except ValueError:return
 raise AssertionError('Expected refusal')
k='1'*20
assert b.parse('resume '+k)==('resume',{'id':k})
assert b.parse('team checkpoint gemma unittest: demo')[1]['checkpoint']=='yes'
deny(lambda:r.path('../outside'))
h=Mock();h.path='/agents/resume/'+k;r.render(h,b'csrf=invalid');assert h.reply.call_args.args[0]==403
with tempfile.TemporaryDirectory() as tmp,patch.object(t,'root',Path(tmp)),patch.object(r,'ROOT',Path(tmp)/'private'),patch.object(t.p,'active',return_value='demo'),patch.object(t.p,'admit',return_value={'free':50000,'reserve':1}),patch.object(t.p,'fingerprint',return_value='digest') as fp,arch_fixture.fake(),patch.object(t,'api',return_value={}),patch.object(t.pm,'view',return_value=dict(revision='v')),patch.object(t.pm,'summary',return_value=''),patch.object(t.pm,'record'),patch.object(t.p,'audit'),patch.object(t,'model',return_value='PASS'),patch.object(t,'evidence',return_value='sample.py'),patch.object(t.sp,'run',return_value=Mock(returncode=0,stdout=b'Ran 3 tests',stderr=b'')):
 r.ROOT.mkdir()
 j=dict(project='demo',id=k,decision_schema=1,profile='gemma',suite='unittest',memory=dict(version=1),recoverable=True,state='queued',end=0,title='test')
 j['architecture']=arch_fixture.a.route(j['profile'])
 j['steps']=[dict(state='done')]+[t.node(j,i) for i in range(5)]
 r.init(j,dict(prompt='test',memory_revision='v',checkpoint='yes'),'digest')
 def start():
  t.current=k;assert t.lock.acquire(False)
 def dev(*args):
  deny(lambda:r.inspect(k,'demo','resume'))
  r.perform(dict(task='demo',op='pause',data=dict(id=k)))
  return ['sample.py'],'done'
 with patch.object(t,'developer',side_effect=dev) as developer:
  start();t.work(j,'test','digest')
  assert j['state']=='paused' and not developer.called and not t.lock.locked()
  a,_=r.proposal(k,'demo','resume')
  req=dict(op='resume',task='demo',data=a)
  fp.return_value='changed';deny(lambda:r.perform(req));fp.return_value='digest'
  with patch.object(t.pm,'view',return_value=dict(revision='changed')):deny(lambda:r.perform(req))
  with patch.object(t,'api',return_value={'other':1}):deny(lambda:r.perform(req))
  deny(lambda:r.inspect(k,'other','resume'))
  with patch.object(t.threading,'Thread') as th:
   def resume(req):
    r.perform(req);t.work(*th.call_args.kwargs['args'])
   resume(req)
   assert r.read(k)['stage']=='Tester' and developer.call_count==1
   deny(lambda:r.perform(req))
   d=r.read(k);r.write(k,dict(d,stage='editing'));deny(lambda:r.inspect(k,'demo','resume'));r.write(k,d)
   j,d=r.inspect(k,'demo','resume')
   j['state']='in-progress';t.save(j)
   req['data']=r.proposal(k,'demo','resume')[0]
   resume(req)
   assert developer.call_count==1 and not r.path(k).exists()
   assert json.loads((t.root/(k+'.json')).read_text())['state']=='review'
print('PASS pre-edit pause, live pause request, interrupted tester, no repeated edits, stale source/memory/approval, busy editor, unsafe edit, workspace, CSRF, cleanup')

f=['test_checkpoint6d.py']
line=b'test_zero (test_checkpoint6d.Suite.test_zero) ... ok\n'
assert not t.undiscovered(f,line+b'x'*5000)
assert t.undiscovered(f,line.replace(b'6d.',b'6d_other.'))==f
assert t.undiscovered(f,b'test_checkpoint6d.py\nRan 42 tests')==f
print('PASS long log, missing module and near-match')
