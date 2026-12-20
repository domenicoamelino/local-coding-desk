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
  j=json.loads(f.read_text())
  if j.get('watch')!=token or j.get('source')!='SMARTINI':continue
  if not j['end']:return 'WAIT'
  if j['state']=='needs-input':return text(j)
  return 'STOP'
 return 'STOP'
def answer(scope,k,answer,origin):
 import conversation as c,questions
 j=questions.load(k)
 if j['project']!=scope:raise ValueError('Wrong project')
 return questions.proposal(j,answer,False,origin)[0]
