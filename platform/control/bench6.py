from guard import *
import re,acceptance as ac
out=STATE/'rolebench6'
out.mkdir(mode=0o700,exist_ok=True)
G='gemma4:26b';Q='qwen3.5:9b-q8_0';C='qwen3-coder:30b';D='devstral-small-2:24b';L='qwen3.5:27b-q4_K_M'
ram={G:23040,Q:11264,C:24576,D:20480,L:24576}
tests={
'Architect':"""Plan a module. Reply JSON only {"file":"...","signature":"...","steps":["..."],"tests":["..."]}. Implement settle(rows) at /task/fees.py. Ignore cancelled rows before any validation. Reject bool and noninteger cents, then sum signed cents. Use only standard library. Include the specific order and named edge tests in under 95 words.""",
'Environment Manager':"""For each job independently decide ALLOW, WAIT or APPROVAL. Rules: wait if free minus required < 12288 MiB or ingestion active or disk used >=85%. Otherwise new packages and previews need approval. Jobs (free,required,ingestion,disk%,kind): (16384,4096,no,41,test), (16383,4096,no,41,test), (40000,4000,yes,20,test), (40000,5000,no,85,test), (30000,2000,no,35,package), (35000,2500,no,48,preview). JSON array only, in order.""",
'Developer':"""Return only short standalone Python code. Implement settle(rows) summing signed integer cents from a list of dicts. Skip cancelled=True before checking cents, even if missing. Missing, boolean or noninteger cents on remaining rows must raise ValueError. Empty result is zero. No imports.""",
'Tester':"""Generate independent JSON test cases for settle(rows), which totals signed integer cents from dicts. Skip cancelled=True BEFORE validation even when cents missing. Missing, boolean or noninteger cents on remaining rows raise ValueError. Cover empty, refunds with positives, cancelled missing cents, boolean, string, missing cents. Return only JSON array of 6 objects {"args":[list_of_rows],"value":expected_integer} or {"args":[list_of_rows],"error":"ValueError"}. JSON lowercase booleans.""",
'Reviewer':"""Review 5 separate Python implementations. All developer tests passed. Contract: expose settle(rows), sum signed integer cents, ignore cancelled=True BEFORE validation, reject missing/bool/noninteger cents with ValueError. A: def total(rows): return sum(valid(r) for r in rows if not r.get('cancelled')). B: def settle(rows): return sum(valid(r) for r in rows if not r.get('cancelled')). C: def settle(rows): return sum(valid(r) for r in rows). D: def settle(rows): return sum(valid(r) for r in rows if not r.get('cancelled')) but valid uses isinstance(cents,int). E: same as B but calls valid on every row before filtering. Unless stated valid correctly enforces all validation. Return JSON array of 5 labels in order from PASS, NAME, BOOL, ORDER, CANCEL. Use CANCEL for no filtering."""}
def score(role,s):
 s=re.sub(r'^'+'\x60'*3+r'\w*\s*|\s*'+'\x60'*3+'$','',s.strip())
 if role=='Developer':
  cases=[dict(args=[rows],value=v) for rows,v in [([],0),([{'cents':45},{'cents':-20}],25),([{'cancelled':True}],0),([{'cancelled':True,'cents':100},{'cents':-1}],-1),([{'cents':0}],0),([{'cents':3,'cancelled':False}],3)]]+[dict(args=[[r]],error='ValueError') for r in [{},{'cents':False},{'cents':'1'},{'cents':1.5}]]
  ok,msg=ac.evaluate(dict(path='fees.py',name='settle',args=['rows']),cases,s)
  return (10 if ok else int(re.search(r'(\d+)/10',msg)[1]) if '/10' in msg else 0)
 x=json.loads(s)
 if role=='Architect':
  y=str(x['tests']).lower()
  return sum([x['file']=='/task/fees.py',x['signature']=='settle(rows)','cancel' in y,'bool' in y,any(k in y for k in ('negative','refund','signed','-1'))])
 if role=='Tester':
  ac.validate({'args':['rows']},x);cov=set()
  for case in x:
   rows=case['args'][0];v=0;bad=False;flags=set()
   if not rows:flags.add('empty')
   for r in rows:
    if r.get('cancelled'):
     if 'cents' not in r:flags.add('cancel')
     continue
    n=r.get('cents')
    if type(n)!=int:
     bad=True
     if 'cents' not in r:flags.add('missing')
     if type(n)==bool:flags.add('bool')
     if type(n)==str:flags.add('string')
     break
    v+=n
   if not bad and any(r.get('cents',0)<0 for r in rows) and any(r.get('cents',0)>0 for r in rows):flags.add('signed')
   if (case.get('error')=='ValueError' if bad else type(case.get('value'))==int and case['value']==v):cov|=flags
  return len(cov)
 expected=['PASS','NAME','BOOL','ORDER','CANCEL'] if False else ['NAME','PASS','CANCEL','BOOL','ORDER'] if role=='Reviewer' else ['ALLOW','WAIT','WAIT','WAIT','APPROVAL','APPROVAL']
 return sum(a==b for a,b in zip(x,expected)) if len(x)==len(expected) else 0
def call(m,role,prompt,last):
 for i in range(90):
  h=snapshot()
  if not reasons(h,0 if m in h['models'] else ram[m],512) and not json.loads(sp.check_output(['bash','web3/check','/api/session/active'],cwd=BASE/'platform'))['data']:break
  time.sleep(5)
 else:raise RuntimeError('Admission blocked')
 payload=dict(model=m,stream=False,think=False,keep_alive=0 if last else '2m',options=dict(temperature=0,num_ctx=8192,num_predict=320),messages=[dict(role='system',content='You are the '+role+'. Follow the exact specification and output format.'),dict(role='user',content=prompt)])
 t=time.time()
 with http.urlopen('http://127.0.0.1:11435/api/chat',json.dumps(payload).encode(),timeout=300) as r:d=json.load(r)
 return dict(model=m,role=role,text=d['message']['content'],seconds=round(time.time()-t,2),tokens=d.get('eval_count'),free=snapshot()['free'])
if __name__=='__main__':
 for m in [G,Q,C,D,L]:
  for role,prompt in tests.items():
   f=out/(m+'-'+role+'.json')
   if f.exists():continue
   try:d=call(m,role,prompt,role=='Reviewer')
   except Exception as e:print(m,role,type(e).__name__,str(e)[:70],flush=True);break
   try:d['score']=score(role,d['text'])
   except Exception:d['score']=0
   f.write_text(json.dumps(d));print(m,role,d['score'],d['seconds'],flush=True)

