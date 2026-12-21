"""Owner-confirmed operations. No incoming sandbox message can confirm a request."""
from portal import *
import socketserver,stat,project_memory as pm
requests={}
base='https://'+host
target=base+':8445/action/'
editor=base+':8444/'
view=base+':8446/'
labels={'create':'Create empty project and activate','switch':'Activate task','branch':'Create and activate worktree','clone':'Clone public repository and activate a worktree','db':'Start private PostgreSQL','packages':'Install project dependencies','preview':'Build and start preview','stop':'Stop environment','starter':'Copy expense starter','commit':'Prepare commit','push':'Prepare push'}
def prune():
 for k in list(requests):
  if requests[k]['expiry']<time.monotonic():del requests[k]
labels.update(remember='Save project memory',retire='Retire project memory')
labels.update(pause='Pause workflow',resume='Resume workflow')
import next_profile as nx
labels.update(nx.OPS)
labels['team']='Run five-agent workflow'
labels['delegate']='Send coding task to OpenCode'
def propose(scope,p,origin='OpenCode'):
 if scope!=active():raise ValueError('Inactive session. Reload OpenCode.')
 op=p['tool'];a=p['args']
 if not isinstance(a,dict) or not all(isinstance(v,str) for v in a.values()):raise ValueError('Expected text fields')
 prune()
 if op=='answer':
  import delivery
  return delivery.answer(scope,a.get('id',''),a.get('answer','').strip(),origin)
 if op=='questions':
  import questions
  return json.dumps(dict(inbox=base+':8445/agents/questions',questions=[dict(x,url=base+':8445'+x['path']) for x in questions.pending(scope)]))
 if op=='profile':return nx.describe(scope)
 if op=='memory':return json.dumps(pm.view(scope),ensure_ascii=False)
 if op=='status':
  import questions
  h=snapshot()
  return json.dumps(dict(inbox=base+':8445/agents/questions',questions=[dict(x,url=base+':8445'+x['path']) for x in questions.pending(scope)],current=scope,mode=h['mode'],blocked=reasons(h),free_mib=h['free'],reserve_mib=h['reserve'],database=scope in running(),preview=view if preview()==scope else None,tasks=sorted(d.name for d in TASKS.iterdir() if (d/'info').is_file()),repositories=sorted(d.name for d in (BASE/'managed/repos').iterdir() if (d/'.git').is_dir())))
 if op=='result':
  r=requests.get(a.get('id'))
  if not r or r['source']!=scope:raise ValueError('Unknown or expired')
  return r['state']
 if op=='review':return review(scope)[:12000] or 'Clean'
 if len(requests)>=64:raise ValueError('Too many requests. Wait five minutes.')
 data={};s=scope;detail=''
 if op in ['create','branch','switch','clone']:
  s=name(a['project'])
  if op=='switch':
   if s!='pilot':task(s)
  elif s=='pilot' or (TASKS/s).exists():raise ValueError('Task name unavailable')
  if op=='branch':
   data['repo']=name(a['repo']);detail='Source: '+data['repo']
   if not (BASE/'managed/repos'/data['repo']/'.git').is_dir():raise ValueError('Unknown repository')
  if op in ('clone','create') and (BASE/'managed/repos'/s).exists():raise ValueError('Repository name unavailable')
  if op=='clone':
   src=a['url']
   if not re.fullmatch(r'https://github[.]com/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+',src) or '..' in src:raise ValueError('Use a public GitHub HTTPS URL without credentials')
   data['url']=src;detail='Download: '+src
  detail+='\nSwitching restarts the isolated editor. Close old tabs. Start a fresh session in /task to continue.'
 elif op in ('remember','retire'):
  data,detail=pm.prepare(s,op,a);data['actor']=origin
 elif op in ('pause','resume'):
  import recovery
  data,detail=recovery.proposal(a.get('id',''),s,op)
 elif op=='team':
  task(s)
  data=dict(prompt=a['prompt'].strip(),profile=a.get('profile','mixed'),suite=a.get('suite','unittest'),origin=origin)
  if not 1<=len(data['prompt'])<=4000 or data['profile'] not in ('mixed','gemma','adaptive') or data['suite'] not in ('unittest','python','node'):raise ValueError('Invalid team settings')
  import acceptance,architect
  cfg=data['architecture']=architect.route(data['profile'])
  spec=acceptance.spec(data['prompt'],data['suite'])
  gate=('Independent tests before coding: '+spec['path']+' / '+spec['name']+'('+', '.join(spec['args'])+'). Offline pinned container, no mounts.' if spec else 'No single supported function detected. Manual review required. To specify one, include a line such as Accept: calc.py double(n)')
  import feature_range as ec,reliability as rel
  profile=ec.profile(s,data['suite'],data['prompt'])
  if profile:
   if spec:raise ValueError('Choose one contract')
   data['expense_contract']=profile
   gate='Independent expense v1 checks · '+profile[:16]+' · '+('API, leap months, PostgreSQL, strict bounds, rollups. Only api.py, summary.py, api_test.py.' if data['suite']=='python' else 'TypeScript, amount, repeat parser and form wiring. Only main.tsx, money.ts, money.test.ts. Browser validation follows separately.')
  import coordination
  full=coordination.contract(s,data['suite'],data['prompt'])
  if full:
   if profile or spec or data['prompt'].startswith('Exact patch. '):raise ValueError('Choose one acceptance profile')
   data['full']=full
   gate='Full stack · existing expense starter only. Both Python and Node tests, isolated database tests, offline Chromium with synthetic data. No preview launch. Category: '+str(full['category'] or 'generic smoke, manual review required')+'. Allowed files: '+', '.join(full['files'])
  if data['suite']=='node' and (task(s)/'package.json').is_file() and nx.detect(s):
   key,_=nx.proposal(s,'next-check')
   data['next_key']=key
   gate+=' Offline Next.js production build and Chromium checks using previously approved dependencies. No preview or install. Manual review required.'
  if data['suite']=='node' and not (profile or full or spec or data.get('next_key')):
   import standalone_web as web
   site=web.proposal(task(s),data['prompt'])
   if site:
    data['site']=site
    gate=web.instructions(site)+' Allow offline execution of the listed site files before and after edits in disposable Chromium. No Git, server deployment or external network. Manual review required.'
  if data['profile']=='adaptive':gate+='\nAdaptive: local text-only escalation, at most four consultations. No additional tools, edits or retries.'
  detail=gate+'\nAllow isolated edits, tests and up to one correction. No provisioning or Git approval. '+data['profile']+' / '+data['suite']+'\n'+data['prompt']
  from team import contract as signatures
  data['reliability']=rel.configure(data['prompt'])
  if data['reliability']['range']:
   gate='Independent expense v2 checks '+profile[:16]+' - v1 plus four first_day and last_day cases. '+('Check API dates against PostgreSQL.' if data['suite']=='python' else 'Check rangeMessage and form wiring. Browser review follows separately.')
   detail=gate+detail[detail.index('\nAllow isolated'):]
  constraints=architect.contract(data['prompt'],spec,[] if spec else signatures(data['prompt'],data['suite']))
  detail+='\nBase roles: '+', '.join(k+' = '+v for k,v in cfg['roles'].items())
  if cfg.get('repair_model')!=cfg['model']:detail+='\nOne replan may use '+cfg['repair_model']+' with the same independent review and scope.'
  detail+='\nArchitect '+cfg['model']+' · independent validator '+cfg['validator']+' · read-only repository symbols and framework checks. One replan maximum. No development without validation.'
  if full and constraints['files']:raise ValueError('Use one scope. Full stack uses the whole starter with a validated plan.')
  if data['reliability']['range'] and constraints['files']!=ec.SCOPES[data['suite']]:raise ValueError('Specify exact approved range files')
  detail+='\nModel capacity wait up to 420s per model admission. Preserve existing public definitions in scoped code. One correction including stalled edits. Three denied tool calls stop this team editor. Partial changes may be tested within scope. Blockers require owner input.'
  detail+=' Two identical failed edit anchors stop the team editor even across reads.'
  if full and data['profile']!='mixed' and full['category']:detail+=' After a repeated category edit failure, the sandbox worker may append '+full['category']+' to the single unchanged categories array in main.tsx within the validated plan. Syntax and hash checks, guarded rollback and the existing correction limit apply.'
  import coordinator
  cfg9=coordinator.contract(s,data)
  if data.get('site') and (cfg9 or data['reliability']['exact'] or set(constraints['files'])-set(data['site']['files'])):
   raise ValueError('Standalone browser checks require existing site files and a standard team request')
  if cfg9:
   if spec:raise ValueError('Choose coordinated assignments or single-function acceptance')
   data['coordinator']=cfg9
   detail+='\n'+coordinator.describe(cfg9,full)
  elif data['reliability']['exact']:
   import exact_patch
   if data['profile']!='mixed':raise ValueError('Exact patch requires mixed team')
   filename=exact_patch.target(constraints['files'])
   if (task(s)/filename).resolve()!=task(s)/filename or not (task(s)/filename).is_file() or (task(s)/filename).is_symlink():raise ValueError('Existing regular file required')
   import engine
   mode='Structural string append '+str(engine.directive(data['prompt'])) if engine.directive(data['prompt']) else 'Qwen3-Coder proposes replacements with verified indentation recovery'
   detail+='\nEXACT PATCH: '+mode+'. Syntax checks and guarded rollback. Only the fixed network-isolated patch worker may write '+filename+'. No free-form editor fallback. Existing tests must be retained.'
  elif data['profile']!='gemma' and constraints['files']:detail+=' Text-only Qwen3-Coder 30B edit advice. Only the OpenCode Developer edits.'
  if any(constraints.values()):detail+='\nPlan constraints: '+json.dumps(constraints,ensure_ascii=False)
  if a.get('checkpoint')=='yes':
   data['checkpoint']='yes';detail='Pause before coding. Fresh owner confirmation required to resume.\n'+detail
 elif op=='delegate' and origin=='SMARTINI':
  task(s)
  data={'prompt':a['prompt']}
  detail='Allow OpenCode to edit and test the active isolated workspace. Review this prompt carefully.\n'+a['prompt']
 elif op=='environment':
  task(s);op=a.get('operation')
  if op in ('packages','preview') and not a.get('extra'):op=nx.route(s,op)
  if op in nx.OPS:
   key,detail=nx.proposal(s,op)
   data=dict(profile_key=key,revision=fingerprint(s))
  elif op not in ('db','packages','preview','stop','starter'):raise ValueError('Unsupported environment request')
  if op=='packages':
   data['extra']=a.get('extra','');extras(data['extra'])
   detail='npm and PyPI registry access. No lifecycle scripts or source distributions.\n'+str(NODE+PYTHON)+'\n'+data['extra']
  if op=='preview':detail='Build main.tsx and serve api.py on '+view
  if op=='db':detail='Start the project database with persistent storage.'
  if op=='stop':detail='Stop this task’s database and preview. Preserve its data.'
 elif op=='git_request':
  task(s);op=a.get('operation')
  if op not in ('commit','push'):raise ValueError('Unknown Git operation')
  data={'files':a.get('files',''),'message':a.get('message','')}
  detail='Request review ONLY. A separate confirmation is mandatory.\n'+data['message']+'\n'+data['files']
 else:raise ValueError('Unsupported tool')
 if op in ('team','delegate'):
  v=pm.view(s);data['memory_revision']=v['revision']
  detail+='\nProject memory revision '+str(v['version'])+' · '+str(len(v['notes']))+' approved notes. Review /agents/memory before confirming.'
 key=secrets.token_urlsafe(24)
 if op=='team' and origin=='SMARTINI':
  import delivery
  data['watch']=delivery.key(key)
 requests[key]=dict(source=scope,op=op,task=s,detail=origin+"\n"+detail,data=data,state='Pending owner decision',digest=fingerprint(s) if (TASKS/s/'info').exists() else '',expiry=time.monotonic()+300)
 audit(s,'chat '+op,origin+' proposed')
 return f'Pending only. Show this exact link to the owner: [Review {op} for {s}]({target}{key}). Expires in five minutes. Stop here.'
