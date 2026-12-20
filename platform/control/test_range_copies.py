"""Use the saved pre-change fixture in a temporary directory, never the active editor."""
import tempfile,runtime as rt,feature_range as fr
from pathlib import Path
src=rt.STATE/'phase6e3'/'base'
d=rt.space('expense-validation')
with tempfile.TemporaryDirectory(dir=d.parent) as tmp:
 p=Path(tmp)
 for f in src.iterdir():(p/f.name).write_bytes(f.read_bytes())
 for suite in ['python','node']:
  for good in [False,True]:
   if suite=='python':
    date='record.day' if good else 'occurrences_date'
    (p/'api.py').write_text((src/'api.py').read_text().replace("'count': count,","'count': count, 'first_day': "+date+".isoformat(),"))
    args=(1,['python','-B','-c',fr.cases(suite)])
    opts=dict(mounts=[(p,'/app',False),(d/'py','/deps',False),(d/'socket','/db',False)],env=['PYTHONPATH=/deps:/app','PGHOST=/db','PGUSER=expense_app','PGDATABASE=expenses'])
   else:
    (p/'main.tsx').write_text((src/'main.tsx').read_text().replace('setMsg(lastDateMessage(result.last_day))','setMsg(rangeMessage(result.first_day,result.last_day))'))
    (p/'money.ts').write_text((src/'money.ts').read_text()+"\nexport function rangeMessage(a:string,b:string){return 'From '+"+('a' if good else 'b')+"+' to '+b}")
    args=(0,['/tools/node_modules/.bin/tsx','-e',fr.cases(suite)])
    opts=dict(mounts=[(p,'/app',False),(d/'js','/tools',False)])
   try:out=rt.container(*args,**opts,limit=40)
   except RuntimeError as err:
    assert not good and 'AssertionError' in str(err),str(err)[:200]
   else:assert good and out.strip()=='PASS range'
   print('PASS',suite,'accepted correct' if good else 'rejected incorrect')
