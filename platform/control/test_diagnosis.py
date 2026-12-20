import diagnosis as dx,team as t,questions as q,tempfile
from unittest.mock import patch,Mock
from pathlib import Path
import architect as a,arch_fixture
for msg in ['permission denied syntax','workspace stale','wrong file','budget','guard blocked','unknown','approval required','pause']:
 assert dx.classify(ValueError(msg))=='stop'
assert dx.route(dx.classify(SyntaxError()))['model']=='qwen3-coder:30b'
assert dx.route(dx.classify(ValueError('implementation only')))['model']=='qwen3.5:35b'
assert dx.marker('Report. NEEDS_INPUT: Choice? Test gate True')=='Choice?'
with tempfile.TemporaryDirectory() as tmp,patch.object(a.rt,'task',return_value=Path(tmp)),patch.object(t.p,'active',return_value='demo'),patch.object(t.p,'fingerprint',return_value='fp'):
 w=Path(tmp);file=w/'m.py';file.write_text('def helper():pass\n')
 j=dict(project='demo',coordinator=dict(files=['m.py']))
 for i in range(2):
  assert not dx.investigate(j,dict(name='Tester'),'A NEEDS_INPUT: Does m.py define helper?','m.py','fp')[1]
 assert len(j['resolved'])==1
 assert dx.investigate(j,{},'NEEDS_INPUT: Does m.py define helper? Should we install?','m.py','fp')[1]
 before=t.rel.capture('demo',['m.py']);file.write_text('def helper():return 2\n')
 for why,expected in [('writer failed',1),('permission denied',0)]:
  n=dict(name='Reviewer',model='gemma4:26b');j.update(steps=[n])
  with patch.object(t,'save'),patch.object(t,'api',return_value={}),patch.object(t.p,'admit'),patch.object(t,'model',return_value='PASS') as model:
   dx.review_partial(j,dict(name='Developer'),before,['m.py'],'m.py',why)
   assert model.call_count==expected and n['state'] in ('review','needs-input'),n
print('PASS routing, safety stops, deduplication, compound questions and partial review')
with tempfile.TemporaryDirectory() as tmp,patch.object(a.rt,'task',return_value=Path(tmp)):
 w=Path(tmp);file=w/'m.py';file.write_text('x=1\n')
 req='Edit only m.py. Add a constant.'
 before=t.rel.capture('demo',['m.py'])
 j=dict(project='demo',id='fixture',profile='mixed',suite='python',architecture=a.route('mixed'),reliability=t.rel.configure(req))
 j['steps']=[dict(state='done')]+[t.node(j,i) for i in range(5)]
 def dev(*args):
  file.write_text('x=1\ny=2\n')
  return ['m.py'],'done'
 with patch.object(t,'save'),patch.object(t.p,'audit'),patch.object(t.p,'active',return_value='demo'),patch.object(t.p,'admit',return_value=dict(free=50000,reserve=12288)),patch.object(t.p,'fingerprint',return_value='fp'),arch_fixture.fake(),patch.object(t,'api',return_value={}),patch.object(t,'model',side_effect=lambda m,r,p:'OK. NEEDS_INPUT: Should labels be translated?' if r=='Tester' else 'PASS'),patch.object(t,'developer',side_effect=dev),patch.object(t,'evidence',return_value='code'),patch.object(t.sp,'run',return_value=Mock(returncode=0,stdout=b'OK',stderr=b'')) as ran,patch.object(t.rel,'wait'),patch.object(t.rel,'baseline',return_value=before):
  assert t.lock.acquire(False)
  t.work(j,req,'fp')
  assert j['state']=='needs-input' and j.get('blocked_at')=='Tester' and j['steps'][-1].get('evidence_files')==['m.py'],j
