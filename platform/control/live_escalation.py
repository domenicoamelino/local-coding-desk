from bench6 import *
import escalation as es
target=ac.spec('Implement settle(rows) in fees.py','unittest')
j=dict(profile='adaptive',steps=[])
def route(role,prompt,validator,reason):
 n=dict(name=role,model=Q);j['steps'].append(n)
 result=es.escalate(j,n,reason,prompt,lambda j:None,validator)
 print(role,n['escalation'],result[:260],flush=True)
 return result
assert not es.plan_ok('Use total(x) in a.py',['settle(rows)','fees.py'])
route('Architect','Give a 35-word plan containing exact strings fees.py and settle(rows). Sum signed cents; skip cancelled rows.',['unused'] if False else lambda x:es.plan_ok(x,['settle(rows)','fees.py']),'Wrong contract in injected plan')
raw=json.loads((out/(Q+'-Tester.json')).read_text())['text']
assert not es.valid_cases(raw,target)
req='Implement settle(rows) in fees.py. rows is one list of dicts. Sum signed integer cents. Ignore cancelled=true rows before checking cents. Reject missing cents, boolean or noninteger with ValueError. Cover empty, refunds with positives, cancelled missing cents, boolean, string and missing cents.'
result=route('Acceptance design',es.design_prompt(target,req),lambda x:es.valid_single(x,target),'Invalid independent test design')
norm=es.single(result,target)
print('Test coverage',score('Tester',norm),norm,flush=True)
j['normalized_cases']=json.loads(norm)
(out/'escalation.log').write_text(json.dumps(j))
