"""Opt-in disposable local Gemma smoke check. No real project input."""
def main():
 import peers,desk,peers_supervisor as sup,subprocess
 original=sup.service
 from contextlib import contextmanager
 @contextmanager
 def test_service(project,env):
  with original(project,env) as values:
   yield values
   assert 'Hello' in (project/'label.js').read_text()
   assert (project/'label.txt').read_text().strip()=='Hello'
   print('Live Gemma files PASS')
 sup.service=test_service
 import tempfile
 from pathlib import Path
 project=Path(tempfile.mkdtemp(dir=desk.WORK,prefix='e-smoke-'))/'project'
 project.mkdir()
 (project/'label.js').write_text('const greeting = "Hi";\nconsole.log(greeting);\n')
 (project/'label.txt').write_text('Hi\n')
 (project/'AGENTS.md').write_text('Use node --check label.js to verify. label.txt is the example.')
 profile=peers.profile
 peers.profile=lambda port,probe,folder: profile(port,True,False)
 import os
 os.startfile=lambda url:None
 run=subprocess.run
 def cli(args,*a,**kw):
  if isinstance(args,list) and args[:2]==[desk.EXE,'--server']:
   args=[desk.EXE,'run',*args[1:],'--format','json','--agent','tech-lead','--model','local/'+desk.model,'Change the greeting to Hello in the application and its example. Please implement and verify.']
   with (project.parent/'events.jsonl').open('wb') as out:return run(args,*a,stdout=out,timeout=420,**kw)
  return run(args,*a,**kw)
 subprocess.run=cli
 peers.session(project)
if __name__=='__main__':main()
