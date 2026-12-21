from team import root,p,json,time,clean,lock,Path
import sqlite3,threading,os,outcome
cache=None
guard=threading.Lock()
def read(db,s,links):
 if not db.is_file():return []
 if db.resolve()!=db or any(Path(str(db)+x).is_symlink() for x in ('-wal','-shm','-journal')):raise ValueError()
 c=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=.3)
 try:
  c.execute('pragma trusted_schema=off')
  c.execute('pragma query_only=on')
  c.row_factory=sqlite3.Row
  jobs=[]
  for row in c.execute('select id,title,time_busy,time_idle from session_v2 order by time_updated desc'):
   sid=row['id'];j=None
   for m in c.execute("select id,type,time_created,data from session_message where session_id=? order by seq",(sid,)):
    typ=m['type'];a=m['time_created']/1000;d=json.loads(m['data'])
    if typ=='user':
     if j and not j['end']:
      j.update(state='interrupted',end=a)
     j=dict(id=m['id'],project=s,title=clean(d.get('text') or row['title'] or 'Request')[:240],source='SMARTINI' if (row['title'] or '').startswith('SMARTINI - ') else 'OpenCode',session=sid,start=a,end=0,state='queued',steps=[])
     jobs.append(j)
    elif j and typ=='idle':
     j.update(end=a,state='done' if d.get('outcome')=='succeeded' else 'failed')
    elif j and typ=='assistant':
     j['state']='in-progress'
     model=(d.get('model') or {}).get('id','')
     parts=[json.loads(r[0]) for r in c.execute("select data from session_part where message_id=? and type in ('text','tool') order by ordinal",(m['id'],))]
     end=d.get('time',{}).get('completed',0)/1000
     for part in parts or [{}]:
      st=part.get('state',{});status=st.get('status')
      name=part.get('name') or 'OpenCode'
      text=part.get('text','')
      if status:text=str(st.get('error') or status)+' '+', '.join(d.get('snapshot',{}).get('files',[]))
      j['steps'].append(dict(name=name,tool_status=status,model=model,start=a,end=end,state='failed' if status=='error' else 'done' if end else 'in-progress',output=clean(text)[:900]))
  for m in c.execute('select id,session_id,time_created from session_inbox'):
   if m['session_id'] not in links:
    jobs.append(dict(id=m['id'],project=s,title='Queued OpenCode request',session=m['session_id'],source='OpenCode',start=m['time_created']/1000,end=0,state='queued',steps=[]))
  for j in jobs:
   outcome.direct(j)
   if not j['steps']:j['steps']=[dict(name='OpenCode',start=j['start'],end=j['end'],state=j['state'],output='Waiting for model' if not j['end'] else j['state'])]
   if j['session'] in links:
    n=links[j['session']]
    n['calls']=j['steps']
  return [j for j in jobs if j['session'] not in links]
 finally:c.close()
health={}
def metrics():
 global health
 if health.get('at',0)<time.time()-20:
  try:
   h=p.snapshot()
   health=dict(at=time.time(),mode=h['mode'],blocked=p.reasons(h),free=h['free'],reserve=h['reserve'],models=h['models'],load=h['load'],cpu=h['cpu'])
  except Exception:health=dict(at=time.time(),error=True)
 return health
def audit_tail():
 from collections import deque
 with (p.STATE/'operations.jsonl').open() as f:
  lines=deque(f,maxlen=80)
 return [[clean(v)[:85] for v in json.loads(x)] for x in reversed(lines) if x.endswith('\n')]
def collect():
 jobs=[];bad=[];links={}
 import workflow
 for j in workflow.records(root):
  import team,recovery
  recovery.decorate(j)
  if not j['end'] and j['state']!='paused' and not (lock.locked() and team.current==j['id']):
   j['state']='interrupted'
   for x in j['steps']:
    if x['state']=='in-progress':x['state']='interrupted'
  jobs.append(j)
  for n in j['steps']:
   if n.get('session'):links[n['session']]=n
 import decisions
 for job in jobs:decisions.decorate(job)
 jobs=list(workflow.project(jobs, detailed=True))
 dirs=[(x.name,x/'state') for x in p.TASKS.iterdir() if (x/'info').is_file()]+[('pilot',p.BASE/'web/data')]
 for s,d in dirs:
  try:jobs.extend(read(d/'share/opencode/opencode.db',s,links))
  except Exception:bad.append(s)
 import next_profile
 jobs.extend(next_profile.records())
 jobs.sort(key=lambda j:(j['state']=='in-progress',j['state']=='queued',j['start']),reverse=True)
 return dict(time=time.time(),active=p.active(),health=metrics(),audit=audit_tail(),jobs=jobs,errors=bad)
def route(path):
 global cache
 if path=='/agents/data':
  with guard:
   if not cache or time.time()-cache['time']>1.5:cache=collect()
   return 200,'application/json',json.dumps(cache).encode()
 if path in ('/agents/','/agents/app.js'):
  return (200,'text/html',Path('traffic.html').read_bytes()) if path.endswith('/') else (200,'application/javascript',Path('traffic.js').read_bytes())
 return 404,'text/plain',b'Missing'

