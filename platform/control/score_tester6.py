from bench6 import *
import escalation as es,team
req=tests['Tester'].split('Return only')[0]
target=ac.spec('Implement settle(rows) in fees.py','unittest')
oracle="""def settle(rows):
 total=0
 for row in rows:
  if row.get('cancelled') is True:continue
  x=row.get('cents')
  if type(x)!=int:raise ValueError()
  total+=x
 return total"""
records=[]
for f in sorted(out.glob('*improved.log')):
 d=json.loads(f.read_text());d['baseline']=0
 try:
  result=es.single_cases(d['text'],target,req)
  d['combined']=score('Tester',result)
  d['cases']=json.loads(result)
  d['oracle_result']=ac.evaluate(target,d['cases'],oracle)[1]
 except (TypeError,ValueError) as e:
  d['combined']=0;d['blocked']=str(e)
 records.append(d)
 print(d['model'],d['score'],d['combined'],d.get('oracle_result',d.get('blocked')))
(out/'tester-results.log').write_text(json.dumps(records,indent=2))
