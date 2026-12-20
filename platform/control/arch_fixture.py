"""Mock the two text services in legacy orchestration tests, keeping plan checks active."""
from unittest.mock import patch
from contextlib import contextmanager
import team as t,architect as a,json
@contextmanager
def fake():
 def call(model,prompt,**kwargs):
  data=json.loads(prompt)
  if 'actual_steps' in data:return dict(answer=json.dumps(dict(defects=[])),reason='stop')
  c=data['required']
  out=t.model(model,'Architect',data['reference_only']+data['owner_request'])
  entries=c['api'] if out!='Use wrong name' or data['validation_feedback'] else ['wrong(n)']
  d=dict.fromkeys(a.KEYS,[])
  d.update(api=entries,files=c['files'] or c['terms'] or ['sample.py'],steps=['Implement'],tests=['test it'],requirements=['exact'])
  return dict(answer=json.dumps(d),reason='stop')
 with patch.object(a,'facts',return_value={}),patch.object(a,'infer',side_effect=call):yield