class Broker(socketserver.StreamRequestHandler):
 def handle(self):
  self.connection.settimeout(4)
  try:
   scope,p=json.loads(self.rfile.readline(24000))
   if p.get('tool') in ('desk_chat','desk_ticket'):
    import desk_chat
    reply=[200,desk_chat.manager(scope,p)]
   else:
    if not mutate.acquire(timeout=3):raise ValueError('Busy, retry later')
    try:reply=[200,propose(scope,p)]
    finally:mutate.release()
  except (ValueError,KeyError,TypeError) as e:reply=[400,str(e)[:200]]
  except Exception:reply=[503,'Could not prepare request']
  self.wfile.write(json.dumps(reply).encode()+b'\n')
def start():
 f=STATE/'proposals.sock'
 if f.is_socket():f.unlink()
 server=socketserver.UnixStreamServer(str(f),Broker)
 os.chmod(f,0o600)
 threading.Thread(target=server.serve_forever,daemon=True).start()
def perform(r):
 op,s,d=r['op'],r['task'],r['data']
 if op in nx.OPS:return nx.execute(s,op,d)
 if op in ('create','clone','branch','switch'):
  if json.loads(cmd('bash','web3/check','/api/session/active',cwd=PLAT))['data']:raise ValueError('Editor busy. Wait until it is idle, then request again.')
  if op=='create':act('blank',s,{})
  if op=='clone':act('clone',s,d);act('new',s,dict(repo=s))
  if op=='branch':act('new',s,d)
  return act('open',s,{})
 if op in ('remember','retire'):
  import team
  if team.lock.locked() or team.api('/active'):raise ValueError('Wait until the editor and team are idle')
  return pm.apply(s,op,{k:v for k,v in d.items() if k!='actor'},d['actor'])
 if op in ('team','delegate') and pm.view(s)['revision']!=d['memory_revision']:raise ValueError('Memory changed, request again')
 if op in ('pause','resume'):
  import recovery
  return recovery.perform(r)
 if op=='team':
  import team
  return team.submit(r)
 if op=='delegate':
  admit(4096,1024)
  def api(path,body=None):
   args=[] if body is None else ['-H','Content-Type: application/json','-d',json.dumps(body)]
   return json.loads(cmd('bash','web3/check','/api/session'+path,*args,cwd=PLAT,timeout=12))['data']
  if api('/active'):raise ValueError('OpenCode busy')
  sid=api('',{'title':'SMARTINI - '+s})['id']
  if not re.fullmatch('ses_[a-zA-Z0-9]+',sid):raise ValueError('Unexpected session ID')
  import desk_chat
  api('/'+sid+'/prompt',{'text':desk_chat.handoff(s,d['prompt'])})
  return 'Submitted. Open the SMARTINI - '+s+' session in OpenCode to follow progress. '+sid
 if op in ['commit','push']:
  if not r.get('git'):raise ValueError('Owner directive missing')
  if active()==s:raise ValueError('Switch away from the task before final Git approval.')
  return execute(r['git'],op.upper()+' agent/'+s)
 return act(op,s,d)
