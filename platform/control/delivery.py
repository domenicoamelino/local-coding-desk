import completion_policy as completion,decisions
import re,json,hashlib,time
def key(token):
 return hashlib.sha256(token.encode()).hexdigest()[:32]
def text(j):
 import conversation as c
 question=re.sub(r'[^\w .,?!-]',' ',j['question'])[:500]
 return '**'+j['blocked_at']+' needs your input** · '+j['project']+'\n\n'+question+'\n\n[Answer this question]('+c.base+':8445/agents/answer/'+j['id']+') · [Question inbox]('+c.base+':8445/agents/questions)'
def poll(token):
 import team,conversation as c
 # A digest only identifies the originating request. No approval or mutation.
 for k,r in list(c.requests.items()):
  if r['op']=='team' and r['data']['origin']=='SMARTINI' and key(k)==token:
   if not r.get('used') or r['state'].startswith('Pending'):return 'WAIT' if r['expiry']>time.monotonic() else 'STOP'
   if r.get('state')!='Queued':return 'STOP'
   break
 for f in team.root.glob('*.json'):
  if f.is_symlink() or not re.fullmatch('[a-f0-9]{20}',f.stem):continue
  j=json.loads(f.read_text())
  if j.get('watch')!=token or j.get('source')!='SMARTINI':continue
  import workflow
  j['workflow_id']=workflow.identity(j,team.root)
  return progress(j,c.base)
 return 'STOP'
def answer(scope,k,answer,origin):
 import conversation as c,questions
 j=questions.load(k)
 if j['project']!=scope:raise ValueError('Wrong project')
 return questions.proposal(j,answer,False,origin)[0]

def progress(j,base):
 if not re.fullmatch('[a-f0-9]{20}',j['id']):return 'STOP'
 wid=j.get('workflow_id',j['id'])
 if not re.fullmatch('[a-f0-9]{20}',wid):return 'STOP'
 if j['state']=='needs-input' and j.get('question'):return text(j)+decisions.chat(j)+'\n\n'+completion.summary(j)+'\n\n[Workflow]('+base+':8445/agents/#'+wid+')'
 # Only controlled labels enter chat. Logs, prompts and code stay on the owner dashboard.
 labels=[]
 for n in j.get('steps',[]):
  name=n.get('name','')
  state=n.get('state','')
  if state=='queued':continue
  if not re.fullmatch('[A-Za-z0-9 ()_-]{1,48}',name):name='Stage'
  if not re.fullmatch('[a-z-]{1,24}',state):state='updated'
  labels.append(name+' · '+state)
 state=j['state']
 if not re.fullmatch('[a-z-]{1,24}',state):state='updated'
 url=base+':8445/agents/#'+wid
 header='FINAL ' if j.get('end') or state=='paused' else 'LIVE '
 return header+'**'+state+'** · [Workflow]('+url+')\n\n'+' → '.join(labels[-8:])+decisions.chat(j)+('\n\n'+completion.summary(j) if header=='FINAL ' else '')
