import conversation as c
from unittest.mock import patch,Mock
from urllib.parse import urlencode
with patch.object(c,'active',return_value='expense-manager') as active, patch.object(c,'audit'),patch.object(c,'perform',return_value='ok') as run:
 def get():
  h=Mock()
  h.path='/action/'+c.propose('expense-manager',dict(tool='create',args=dict(project='mock-'+c.secrets.token_hex(5)))).split(c.target)[1].split(')')[0]
  return h
 def post(h,phrase='APPROVE',decision='confirm',csrf=c.csrf):
  c.action(h,urlencode(dict(phrase=phrase,decision=decision,csrf=csrf)).encode())
  return h.reply.call_args.args[0]
 h=get()
 assert post(h,csrf='bad')==403
 assert post(h,decision='decline')==200 and post(h)==409
 h=get();c.requests[h.path[8:]]['expiry']=0
 assert post(h)==410
 h=get();post(h,'wrong');assert post(h)==409
 h=get();active.return_value='pilot';post(h);active.return_value='expense-manager'
 h=get();c.requests[h.path[8:]]['digest']='changed';post(h)
 run.assert_not_called()
 h=get();assert post(h)==200 and post(h)==409
 run.assert_called_once()
 print('PASS csrf decline replay expiry phrase scope digest single use (mock execution)')
