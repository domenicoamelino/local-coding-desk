"""Two real OpenCode sessions (parent and child), deterministic responses, synthetic disposable files."""
if __name__=='__main__':
 import autonomous as auto,peers_inference as pi,gemma_context as gc,coordination,contextlib,peers,peers_runtime,desk
 from unittest.mock import patch
 from pathlib import Path
 import json,traffic,os,subprocess,tempfile,shutil
 dev=0;lead=0
 project=Path(tempfile.mkdtemp(dir=desk.WORK,prefix='auto-test-'))/'project'
 (project/'tools').mkdir(parents=True)
 (project/'label.js').write_text('const greeting = "Hi";\n')
 (project/'tools/check.mjs').write_text('import {readFileSync} from "node:fs"; console.log(readFileSync("label.js","utf8"));')
 inv={p.relative_to(project):p.read_bytes() for p in project.rglob('*') if p.is_file()}
 grants=auto.Grants(project,shutil.which('node.exe'),inv)
 assert grants.approve(lambda _:'ALLOW 1 2')
 def stream(s,port,p,role):
  global lead,dev
  def call(name,**args):
   out=coordination.answer('')
   out['message']['tool_calls']=[dict(function=dict(name=name,arguments=args))]
   return out
  if role=='developer':
   dev+=1
   if dev==1:return call('shell',command=auto.TEST)
   if dev==2:return call('read',path='label.js')
   if dev==3:return call('edit',path='label.js',oldString='Hi',newString='Hello')
   if dev==4:return call('shell',command=auto.TEST)
   return coordination.answer('Updated greeting and verified with the approved script.')
  if role!='tech-lead':return coordination.answer('Example')
  lead+=1
  if lead==1:return call('subagent',agent='developer',description='Update greeting',prompt='Update label.js greeting to Hello')
  if lead==2:return call('shell',command=auto.TEST)
  if lead==3:return call('shell',command='node --check label.js')
  return coordination.answer('Reviewed the change and verified syntax.')
 run=subprocess.run
 def cli(args,*a,**kw):
  if isinstance(args,list) and args[:2]==[desk.EXE,'--server']:
   args=[desk.EXE,'run',*args[1:],'--format','json','--agent','tech-lead','--model','local/'+desk.model,'Update the greeting to Hello']
   with (project.parent/'events.jsonl').open('wb') as out:return run(args,*a,stdout=out,timeout=60,**kw)
  return run(args,*a,**kw)
 with patch.object(pi,'stream',stream),patch.object(peers,'gateway',lambda:contextlib.nullcontext(1)),patch.object(gc,'check',return_value=True),patch.object(gc,'model_state',return_value={'digest':'synthetic'}),patch.object(peers_runtime,'admit'),patch.object(subprocess,'run',cli),patch.object(os,'startfile'):
  peers.session(project,folder=True,grants=grants)
 rows=[json.loads(line)['data'] for line in (project.parent/'engineering/validation.jsonl').read_text().splitlines()]
 print([(x['role'],x['args']['command'],x['exit']) for x in rows])
 assert [x['role'] for x in rows]==['Developer','Developer','Tech Lead','Tech Lead']
 assert all(x['exit']==0 and x['authorization']=='session' for x in rows)
 assert 'Hi' in rows[0]['output'] and 'Hello' in rows[1]['output']
 assert not any(x['tool']=='shell' for x in traffic.records(project)[1])
 print('Autonomous two-role check PASS')
