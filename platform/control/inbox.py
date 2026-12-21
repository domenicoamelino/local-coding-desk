import json,time,re
from pathlib import Path
import resolution as res,portal as p
def records():
 import team
 import workflow
 jobs={j['id']:j for j in workflow.records(team.root)}
 roots={item['id']:chain[0]['id'] for chain in workflow.chains(jobs.values()) for item in chain}
 rows=[]
 for k,j in jobs.items():
  def row(key,text,answer,kind,state,stage,excerpt=False):
   return dict(key=key,id=k,workflow=roots[k],project=j['project'],stage=stage,state=state,kind=kind,question=text,answer=answer,excerpt=excerpt,title=j['title'],source=j['source'],date=time.strftime('%d %b · %H:%M',time.localtime(j['start'])),start=j['start'],follow=j.get('followup'),parent=j.get('parent'),cycle=j.get('cycle',False))
  if j.get('question') and j.get('end'):
   child=jobs.get(j.get('followup'),{})
   if child.get('project')!=j['project']:child={}
   r=row(k,j['question'],j.get('answer') or child.get('title',''),j.get('kind') or res.kind(j['question']),j['state'],j['blocked_at'],bool(child and not j.get('answer')))
   r['prior']=[old for old in res.history(j) if res.related(j['question'],old['question'])]
   r['cycle']=r['cycle'] or bool(r['prior'])
   rows.append(r)
  for i,v in enumerate(j.get('resolved',[])):
   rows.append(row(k+'-'+str(i),v['question'],v['answer'],v['kind'],'verified',v['stage']))
 return sorted(rows,key=lambda r:(r['state']=='needs-input',r['start']),reverse=True)
def page(h,k=None,error=''):
 rows=records()
 selected=next((x for x in rows if x['key']==k),None) if k else next(iter(rows),None)
 if k and not selected:return h.reply(404,'text/plain',b'Question not found')
 active=p.active()
 editable=bool(selected and selected['state']=='needs-input' and selected['project']==active)
 digest=p.fingerprint(active) if editable else ''
 prior=[]
 if selected:
  ids={r['id'] for r in selected.get('prior',[])}
  prior=[r for r in rows if r['key'] in ids]
 html=p.jinja2.Environment(autoescape=True).from_string(Path('inbox.html').read_text()).render(rows=rows,item=selected,active=active,editable=editable,csrf=p.csrf,digest=digest,prior=prior,error=error,count=sum(r['state']=='needs-input' for r in rows))
 return h.reply(200,'text/html',html.encode())
