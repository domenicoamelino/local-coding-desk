import os,subprocess,threading,time,secrets,json,tempfile,http.server
from pathlib import Path
import desk,peers,traffic,coordination,peers_supervisor as sup
from unittest.mock import Mock
def run(auto=False):
 root=Path(tempfile.mkdtemp(dir=desk.WORK,prefix='e-test-'))
 env=peers.peers_runtime.environment()
 for k in ('CONFIG','DATA','CACHE','STATE'):env['XDG_'+k+'_HOME']=str(desk.STATE/k.lower())
 project=root/'project';project.mkdir()
 (project/'sample.txt').write_text('Before\n')
 hit=threading.Event();release=threading.Event();returned=threading.Event()
 class Model(http.server.BaseHTTPRequestHandler):
  def log_message(self,*a):pass
  def do_POST(self):
   data=json.loads(self.rfile.read(int(self.headers['content-length'])))
   names=[x['function']['name'] for x in data.get('tools',[])]
   role='lead' if 'subagent' in names else 'dev' if 'edit' in names else 'other'
   print(role,len(data['messages']),flush=True)
   m=dict(role='assistant',content='Done')
   def tool(name,**args):
    m.update(content='',tool_calls=[dict(id='call_'+secrets.token_hex(8),index=0,type='function',function=dict(name=name,arguments=json.dumps(args)))])
   if role=='lead':
    if not any(x['role']=='assistant' for x in data['messages']):tool('subagent',agent='developer',description='Update greeting',prompt='Update sample.txt')
    elif hit.is_set():
     assert b.ready.wait(8)
     packet={'messages':[]}
     w.before('tech-lead',packet,[],{}, {})
     assert 'sample.txt' in packet['messages'][-1]['content']
     returned.set()
   elif role=='dev':
    if not any(x['role']=='tool' for x in data['messages']):tool('read',path='sample.txt')
    elif (project/'sample.txt').read_text().strip()=='Before':tool('edit',path='sample.txt',oldString='Before',newString='After')
    else:hit.set();release.wait(30)
   finish='tool_calls' if m.get('tool_calls') else 'stop'
   def packet(msg,reason):return 'data: '+json.dumps(dict(id='chatcmpl-demo',model=desk.model,object='chat.completion.chunk',created=int(time.time()),choices=[dict(index=0,delta=msg,finish_reason=reason)]))+'\n\n'
   body=(packet(m,None)+packet({},finish)+'data: [DONE]\n\n').encode()
   if role=='dev' and hit.is_set():return
   self.send_response(200);self.send_header('Content-Type','text/event-stream');self.send_header('Content-Length',str(len(body)));self.end_headers()
   try:self.wfile.write(body)
   except OSError:pass
 srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),Model)
 threading.Thread(target=srv.serve_forever,daemon=True).start()
 (project/'opencode.json').write_text(json.dumps(peers.profile(srv.server_port,folder=True)))
 
 print(root)
 w=coordination.Watch(Mock());live=traffic.Traffic(project,w,True);live.start()
 try:
  with sup.service(project,env) as (url,client,port,password):
   if auto:w.limits.update(quiet_seconds=1,stall_seconds=3)
   b=sup.Bridge(live,port,password)
   try:
    q=subprocess.Popen([desk.EXE,'run','--server',url,'--format','json','--agent','tech-lead','--model','local/'+desk.model,'Update greeting'],cwd=project,env=client,stdout=(root/'events').open('wb'),stderr=subprocess.STDOUT)
    try:
     assert hit.wait(20),(root/'events').read_text()[-500:]
     for _ in range(60):
      if b.status.get('developer') and b.status.get('changed'):break
      time.sleep(.1)
     print(b.status)
     assert b.status['changed']==['sample.txt']
     assert b.status['power']=='System awake requested'
     assert not b.control('return','wrong')
     import urllib.request as u
     def control(name,valid=True):
      r=u.Request(live.url+'control',json.dumps(dict(action=name,developer=b.status.get('developer'),active=b.status.get('active'))).encode(),{'Origin':live.url.rsplit('/',2)[0],'X-Peers':'control' if valid else 'wrong'})
      try:return u.urlopen(r,timeout=4).status
      except u.HTTPError as e:return e.code
     assert control('return',False)==403
     if auto:b.generating('developer');b.chunk();b.generation['output']=time.time()-10
     else:subprocess.run(['node','verify_traffic.cjs',live.url],check=True,timeout=24)
     for _ in range(60):
      if w.blocks:break
      time.sleep(.1)
     release.set()
     print(w.last_block)
     assert w.blocks==1 and returned.wait(6)
     assert (project/'sample.txt').read_text().strip()=='After'
     q.wait(12)
     for _ in range(60):
      if not b.status.get('active'):break
      time.sleep(.1)
     assert not b.status.get('active')
     if auto:b.generating(None)
     for _ in range(60):
      if b.status.get('power')=='Idle sleep allowed':break
      time.sleep(.1)
     assert b.status['power']=='Idle sleep allowed'
     assert control('pause')==204 and b.hold=='pause'
     assert control('resume')==204 and not b.hold
     assert control('stop')==204 and b.hold=='stop'
     assert control('resume')==409
     print('PASS')
    finally:
     release.set()
     if q.poll()==None:q.terminate();q.wait()
   finally:b.close()
 finally:live.close();srv.shutdown()
 if not auto:subprocess.run(['node','verify_traffic.cjs',(root/'Agent Traffic.html').as_uri()],check=True,timeout=20)
if __name__=='__main__':run();run(True)