template4=jinja2.Environment(loader=jinja2.FileSystemLoader('.'),autoescape=True).get_template('action.html')
def action(h,body):
 key=h.path[len('/action/'):]
 if not mutate.acquire(timeout=3):return h.reply(409,'text/plain',b'Busy. Retry.')
 try:
  prune();r=requests.get(key)
  if not r:return h.reply(410,'text/plain',b'Unknown or expired request. Ask OpenCode to propose it again.')
  s,op=r['task'],r['op']
  isgit=op in ('commit','push')
  phrase=('REQUEST '+op.upper() if not r.get('git') else op.upper()+' agent/'+s) if isgit else 'APPROVE'
  if body is not None:
   x=dict(url.parse_qsl(body.decode(),max_num_fields=5))
   if not hmac.compare_digest(x.get('csrf',''),csrf):return h.reply(403,'text/plain',b'Stale form.')
   if r.get('used'):return h.reply(409,'text/plain',b'Already decided.')
   r['used']=True
   try:
    if x.get('decision')!='confirm':r['state']='Declined'
    elif x.get('phrase')!=phrase:raise ValueError('Incorrect confirmation')
    elif not r.get('git') and active()!=r['source']:raise ValueError('Workspace changed')
    elif r['digest']!=(fingerprint(s) if (TASKS/s/'info').exists() else ''):raise ValueError('Source changed')
    elif isgit and not r.get('git'):
     plan=intent(s,op,r['data']['files'],r['data']['message'])
     new=secrets.token_urlsafe(24)
     requests[new]=dict(r,git=plan,used=False,detail=json.dumps(plan,indent=2).replace('\\n','\n')+'\nActivate another task before confirming. Reopen this page within five minutes.',state='Pending final Git confirmation',expiry=time.monotonic()+300)
     r['state']='Review prepared';audit(s,'chat '+op,'owner requested review')
     h.send_response(303);h.send_header('Location','/action/'+new);h.end_headers();return
    else:
     audit(s,'chat '+op,'owner confirmed')
     result=perform(r)
     r['state']='Queued' if op in ('team','resume') else 'Completed';r['result']=result[:1500]
   except Exception as e:r['state']='Blocked or failed';r['result']=str(e)[:800]
   audit(s,'chat '+op,r['state'])
  return h.reply(200,'text/html',template4.render(r=r,csrf=csrf,phrase=phrase,label=labels[op],editor=editor,view=view).encode())
 finally:mutate.release()
