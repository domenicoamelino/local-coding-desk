import team,resolution as r,delivery,json,tempfile,questions
from pathlib import Path
from unittest.mock import patch
with tempfile.TemporaryDirectory() as d,patch.object(team,'root',Path(d)),patch.object(r.rt,'task',return_value=Path(d)):
 j=dict(project='trial',parent='a'*20,suite='python')
 old=dict(id=j['parent'],state='answered',project='trial',question='Does the request helper forward kwargs?',answer='Yes it forwards kwargs.',parent=j['parent'])
 Path(d,old['id']+'.json').write_text(json.dumps(old))
 assert len(r.history(j))==1 and not r.history(dict(j,project='other'))
 t='Can the request fixture pass kwargs?'
 r.record(j,t);assert j['cycle'] and j['duplicate_of']==old['id']
 j['question']=t
 try:questions.proposal(j,old['answer'],True)
 except ValueError as ex:assert 'already tried' in str(ex)
 else:raise AssertionError
 f=Path(d,'api_test.py');f.write_text(r.TEMPLATE)
 assert r.resolve(j,t,'api_test.py')
 for q in ['Should the request helper pass kwargs?','Install pytest?','Can the request helper pass kwargs? Should we reject it?']:
  assert not r.resolve(j,q,'api_test.py')
 f.write_text(r.TEMPLATE.replace('return await client.request(method,path,**kwargs)','return None'))
 assert not r.resolve(j,t,'api_test.py')
 import conversation as c
 with patch.object(c,'requests',{'abc':dict(op='team',data=dict(origin='SMARTINI'),used=True,state='Pending owner decision',expiry=1e15)}):
  assert delivery.poll(delivery.key('abc'))=='WAIT'
  assert delivery.poll(delivery.key('other'))=='STOP'
print('Resolution checks passed')
