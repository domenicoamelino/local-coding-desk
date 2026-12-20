"""Generate sealed independent expense date-range checks before the first edit."""
import hashlib,json
import expense_contract as ec,runtime as rt
from pathlib import Path
PREFIX='Expense validation v2.'
SCOPES={'python':['api.py','api_test.py'],'node':['main.tsx','money.test.ts','money.ts']}
def profile(s,suite,text):
 if not text.startswith(PREFIX):return ec.profile(s,suite,text)
 if s!='expense-validation' or suite not in SCOPES or not all(k in text for k in ['first_day','last_day']):raise ValueError('Specify the expense date range contract')
 if suite=='node' and 'rangeMessage' not in text:raise ValueError('Specify rangeMessage for the expense range UI')
 return hashlib.sha256(Path(__file__).read_bytes()+Path(ec.__file__).read_bytes()).hexdigest()
def cases(suite):
 rows=[('2027-12-31',3,'2028-02-29'),('2026-02-14',1,'2026-02-14'),('2026-01-31',2,'2026-02-28'),('2027-12-31',12,'2028-11-30')]
 if suite=='python':
  return """import uuid,asyncio,psycopg,httpx
from api import app
async def run():
 async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as client:
  for first,n,last in %r:
   label='range-'+uuid.uuid4().hex
   row=dict(description=label,cents=156,category='Home',day=first)
   if n>1:row['occurrences']=n
   try:
    r=await client.post('/api/expenses',json=row)
    assert r.status_code==201
    d=r.json()
    assert d['first_day']==first and d['last_day']==last and d['count']==n,'Wrong response date range'
    with psycopg.connect() as conn:
     saved=conn.execute('select id,day from expenses where description=%%s order by day',(label,)).fetchall()
    assert len(saved)==n and saved[0][0]==d['id'] and saved[0][1].isoformat()==first and saved[-1][1].isoformat()==last
   finally:
    with psycopg.connect() as conn:conn.execute('delete from expenses where description=%%s',(label,))
asyncio.run(run())
print('PASS range')
"""%rows
 return r"""const assert=require('node:assert/strict'),m=require('/app/money.ts'),fs=require('node:fs')
for(const [a,n,b] of %s){
 assert.equal(m.rangeMessage(a,b),'From '+a+' to '+b)
 assert.equal(m.lastDateMessage(b),'Last occurrence: '+b)
}
const src=fs.readFileSync('/app/main.tsx','utf8')
assert.match(src,/setMsg\(\s*rangeMessage\(\s*result\.first_day\s*,\s*result\.last_day\s*\)\s*\)/)
assert.match(src,/role=['"]status['"]/)
console.log('PASS range')
"""%json.dumps(rows)
def seal(suite):
 return hashlib.sha256(cases(suite).encode()).hexdigest()
def verify(s,suite,files,stamp):
 if s!='expense-validation' or suite not in SCOPES or stamp!=seal(suite):raise ValueError('Range contract changed')
 if set(files)!=set(SCOPES[suite]):return False,'Date range requires exactly '+str(SCOPES[suite])
 w=rt.task(s);d=rt.space(s)
 import reliability as rel
 testname='api_test.py' if suite=='python' else 'money.test.ts'
 test=rel.capture(s,[testname])['files'].get(testname,'')
 if ('first_day' if suite=='python' else 'rangeMessage') not in test:return False,'Add date range assertions to the approved test file'
 ok,log=ec.check(s,suite,files)
 if not ok:return ok,log
 try:
  if suite=='python':
   out=rt.container(1,['python','-B','-c',cases(suite)],mounts=[(w,'/app',False),(d/'py','/deps',False),(d/'socket','/db',False)],env=['PYTHONPATH=/deps:/app','PGHOST=/db','PGUSER=expense_app','PGDATABASE=expenses'],limit=50)
  else:
   out=rt.container(0,['/tools/node_modules/.bin/tsx','-e',cases(suite)],mounts=[(w,'/app',False),(d/'js','/tools',False),(d/'js/node_modules','/node_modules',False)],limit=50)
  return out.strip()=='PASS range',log+' | '+out.strip()+' (4 cases)'
 except RuntimeError as err:return False,'Date range failure: '+str(err)[-550:]
