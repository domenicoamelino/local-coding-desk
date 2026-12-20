from pathlib import Path
import tempfile,json,os
from unittest.mock import patch
import coordinator as d,team as t
rt=d.rt
s='expense-validation'
files=['summary.py','money.ts','money.test.ts','test_summary.py']
req='Coordinated append. Edit only '+', '.join(files)+'. Add helpers with tests.'
def denied(fn):
 try:fn()
 except (ValueError,d.q.Need):return
 raise AssertionError('Expected refusal')
for names in [['../x.py','x.test.ts'],['x.ts','x.ts'],['x.ts','y.py'],['one.py']]:denied(lambda:d.graph(names))
assert d.retry_target(files,'summary.py\nline',[])=='summary.py'
assert d.retry_target(files,'unverified',['money.test.ts missing assertion'])=='money.test.ts'
assert not d.retry_target(files,'unknown',['summary.py and money.ts'])
assert not d.retry_target(files,'unverified',['secret.py'])
print('PASS dependency scope, traversal, missing tests and ambiguous retry rejection')
with tempfile.TemporaryDirectory(dir=rt.STATE/'projects') as tmp,patch.object(rt,'TASKS',Path(tmp)):
 root=Path(tmp)/s/'tree';root.mkdir(parents=True)
 (root/'.git').write_text('guard');(root.parent/'info').touch()
 src={'summary.py':'a=1\n','money.ts':'export const a=1\n','test_summary.py':'import unittest\n','money.test.ts':"import {test} from 'node:test'\nimport {strict as assert} from 'node:assert'\n"}
 additions={'summary.py':'def count(n):return str(n)\n','money.ts':'export function count(n:number){return String(n)}\n','test_summary.py':"from summary import count\ndef test_count():\n assert count(2)=='2'\n",'money.test.ts':"import {count} from './money'\ntest('count',()=>assert.equal(count(2),'2'))\n"}
 def reset():
  for f in files:(root/f).write_text(src[f])
 reset()
 before=d.rel.capture(s,files)
 data=dict(profile='mixed',suite='node',prompt=req,reliability=t.rel.configure(req))
 cfg=d.contract(s,data)
 denied(lambda:d.contract(s,dict(data,profile='adaptive')))
 assert d.contract(s,dict(data,prompt='Regular request')) is None
 def trial(fault='',veto=False,retry=None):
  j=dict(project=s,coordinator=cfg);n={};calls=[]
  if retry:j.update(retry_file=retry,correction_used=True)
  def gen(s,r,work,*args):
   f=r['file'];calls.append(f)
   assert all('count' in work[k] for k in r['needs'])
   if fault=='leak' and f=='summary.py' and calls.count(f)==1:return [dict(file=f,old=work[f],new=work[f]+additions[f]+'import unittest\nclass TestDup(unittest.TestCase): pass\n')]
   if fault=='wrong':return [dict(file='other.py',old='a',new='b')]
   if f=='money.ts' and (fault=='twice' or (fault=='once' and calls.count(f)==1)):return [dict(file=f,old='missing',new='z')]
   return [dict(file=f,old=work[f],new=work[f]+additions[f])]
  def guard(cur):
   if veto and len(calls)==4:raise ValueError('owner pause')
  with patch.object(d,'generate',gen):
   d.execute(j,n,before,d.rel.capture(s,files),files,req,json.dumps(dict(files=files)),'','','',lambda m:None,t.clean,guard,lambda j:None)
  return calls,n
 for f in ['twice','wrong']:
  denied(lambda:trial(f));assert d.rel.capture(s,files)==before
 denied(lambda:trial(veto=True));assert d.rel.capture(s,files)==before
 print('PASS no writes on exhausted correction, wrong file, or pre-write veto')
 calls,n=trial('leak')
 assert calls==['summary.py','summary.py','money.ts','money.test.ts','test_summary.py']
 assert 'unittest' not in (root/'summary.py').read_text()
 assert d.test_markers('money.ts',"test('leak',()=>{})")
 print('PASS test leakage blocked before writing and only backend retried')
 reset()
 calls,n=trial('once')
 assert calls==['summary.py','money.ts','money.ts','money.test.ts','test_summary.py']
 assert all(x['state']=='done' for x in n['assignments'])
 assert 'PASSED' in d.python_tests(s,files)
 assert (root/'.git').read_text()=='guard'
 print('PASS sequential backend, frontend and tests, one retry, real sandbox, offline pytest')
 (root/'money.test.ts').write_text(src['money.test.ts'])
 stamps={f:(root/f).stat().st_ino for f in files}
 calls,n=trial(retry='money.test.ts')
 assert calls==['money.test.ts'] and all((root/f).stat().st_ino==stamps[f] for f in files if f!='money.test.ts')
 assert sum(x['state']=='retained' for x in n['assignments'])==3
 print('PASS targeted review correction kept all three other files intact')
