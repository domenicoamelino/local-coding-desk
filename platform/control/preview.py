from ops import *
import socket,http.client
def page(s,path,body):
 if own(s,'site'):
  import next_profile
  return next_profile.serve(s,path,body)
 d=space(s)
 if path=='/':return 200,'text/html',b'<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Project preview</title><div id="root"></div><script src="/app.js"></script>'
 if path=='/app.js':
  fd=os.open(d/'dist/app.js',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
  with os.fdopen(fd,'rb') as f:
   if not stat.S_ISREG(os.fstat(fd).st_mode):raise ValueError('invalid asset')
   return 200,'text/javascript',f.read(4000000)
 if not re.fullmatch(r'/api/[A-Za-z0-9_/-]+',path):return 404,'text/plain',b'Missing'
 if not own(s,'api'):raise ValueError('Inactive')
 code="""import http.client,socket,sys
conn=http.client.HTTPConnection('localhost')
sock=socket.socket(socket.AF_UNIX)
sock.settimeout(8)
sock.connect('/link/api.sock')
conn.sock=sock
conn.request(sys.argv[1],sys.argv[2],sys.stdin.buffer.read(),{'Content-Type':'application/json'})
r=conn.getresponse()
sys.stdout.buffer.write(str(r.status).encode()+b' '+r.read(1000000))
"""
 proc=sp.run(['docker','exec','-i',ident(s,'api'),'python','-I','-S','-c',code,'POST' if body is not None else 'GET',path],input=body or b'',timeout=12,stdout=sp.PIPE,stderr=sp.DEVNULL,check=True)
 status,content=proc.stdout.split(b' ',1)
 if status not in (b'200',b'201',b'400',b'404',b'409',b'422',b'500'):raise ValueError('Unexpected response')
 return int(status),'application/json',content
