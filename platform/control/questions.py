"""Owner-only clarification. No old command or approval is reused."""
import re,json,hmac,html
import portal as p
class Need(Exception):pass

def ambiguity(text):
 if re.search(r'(?i)\b(?:undecided|unspecified|to be decided|tbd|not yet decided|ask me (?:first|before)|not sure whether)\b',text):
  if 'category' in text.lower() and 'missing' in text.lower():return 'When an expense has no category, should it be rejected or assigned a default? Specify the expected result and whether to change behavior or only test it.'
  return 'Which outcome should the implementation enforce? Please specify the expected behavior and an example before any edits.'
 if re.fullmatch(r'(?i)\s*(?:fix|improve|change|update|make better)(?: (?:this|it|the app|the project))?[.! ]*',text):
  return 'What is wrong today, and what should happen instead? Give one example and identify the affected screen or operation.'
 return ''
def pending(s):
 import team
 results=[]
 for f in sorted(team.root.glob('*.json'),key=lambda f:f.stat().st_mtime,reverse=True):
  j=json.loads(f.read_text())
  if j['project']==s and j['state']=='needs-input' and j.get('end'):
   results.append(dict(id=j['id'],question=j['question'],path='/agents/answer/'+j['id']))
   if len(results)==10:break
 return results

def load(k):
 import team
 if not re.fullmatch('[a-f0-9]{20}',k):raise ValueError('Invalid workflow')
 j=json.loads((team.root/(k+'.json')).read_text())
 if j['id']!=k or j['project']!=p.active() or j['state']!='needs-input' or not j['end']:raise ValueError('Select the original project and an open question.')
 return j
def link(j,parent,answer=''):
 import team
 if not parent:return
 old=load(parent)
 if old['project']!=j['project']:raise ValueError('Project changed')
 old.update(state='answered',followup=j['id'],answer=team.clean(answer)[:4000])
 import workflow
 j['parent']=parent
 j['workflow_id']=workflow.identity(old,team.root)
 team.save(old)
def proposal(j,answer,changed=False,origin='Owner clarification'):
 import conversation as c,team,resolution as res
 if not 2<=len(answer)<=4000 or team.clean(answer)!=answer:raise ValueError('Provide an answer without credentials.')
 if j.get('cycle') or res.repeated(j,j['question']):
  if not changed or len(answer)<20:raise ValueError('Repeated question. Supply new evidence through the inbox or close it.')
  if any(res.related(answer,x.get('answer','')) for x in res.history(j) if x.get('answer')):raise ValueError('This answer was already tried. Give new evidence or close the question.')
 replace=answer.lower().startswith('replace task:')
 original=j.get('request_excerpt','')
 if replace:prompt=answer[13:].strip()
 elif not original:prompt=answer
 else:prompt=original+'\nOwner clarification: '+answer
 if len(prompt)<8 or len(prompt)>4000 or ambiguity(answer if original and not replace else prompt):raise ValueError('Give a complete, unambiguous revised task. Start with Replace task: to replace the earlier text.')
 args=dict(prompt=prompt,profile=j['profile'],suite=j['suite'])
 if j.get('pause_before_code'):args['checkpoint']='yes'
 result=c.propose(j['project'],dict(tool='team',args=args),origin=origin)
 key=result.split(c.target)[1].split(')')[0]
 r=c.requests[key]
 r['data'].update(parent=j['id'],answer=answer)
 r['detail']='Follow-up to attempt '+j['id']+' in the same workflow. Review the complete new scope.\n'+r['detail']
 return result,key
def render(h,body):
 import conversation as c,team,inbox
 k=h.path.split('/')[-1]
 if not c.mutate.acquire(timeout=3):return h.reply(409,'text/plain',b'Busy')
 try:
  if body is None:return inbox.page(h,None if k=='questions' else k)
  j=load(k)
  a=dict(p.url.parse_qsl(body.decode(),max_num_fields=6))
  if not hmac.compare_digest(a.get('csrf','').encode(),p.csrf.encode()):return h.reply(403,'text/plain',b'Stale form')
  if a.get('decision')=='close':
   j.update(state='closed');team.save(j);p.audit(j['project'],'team '+k,'question closed')
   h.send_response(303);h.send_header('Location','/agents/questions');h.end_headers();return
  if a.get('digest')!=p.fingerprint(j['project']):raise ValueError('Files changed')
  try:_,key=proposal(j,a.get('answer','').strip(),a.get('changed')=='yes')
  except ValueError as exc:return inbox.page(h,k,team.clean(str(exc))[:250])
  if c.requests[key]['digest']!=a['digest']:raise ValueError('Project changed')
  h.send_response(303);h.send_header('Location','/action/'+key);h.end_headers()
 except (ValueError,FileNotFoundError,KeyError):return h.reply(409,'text/plain',b'Question unavailable or stale. Check active workspace and files. Nothing launched.')
 finally:c.mutate.release()
