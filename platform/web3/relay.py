import subprocess
import socketserver as ss,socket,http.server as h,http.client as c,sys,json,subprocess,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'control'))
import project_memory
class Unix(ss.ThreadingUnixStreamServer):
 daemon_threads=True
 def get_request(self):
  s,_=super().get_request();return s,('localhost',0)
class Handler(h.BaseHTTPRequestHandler):
 def do_POST(self):
  if len(sys.argv)==4 and self.path in ('/internal/test/python','/internal/test/node'):
   r=subprocess.run(['/usr/bin/python3','-B','control/check-run',sys.argv[3],self.path.split('/')[-1]],capture_output=True,timeout=210)
   self.send_response(200 if not r.returncode else 422);self.end_headers();self.wfile.write(r.stdout[:5500]);return
  size=int(self.headers.get('Content-Length',-1))
  if self.path=='/internal/workspace' and 0<size<=16000:
   data=json.loads(self.rfile.read(size))
   with socket.socket(socket.AF_UNIX) as u:
    u.settimeout(40);u.connect(os.path.expanduser('~/ai-coding/control-state/proposals.sock'))
    u.sendall(json.dumps([sys.argv[3] if len(sys.argv)==4 else 'pilot',data]).encode()+b'\n')
    code,text=json.loads(u.makefile('rb').readline(100000))
   self.send_response(code);self.end_headers();self.wfile.write(text.encode());return
  if self.path!='/v1/chat/completions' or not 0<size<4000000:return self.send_error(403)
  d=json.loads(self.rfile.read(size))
  if d['model'] not in ('gemma4:26b','qwen3.5:9b-q8_0'):return self.send_error(403)
  if len(sys.argv)==4:
   import desk_chat
   request=desk_chat.select(d,sys.argv[3])
   if request:
    try:text=desk_chat.answer(sys.argv[3],request)
    except Exception:text='Planner unavailable. Check workspace and workflow status before retrying.'
    kind,body=desk_chat.response(d,text)
    self.send_response(200);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(body)));self.end_headers()
    self.wfile.write(body);return
  if subprocess.call(["python3","-B","control/gate",d["model"]]):return self.send_error(503)
  if subprocess.call(['python3','web3/prepare.py',d['model']]):return self.send_error(503)
  if len(sys.argv)==4:project_memory.inject(sys.argv[3],d)
  d['think']=False
  d['reasoning_effort']='none'
  conn=c.HTTPConnection('127.0.0.1',11435,timeout=400)
  conn.request('POST',self.path,json.dumps(d),{'Content-Type':'application/json'})
  r=conn.getresponse();self.send_response(r.status);self.send_header('Content-Type',r.getheader('Content-Type','application/json'));self.end_headers()
  while block:=r.read1(65536):
   if r.status!=200:print(block[:250],flush=True)
   self.wfile.write(block)
if __name__=='__main__':Unix(sys.argv[2],Handler).serve_forever()
