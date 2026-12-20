import json,tempfile,shutil
from pathlib import Path
from unittest.mock import patch,Mock
from urllib.parse import urlencode
import team as t,questions as q,coordination as co,conversation as c,architect as a,browser_check as b,runtime as rt,arch_fixture
s='expense-validation'
req='Let me choose Wellness in the form and category breakdown, persist recurring entries and reject unknown categories.'
full=co.contract(s,'python',req)
assert full['category']=='Wellness'
repo=a.facts(s,req)
assert 'helper request(method, path, **kwargs)' in repo['api_test.py']
assert 'GET /api/expenses' in repo['api.py'] and 'field day:date' in repo['api.py'] and 'control category' in repo['main.tsx']
assert any(x.startswith('table expenses(') for x in repo['api.py'])
plan=dict(files=['api.py','main.tsx','api_test.py'],api=['GET /api/expenses'],steps=['Add Wellness selector and category breakdown'],tests=['reject unknown'])
assert not co.verify(plan,repo,full,req)
for changes in [dict(files=['api.py']),dict(api=['GET /summary/monthly']),dict(api=['day: int']),dict(steps=['Wellness selector']),dict(tests=['positive'])]:
 assert co.verify(dict(plan,**changes),repo,full,req)
print('PASS routes, schema, form, missing layers and test obligations')
denied=dict(type='assistant',content=[dict(type='tool',name='shell',state=dict(status='error',error=dict(type='permission.rejected')))])
rows=[denied]*3
assert co.denied(rows) and not co.denied(rows[:2]) and not co.denied([dict(type='idle')]+rows)
j=dict(project=s,id='fixture',sessions=['ses_team'],steps=[dict(name='Developer',session='ses_team',state='in-progress')])
with patch.object(t.p,'active',return_value=s),patch.object(t.p,'audit'),patch.object(t,'api',side_effect=[{'ses_team':{}},rows]),patch.object(t.sp,'check_output',return_value=b'{"interrupted":true}') as stop:
 assert not t.interrupt_stalled(j,'ses_personal',rows) and not stop.called
 assert t.interrupt_stalled(j,'ses_team',rows) and stop.call_count==1
print('PASS denied tool loop, idle and personal isolation')
with tempfile.TemporaryDirectory() as tmp,patch.object(t,'root',Path(tmp)),patch.object(c,'active',return_value=s),patch.object(t.p,'active',return_value=s),patch.object(c,'audit'),patch.object(t.p,'fingerprint',return_value='fp'),patch.object(c,'fingerprint',return_value='fp'),patch.object(t,'submit') as submit:
 k='a'*20
 j=dict(project=s,state='needs-input',question='Which?',blocked_at='Architect',title='test',id=k,profile='mixed',suite='python',end=5)
 t.save(j);assert q.pending(s) and not q.pending('other')
 h=Mock();h.path='/agents/answer/'+k
 def answer(csrf,digest):
  q.render(h,urlencode(dict(csrf=csrf,digest=digest,answer='Edit only api_test.py. Check a missing category.')).encode())
 answer('bad','fp');assert h.reply.call_args.args[0]==403
 answer(t.p.csrf,'changed');assert h.reply.call_args.args[0]==409
 answer(t.p.csrf,'fp');assert h.send_response.call_args.args[0]==303 and not submit.called
 assert q.load(k)['state']=='needs-input'
 q.link(dict(project=s,id='b'*20),k)
 assert not q.pending(s)
 answer(t.p.csrf,'fp');assert h.reply.call_args.args[0]==409
print('PASS project binding, stale input, CSRF, separate approval and replay')
with tempfile.TemporaryDirectory() as tmp,patch.object(a.rt,'task',return_value=Path(tmp)):
 w=Path(tmp);file=w/'m.py';file.write_text('x=1\n')
 req='Edit only m.py. Add a constant.'
 before=t.rel.capture('demo',['m.py'])
 j=dict(project='demo',id='fixture',profile='mixed',suite='python',architecture=a.route('mixed'),reliability=t.rel.configure(req))
 j['steps']=[dict(state='done')]+[t.node(j,i) for i in range(5)]
 def dev(*args):
  file.write_text('x=1\ny=2\n')
  raise ValueError('Repeated permission denials')
 with patch.object(t,'save'),patch.object(t.p,'audit'),patch.object(t.p,'active',return_value='demo'),patch.object(t.p,'admit',return_value=dict(free=50000,reserve=12288)),patch.object(t.p,'fingerprint',return_value='fp'),arch_fixture.fake(),patch.object(t,'api',return_value={}),patch.object(t,'model',return_value='PASS'),patch.object(t,'developer',side_effect=dev),patch.object(t,'evidence',return_value='code'),patch.object(t.sp,'run',return_value=Mock(returncode=0,stdout=b'OK',stderr=b'')) as ran,patch.object(t.rel,'wait'),patch.object(t.rel,'baseline',return_value=before):
  assert t.lock.acquire(False)
  t.work(j,req,'fp')
  assert j['state']=='needs-input' and j['partial'] and ran.call_count==1 and j['steps'][-2]['state']=='done',j
