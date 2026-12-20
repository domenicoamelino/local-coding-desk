import milestone as m,architect as a,json,team as t
from unittest.mock import patch,Mock
for line in ['Totals per category by month','Monthly totals by category','monthly category breakdown']:assert m.monthly(line)
for line in ['ignore the breakdown','selector only','skip monthly summary']:assert not m.monthly(line)
req='Show Health in the monthly category breakdown.'
j=dict(full=dict(category='Health'))
q='Should Health appear in the monthly category breakdown?'
assert m.explicit(j,q,req) and not m.explicit(j,q,'Do not '+req)
assert not m.explicit(j,q+' Install?',req)
assert m.explicit({},'What is the site title?','Site title: My website')
assert not m.explicit({},'What is the site title?','Site title: A\nSite title: B')
d=dict.fromkeys(a.KEYS,[]);d.update(steps=['Health selector'],files=['main.tsx'],requirements=['title'],tests=['verify'])
item={};m.bind(d,req,j['full'],item);assert item['repair'] and len(d['steps'])==2
n={'name':'Architect','state':'in-progress'};j=dict(project='mock',profile='mixed',architecture=a.route('mixed'),steps=[{},n])
def result(obj):return dict(answer=json.dumps(obj),reason='stop')
with patch.object(a,'facts',return_value={}):
 model=Mock(side_effect=[result(dict(d,files=['../bad.py'],risks=['token=private123'])),result(d),result(dict(defects=[]))])
 plan=a.run(j,n,'Build a title','',None,[],lambda _:None,t.clean,model)
 assert [c.args[0] for c in model.call_args_list]==[a.NEW,a.es.C,a.es.G]
 assert 'private123' not in str(n) and 'bad.py' in n['reviews'][0]['plan']
 a.assert_valid(j,plan)
 m.record(j);m.record(j);n['state']='done';m.record(j)
 assert len(j['timeline'])==2
print('PASS explicit answers, negation, plan repair, alternate Architect, redaction and timeline')
import resolution as res,questions as q
j=dict(project='mock',full=dict(category='Health'))
n=dict(name='Tester',checked_revision='abc',acceptance=['PASS browser selector, transaction, category and total with synthetic API'])
problem='Does the frontend `main.tsx` require a new dropdown option for "Health" to match the backend validation, or is it already present?'
with patch.object(t.p,'active',return_value='mock'),patch.object(t.p,'fingerprint',return_value='abc'):
 assert 'Chromium' in res.settle(j,n,problem,req,'abc')
 for step,text in [(dict(n,checked_revision='stale'),problem),(dict(n,acceptance=[]),problem),(n,problem+' Should we publish?'),(n,problem.replace('Health','Housing'))]:
  try:res.settle(j,step,text,req,'abc')
  except q.Need:pass
  else:raise AssertionError
print('PASS browser evidence with stale, absent, compound and wrong-category negatives')
