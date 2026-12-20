import team as t
from unittest.mock import patch
row=lambda s:dict(type='assistant',content=[dict(name='edit',state=dict(status=s))])
errors=[row('error')]*5
assert t.stalled_edits(errors) and not t.stalled_edits(errors[:4])
assert not t.stalled_edits(errors[:2]+[row('completed')]+errors)
assert not t.stalled_edits([dict(type='idle')]+errors)
assert not t.stalled_edits(errors[:2]+[dict(type='user')]+errors)
j=dict(project='mock',id='mock',sessions=['ses_team'],steps=[dict(name='Developer',session='ses_team',state='in-progress')])
with patch.object(t.p,'active',return_value='mock'),patch.object(t.p,'audit'),patch.object(t,'api',side_effect=[{'ses_team':{}},errors]),patch.object(t.sp,'check_output',return_value=b'{"interrupted":true}') as stop:
 assert not t.interrupt_stalled(j,'ses_personal',errors) and not stop.called
 assert t.interrupt_stalled(j,'ses_team',errors) and stop.call_count==1
print('PASS bounded stalled edit interruption and session isolation')

sample="sorted(rows, key=lambda x: x['day'])"
assert t.clean(sample)==sample
for field in ('key','password','token','private_key','api_key','secret','access_token'):
 for v in ('example123','lambdaSecret','lambda'):
  assert v not in t.clean(field+'='+v)
assert 'secret123' not in t.clean('password=lambda obj: key=secret123')
print('PASS lambda keyword retained and credential redaction')
prompt=t.review_prompt('add value','result','six passed','opinion',True,'python')
assert prompt.index('POST-EDIT FILES')<prompt.index('ACTUAL RUNNER')<prompt.index('TESTER OPINION')
assert 'gate=False' in t.review_prompt('add value','result','failed','PASS',False,'node')
print('PASS reviewer receives final files, actual gate and separate opinion')
