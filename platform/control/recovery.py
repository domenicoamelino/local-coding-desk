"""Private recovery data, separate from the dashboard and sandbox."""
import json,re,time,os,tempfile,threading,hashlib
import portal as p,project_memory as pm,acceptance as ac
ROOT=p.STATE/'checkpoints'
ROOT.mkdir(mode=0o700,exist_ok=True)
gate=threading.RLock()
class Paused(Exception):pass
def path(k):
 if not re.fullmatch('[a-f0-9]{20}',k):raise ValueError('Invalid workflow')
 return ROOT/(k+'.json')
def write(k,d):
 with tempfile.NamedTemporaryFile('w',dir=ROOT,delete=False) as f:
  json.dump(d,f);f.flush();os.fsync(f.fileno())
 os.replace(f.name,path(k))
def read(k):
 f=path(k)
 if not f.is_file():raise ValueError('No recovery record')
 return json.loads(f.read_text())
def init(j,d,digest):
 write(j['id'],dict(prompt=d['prompt'],revision=d['memory_revision'],digest=digest,pause=False,before_code=d.get('checkpoint')=='yes',stage='planning',created=time.time(),project=j['project'],profile=j['profile'],suite=j['suite']))
def boundary(j,digest,stage,**fields):
 if not j.get('recoverable'):return
 import team
 with gate:
  k=j['id'];d=read(k)
  d.update(fields,stage=stage,digest=digest)
  if d.get('before_code') and stage=='Developer':d.update(pause=True,before_code=False)
  if d['pause']:
   j.update(state='paused',paused_at=time.time())
   j.pop('pausing',None)
  j['checkpoint']=stage
  d['snapshot']=pm.sha(j);d['job']=j
  write(k,d);team.save(j)
  if d['pause']:raise Paused()
  if stage=='Developer':
   d['stage']='editing';write(k,d)
def inspect(k,s,op):
 import team
 d=read(k);j=json.loads((team.root/(k+'.json')).read_text())
 if j['id']!=k or j['end'] or s!=p.active() or s!=j['project'] or s!=d['project']:raise ValueError('Select the original active worktree and an unfinished run')
 if op=='pause':
  if not team.lock.locked() or team.current!=k or d['pause'] or j['state']=='paused':raise ValueError('No running workflow to pause')
 else:
  if team.lock.locked() or team.api('/active'):raise ValueError('Wait for idle editor and team')
  if d['stage']=='editing':raise ValueError('Interrupted edit. Review partial files and request a new plan.')
  if j['state']=='in-progress' and d.get('job') and j.get('seal')==d['job'].get('seal'):j=d['job']
  if d['stage'] not in ('Architect','Environment Manager','Acceptance design','Developer','Tester','Reviewer') or d.get('snapshot')!=pm.sha(j):raise ValueError('No matching stable checkpoint. Inspect the worktree.')
  if d['revision']!=pm.view(s)['revision'] or d['digest']!=p.fingerprint(s):raise ValueError('Workspace or memory changed. Request a new plan.')
  if j.get('seal') and ac.digest(json.loads((ac.ROOT/(k+'.json')).read_text()))!=j['seal']:raise ValueError('Independent tests changed')
 return j,d
def proposal(k,s,op):
 with gate:
  j,d=inspect(k,s,op)
  if op=='pause':return dict(id=k),'Pause '+k+' after the current stage. A final review may finish first.\n'+j['title']
  return dict(id=k,stamp=pm.sha(d)),('Resume '+k+' at '+d['stage']+' · '+j['profile']+' / '+j['suite']+' · memory v'+str(j['memory']['version'])+'\nSame isolated editing and test scope, original correction limit. No Git or provisioning.\n'+d['prompt'])
def perform(r):
 import team
 a=r['data'];k=a['id'];s=r['task']
 with gate:
  j,d=inspect(k,s,r['op'])
  if not j.get('architecture'):raise ValueError('Legacy checkpoint. New plan required.')
  if r['op']=='pause':
   d['pause']=True;write(k,d)
   return 'Pause requested at the next stage boundary.'
  if j['architecture']!=team.arch.route(j['profile']):raise ValueError('Team settings changed. New proposal required.')
  if a['stamp']!=pm.sha(d):raise ValueError('Stale checkpoint')
  p.admit(4096,1024)
  if not team.lock.acquire(False):raise ValueError('Team busy')
  try:
   d['pause']=False
   j.setdefault('resumes',[]).append(dict(at=time.time(),stage=d['stage'],since=j.pop('paused_at',None)))
   j['state']='queued';team.current=k
   d['snapshot']=pm.sha(j);d['job']=j;write(k,d);team.save(j)
   threading.Thread(target=team.work,args=(j,d['prompt'],d['digest'],pm.summary(pm.view(s)),d),daemon=True).start()
   return 'Queued. Monitor /agents/#'+k
  except Exception:
   team.current=None;team.lock.release();raise
def decorate(j):
 import team
 if j.get('recoverable') and not j['end']:
  with gate:
   try:d=read(j['id'])
   except Exception:return
   if team.current==j['id'] and team.lock.locked():
    j['control']='pending' if d['pause'] else 'pause'
   elif d.get('snapshot') and d['stage']!='editing':j['control']='resume'
   else:j['control']='inspect'
def render(h,body):
 import conversation as c
 try:
  op,k=h.path.split('/')[-2:];path(k)
  if op not in ('pause','resume'):raise ValueError('Unknown action')
  if body is None:
   return h.reply(200,'text/html',('<!doctype html><title>Workflow control</title><main style="font:17px system-ui;margin:8%"><h1>'+op.title()+' workflow</h1><p>'+k+'</p><form method=post><input type=hidden name=csrf value="'+c.csrf+'"><button style="padding:12px">Review '+op+'</button></form></main>').encode())
  if not c.hmac.compare_digest(dict(c.url.parse_qsl(body.decode(),max_num_fields=2)).get('csrf',''),c.csrf):return h.reply(403,'text/plain',b'Invalid form')
  if not c.mutate.acquire(timeout=3):raise ValueError('Busy')
  try:
   result=c.propose(c.active(),dict(tool=op,args=dict(id=k)),origin='Agent traffic')
   key=result.split(c.target)[1].split(')')[0]
   h.send_response(303);h.send_header('Location','/action/'+key);h.end_headers()
  finally:c.mutate.release()
 except ValueError as e:return h.reply(409,'text/plain',str(e).encode())

