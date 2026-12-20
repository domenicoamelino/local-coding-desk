import edit_specialist as e,architect as a,runtime as rt,team,time,json,tempfile
from pathlib import Path
out=rt.STATE/'phase6e3'
base=out/'base'
src={p.name:p.read_text() for p in (base/'money.ts',base/'money.test.ts')}
broken=src.copy()
broken['money.ts']=broken['money.ts'].replace('(?:[1-9]|1[0-2])','[0-9]{1,2}')
cases=[
 ('range',src,"In money.ts export rangeText(a:string,b:string):string returning a+' to '+b. Import and test it in money.test.ts with values A and B. Keep all existing tests and exports."),
 ('repair',broken,'Only edit money.ts to make occurrences accept exclusively strings 1 to 12 with no leading zeros or whitespace. Keep the error message, signature and other functions unchanged.'),
 ('change',src,"In money.ts change only the lastDateMessage prefix to Final date: followed by a space. Update its existing test in money.test.ts to match. Preserve everything else.")]
def test(tag,d):
 tools=rt.space('expense-validation')/'js'
 with tempfile.TemporaryDirectory(dir=tools.parent.parent) as tmp:
  p=Path(tmp)
  for f in src:(p/f).write_text(d[f])
  extra=dict(range="assert.equal(m.rangeText('A','B'),'A to B');assert.equal(m.rangeText('x','y'),'x to y')",repair='',change="assert.equal(m.lastDateMessage('X'),'Final date: X')")[tag]
  if tag=='range':assert 'rangeText(' in d['money.test.ts']
  if tag=='repair':assert d['money.test.ts']==src['money.test.ts']
  if tag!='change':extra+=";assert.equal(m.lastDateMessage('X'),'Last occurrence: X')"
  for name in ['integer cents','invalid amounts','occurrences parser','last date message']:assert name in d['money.test.ts']
  oracle="""const assert=require('node:assert/strict'),m=require('/app/money.ts')
assert.equal(m.cents('9.9'),990)
for(const v of ['0','13','01','99','1e1',' 2','2a','']) assert.throws(()=>m.occurrences(v))
for(let n=1;n<=12;n++)assert.equal(m.occurrences(String(n)),n)
"""+extra
  for args in [['--test','/app/money.test.ts'],['-e',oracle]]:
   rt.container(0,['/tools/node_modules/.bin/tsx',*args],mounts=[(p,'/app',False),(tools,'/tools',False)],limit=25)
if __name__=='__main__':
 for model in [a.es.C,a.es.G,a.es.Q,a.NEW]:
  for i,(tag,d,req) in enumerate(cases):
   dest=out/(model+'-'+tag+'.json')
   if dest.exists():continue
   for _ in range(90):
    h=a.g.snapshot()
    if not team.api('/active') and not a.g.reasons(h,0 if model in h['models'] else a.RAM[model],512):break
    time.sleep(6)
   else:raise SystemExit('Busy')
   r=dict(model=model,case=tag,passed=False);start=time.monotonic()
   try:
    edits,copy=e.propose(model,req,d,last=i==2)
    r['edits']=edits
    test(tag,copy);r['passed']=True
   except Exception as x:r['error']=type(x).__name__+' '+str(x)[:120]
   r['seconds']=round(time.monotonic()-start,1)
   dest.write_text(json.dumps(r));print(model,tag,r['passed'],r['seconds'],r.get('error','')[:50],flush=True)
