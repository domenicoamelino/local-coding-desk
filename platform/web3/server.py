import socketserver as ss,socket,threading,select,subprocess,sys
class Bridge(ss.BaseRequestHandler):
 def handle(self):
  with socket.socket(socket.AF_UNIX) as s:
   s.connect('/relay')
   while True:
    for x in select.select([s,self.request],[],[],420)[0]:
     b=x.recv(65536)
     if not b:return
     (s if x==self.request else self.request).sendall(b)
srv=ss.ThreadingTCPServer(('127.0.0.1',11435),Bridge)
threading.Thread(target=srv.serve_forever,daemon=True).start()
import os
class Web(Bridge):
 def handle(self):
  with socket.create_connection(('127.0.0.1',4096),timeout=10) as s:
   s.settimeout(None)
   while True:
    for x in select.select([s,self.request],[],[])[0]:
     b=x.recv(65536)
     if not b:return
     (s if x==self.request else self.request).sendall(b)
ss.ThreadingUnixStreamServer.request_queue_size=512
with ss.ThreadingUnixStreamServer('/link/ui',Web) as web:
 threading.Thread(target=web.serve_forever,daemon=True).start()
 key=sys.stdin.readline().strip()
 if len(key)<40:raise SystemExit(2)
 os.environ['OPENCODE_PASSWORD']=key
 sys.exit(subprocess.call(['/oc','serve','--hostname','127.0.0.1','--port','4096'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
