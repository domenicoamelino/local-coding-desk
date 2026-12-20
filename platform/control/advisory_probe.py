from bench6 import *
import escalation as es
for role,m,prompt,validator in [('Developer',G,'Suggest only a concise Python correction. Candidate uses isinstance(cents,int) and accepts True by mistake. Reject booleans with ValueError while keeping integer refunds. No tools.',lambda s:'bool' in s.lower() and 'ValueError' in s),('Reviewer',G,'Mandatory independent gate failed. Requested settle(rows), implementation defines only total(rows). First word PASS or FIX, then explain the public name mismatch in one sentence.',lambda s:es.verdict_ok(s,False) and 'settle' in s)]:
 if json.loads(sp.check_output(['bash','web3/check','/api/session/active'],cwd=BASE/'platform'))['data']:raise SystemExit('busy')
 n=dict(name=role,model=m);j=dict(steps=[n],profile='adaptive')
 try:
  response=es.escalate(j,n,'Injected failure',prompt,lambda j:None,validator)
  n['output']=response;print(role,response[:250],flush=True)
 finally:
  (out/(role+'.log')).write_text(json.dumps(n))
  print(n.get('escalation'),flush=True)
