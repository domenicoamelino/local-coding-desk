from pathlib import Path
import textwrap
def read(n):return Path(n).read_text()
def put(n,s):
 if n.endswith('.py'):compile(s,n,'exec')
 Path(n).write_text(s)
s=read('team.py').replace('lock=threading.Lock()', 'lock=threading.Lock()\nimport recovery as rc\ncurrent=None')
s=s.replace("  save(j)\n  threading.Thread","  global current\n  j['recoverable']=True;rc.init(j,d,r['digest']);current=j['id']\n  save(j)\n  threading.Thread")
s=s.replace("digest,context=''):","digest,context='',resume=None):\n global current\n resume=resume or {};stage=resume.get('stage','Architect')")
s=s.replace("   steps.insert(3,", "   if not resume:steps.insert(3,")
a=s.index('  begin(1)');b=s.index('  begin(2)',a);c=s.index('  if target:\n   begin(3)',b);e=s.index("  feedback='';files=[]",c)
s=s[:a]+"""  plan=resume.get('plan','');env=resume.get('env','');seal=j.get('seal')
  if stage=='Architect':
   rc.boundary(j,digest,'Architect')
"""+textwrap.indent(s[a:b],' ')+"""  if stage in ('Architect','Environment Manager'):
   rc.boundary(j,digest,'Environment Manager',plan=plan)
"""+textwrap.indent(s[b:c],' ')+"""  if target and not seal:
   rc.boundary(j,digest,'Acceptance design',plan=plan,env=env)
"""+s[c:].split('  if target:\n',1)[1]
s=s.replace("  feedback='';files=[]\n  for attempt in range(2):\n   if attempt:steps.extend(node(j,i) for i in (2,3,4))","""  feedback=resume.get('feedback','');files=resume.get('files',[])
  for attempt in range(resume.get('attempt',0),2):
   if attempt and len([x for x in steps if x.get('name')=='Developer'])==1:steps.extend(node(j,i) for i in (2,3,4))
   if stage not in ('Tester','Reviewer'):
    rc.boundary(j,digest,'Developer',plan=plan,env=env,feedback=feedback,files=files,attempt=attempt)""")
a=s.index('   begin(-3)');b=s.index('   begin(-2)',a)
s=s[:a]+textwrap.indent(s[a:b],' ')+"""   else:
    units={};code=evidence(s,files,units)
   stage=''
   rc.boundary(j,digest,'Tester',plan=plan,env=env,files=files,attempt=attempt)
"""+s[b:]
s=s.replace('   begin(-1)',"""   rc.boundary(j,digest,'Reviewer',plan=plan,env=env,files=files,attempt=attempt)
   begin(-1)""")
s=s.replace(' except Exception as e:\n  j[',' except rc.Paused:\n  p.audit(s,"team "+j["id"],"paused")\n except Exception as e:\n  j[')
s=s.replace("  for x in steps:\n   if x['state']=='queued'", """  if j['state']=='paused':
   current=None;lock.release();return
  for x in steps:
   if x['state']=='queued'""")
s=s.replace('  finally:lock.release()',"""   if j.get('recoverable'):rc.path(j['id']).unlink(missing_ok=True)
  finally:current=None;lock.release()""")
put('team.py',s)
s=read('conversation.py').replace("labels['team']=","labels.update(pause='Pause workflow',resume='Resume workflow')\nlabels['team']=")
s=s.replace(" elif op=='team':"," elif op in ('pause','resume'):\n  import recovery\n  data,detail=recovery.proposal(a.get('id',''),s,op)\n elif op=='team':")
s=s.replace(" elif op=='delegate' and", """  if a.get('checkpoint')=='yes':
   data['checkpoint']='yes';detail='Pause before coding. Fresh owner confirmation required to resume.\\n'+detail
 elif op=='delegate' and""")
s=s.replace(" if op=='team':\n  import team"," if op in ('pause','resume'):\n  import recovery\n  return recovery.perform(r)\n if op=='team':\n  import team").replace("'Queued' if op=='team'","'Queued' if op in ('team','resume')")
put('conversation.py',s)
put('action.html',read('action.html').replace('r.op=="team"','r.op in ("team","resume")'))
put('portal.py',read('portal.py').replace("  if self.path=='/agents/memory':","  if self.path.startswith(('/agents/pause/','/agents/resume/')):\n   import recovery\n   return recovery.render(self,body)\n  if self.path=='/agents/memory':"))
put('traffic.py',read('traffic.py').replace('  if not j[\'end\'] and not lock.locked():',"""  import team,recovery
  recovery.decorate(j)
  if not j['end'] and j['state']!='paused' and not (lock.locked() and team.current==j['id']):"""))
s=read('traffic.js').replace("'queued','done'","'queued','paused','done'").replace('x.end||data.time','x.end||x.paused_at||data.time')
a=s.index('\n',s.index(" if(j.memory)"))
s=s[:a]+"""
 if(j.checkpoint){
  const op=j.control
  $('head').innerHTML+='<div style="padding:10px 0">Checkpoint · '+esc(j.checkpoint)+' · Resumes '+(j.resumes||[]).length+'　'+
  (['pause','resume'].includes(op)?'<a style="color:inherit;text-decoration:underline" href="/agents/'+op+'/'+esc(j.id)+'">'+label(op)+' workflow</a>':op==='inspect'?'Inspect partial changes before a new request':op==='pending'?'Pause requested':'')+'</div>'
 }
"""+s[a:]
put('traffic.js',s)
s=read('smart_bridge.py').replace('    m=re.fullmatch(r"team(?:',"""    m=re.fullmatch(r"(pause|resume) ([a-f0-9]{20})",text)
    if m:return m[1],dict(id=m[2])
    m=re.fullmatch(r"team checkpoint (mixed|gemma|adaptive) (unittest|python|node): +(.+)",text,re.S)
    if m:return "team",dict(prompt=m[3],profile=m[1],suite=m[2],checkpoint="yes")
    m=re.fullmatch(r"team(?:""")
put('smart_bridge.py',s)
s=read('platform_mcp.py').replace(" tool('team',",""" tool('pause','Propose a pause at the next stage boundary.',{'id':'workflow ID'},['id']),
 tool('resume','Propose resuming an existing checkpoint with new approval.',{'id':'workflow ID'},['id']),
 tool('team',""").replace("{'prompt':'exact requested change','profile'","{'checkpoint':'yes to pause before coding','prompt':'exact requested change','profile'")
put('platform_mcp.py',s)
