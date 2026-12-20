from bench6 import *
import escalation as es
target=ac.spec('Implement settle(rows) in fees.py','unittest')
req=tests['Tester'].split('Return only')[0]
for m in [G,Q,C,D,L]:
 f=out/(m+'-improved.log')
 if f.exists():continue
 d=call(m,'Tester',es.design_prompt(target,req),True)
 try:
  norm=es.single(d['text'],target)
  d['score']=score('Tester',norm)
  es.single_cases(d['text'],target,req)
  d['format']='passed'
 except Exception as e:
  d.setdefault('score',0);d['format']=str(e)[:90]
 print(m,d['score'],d['format'],d['seconds'],flush=True)
 f.write_text(json.dumps(d))
