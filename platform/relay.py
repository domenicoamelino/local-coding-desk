import socketserver as ss,socket,http.server as h,http.client as c,sys,json,subprocess,os
class Unix(ss.ThreadingUnixStreamServer):
 daemon_threads=True
 def get_request(self):
  s,_=super().get_request();return s,('localhost',0)
class Handler(h.BaseHTTPRequestHandler):
 def do_POST(self):
  size=int(self.headers.get('Content-Length',-1))
  if self.path!='/v1/chat/completions' or not 0<size<4000000:return self.send_error(403)
  d=json.loads(self.rfile.read(size))
  if d['model']!=sys.argv[1]:return self.send_error(403)
  d['think']=False
  d['reasoning_effort']='none'
  conn=c.HTTPConnection('127.0.0.1',11435,timeout=400)
  conn.request('POST',self.path,json.dumps(d),{'Content-Type':'application/json'})
  r=conn.getresponse();self.send_response(r.status);self.send_header('Content-Type',r.getheader('Content-Type','application/json'));self.end_headers()
  while block:=r.read1(65536):
   if r.status!=200:print(block[:250],flush=True)
   self.wfile.write(block)
if __name__=='__main__':Unix(sys.argv[2],Handler).serve_forever()
