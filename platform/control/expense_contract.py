"""Independent, project-specific acceptance profile for the expense starter."""
import runtime as rt,hashlib
from pathlib import Path
BACK=r"""
import ast
for testfile in ('api_test.py','test_summary.py'):
 source=open('/app/'+testfile,encoding='utf-8').read()
 tree=ast.parse(source)
 for scope in [tree]+[item for item in ast.walk(tree) if isinstance(item,ast.ClassDef)]:
  names=[item.name for item in scope.body if isinstance(item,(ast.FunctionDef,ast.AsyncFunctionDef)) and item.name.startswith('test_')]
  assert len(names)==len(set(names)),('Duplicate test name in '+testfile, names)
import asyncio,httpx,psycopg,uuid
from api import app
from datetime import date
from summary import monthly
assert monthly([])=={}
assert monthly([dict(day=date(2027,2,1),cents=11),dict(day=date(2027,2,20),cents=90),dict(day=date(2028,2,1),cents=7)])=={'2027-02':101,'2028-02':7},'incorrect monthly rollup'
async def verify():
 label='oracle-'+uuid.uuid4().hex
 async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as client:
  url='/api/expenses'
  row=dict(description=label,cents=101,day='2027-12-31',category='Home')
  try:
   before=(await client.get(url)).json()['months']
   for bad in [0,-1,13,True,'3',1.5]:
    assert (await client.post(url,json=dict(row,occurrences=bad))).status_code==422,('invalid repeat accepted',bad)
   res=await client.post(url,json=dict(row,occurrences=4))
   assert res.status_code==201 and res.json()['count']==4
   data=(await client.get(url)).json()
   rows=sorted((r for r in data['items'] if r['description']==label),key=lambda r:r['day'])
   assert [r['day'] for r in rows]==['2027-12-31','2028-01-31','2028-02-29','2028-03-31'],'calendar drift'
   assert rows[0]['id']==res.json()['id']
   for r in rows:
    m=r['day'][:7]
    assert r['category']=='Home' and r['cents']==101 and data['months'][m]==before.get(m,0)+101
   assert (await client.post(url,json=row)).json()['count']==1
   assert (await client.post(url,json=dict(row,occurrences=12))).json()['count']==12
   with psycopg.connect() as con:
    assert con.execute('select count(*) from expenses where description=%s',(label,)).fetchone()[0]==17
  finally:
   with psycopg.connect() as con:con.execute('delete from expenses where description=%s',(label,))
asyncio.run(verify())
print('PASS API recurrence, strict bounds, leap year, no drift, monthly cents and PostgreSQL')
"""
FRONT=r"""
const assert=require('node:assert/strict')
const {cents,occurrences}=require('/app/money.ts')
for (const n of [1,2,6,12]) assert.equal(occurrences(String(n)),n)
for (const x of ['','0','-1','1.5','13','2a','1e1',' 2']) assert.throws(()=>occurrences(x))
assert.equal(cents('19.95'),1995)
const src=require('node:fs').readFileSync('/app/main.tsx','utf8')
assert.match(src,/name=['"]occurrences['"]/)
assert.match(src,/occurrences\s*:\s*occurrences\s*\(/)
const fs=require('node:fs'),cp=require('node:child_process')
const original=fs.readFileSync('/app/money.ts','utf8')
const testSource=fs.readFileSync('/app/money.test.ts','utf8')
const dir=fs.mkdtempSync('/tmp/expense-')
fs.writeFileSync(dir+'/money.test.ts',testSource)
const marker=/export function occurrences\(raw:string\):number\s*\{/
assert.ok(marker.test(original),'Check fixture signature before mutation')
function run(source){
 fs.writeFileSync(dir+'/money.ts',source)
 const proc=cp.spawnSync('/tools/node_modules/.bin/tsx',['--test',dir+'/money.test.ts'],{encoding:'utf8',timeout:4500})
 if(proc.error||proc.signal)throw Error('Mutation runner unavailable')
 return proc
}
assert.equal(run(original).status,0)
const survivors=[]
for(const bad of ['',' 2','1e1','2a']){
 const result=run(original.replace(marker,match=>match+'if(raw==='+JSON.stringify(bad)+')return 1;'))
 if(result.status!==1||!result.stdout.includes('Missing expected exception'))survivors.push(bad)
}
if(survivors.length)throw Error('Missing occurrences rejection tests for '+JSON.stringify(survivors)+' in money.test.ts. Extend the loop that calls occurrences(x), not cents(x).')
if(original.includes('export function rangeMessage')){
 for(const helper of ['lastDateMessage','rangeMessage']){
  const broken=original.replace(new RegExp('export function '+helper+'\\s*\\([^)]*\\)\\s*:\\s*string\\s*\\{'),m=>m+"return 'deliberately wrong';")
  assert.notEqual(broken,original,'Cannot verify '+helper+' definition')
  const result=run(broken)
  assert.ok(result.status===1 && result.stdout.includes('ERR_ASSERTION'),'Restore a working assertion for '+helper+' in money.test.ts, preserving all other tests')
 }
}
console.log('PASS four mutants rejected, occurrence parser, cents and form wiring')
"""
def profile(s,suite,text):
 if not text.startswith('Expense validation v1.'):return None
 if s!='expense-validation' or suite not in ('python','node'):raise ValueError('Wrong validation workspace or suite')
 return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
def check(s,suite,files):
 if s!='expense-validation' or suite not in ('python','node'):raise ValueError('Wrong profile')
 allowed={'api.py','summary.py','api_test.py'} if suite=='python' else {'main.tsx','money.ts','money.test.ts'}
 if not files or not {f.removeprefix('/task/') for f in files}<=allowed:return False,'Changes outside approved file list or empty diff'
 d=rt.space(s);w=rt.task(s)
 try:
  if suite=='python':
   out=rt.container(1,['python','-B','-c',BACK],mounts=[(w,'/app',False),(d/'py','/deps',False),(d/'socket','/db',False)],env=['PYTHONPATH=/deps:/app','PGHOST=/db','PGUSER=expense_app','PGDATABASE=expenses'],limit=50)
  else:
   out=rt.container(0,['/tools/node_modules/.bin/tsx','-e',FRONT],mounts=[(w,'/app',False),(d/'js','/tools',False),(d/'js/node_modules','/node_modules',False)],limit=50)
  return out.strip().startswith('PASS '),out.strip()[:400]
 except RuntimeError as err:return False,'Acceptance failed: '+str(err)[-600:]

