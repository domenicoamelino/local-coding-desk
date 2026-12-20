from pathlib import Path
import tempfile,json
from unittest.mock import patch
import conventions as cv,architect as a,exact_patch as x
src="import {test} from 'node:test'\nimport {strict as assert} from 'node:assert'\ntest('ok',()=>assert.equal(1,1))\n"
f='money.test.ts'
kind=cv.mode({f:cv.facts(f,src)},[f])
assert kind=='node:test'
assert cv.check(kind,"expect(() => cents('0')).toThrow()")
assert cv.check(kind,"Import assert from node:test")
assert cv.check(kind,"assert.throws(cents('0'))")
assert not cv.check(kind,"assert.throws(()=>cents('0'))")
assert cv.check('pytest','self.assertRaises()')
assert not cv.mode({f:cv.facts(f,"import {test} from 'vitest'")},[f])
assert cv.metrics('') is None
with tempfile.TemporaryDirectory() as tmp,patch.object(a.rt,'task',return_value=Path(tmp)):
 p=Path(tmp);(p/f).write_text(src)
 (p/'.git').write_text('guard')
 (p/'tests').mkdir();(p/'link').symlink_to('tests')
 (p/'tests/a.py').write_text('x=1')
 for name in ['link/a.py','tests/a.py']:
  packet,out=x.prepare(name,'x=1',[dict(file=name,old='x=1',new='x=2')])
  try:x.sandbox(p,packet)
  except ValueError:assert name=='link/a.py'
  else:assert name=='tests/a.py'
 assert (p/'tests/a.py').read_text()=='x=2'
 plan=dict.fromkeys(a.KEYS,[])
 plan.update(files=[f],requirements=['zero'],steps=['Append assert.throws(()=>cents("0"))'],tests=['zero rejected'])
 for bad in ['expect(() => cents("0")).toThrow()', 'Import assert from node:test', 'Independent']:
  n={};j=dict(project='mock',architecture=a.route('mixed'),steps=[{},n])
  calls=[]
  def call(m,data,**kw):
   calls.append(json.loads(data))
   if m==j['architecture']['validator']:v=dict(defects=['wrong input'] if bad=='Independent' and len(calls)==2 else [])
   elif len(calls)==1:v=plan if bad=='Independent' else dict(plan,steps=[bad])
   else:
    assert 'repair' in calls[-1] and 'assert.throws' in calls[-1]['repair']['required_fix']
    v=plan
   return dict(answer=json.dumps(v),reason='stop')
  approved=a.run(j,n,'Edit only money.test.ts. Test zero.', '',None,[],lambda j:None,str,call)
  a.assert_valid(j,approved)
  assert [r['state'] for r in n['reviews']]==['rejected','accepted']
print('PASS nested worker, symlink refusal, framework detection and three bounded replans')
