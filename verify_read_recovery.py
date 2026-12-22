"""Real OpenCode + controlled local provider. Forces three bad edits and Lead takeover."""
if __name__=='__main__':
 import peers_inference as pi,verify_e_smoke,gemma_context as gc,coordination,contextlib,peers,peers_runtime,desk
 from unittest.mock import patch
 from pathlib import Path
 import json,traffic
 seen=[];dev=0;lead=0;state={}
 def stream(s,port,p,role):
  global lead,dev
  state['root']=s.project_root
  def call(name,**args):
   out=coordination.answer('')
   out['message']['tool_calls']=[dict(function=dict(name=name,arguments=args))]
   return out
  if role=='developer':
   dev+=1
   if dev==1:return call('read',path='label.js')
   return call('edit',path='label.js',oldString='const greeting = "Hey";',newString='const greeting = "Hello";')
  if role!='tech-lead':return coordination.answer('Example')
  lead+=1
  body=json.dumps(p['messages'])
  seen.append(body)
  print('Lead',lead,'Dev',dev,flush=True)
  if lead==1:return call('subagent',agent='developer',description='Update greeting',prompt='Update label.js greeting to Hello')
  if lead==2:
   assert 'nearest_source_only' in body and 'Hey' in body and 'Hi' in body
   return coordination.answer('I am now running a shell command. Waiting for shell command result.')
  if lead==3:
   assert 'No shell invocation' in body
   return call('inspect_evidence',what='failures',path='')
  if lead==4:
   assert 'Requested evidence' in body
   return call('read',path='label.js')
  if lead in (5,6,7):return call('read',path='label.js')
  if lead==8:
   assert 'Repeated read withheld' in body
   assert not any(t['function']['name']=='read' for t in p['tools'])
   return call('shell_edit',path='label.js',start=1,end=1,replacement='const greeting = "Hello";')
  if lead==9:return call('read',path='label.txt')
  if lead==10:return call('patch_lines',path='label.txt',start=1,end=1,replacement='Hello')
  if lead==11:return call('shell',command='node --check label.js')
  return coordination.answer('Implemented the requested changes and checked syntax.')
 with patch.object(pi,'stream',stream),patch.object(peers,'gateway',lambda:contextlib.nullcontext(1)),patch.object(gc,'check',return_value=True),patch.object(gc,'model_state',return_value={'digest':'synthetic'}),patch.object(peers_runtime,'admit'):
  verify_e_smoke.main()
 rows=traffic.records(state['root'])[1]
 print([(r['role'],r['tool'],r['status']) for r in rows])
 assert len([r for r in rows if r['role']=='Tech Lead' and r['tool']=='edit' and r['status']=='completed'])==2
 assert any(r['tool']=='shell' and 'exit 0' in r['label'] for r in rows)
 assert len([r for r in rows if r['role']=='Tech Lead' and r['tool']=='read' and r['label']=='label.js'])==2
 assert (state['root']/'label.txt').read_text().strip()=='Hello'
 print('Read recovery PASS')
