from preview import *
import base64,hmac,html,jinja2,urllib.parse as url,http.server as h
host=json.loads(run('tailscale','status','--json'))['Self']['DNSName'].rstrip('.')
owner=(STATE/'identity').read_text().strip()
tokens={}
csrf=secrets.token_urlsafe(32)
template=jinja2.Environment(loader=jinja2.FileSystemLoader('.'),autoescape=True).get_template('portal.html')
def operator(addr,port):
 import struct
 try:
  with socket.socket(socket.AF_UNIX) as probe:
   probe.settimeout(2)
   probe.connect(os.environ['XDG_RUNTIME_DIR']+'/um870-peer.sock')
   probe.sendall(struct.pack('!HH',addr,port))
   return probe.recv(1)==b'Y'
 except OSError:return False
class H(h.BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def reply(self,status,mime,data):
  self.send_response(status)
  self.send_header('Content-Type',mime+'; charset=utf-8')
  self.send_header('Content-Length',str(len(data)))
  self.send_header('Cache-Control','no-store')
  self.send_header('X-Content-Type-Options','nosniff')
  self.send_header('Referrer-Policy','same-origin')
  if getattr(self,'site_response',False):
   import re as rx
   hashes=[]
   if mime=='text/html':
    for script in rx.findall(rb'<script(?:\s[^>]*)?>(.*?)</script\s*>',data,rx.I|rx.S):
     if script:hashes.append("'sha256-"+base64.b64encode(hashlib.sha256(script).digest()).decode()+"'")
   self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self' "+' '.join(hashes[:100])+"; style-src 'self' 'unsafe-inline'; font-src 'self' data:; connect-src 'self'; img-src 'self' data: blob:; media-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; worker-src 'none'")
  else:self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; connect-src 'self'; img-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; worker-src 'none'")
  if status==401:self.send_header('WWW-Authenticate','Basic realm="UM870 private"')
  self.end_headers();self.wfile.write(data)
 def serve(self,posting):
  port=self.server.server_address[1]
  admin=port==4105
  external=host+(':' + str(port+4340))
  local='127.0.0.1:'+str(port+10000)
  if self.headers.get('Host')==external:
   if not operator(self.client_address[1],port) or not owner or self.headers.get('Tailscale-User-Login')!=owner:return self.reply(403,'text/plain',b'Owner only')
   origin='https://'+external
  elif self.headers.get('Host')==local:
   secret=(STATE/('operator' if admin else 'viewer')).read_text().strip()
   if not hmac.compare_digest(self.headers.get('Authorization',''),'Basic '+base64.b64encode(('operator:'+secret).encode()).decode()):return self.reply(401,'text/plain',b'SSH access')
   origin='http://'+local
  else:return self.reply(403,'text/plain',b'Invalid host')
  body=None
  if posting:
   if self.headers.get('Origin')!=origin:return self.reply(403,'text/plain',b'Bad origin')
   n=int(self.headers.get('Content-Length','0'))
   if n<1 or n>64000:return self.reply(400,'text/plain',b'Body size')
   body=self.rfile.read(n)
  if not admin:
   s=preview()
   if not s:return self.reply(404,'text/plain',b'No active preview')
   self.site_response=own(s,'site')
   touch(s);return self.reply(*page(s,self.path,body))
  if self.path in ('/agents/inbox.js','/agents/questions-index'):
   if posting:return self.reply(405,'text/plain',b'Read only')
   if self.path.endswith('.js'):return self.reply(200,'application/javascript',Path('inbox.js').read_bytes())
   import inbox
   return self.reply(200,'application/json',json.dumps(['/agents/answer/'+r['key']+'#detail'+r['state'] for r in inbox.records()]).encode())
  if self.path=='/agents/questions' or self.path.startswith('/agents/answer/'):
   import questions
   return questions.render(self,body)
  if self.path.startswith(('/agents/pause/','/agents/resume/')):
   import recovery
   return recovery.render(self,body)
  if self.path=='/agents/memory':
   import memory_page
   return memory_page.render(self,body)
  if self.path.startswith('/agents/'):
   if posting:return self.reply(405,'text/plain',b'Read only')
   from traffic import route
   return self.reply(*route(self.path))
  if self.path.startswith('/action/'):
   from conversation import action
   return action(self,body)
  if self.path!='/':return self.reply(404,'text/plain',b'Missing')
  result='';pending=None;proposal=''
  if posting:
   x=dict(url.parse_qsl(body.decode(),max_num_fields=16))
   if not hmac.compare_digest(x.get('csrf',''),csrf):return self.reply(403,'text/plain',b'Stale form. Refresh.')
   op=x.get('op','');s=x.get('task','')
   if not mutate.acquire(False):return self.reply(409,'text/plain',b'Another operation is running')
   try:
    if op=='confirm':
     until,op,s,data,digest=tokens.pop(x['token'])
     if time.time()>until:raise ValueError('Expired')
     audit(s,op,'confirmation submitted')
     if op in ['commit','push']:result=execute(data,x.get('phrase',''))
     else:
      if x.get('phrase')!='APPROVE':raise ValueError('Approval required')
      if op!='clone' and digest!=fingerprint(s):raise ValueError('Source changed. Request again.')
      result=act(op,s,data)
     audit(s,op,'completed')
    elif op in ['commit','push','packages','db','preview','clone']:
     name(s)
     if op=='packages':extras(x.get('extra',''))
     data=intent(s,op,x.get('files',''),x.get('message','')) if op in ['commit','push'] else x
     proposal=json.dumps(data,indent=2).replace('\\n','\n') if op in ['commit','push'] else {'packages':'Registry access for npm and PyPI. No lifecycle scripts or source distributions. '+str(NODE+PYTHON)+" Additional packages: "+x.get("extra",""),'db':'Start private PostgreSQL 17 with persistent data','preview':'Compile main.tsx and serve api.py on the owner-only preview origin.','clone':'Import '+x.get('url','')}[op]
     key=secrets.token_urlsafe(32)
     tokens.clear();tokens[key]=(time.time()+300,op,s,data,fingerprint(s) if op!='clone' else '')
     pending=(key,op,s,op.upper()+' agent/'+s if op in ['commit','push'] else 'APPROVE')
     audit(s,op,'proposed')
    elif op in ['plan','blank','new','open','review','node','python','stop','starter']:
     if op!='plan':name(s)
     audit(s,op,'requested');result=act(op,s,x);audit(s,op,'completed')
    else:raise ValueError('Unknown action')
   except Exception as e:
    result='Blocked or failed: '+str(e)[:3000];audit('-',op[:24],'blocked or failed')
   finally:mutate.release()
  try:
   health=snapshot();issues=reasons(health)
  except Exception:health={};issues=['Health unavailable']
  ctx=dict(health=health,issues=issues,csrf=csrf,result=result,pending=pending,proposal=proposal,active=active(),tasks=sorted(d.name for d in TASKS.iterdir() if (d/'info').exists()),repos=sorted(d.name for d in (BASE/'managed/repos').iterdir() if (d/'.git').is_dir()),editor='https://'+host+':8444/',previewurl='https://'+host+':8446/' if origin.startswith('https') else 'http://127.0.0.1:14106/',visible=preview(),running=sorted(running()),events=(STATE/'operations.jsonl').read_text().splitlines()[-8:])
  self.reply(200,'text/html',template.render(**ctx).encode())
 def do_GET(self):
  try:self.serve(self.command=='POST')
  except Exception as exc:self.reply(503,'text/plain',b'Unavailable. Check service and environment.')
 do_POST=do_GET
def fingerprint(s):
 if not (TASKS/s/'info').exists():return ''
 h=hashlib.sha256((s+head(s)).encode())
 total=0
 for folder,dirs,files,fd in os.fwalk(task(s),follow_symlinks=False):
  for filename in sorted(files):
   if filename=='.git':continue
   f=os.open(filename,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY,dir_fd=fd)
   with os.fdopen(f,'rb') as src:
    st=os.fstat(f);total+=st.st_size
    if not stat.S_ISREG(st.st_mode) or total>200*1024**2:raise ValueError('Snapshot requires regular files up to 200 MiB total')
    h.update(os.fsencode(folder+'/'+filename));h.update(hashlib.file_digest(src,'sha256').digest())
 return h.hexdigest()