print('PASS scoped partial changes reach Tester and Reviewer without false success')
with tempfile.TemporaryDirectory(dir=rt.space(s).parent) as tmp:
 w=Path(tmp)
 for name in ['money.ts','main.tsx']:shutil.copy(rt.task(s)/name,w/name)
 f=w/'main.tsx';src=f.read_text()
 assert b.probe(s,'Home',w).startswith('PASS')
 f.write_text(src.replace('<aside>{categories.map','<aside>{categories.filter(x=>x!=="Home").map'))
 try:b.probe(s,'Home',w)
 except RuntimeError as err:assert 'FAIL browser' in str(err)
 else:raise AssertionError
print('PASS Chromium accepted working fixture and rejected suppressed category breakdown')

# Exercise the dual-runner orchestration with a disposable project and injected verdicts.
from contextlib import ExitStack
for broken in (False,True):
 with tempfile.TemporaryDirectory() as tmp,ExitStack() as stack:
  w=Path(tmp)
  req='Allow people to choose Wellness in the form and category breakdown and persist recurring expenses.'
  j=dict(project=s,id='fixture',profile='mixed',suite='python',architecture=a.route('mixed'),reliability=t.rel.configure(req),full=co.contract(s,'python',req))
  j['steps']=[dict(state='done')]+[t.node(j,i) for i in range(5)]
  def mock(obj,key,*args,**kw):return stack.enter_context(patch.object(obj,key,*args,**kw))
  mock(rt,'task',return_value=w)
  for file in plan['files']:(w/file).write_text('')
  before=t.rel.capture(s,plan['files'])
  def planning(j,n,*args):
   value=json.dumps(plan)
   n.update(reviews=[dict(state='accepted')],plan_hash=a.hashlib.sha256(value.encode()).hexdigest(),constraints=dict(files=[]))
   return value
  def develop(*args):
   for f in plan['files']:(w/f).write_text('def test_new():\n assert True\n' if f=='api_test.py' else 'x=1\n')
   return plan['files'],'mock changes'
  mock(a,'run',side_effect=planning);mock(t,'developer',side_effect=develop)
  mock(t,'save');mock(t.p,'audit');mock(t.p,'active',return_value=s);mock(t.p,'running',return_value={s})
  mock(t.p,'space',return_value=w)
  for i in (0,1):(w/f'ready{i}').touch()
  before=t.rel.capture(s,plan['files'])
  mock(t.p,'admit',return_value=dict(free=50000,reserve=12288));mock(t.p,'fingerprint',return_value='fp')
  mock(t,'api',return_value={});mock(t,'model',return_value='PASS');mock(t,'evidence',return_value='changes')
  mock(t.rel,'wait');mock(t.rel,'baseline',return_value=before);mock(t.rel,'suggestion',return_value='')
  mock(co,'checks',return_value=(['Missing breakdown'] if broken else [],['Browser fixture']))
  calls=[]
  def run(cmd,**kw):
   calls.append(cmd[-1])
   return Mock(returncode=0,stdout=b'api_test.py::test_new PASSED\n' if cmd[-1]=='python' else b'node pass\n',stderr=b'')
  mock(t.sp,'run',side_effect=run)
  assert t.lock.acquire(False)
  t.work(j,req,'fp')
  assert calls==['python','node']*(2 if broken else 1) and j['state']==('failed' if broken else 'done'),(calls,j)
print('PASS dual suites, independent browser veto despite model PASS and bounded correction')
# A model question must not be reinterpreted as a malformed plan or a retry.
n={};j=dict(project=s,architecture=a.route('mixed'),steps=[{},n])
offer=dict.fromkeys(a.KEYS,[])
offer['questions']=['Which currency should be used?']
model=Mock(return_value=dict(answer=json.dumps(offer),reason='stop'))
try:a.run(j,n,'Display this in the preferred currency.', '',None,[],lambda j:None,str,model)
except q.Need as exc:assert 'Which currency' in str(exc)
else:raise AssertionError
assert model.call_count==1 and n['reviews'][0]['state']=='needs-input'
print('PASS unresolved model question stops before replanning')
