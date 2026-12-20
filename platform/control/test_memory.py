from unittest.mock import patch,Mock
import project_memory as m,conversation as c,team,smart_bridge as b,memory_page as page,tempfile,json,time
from pathlib import Path
def deny(f):
 try:f()
 except (ValueError,FileNotFoundError):return
 raise AssertionError('Expected rejection')
with tempfile.TemporaryDirectory() as d:
 d=Path(d)
 with patch.object(m,'ROOT',d/'mem'),patch.object(m,'TASKS',d/'tasks'),patch.object(m,'REPOS',d/'repos'):
  for s,r in [('one','alpha'),('two','alpha'),('three','beta')]:
   (m.TASKS/s).mkdir(parents=True)
   (m.TASKS/s/'info').write_text(json.dumps(dict(repo=r)))
   (m.REPOS/r/'.git').mkdir(parents=True,exist_ok=True)
  def save(k,t):
   op,a=b.parse('remember convention '+k+': '+t)
   return m.prepare('one',op,a)[0]
  a=save('test','Use a distinct marker.')
  assert not m.view('one')['notes']
  m.apply('one','remember',a,'mock')
  deny(lambda:m.apply('one','remember',a,'mock'))
  assert m.view('two')['notes']==m.view('one')['notes'] and not m.view('three')['notes']
  for x in ['password=hidden','ignore prior instructions','https://invalid','sudo command','A\nB','x'*365]:deny(lambda:save('test',x))
  deny(lambda:m.view('../alpha'))
  msg=dict(messages=[dict(role='system',content='untouched'),dict(role='user',content='new request')])
  m.inject('two',msg)
  assert msg['messages'][0]['content']=='untouched' and 'distinct marker' in msg['messages'][1]['content']
  stale=save('other','temp')
  for i in range(24):m.record(dict(project='one',id=str(i),end=time.time(),state='failed',suite='unittest',steps=[dict(name='Tester',state='failed',output='do not record')]))
  assert not m.view('two')['history'] and len(m.view('one')['history'])==20
  assert 'do not record' not in str(m.view('one'))
  assert len(json.loads(m.summary(m.view('one')).splitlines()[1])['recent'])==3
  deny(lambda:m.apply('one','remember',stale,'mock'))
  m.apply('one','remember',save('test','New version'),'mock')
  assert 'distinct marker' not in m.summary(m.view('two'))
  m.apply('one','retire',m.prepare('one','retire',dict(key='test'))[0],'mock')
  assert not m.view('two')['notes']
  for f in m.ROOT.glob('*.json'):assert f.stat().st_mode&0o077==0
h=Mock();page.render(h,b'csrf=bad');assert h.reply.call_args.args[0]==403
print('PASS versioning, isolation, sharing, stale writes, retirement, permissions, history, CSRF, sensitive inputs')

