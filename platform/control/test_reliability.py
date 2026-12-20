from unittest.mock import patch,Mock
from pathlib import Path
import tempfile,json
import team as t,reliability as r,arch_fixture,feature_range as f
def deny(fn):
 try:fn()
 except (ValueError,OSError):return
 raise AssertionError('unsafe operation permitted')
with patch.object(r.g,'snapshot',return_value={'models':[]}),patch.object(r.g,'reasons',side_effect=[['memory reserve'],['CPU busy'],[],['protected service'],['memory reserve'],[]]),patch.object(r.time,'sleep'):
 j=dict(project='x');n={};states=[]
 args=(j,n,t.G,'fp',lambda j:states.append(j['state']),lambda:'x',lambda _: 'fp',lambda:False)
 r.wait(*args)
 assert states==['queued','queued','in-progress']
 deny(lambda:r.wait(*args));deny(lambda:r.wait(*args,timeout=0))
 deny(lambda:r.wait(*args[:6],lambda _:'changed',lambda:False))
print('PASS capacity queue, hard guard, expiry and changed workspace')
req='Edit only money.ts. Add a formatter.'
with tempfile.TemporaryDirectory() as tmp,patch.object(r.a.rt,'task',return_value=Path(tmp)):
 w=Path(tmp);file=w/'money.ts';old='export function original(){return 1}\n';file.write_text(old)
 before=r.capture('demo',['money.ts'])
 file.write_text('export function added(){return 2}\n')
 after=r.capture('demo',['money.ts'])
 assert r.defects(before,after)
 assert 'original' in r.context(before,after,t.clean)
 (w/'other').write_text('outside');deny(lambda:r.delta(before,r.capture('demo',['money.ts']),['money.ts']))
 (w/'other').unlink();(w/'link').symlink_to(file);deny(lambda:r.capture('demo',['money.ts']));(w/'link').unlink()
 assert r.defects(dict(files={'a.py':'def x(): pass'}),dict(files={'a.py':'def y(): pass'}))
 assert r.defects(dict(files={'a.ts':'import x from "x"'}),dict(files={'a.ts':'import x from "x"\nimport x from "x"'}))
 for mode in ('removed','stall','repeat','outside'):
  file.write_text(old)
  j=dict(project='demo',id='fixture',profile='mixed',suite='node',architecture=t.arch.route('mixed'),reliability=r.configure(req))
  j['steps']=[dict(state='done')]+[t.node(j,i) for i in range(5)]
  calls=[]
  def dev(j,msg,n):
   calls.append(msg)
   if len(calls)==1:
    file.write_text('export function added(){return 2}\n')
    if mode=='outside':(w/'other').write_text('changed')
    if mode=='stall':raise ValueError('Five consecutive failed edits. Test')
   elif mode!='repeat':file.write_text(old+'export function added(){return 2}\n')
   return ['money.ts'],'mock'
  with patch.object(t,'save'),patch.object(t.p,'audit'),patch.object(t.p,'active',return_value='demo'),patch.object(t.p,'admit',return_value=dict(free=50000,reserve=12288)),patch.object(t.p,'fingerprint',return_value='fp'),arch_fixture.fake(),patch.object(t,'api',return_value={}),patch.object(t,'model',return_value='PASS'),patch.object(t,'developer',side_effect=dev),patch.object(t,'evidence',return_value='code'),patch.object(t.sp,'run',return_value=Mock(returncode=0,stdout=b'OK',stderr=b'')),patch.object(r,'wait'),patch.object(r,'baseline',return_value=before),patch.object(r,'suggestion',return_value=''):
   assert t.lock.acquire(False)
   t.work(j,req,'fp')
   assert j['state']==('failed' if mode in ('repeat','outside') else 'review'),j
   assert len(calls)==(1 if mode=='outside' else 2),j
   if len(calls)>1:assert 'original' in calls[1]
print('PASS lost export and stalled edit get one correction, repeated failure and outside edits stop')
deny(lambda:f.verify('expense-validation','node',f.SCOPES['node'],'bad'))
deny(lambda:f.profile('other','python','Expense validation v2. first_day last_day'))
for suite in f.SCOPES:
 assert f.seal(suite)==f.seal(suite)
 assert not f.verify('expense-validation',suite,[],f.seal(suite))[0]
print('PASS contract tamper and wrong scope blocked')
from pathlib import Path
import reliability as r
base="import {test} from 'node:test'\nimport {strict as assert} from 'node:assert'\nimport {cents, occurrences, lastDateMessage} from './money'\ntest('integer cents',()=>{assert.equal(cents('9.9'),990);assert.equal(cents('0.01'),1)})\ntest('invalid amounts',()=>{for(const x of ['0','-1','1.999','abc','',' 2','1e1','2a'])assert.throws(()=>cents(x))})\ntest('occurrences parser',()=>{\n  assert.equal(occurrences('1'),1)\n  assert.equal(occurrences('12'),12)\n  for(const x of ['0','13','01','1.5','',' 2','1e1','2a'])assert.throws(()=>occurrences(x))\n})\ntest('last date message',()=>{assert.equal(lastDateMessage('2028-02-29'),'Last occurrence: 2028-02-29')})\n"
def wrapper(text):return dict(files={'money.test.ts':text})
for bad in (base.replace('last date message','range message'),base+base.splitlines()[-1],base[:base.index("test('last date message")]):
 assert r.defects(wrapper(base),wrapper(bad))
assert not r.defects(wrapper(base),wrapper(base+"\\ntest('range message',()=>{})"))
print('PASS named tests cannot be dropped, renamed or duplicated')
