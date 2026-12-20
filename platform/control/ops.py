from gitgate import *
from urllib.request import Request,urlopen
import threading
mutate=threading.Lock()
def active():return (BASE/'managed/active').read_text().strip()
def tool(*a):return cmd(str(PLAT/'phase4/task'),*a,cwd=PLAT)
def touch(s):(space(s)/'seen').touch()
def down(s):
 for k in ['api','db','site']:stop(s,k)
 if preview()==s:(STATE/'preview').unlink()
 return 'Environment stopped. Files and database retained.'
def preview():
 f=STATE/'preview'
 return f.read_text().strip() if f.exists() else ''
def running():
 return {x[3:-3] for x in run('docker','ps','--filter','label=um870.owner=phase4b','--format','{{.Names}}').splitlines() if x.endswith('-db') and x.startswith('uc-')}
def check_idle(s,now):
 marker=space(s)/'seen'
 if not marker.exists():touch(s);return
 if now-marker.stat().st_mtime>1800:
  down(s);audit(s,'idle stop','ok')
def monitor():
 while True:
  try:
   with mutate:
    for s in running()|({preview()} if preview() else set()):check_idle(s,time.time())
  except Exception:audit('-','monitor','unavailable')
  time.sleep(60)
def plan(text):
 s=snapshot()
 blocks=reasons(s,0 if 'gemma4:26b' in s['models'] else 23552,512)
 if blocks:raise ValueError(', '.join(blocks))
 choices=['Node 24','Python 3.12','React + FastAPI + PostgreSQL 17']
 message='Pick one stack for the user project, using full stack for projects with both backend and frontend. Return only the specified JSON. Project: '+text[:800]
 schema={'type':'object','properties':{'stack':{'type':'string','enum':choices}},'required':['stack']}
 payload=dict(model='gemma4:26b',messages=[dict(role='user',content=message)],think=False,stream=False,format=schema,options=dict(num_ctx=32768,num_predict=100,temperature=0))
 stack=json.loads(json.load(urlopen(Request('http://127.0.0.1:11435/api/chat',json.dumps(payload).encode(),{'Content-Type':'application/json'}),timeout=240))['message']['content'])['stack']
 if stack not in choices:raise ValueError('Unsupported stack')
 return f"Gemma recommends {stack}. SMARTINI mode {s['mode']}. Available {s['free']} MiB. Keep {s['reserve']} MiB free. Review package installation before tests. Database and preview each require a separate confirmation. No changes made."
def act(op,s,x):
 if op in ('packages','db','node','python','preview','stop'):
  import fcntl
  with open(STATE/'build.lock','a') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   return operation(op,s,x)
 return operation(op,s,x)
def operation(op,s,x):
 if op=='plan':return plan(x.get('request',''))
 name(s)
 if op=='review':return review(s) or 'Clean working tree'
 if op=='stop':return down(s)
 admit(4096,4096)
 if op=='blank':return tool('blank',s)
 if op=='clone':
  src=x.get('url','')
  if not re.fullmatch(r'https://github[.]com/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+',src):raise ValueError('Enter public https://github.com/owner/repository')
  return tool('clone',s,src)
 if op=='new':return tool('new',name(x['repo']),s)
 if op=='open':
  import team
  if team.lock.locked():raise ValueError('Team running')
  return tool('open',s)
 task(s)
 if op=='starter':
  w=task(s)
  if any(k.name!='.git' for k in w.iterdir()):raise ValueError('Starter requires an empty task')
  for f in Path('expense').iterdir():
   if f.suffix not in ('.py','.ts','.tsx'):continue
   with (w/f.name).open('xb') as out:out.write(f.read_bytes())
  return 'Expense starter created. Implement monthly(rows) in summary.py and run tests.'
 if op=='packages':return provision(s,x.get("extra",""))
 if op not in ('db','python','node','preview'):raise ValueError('Unsupported action')
 if s not in running() and len(running())>=2:raise ValueError('Stop an idle environment first')
 touch(s)
 if op=='db':db(s);return 'PostgreSQL ready'
 if not all((space(s)/f'ready{i}').exists() for i in [0,1]):raise ValueError('Approve the packages first')
 if op in ['python','node']:return offline(s,op)
 if s not in running():raise ValueError('Start the database first')
 if own(s,'site'):raise ValueError('Stop the Next preview first')
 if preview() and preview()!=s:raise ValueError('Stop the previous preview before switching')
 offline(s,'build')
 offline(s,'serve')
 for _ in range(40):
  time.sleep(.5)
  if (space(s)/'api/api.sock').is_socket() and own(s,'api'):
   (STATE/'preview').write_text(s)
   return 'Preview enabled'
 raise ValueError('Check api.py and dependencies')
