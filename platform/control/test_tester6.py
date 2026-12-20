from bench6 import *
import escalation as es,team
target=ac.spec('Implement settle(rows) in fees.py','unittest')
req=tests['Tester'].split('Return only')[0]
def test(t):
 good='''def settle(rows):
 total=0
 for row in rows:
  if row.get("cancelled"):continue
  if type(row.get("cents"))!=int:raise ValueError()
  total+=row["cents"]
 return total'''
 cases=json.loads(es.single_cases(t,target,req))
 assert score("Tester",json.dumps(cases))==6
 assert ac.evaluate(target,cases,good)[0]
 for x in [good.replace("settle","wrong"),good.replace('if row.get("cancelled"):continue','if row.get("cancelled") and "cents" in row:continue'),good.replace('type(row.get("cents"))!=int','not isinstance(row.get("cents"),int)'),good.replace('if type','if "cents" not in row:continue\n  if type'),good.replace('total+=row["cents"]','total+=abs(row["cents"])')]:
  assert not ac.evaluate(target,cases,x)[0]
 print("PASS control and five mutants",len(cases))
for m in [G,Q]:
 text=json.loads((out/(m+'-improved.log')).read_text())['text']
 test(text)
 assert not es.valid_design('[]',target,req)
 assert not es.valid_design('[{"input":[],"value":0},{"input":[{}],"value":0},{"input":[{"cancelled":true}],"value":0}]',target,req)
print("PASS malformed and inconsistent expectations rejected")

