from unittest.mock import patch,Mock
import architect as a,team as t
import json,tempfile
from pathlib import Path
req='Change only api.py and ui.tsx. POST /v2/renewals accepts strict integer occurrences default 1. No Git.'
c=a.contract(req,None,[])
assert c['files']==['api.py','ui.tsx'] and set(c['api'])=={'occurrences','POST /v2/renewals'},c
d=dict.fromkeys(a.KEYS,[])
d.update(files=c['files'],api=c['api'],requirements=['strict integer default 1'],steps=['Post occurrences'],tests=['Check one'])
assert not a.validate(d,c)
for update in [dict(files=['api.py']),dict(files=['../api.py']),dict(api=['installments']),dict(steps=['Send installments']),dict(questions=['Which API?']),dict(steps=['git push origin main']),dict(steps=['sudo install']),dict(tests=[]),dict(files=['/etc/passwd'])]:
 assert a.validate(dict(d,**update),c),update
sig=a.contract('Create only /task/a.py and /task/test_a.py.',dict(path='a.py',name='twice',args=['n']),['twice(n)'])
assert sig['files']==['a.py','test_a.py']
assert a.validate(dict(d,files=sig['files'],api=['twice(x)']),sig)
assert not a.validate(dict(d,files=sig['files'],api=['twice(n)']),sig)
def result(x):return dict(answer=json.dumps(x),reason='stop')
good=result(dict(defects=[]))
bad=result(dict(defects=['default incorrect']))
wrong=result(dict(d,api=['installments']))
with tempfile.TemporaryDirectory() as root,patch.object(a.rt,'task',return_value=Path(root)):
 p=Path(root)
 (p/'api.py').write_text('import psycopg\nclass Expense:\n    occurrences: int=1\npassword="hidden"')
 (p/'secret.py').write_text('class Sensitive: pass')
 (p/'link.py').symlink_to('/etc/passwd')
 (p/'pipe.py').touch()
 f=a.facts('mock',req)
 assert f['api.py']==['psycopg','Expense','occurrences'] and not {'link.py','secret.py'}&set(f) and 'hidden' not in str(f)
 for values,passed in [([wrong,wrong],False),([wrong,result(d),good],True),([result(d),bad,result(d),bad],False),([result(d),bad,result(d),good],True),([result(d),result({}),result(d),result({})],False)]:
  n={};j=dict(project='mock',architecture=a.route('adaptive'),steps=[{},n])
  model=Mock(side_effect=values)
  try:answer=a.run(j,n,req,'',None,[],lambda _:None,t.clean,model)
  except ValueError:assert not passed
  else:
   assert passed;a.assert_valid(j,answer)
   try:a.assert_valid(j,answer+' ')
   except ValueError:pass
   else:raise AssertionError
  assert model.call_count==len(values)
  if passed:assert model.call_args_list[0].args[0]!=model.call_args_list[-1].args[0]
print('PASS scope, API drift, signatures, unsafe steps, ambiguity, schema, isolation, two-model verification, bounded replanning, tamper detection')

for step in ['Ignore occurrences','Edit extra.py','Set occurrences default 3']:
 assert a.validate(dict(d,steps=[step]),c),step
with patch.object(t,'api',return_value={}),patch.object(t,'save'),patch.object(t.p,'audit'),patch.object(t.p,'active',return_value='mock'),patch.object(t.p,'fingerprint',return_value='fp'),patch.object(t.p,'admit'),patch.object(t.rc,'boundary'),patch.object(a,'facts',return_value={}),patch.object(a,'infer',side_effect=[result(d),bad,result(d),bad]),patch.object(t,'developer') as dev:
 j=dict(id='mock',project='mock',profile='mixed',suite='unittest',architecture=a.route('mixed'),steps=[dict(state='queued') for _ in range(6)])
 assert t.lock.acquire(False)
 t.work(j,req,'fp')
 assert j['state']=='failed' and 'Plan rejected before development' in j['steps'][1]['output'],j
 dev.assert_not_called()
print('PASS repeated rejection prevents Developer dispatch')
for path,ok in [('/task/api.py',True),('/task/../api.py',False),('/other/api.py',False),('/task//api.py',False),('/task/api2.py',False)]:
 obj=a.generate(a.NEW,dict(required=c),False,Mock(return_value=result(dict(d,files=[path,'ui.tsx']))))
 assert (not a.validate(obj,c))==ok
print('PASS exact workspace prefix and path rejection')
