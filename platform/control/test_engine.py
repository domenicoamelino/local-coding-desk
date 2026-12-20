from pathlib import Path
import tempfile,json,sqlite3
from unittest.mock import patch
import team,engine as en,exact_patch as x,reliability as rel,runtime as rt,browser_check as bc
s='expense-validation';f='main.tsx'
def deny(fn):
 try:fn()
 except (SyntaxError,ValueError):return
 raise AssertionError('Expected refusal')
req='Exact patch. Edit only main.tsx. Append string Health to array categories.'
assert en.directive(req)==('categories','Health')
assert not en.directive(req+' Also remove other categories.')
assert team.arch.contract(req,None,[])['files']==[f]
py="tags = ['Food','Other']\n"
assert 'Health' in en.append(s,'a.py',py,'tags','Health')['new']
for code in [py+py,py.replace('Food','Health'),'tags=[call()]','tags=[]']:
 deny(lambda:en.append(s,'a.py',code,'tags','Health'))
deny(lambda:en.parse(s,'a.py','def f(:'))
deny(lambda:en.parse(s,f,'const x = [;'))
deny(lambda:en.append(s,f,"const categories=['A']; function foo(){const categories=['B']}",'categories','Health'))
print('PASS structural Python and TS, syntax rejection, duplicate and dynamic collection refusal')
base=rt.STATE/'phase6e6/base'
source=(base/f).read_text()
line=next(v for v in source.splitlines() if 'const categories=' in v)
bad=dict(path=f,oldString=' '+line,newString=' '+line.replace('Other',"Health','Other"))
row=lambda name,st,v:dict(type='assistant',content=[dict(type='tool',name=name,state=dict(status=st,input=v,error={'type':'tool.execution','message':'Could not find oldString in main.tsx'}))])
err=row('edit','error',bad)
rows=[err,row('read','completed',{}),err]
permission=row('edit','error',bad)
permission['content'][0]['state']['error']={'type':'permission.rejected'}
assert not en.duplicate([permission,permission])
assert en.duplicate(rows)==bad and not en.duplicate(rows[:2])
for sep in [row('edit','completed',{}),dict(type='user'),dict(type='idle')]:assert not en.duplicate([err,sep,err])
assert not en.duplicate([err,row('edit','error',dict(bad,path='different.tsx'))])
j=dict(project=s,id='fixture',sessions=['ses_team'],steps=[dict(name='Developer',session='ses_team',state='in-progress')],full=dict(category='Health'))
with patch.object(team.p,'active',return_value=s),patch.object(team.p,'audit'),patch.object(team,'api',side_effect=[{'ses_team':{}},rows]),patch.object(team.sp,'check_output',return_value=b'{"interrupted":true}') as stop:
 assert not team.interrupt_stalled(j,'ses_personal',rows) and not stop.called
 assert team.interrupt_stalled(j,'ses_team',rows) and stop.call_count==1
print('PASS repeated failure across reads, session boundaries and personal isolation')
ed=dict(file=f,old=bad['oldString'],new=bad['newString'])
n={};resolved=en.resolve(s,f,source,[ed],n)
assert x.prepare(f,source,resolved)[1]==source.replace(line,bad['newString'][1:])
deny(lambda:en.resolve(s,f,source+line,[ed],{}))
deny(lambda:en.resolve(s,f,'// '+line.strip(),[ed],{}))
print('PASS unique indentation repair, ambiguous input and comment rejected')
with tempfile.TemporaryDirectory(dir=rt.STATE/'projects') as tmp,patch.object(rt,'TASKS',Path(tmp)):
 w=Path(tmp)/s/'tree';w.mkdir(parents=True);(w.parent/'info').touch();(w/'.git').write_text('guard')
 for src in base.iterdir():(w/src.name).write_bytes(src.read_bytes())
 before=rel.capture(s,[f])
 deny(lambda:en.recover(j,{},[],before,bad,lambda:None))
 en.recover(j,n,[f],before,bad,lambda:None)
 assert rel.delta(before,rel.capture(s,[f]),[f])==[f]
 assert bc.probe(s,'Health',w).startswith('PASS')
 deny(lambda:en.recover(j,{},[f],before,bad,lambda:None))
 print('PASS 6E.8 recovery with real sandbox, Chromium, target binding and stale snapshot refusal')
 (w/f).write_text(source)
 j.update(reliability=rel.configure(req))
 n={}
 assert team.clean(source)!=source
 secret=source+'\n// password=synthetic\n'
 locked=dict(before,files={f:secret})
 def veto():raise ValueError('Approval withdrawn')
 try:x.execute(j,n,before,locked,[f],req,'',veto,team.clean,veto)
 except ValueError as ex:assert 'Redacted file' in str(ex)
 else:raise AssertionError
 deny(lambda:x.execute(j,n,before,before,[f],req,'',veto,team.clean,veto))
 assert (w/f).read_text()==source
 x.execute(j,n,before,before,[f],req,'',veto,team.clean,lambda:None)
 assert 'Health' in (w/f).read_text() and n['patch']['file']==f
 print('PASS exact directive, approval veto, scoped worker and dashboard evidence')
 a=w/'a.py';a.write_text(py)
 cur=rel.capture(s,['a.py']);packet,out=x.prepare('a.py',py,[en.append(s,'a.py',py,'tags','Health')])
 for external in [False,True]:
  count=[0]
  def reject(*args):
   count[0]+=1
   if count[0]==2:
    if external:a.write_text('external=1')
    raise ValueError('Injected failure')
  with patch.object(en,'parse',side_effect=reject):deny(lambda:en.commit(s,['a.py'],cur,packet,out,n,lambda:None,w))
  assert a.read_text()==('external=1' if external else py)
 assert (w/'.git').read_text()=='guard'
 print('PASS guarded rollback and preservation of concurrent changes')
