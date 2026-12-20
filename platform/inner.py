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
sys.exit(subprocess.call(sys.argv[1:]))
